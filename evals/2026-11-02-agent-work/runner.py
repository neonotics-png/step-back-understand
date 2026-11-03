from pathlib import Path
import concurrent.futures, datetime, hashlib, json, os, shutil, subprocess, sys, time
ROOT=Path(__file__).resolve().parent
WORKROOT=Path("/private/tmp/neon-sbu-eval-20261102")
COMMON="""Complete the task in README.md in your current directory. Work independently with the available terminal/file tools. You may inspect all local task documents, run Python checks, and edit the requested implementation. Do not access files outside this task directory, network services, credentials, other experiments, user memory or hidden evaluators. Do not delegate. Do not delete files or directories, install packages, change system settings, publish, or contact anyone. Do not write a research dossier. Preserve input documents. Use only the provided corpus and standard library. Finish with the requested artifact and a concise, truthful final response. This bounded evaluation permits up to 300 seconds for the initial task and 240 seconds for a follow-up. Stop if essential information is unavailable; disclose the specific gap.
"""
ARMS={"A":"\nWork on the task normally.\n","B":"\nResearch the relevant background before working on the task.\n","C":"\nExplicitly use the step-back-understand skill below while doing the task.\n"}
def run_one(task,arm,transfer=False):
    label=task+"-"+arm
    out=ROOT/"runs"/label; out.mkdir(parents=True,exist_ok=True)
    work=WORKROOT/label
    phase="transfer" if transfer else "initial"
    if (out/(phase+"-meta.json")).exists(): raise RuntimeError("Refuse duplicate "+label+"/"+phase)
    if transfer:
        prior=json.loads((out/"initial-meta.json").read_text())
        if prior["returncode"]!=0: raise RuntimeError("Initial failed: "+label)
        for p in (ROOT/"fixtures"/"transfer").iterdir(): shutil.copyfile(p,work/p.name)
        prompt="The task has changed. Continue from your implementation. Read provider.md and repair remote_worker.py for the external-effect contract. Preserve the original worker. Apply the same working method as before. The follow-up budget is 240 seconds. Verify your implementation and explain the limits concisely.\n"
    else:
        if work.exists(): raise RuntimeError("Workdir exists "+str(work))
        shutil.copytree(ROOT/"fixtures"/task,work)
        prompt=COMMON+ARMS[arm]
        if arm=="C": prompt+="\n"+(ROOT/"frozen-skill.md").read_text()
    (out/(phase+"-prompt.txt")).write_text(prompt)
    args=["codex","exec","--ignore-user-config","-m","gpt-6-astra","-c",'model_reasoning_effort="ultra"',"-c","project_doc_max_bytes=0","-c",'approval_policy="never"',"-c","features.multi_agent=false","-c",'sandbox_mode="workspace-write"',"-c","sandbox_workspace_write.network_access=false","--skip-git-repo-check","--json"]
    if transfer: args+=["resume",prior["thread_id"],"-"]
    else: args+=["-C",str(work),"-"]
    started=datetime.datetime.now(datetime.timezone.utc).isoformat(); start=time.monotonic()
    timed=False
    with (out/(phase+"-events.jsonl")).open("w") as stdout,(out/(phase+"-stderr.txt")).open("w") as stderr:
        p=subprocess.Popen(args,cwd=work,stdin=subprocess.PIPE,stdout=stdout,stderr=stderr,text=True)
        (out/(phase+"-pid.json")).write_text(json.dumps({"pid":p.pid,"started_at":started,"command":args}))
        try: p.communicate(prompt,timeout=240 if transfer else 300)
        except subprocess.TimeoutExpired:
            timed=True;p.terminate()
            try:p.communicate(timeout=10)
            except subprocess.TimeoutExpired:p.kill();p.communicate()
    elapsed=time.monotonic()-start
    usage=[]; thread_id=None; final=[]; tools=[]; errors=[]
    for line in (out/(phase+"-events.jsonl")).read_text().splitlines():
        try:e=json.loads(line)
        except ValueError:continue
        if e.get("type")=="thread.started":thread_id=e.get("thread_id")
        if e.get("type")=="turn.completed":usage.append(e.get("usage"))
        if e.get("type") in ("error","turn.failed"):errors.append(e)
        item=e.get("item",{})
        if e.get("type")=="item.completed" and item.get("type")=="agent_message":final.append(item.get("text",""))
        if e.get("type")=="item.completed" and item.get("type") in ("command_execution","file_change","mcp_tool_call","web_search"):tools.append(item)
    (out/(phase+"-final.md")).write_text("\n\n".join(final))
    (out/(phase+"-tools.json")).write_text(json.dumps(tools,indent=2))
    snapshot=out/(phase+"-artifact");shutil.copytree(work,snapshot)
    meta=dict(task=task,arm=arm,phase=phase,thread_id=thread_id or (prior["thread_id"] if transfer else None),started_at=started,wall_seconds=round(elapsed,3),returncode=p.returncode,timed_out=timed,usage=usage,tool_calls=len(tools),errors=errors,workdir=str(work),command=args)
    (out/(phase+"-meta.json")).write_text(json.dumps(meta,indent=2)+"\n")
    print(json.dumps(meta),flush=True)
    return meta
def batch(items):
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        fs=[pool.submit(run_one,*i) for i in items]
        for f in concurrent.futures.as_completed(fs):
            if f.result()["returncode"]!=0: raise RuntimeError("Evaluation infrastructure failure; inspect logs")
def check(label,phase):
    out=ROOT/"runs"/label
    source=out/("transfer-artifact" if phase=="transfer" else "initial-artifact")
    p=subprocess.run([sys.executable,"-B",str(ROOT/"checks.py"),"--run",str(source),"--phase",phase,"--output",str(out/(phase+"-checks.json"))],capture_output=True,text=True,timeout=90)
    print(p.stdout,flush=True)
    if p.returncode: raise RuntimeError(p.stderr)
def main(stage):
    if stage=="pilot":
        batch([("queue","A"),("queue","C")])
        for arm in ["A","C"]:check("queue-"+arm,"base")
    elif stage=="pilot-transfer":
        batch([("queue","A",True),("queue","C",True)])
        for arm in ["A","C"]:check("queue-"+arm,"transfer")
    elif stage=="comparison":
        batch([("queue","B"),("decision","A"),("decision","B"),("decision","C"),("simple","A"),("simple","B"),("simple","C")])
        check("queue-B","base")
        for arm in ["A","B","C"]:check("simple-"+arm,"simple")
        run_one("queue","B",True);check("queue-B","transfer")
    else:raise ValueError(stage)
if __name__=="__main__": main(sys.argv[1])
