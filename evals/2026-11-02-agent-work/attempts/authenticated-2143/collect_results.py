from pathlib import Path
import hashlib, json
ROOT=Path(__file__).resolve().parent
ORIGINAL=ROOT.parent.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for manifest in ["input-manifest.json","pre-run-freeze.json"]:
    for rel, expected in json.loads((ORIGINAL/manifest).read_text()).items():
        assert sha(ORIGINAL/rel)==expected, rel
        if rel!="runner.py": assert sha(ROOT/rel)==expected, rel
freeze=json.loads((ROOT/"resume-freeze.json").read_text())
assert sha(ROOT/"resume_runner.py")==freeze["wrapper_sha256"]
assert sha(ORIGINAL/"runner.py")==freeze["runner_sha256"]
rows=[]
hashes={}
for task in ["queue","decision","simple"]:
    for arm in ["A","B","C"]:
        run=ROOT/"runs"/(task+"-"+arm)
        for phase in (["initial","transfer"] if task=="queue" else ["initial"]):
            meta=json.loads((run/(phase+"-meta.json")).read_text())
            assert meta["returncode"]==0 and not meta["timed_out"] and not meta["errors"], (task,arm,phase)
            art=run/(phase+"-artifact")
            for p in (ROOT/"fixtures"/task).rglob("*.md"):
                assert (art/p.relative_to(ROOT/"fixtures"/task)).read_bytes()==p.read_bytes(),str(p)
            if phase=="transfer":
                assert (art/"worker.py").read_bytes()==(run/"initial-artifact"/"worker.py").read_bytes()
                assert (art/"provider.md").read_bytes()==(ROOT/"fixtures"/"transfer"/"provider.md").read_bytes()
            check_phase="transfer" if phase=="transfer" else "base" if task=="queue" else "simple" if task=="simple" else None
            check=json.loads((run/(check_phase+"-checks.json")).read_text()) if check_phase else None
            row={"task":task,"arm":arm,"phase":phase,"wall_seconds":meta["wall_seconds"],"observed_actions":meta["tool_calls"],"reported_usage":meta["usage"],"executable_passed":check.get("passed") if check else None,"executable_total":check.get("total") if check else None}
            items=json.loads((run/(phase+"-tools.json")).read_text())
            row["action_types"]=sorted(set(i["type"] for i in items))
            assert set(row["action_types"]) <= {"command_execution","file_change"}
            row["commands"]=[i["command"].splitlines()[0] for i in items if i["type"]=="command_execution"]
            rows.append(row)
            for suffix in ["-meta.json","-tools.json","-events.jsonl","-prompt.txt","-final.md"]:
                p=run/(phase+suffix);hashes[str(p.relative_to(ROOT))]=sha(p)
            for name in ["worker.py","remote_worker.py","decision.json","formatting.py"]:
                p=art/name
                if p.exists():hashes[str(p.relative_to(ROOT))]=sha(p)
assert len(rows)==12
summary={"interpretation":"One run per condition and case; descriptive pilot only. Decision evidence is separately manually audited, unblinded.","rows":rows,"totals":{}}
for arm in ["A","B","C"]:
    rs=[r for r in rows if r["arm"]==arm]
    usage=[u for r in rs for u in r["reported_usage"]]
    summary["totals"][arm]={"summed_run_wall_seconds":round(sum(r["wall_seconds"] for r in rs),3),"observed_actions":sum(r["observed_actions"] for r in rs),"input_tokens_including_cached":sum(u.get("input_tokens",0) for u in usage),"cached_input_tokens":sum(u.get("cached_input_tokens",0) for u in usage),"output_tokens":sum(u.get("output_tokens",0) for u in usage)}
(ROOT/"results-summary.json").write_text(json.dumps(summary,indent=2)+"\n")
(ROOT/"result-hashes.json").write_text(json.dumps(hashes,indent=2,sort_keys=True)+"\n")
print(json.dumps({"rows":[{k:v for k,v in r.items() if k not in ["commands","reported_usage"]} for r in rows],"totals":summary["totals"]},indent=2))
