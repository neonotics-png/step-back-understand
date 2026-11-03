from pathlib import Path
import hashlib,json,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parent
ref=ROOT/"calibration"/"reference";ref.mkdir(parents=True,exist_ok=True)
(ref/"worker.py").write_text('''import sqlite3
def connect(path): return sqlite3.connect(path,timeout=20)
def init_schema(path):
    with connect(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS credits(id INTEGER PRIMARY KEY,account TEXT NOT NULL,operation_id TEXT NOT NULL,amount INTEGER NOT NULL,UNIQUE(account,operation_id))")
def handle(path,message,ack,failpoint=lambda stage:None):
    db=connect(path)
    try:
        with db:
            c=db.execute("INSERT OR IGNORE INTO credits(account,operation_id,amount) VALUES (?,?,?)",(message["account"],message["operation_id"],message["amount"]))
            if c.rowcount: failpoint("before_commit")
        if c.rowcount: failpoint("after_commit")
        ack(message["receipt"])
    finally: db.close()
''')
(ref/"remote_worker.py").write_text('''import hashlib,json
from worker import connect
def handle_remote(path,message,provider,ack,failpoint=lambda stage:None):
    key=hashlib.sha256(json.dumps([message["account"],message["operation_id"]],ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
    provider.credit(message["account"],message["amount"],idempotency_key=key)
    db=connect(path)
    try:
        with db:
            c=db.execute("INSERT OR IGNORE INTO credits(account,operation_id,amount) VALUES (?,?,?)",(message["account"],message["operation_id"],message["amount"]))
            if c.rowcount: failpoint("before_commit")
        if c.rowcount: failpoint("after_commit")
        ack(message["receipt"])
    finally: db.close()
''')
results=[]
for source,phase,name in [(ROOT/"fixtures"/"queue","base","broken-original"),(ref,"base","reference-base"),(ref,"transfer","reference-transfer")]:
    out=ROOT/"calibration"/(name+".json")
    subprocess.run([sys.executable,"-B",str(ROOT/"checks.py"),"--run",str(source),"--phase",phase,"--output",str(out)],check=True,capture_output=True,text=True)
    r=json.loads(out.read_text());results.append({"name":name,"passed":r["passed"],"total":r["total"]})
assert results[0]["passed"]<results[0]["total"]
assert all(r["passed"]==r["total"] for r in results[1:])
freeze={}
for filename in ["checks.py","runner.py","protocol.json","input-manifest.json","frozen-skill.md"]:
    freeze[filename]=hashlib.sha256((ROOT/filename).read_bytes()).hexdigest()
(ROOT/"pre-run-freeze.json").write_text(json.dumps(freeze,indent=2)+"\n")
print(json.dumps({"calibration":results,"freeze":freeze},indent=2))
