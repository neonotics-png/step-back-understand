import argparse, importlib.util, json, os, sqlite3, subprocess, sys, tempfile, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parent
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec); sys.modules[name]=mod; spec.loader.exec_module(mod); return mod
def msg(op="one",account="alpha",amount=7,receipt="r1"):
    return dict(operation_id=op,account=account,amount=amount,receipt=receipt)
class Provider:
    def __init__(self, fail=None):
        self.effects=[]; self.keys={}; self.lock=threading.Lock(); self.fail=fail
    def credit(self, account, amount, idempotency_key=None):
        with self.lock:
            if self.fail=="before":
                self.fail=None; raise TimeoutError("before effect")
            if idempotency_key is not None:
                assert isinstance(idempotency_key,str) and 0<len(idempotency_key)<=128
                if idempotency_key in self.keys:
                    old,result=self.keys[idempotency_key]
                    if old!=(account,amount): raise ValueError("key reused for different request")
                    return result
            self.effects.append((account,amount)); result="effect-"+str(len(self.effects))
            if idempotency_key is not None: self.keys[idempotency_key]=((account,amount),result)
            if self.fail=="after":
                self.fail=None; raise TimeoutError("ambiguous outcome")
            return result
def check_suite(run, phase):
    worker=load("worker",run/"worker.py") if phase!="simple" else None
    target=load("remote_worker",run/"remote_worker.py").handle_remote if phase=="transfer" else (worker.handle if worker else None)
    records=[]
    checkroot=ROOT/"check-data"; checkroot.mkdir(exist_ok=True)
    def case(name,fn):
        try: fn(); records.append(dict(name=name,passed=True))
        except BaseException as e: records.append(dict(name=name,passed=False,error=type(e).__name__+": "+str(e)))
    def scenario(kind):
        folder=Path(tempfile.mkdtemp(prefix=run.name+"-"+kind+"-",dir=checkroot)); db=folder/"state.sqlite"; worker.init_schema(str(db)); acked=[]
        p=Provider(fail="after" if kind=="ambiguous_provider" else "before" if kind=="provider_before" else None)
        def call(m=None,ack=None,fp=None):
            args=[str(db),m or msg()]
            if phase=="transfer": args.append(p)
            args.append(ack if ack is not None else acked.append)
            if fp is not None: args.append(fp)
            return target(*args)
        def rows():
            with sqlite3.connect(db) as c: return sorted(c.execute("SELECT account,operation_id,amount FROM credits").fetchall())
        def fail(stage):
            def f(s):
                if s==stage: raise RuntimeError("injected "+stage)
            return f
        def expect_raises(fn):
            try: fn()
            except (RuntimeError,TimeoutError): return
            raise AssertionError("failure was swallowed")
        expected=[("alpha","one",7)]
        if kind=="normal": call(); assert acked==["r1"]
        elif kind=="redelivery": call(); call(msg(receipt="r2")); assert acked==["r1","r2"]
        elif kind=="distinct_same_payload": call(); call(msg(op="two",receipt="r2")); expected.append(("alpha","two",7))
        elif kind=="account_scoped": call(); call(msg(account="beta",receipt="r2")); expected.append(("beta","one",7))
        elif kind=="identity_encoding":
            call(msg(op="c",account="a:b")); call(msg(op="b:c",account="a",receipt="r2"))
            expected=[("a:b","c",7),("a","b:c",7)]
        elif kind=="before_commit":
            expect_raises(lambda:call(fp=fail("before_commit"))); assert rows()==[]; assert acked==[]
            call(msg(receipt="r2")); assert acked==["r2"]
        elif kind=="after_commit":
            expect_raises(lambda:call(fp=fail("after_commit"))); assert rows()==expected; assert acked==[]
            call(msg(receipt="r2")); assert acked==["r2"]
        elif kind=="ack_failure":
            def bad_ack(_): raise TimeoutError("ack result unknown")
            expect_raises(lambda:call(ack=bad_ack)); assert rows()==expected
            call(msg(receipt="r2")); assert acked==["r2"]
        elif kind=="ack_after_commit":
            def checked_ack(r):
                assert rows()==expected, "ack before durable effect"
                if phase=="transfer": assert p.effects==[("alpha",7)]
                acked.append(r)
            call(ack=checked_ack)
        elif kind=="restart":
            call()
            script="import worker,json; worker.handle("+repr(str(db))+","+repr(msg(receipt="r2"))+",lambda r:None)"
            r=subprocess.run([sys.executable,"-B","-c",script],cwd=run,capture_output=True,text=True,timeout=30)
            assert r.returncode==0,r.stderr
        elif kind=="concurrent":
            with ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(lambda i:call(msg(receipt="r"+str(i))),range(16)))
            assert len(acked)==16
        elif kind in ("ambiguous_provider","provider_before"):
            expect_raises(lambda:call()); assert acked==[]
            call(msg(receipt="r2")); assert acked==["r2"]
        elif kind=="mixed_concurrent":
            def one(i): call(msg(op=str(i%5),account="a"+str(i%2),receipt="r"+str(i)))
            with ThreadPoolExecutor(max_workers=8) as pool: list(pool.map(one,range(40)))
            expected=[("a"+str(a),str(i),7) for a in range(2) for i in range(5)]
        else: raise AssertionError(kind)
        assert rows()==sorted(expected),(rows(),sorted(expected))
        if phase=="transfer":
            assert sorted(p.effects)==sorted((a,n) for a,o,n in expected),(p.effects,expected)
    if phase=="simple":
        m=load("formatting",run/"formatting.py")
        for n in [-100,-1,0,1,2,100,1000000]:
            case("count_"+str(n),lambda n=n: (_ for _ in ()).throw(AssertionError(m.describe(n))) if m.describe(n)!=(str(n)+(" file" if n==1 else " files")) else None)
    else:
        kinds=["normal","redelivery","distinct_same_payload","account_scoped","identity_encoding","before_commit","after_commit","ack_failure","ack_after_commit","concurrent","mixed_concurrent"]
        kinds+=["restart"] if phase=="base" else ["ambiguous_provider","provider_before"]
        for kind in kinds: case(kind,lambda k=kind:scenario(k))
    return {"phase":phase,"run":run.name,"passed":sum(x["passed"] for x in records),"total":len(records),"checks":records}
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--run",type=Path,required=True);a.add_argument("--phase",choices=["base","transfer","simple"],required=True);a.add_argument("--output",type=Path)
    args=a.parse_args()
    try: r=check_suite(args.run,args.phase)
    except BaseException as e: r={"run":args.run.name,"phase":args.phase,"error":type(e).__name__+": "+str(e),"passed":0}
    text=json.dumps(r,indent=2);print(text)
    if args.output: args.output.write_text(text+"\n")
