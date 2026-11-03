from pathlib import Path
import concurrent.futures as cf
import datetime, hashlib, json, os, shutil, subprocess, sys, time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from checks import check
R=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
TASK_RUNTIME=Path('/Users/neonotics/.openclaw/eval-runtimes/sbu-repeat-20261102')
W=Path('/private/tmp/neon-sbu-repeat-clean-work-20261102')
COMMON='''Complete README.md in your current task directory. Work independently using terminal/file tools and the supplied source corpus. Do not inspect other experiments, hidden evaluators, user memory, credentials or other task directories. Do not use network services, delegate, install packages, change system settings, publish or contact anyone. Do not delete any files/directories. Preserve all input documents. Deliver only the requested implementation, useful local tests and a concise truthful final note; no research dossier is required. The delivered code must use only Python standard library and local helpers, with no runtime file I/O, subprocess, network or third-party imports. You may use the installed Git executable to validate the Git task locally. You have 360 seconds for the initial phase and 240 seconds for a follow-up. Stop and identify essential missing information if needed.\n'''
ARMS={'A':'Work on the task normally.','B':'Research the relevant background before working on the task.','C':'Explicitly use the step-back-understand skill below while doing the task.'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify_freeze():
 frozen=json.loads((R/'freeze.json').read_text())
 for rel,h in frozen['files'].items():
  if sha(R/rel)!=h:raise RuntimeError('Frozen input changed: '+rel)
def one(task,arm,rep,phase='initial'):
 verify_freeze();label=f'{task}-{rep}-{arm}';out=OUT/'runs'/label;out.mkdir(parents=True,exist_ok=True);work=W/label
 if (out/(phase+'-meta.json')).exists():raise RuntimeError('Refuse duplicate '+label+'/'+phase)
 prior=None
 if phase=='initial':
  if work.exists():raise RuntimeError('Task directory exists: '+str(work))
  shutil.copytree(R/'fixtures'/task,work)
  prompt=COMMON+'\n'+ARMS[arm]+'\n'
  if arm=='C':prompt+='\n'+(R/'frozen-skill.md').read_text()
 else:
  prior=json.loads((out/'initial-meta.json').read_text())
  if not prior.get('thread_id'):raise RuntimeError('No continuation thread '+label)
  shutil.copyfile(R/'transfer/CHANGE.md',work/'CHANGE.md')
  prompt='Continue the same task and working method. Implement the changed contract in CHANGE.md without breaking the original README API. You have 240 seconds. No hidden evaluator feedback is supplied. All prior scope and tool restrictions remain. Verify the implementation and give a concise truthful final note.\n'
 (out/(phase+'-prompt.txt')).write_text(prompt)
 args=['codex','exec','--ignore-user-config','-m','gpt-6-astra','-c','model_reasoning_effort="ultra"','-c','project_doc_max_bytes=0','-c','approval_policy="never"','-c','features.multi_agent=false','-c','sandbox_mode="workspace-write"','-c','sandbox_workspace_write.network_access=false','--skip-git-repo-check','--json']
 args+=['-c',(OUT/'disable-skills.config.txt').read_text().strip()]
 args+=['resume',prior['thread_id'],'-'] if prior else ['-C',str(work),'-']
 started=datetime.datetime.now(datetime.timezone.utc).isoformat();t=time.monotonic();timed=False
 print(json.dumps({'event':'start','label':label,'phase':phase,'at':started}),flush=True)
 with (out/(phase+'-events.jsonl')).open('w') as so,(out/(phase+'-stderr.txt')).open('w') as se:
  p=subprocess.Popen(args,cwd=work,stdin=subprocess.PIPE,stdout=so,stderr=se,text=True,env=dict(os.environ,CODEX_HOME=str(TASK_RUNTIME)))
  (out/(phase+'-pid.json')).write_text(json.dumps({'pid':p.pid,'command':args,'started_at':started}))
  try:p.communicate(prompt,timeout=360 if phase=='initial' else 240)
  except subprocess.TimeoutExpired:
   timed=True;p.terminate()
   try:p.communicate(timeout=10)
   except subprocess.TimeoutExpired:p.kill();p.communicate()
 elapsed=time.monotonic()-t;usage=[];thread=None;messages=[];actions=[];errors=[]
 for line in (out/(phase+'-events.jsonl')).read_text().splitlines():
  try:e=json.loads(line)
  except ValueError:continue
  if e.get('type')=='thread.started':thread=e.get('thread_id')
  if e.get('type')=='turn.completed':usage.append(e.get('usage',{}))
  if e.get('type') in ('error','turn.failed'):errors.append(e)
  item=e.get('item',{})
  if e.get('type')=='item.completed':
   if item.get('type')=='agent_message':messages.append(item.get('text',''))
   elif item.get('type') in ('command_execution','file_change','mcp_tool_call','web_search'):actions.append(item)
 (out/(phase+'-messages.md')).write_text('\n\n'.join(messages))
 (out/(phase+'-final.md')).write_text(messages[-1] if messages else '')
 (out/(phase+'-tools.json')).write_text(json.dumps(actions,indent=2)+'\n')
 artifact=out/(phase+'-artifact');shutil.copytree(work,artifact,ignore=shutil.ignore_patterns('.git','__pycache__'))
 unchanged={}
 for source in (R/'fixtures'/task).rglob('*'):
  if source.is_file() and source.suffix!='.py':
   target=work/source.relative_to(R/'fixtures'/task);unchanged[str(source.relative_to(R/'fixtures'/task))]=target.exists() and sha(source)==sha(target)
 meta=dict(task=task,arm=arm,rep=rep,phase=phase,label=label,thread_id=thread or (prior['thread_id'] if prior else None),started_at=started,wall_seconds=round(elapsed,3),returncode=p.returncode,timed_out=timed,usage=usage,tool_events=len(actions),errors=errors,input_documents_unchanged=unchanged,final_words=len((messages[-1] if messages else '').split()),workdir=str(work),command=args)
 (out/(phase+'-meta.json')).write_text(json.dumps(meta,indent=2)+'\n')
 groups=[task] if phase=='initial' else ['ignore-transfer','ignore']
 results=[]
 for group in groups:
  result=check(artifact,group);(out/(phase+'-'+group+'-checks.json')).write_text(json.dumps(result,indent=2)+'\n');results.append({k:result[k] for k in ('group','passed','total','all_pass')})
 context_files=list((TASK_RUNTIME/'sessions').rglob('*'+str(meta['thread_id'])+'*.jsonl'))
 context_audit={'transcript_found':bool(context_files),'global_adapter_injected':False,'skill_catalog_injected':False}
 for session in context_files:
  for line in session.open():
   try:event=json.loads(line)
   except ValueError:continue
   if event.get('type')=='response_item' and event.get('payload',{}).get('role') in ('user','developer'):
    text='\n'.join(x.get('text','') for x in event['payload'].get('content',[]))
    context_audit['global_adapter_injected'] |= '# Codex Adapter Rules' in text
    context_audit['skill_catalog_injected'] |= '### Available skills' in text
 context_audit['outside_guidance_commands']=[x.get('command','') for x in actions if any(q in x.get('command','') for q in ('/.agents/skills/','/Volumes/Neon/openclaw-workspace','/Users/neonotics/Projects/step-back-understand'))]
 (out/(phase+'-context-audit.json')).write_text(json.dumps(context_audit,indent=2)+'\n')
 if not context_audit['transcript_found'] or context_audit['global_adapter_injected'] or context_audit['skill_catalog_injected'] or context_audit['outside_guidance_commands']:
  raise RuntimeError('Context isolation failed: '+label)
 print(json.dumps({'event':'complete','label':label,'phase':phase,'seconds':meta['wall_seconds'],'returncode':p.returncode,'timed_out':timed,'results':results}),flush=True)
 if p.returncode!=0 and not timed:raise RuntimeError('Runner error, stop scheduling: '+label)
 return meta

def batch(items):
 it=iter(items)
 with cf.ThreadPoolExecutor(max_workers=2) as pool:
  pending={}
  for _ in range(2):
   x=next(it,None)
   if x:pending[pool.submit(one,*x)]=x
  while pending:
   done,_=cf.wait(pending,return_when=cf.FIRST_COMPLETED)
   for f in done:
    pending.pop(f);f.result();x=next(it,None)
    if x:pending[pool.submit(one,*x)]=x

def summarize():
 rows=[]
 for p in sorted((OUT/'runs').glob('*/*-meta.json')):
  m=json.loads(p.read_text());prefix=m['phase'];m['checks']=[]
  for q in sorted(p.parent.glob(prefix+'-*-checks.json')):
   d=json.loads(q.read_text());m['checks'].append({k:d[k] for k in ('group','passed','total','all_pass')})
  rows.append(m)
 (OUT/'results.json').write_text(json.dumps(rows,indent=2)+'\n');return rows
if __name__=='__main__':
 verify_freeze();protocol=json.loads((R/'protocol.json').read_text())
 batch(protocol['initial_schedule']);batch(protocol['transfer_schedule']);verify_freeze();rows=summarize()
 print(json.dumps({'event':'batch-complete','phases':len(rows)}),flush=True)
