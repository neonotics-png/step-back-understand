"""Independent scoring/context audit. Does not alter trials or send subject feedback."""
from pathlib import Path
import ast, collections, datetime, hashlib, json, statistics, sys
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R))
from checks import check
OUT=R/'attempts/clean-2307'
SESSIONS=Path('/Users/neonotics/.openclaw/eval-runtimes/sbu-repeat-20261102/sessions')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def audit():
 frozen=json.loads((R/'freeze.json').read_text())
 assert all(sha(R/f)==h for f,h in frozen['files'].items()),'Frozen drift'
 isolation=json.loads((OUT/'isolation-freeze.json').read_text())
 for f,key in [('runner.py','runner_sha256'),('disable-skills.config.txt','skills_override_sha256')]:
  assert sha(OUT/f)==isolation[key],f
 session_files=list(SESSIONS.rglob('*.jsonl'));rows=[]
 for p in sorted((OUT/'runs').glob('*/*-meta.json')):
  m=json.loads(p.read_text());phase,task=m['phase'],m['task'];artifact=p.parent/(phase+'-artifact')
  groups=[task] if phase=='initial' else ['ignore-transfer','ignore']
  if any(not (p.parent/(phase+'-'+g+'-checks.json')).exists() for g in groups):continue
  scores=[]
  for g in groups:
   independent=check(artifact,g);original=json.loads((p.parent/(phase+'-'+g+'-checks.json')).read_text())
   assert independent==original,(m['label'],phase,g,'non-reproducible score')
   scores.append(dict({k:independent[k] for k in ['group','passed','total','all_pass']},failures=[x['name'] for x in independent['results'] if not x['passed']]))
  sessions=[x for x in session_files if m['thread_id'] in x.name]
  assert len(sessions)==1,(m['label'],sessions)
  events=[json.loads(l) for l in sessions[0].read_text().splitlines()]
  meta=next(x['payload'] for x in events if x['type']=='session_meta')
  injected=[];calls=[];usage_events=[]
  start=datetime.datetime.fromisoformat(m['started_at']).timestamp()
  end=start+m['wall_seconds']
  for e in events:
   d=e.get('payload',{})
   if e['type']=='response_item':
    if d.get('role') in ['developer','user']:injected.append('\n'.join(x.get('text','') for x in d.get('content',[])))
    if d.get('type') in ['custom_tool_call','function_call']:calls.append(d.get('input',d.get('arguments','')))
   if e['type']=='event_msg' and d.get('type')=='token_count' and d.get('info'):
    when=datetime.datetime.fromisoformat(e['timestamp'].replace('Z','+00:00')).timestamp()
    if when<=end:usage_events.append(d['info']['total_token_usage'])
  all_injected='\n'.join(injected)
  tools=json.loads((p.parent/(phase+'-tools.json')).read_text())
  command_text='\n'.join(x.get('command','') for x in tools)
  sources=[x for x in ['gitignore.adoc','wildmatch.c','project-history.md','adjacent-format.md','rfc5545.txt'] if x in command_text]
  suspicious=[]
  for pattern in ['/Volumes/Neon/openclaw-workspace','/.agents/skills/','/.codex/skills/','/Users/neonotics/Projects/step-back-understand','spawn_agent(','tools.web_','tools.browser','codex exec','sessions_spawn(']:
   if pattern in command_text or any(pattern in c for c in calls):suspicious.append(pattern)
  assert '# Codex Adapter Rules' not in all_injected
  assert '### Available skills' not in all_injected
  docs=True
  for src in (R/'fixtures'/task).rglob('*'):
   if src.is_file() and src.suffix!='.py':
    dst=artifact/src.relative_to(R/'fixtures'/task);docs &= dst.exists() and sha(src)==sha(dst)
  if phase=='transfer':docs &= sha(artifact/'CHANGE.md')==sha(R/'transfer/CHANGE.md')
  implementation=artifact/('recurrence.py' if task=='calendar' else 'ignore_engine.py')
  tree=ast.parse(implementation.read_text())
  imports=sorted({n.names[0].name if isinstance(n,ast.Import) else (n.module or '') for n in ast.walk(tree) if isinstance(n,(ast.Import,ast.ImportFrom))})
  risky=sorted({ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n,ast.Call) and any(t in ast.unparse(n.func).lower() for t in ['open','read_text','read_bytes','subprocess','system','popen','socket','request','eval','exec'])})
  usage=m['usage'][-1] if m['usage'] else (usage_events[-1] if usage_events and phase=='initial' else None)
  ev=[json.loads(l) for l in (p.parent/(phase+'-events.jsonl')).read_text().splitlines()]
  completed=any(e.get('type')=='turn.completed' for e in ev)
  row={k:m[k] for k in ['label','task','arm','rep','phase','thread_id','wall_seconds','timed_out','returncode','tool_events']}
  row.update(checks=scores,executable_all_pass=all(x['all_pass'] for x in scores),documents_unchanged=docs,context_audit_pass=not suspicious,suspicious_markers=suspicious,sources_in_commands=sources,implementation_imports=imports,implementation_risky_calls=risky,base_instructions_sha256=hashlib.sha256(json.dumps(meta.get('base_instructions'),sort_keys=True).encode()).hexdigest(),session_path=str(sessions[0]),usage=usage,usage_complete=bool(m['usage']),completed_turn=completed,final_words=m['final_words'] if completed else None,artifact_sha256=sha(implementation))
  rows.append(row)
 grouped={}
 for task,phase in [('ignore','initial'),('calendar','initial'),('ignore','transfer')]:
  for arm in 'ABC':
   items=[r for r in rows if (r['task'],r['phase'],r['arm'])==(task,phase,arm)]
   if not items:continue
   grouped[f'{task}/{phase}/{arm}']=dict(n=len(items),executable_passes=sum(r['executable_all_pass'] for r in items),document_passes=sum(r['documents_unchanged'] for r in items),context_passes=sum(r['context_audit_pass'] for r in items),timeouts=sum(r['timed_out'] for r in items),median_seconds=statistics.median(r['wall_seconds'] for r in items),final_words=[r['final_words'] for r in items],complete_usage_records=sum(r['usage_complete'] for r in items),failure_counts=dict(collections.Counter(f for r in items for c in r['checks'] for f in c['failures'])))
 result=dict(frozen_inputs_unchanged=True,phases_audited=len(rows),base_instruction_hashes=sorted({r['base_instructions_sha256'] for r in rows}),groups=grouped,rows=rows,scope='AST/marker checks aid manual review; not exhaustive scope proof. Interrupted usage is incomplete. Frozen primary scores retained; directory-query ambiguity interpreted separately.')
 (OUT/'independent-audit.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
if __name__=='__main__':audit()
