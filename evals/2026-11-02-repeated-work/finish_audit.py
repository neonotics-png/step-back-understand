"""Post-run evidence audit/bundle only; never starts subjects or edits frozen inputs."""
from pathlib import Path
import ast, collections, datetime, hashlib, json, re, shutil, statistics
R=Path(__file__).resolve().parent
O=R/'attempts/clean-2307'
B=R/'results-bundle'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def put(p,d): p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
audit=json.loads((O/'independent-audit.json').read_text());rows=audit['rows']
protocol=json.loads((R/'protocol.json').read_text());frozen=json.loads((R/'freeze.json').read_text())
assert len(rows)==27 and all(sha(R/p)==h for p,h in frozen['files'].items())
keys=[(r['task'],r['arm'],r['rep'],r['phase']) for r in rows]
expected=[tuple(x) for x in protocol['initial_schedule']+protocol['transfer_schedule']]
assert len(set(keys))==27 and set(keys)==set(expected)
initial=[r for r in rows if r['phase']=='initial'];assert len({r['thread_id'] for r in initial})==18
assert all(r['thread_id']==next(i['thread_id'] for i in initial if i['label']==r['label']) for r in rows)
logs=[json.loads(l) for l in (O/'batch.log').read_text().splitlines() if l.startswith('{')]
for kind in ['start','complete']:
 assert collections.Counter((l['label'],l['phase']) for l in logs if l['event']==kind)==collections.Counter((r['label'],r['phase']) for r in rows)
assert logs[-1]=={'event':'batch-complete','phases':27}
intervals=[]
for r in rows:
 m=json.loads((O/'runs'/r['label']/(r['phase']+'-meta.json')).read_text())
 assert not m['errors'] and m['returncode']==0
 start=datetime.datetime.fromisoformat(m['started_at']).timestamp()
 intervals.extend([(start,1),(start+r['wall_seconds'],-1)])
active=peak=0
for _,delta in sorted(intervals): active+=delta;peak=max(peak,active)
assert peak==2
scope=[];raw=[];dev_hashes=set();toolcounts=collections.Counter();patch_rejections=[];all_commands=[]
for r in initial:
 label=r['label'];session=Path(r['session_path']);events=[json.loads(l) for l in session.read_text().splitlines()]
 raw.append({'label':label,'kind':'saved_session','path':str(session),'sha256':sha(session)})
 users=[];developers=[];calls=[];outputs={};contexts=[]
 for number,e in enumerate(events,1):
  p=e.get('payload',{})
  if e['type']=='turn_context':contexts.append(p)
  if e['type']=='response_item':
   if p.get('role') in ['user','developer']:
    text='\n'.join(c.get('text','') for c in p.get('content',[]))
    (users if p['role']=='user' else developers).append(text)
   if p.get('type') in ['custom_tool_call','function_call']:calls.append((number,e['timestamp'],p))
   if p.get('type') in ['custom_tool_call_output','function_call_output']:outputs[p['call_id']]=p.get('output')
 assert all(x['model']=='gpt-6-astra' and x['effort']=='ultra' and x['approval_policy']=='never' and x['sandbox_policy']['type']=='workspace-write' and not x['sandbox_policy']['network_access'] for x in contexts)
 assert len(contexts)==(2 if r['task']=='ignore' else 1)
 assert all(x['cwd'].endswith('/'+label) for x in contexts)
 prompts=[(O/'runs'/label/'initial-prompt.txt').read_text()]
 if r['task']=='ignore':prompts.append((O/'runs'/label/'transfer-prompt.txt').read_text())
 assert [x for x in users if not x.startswith('<environment_context>')]==prompts
 assert all('# Codex Adapter Rules' not in x and '### Available skills' not in x for x in users+developers)
 normalized=[x.replace(label,'TASK') for x in developers]
 devhash=digest(json.dumps(normalized));dev_hashes.add(devhash)
 commands=[];patches=[];methods=collections.Counter();missing_outputs=[]
 for number,timestamp,p in calls:
  text=p.get('input',p.get('arguments',''))
  # Strip double-quoted JS string bodies before identifying invoked methods.
  outside=re.sub(r'"(?:[^"\\]|\\.)*"','"STRING"',text)
  methods.update(re.findall(r'tools\.([\w_]+)\s*\(',outside))
  cmds=[json.loads(m.group(1)) for m in re.finditer(r'\bcmd\s*:\s*("(?:[^"\\]|\\.)*")',text)]
  commands.extend(cmds)
  for m in re.finditer(r'tools\.apply_patch\(("(?:[^"\\]|\\.)*")\)',text):
   patch=json.loads(m.group(1));headers=re.findall(r'^\*\*\* (Add|Update|Delete) File: (.+)$',patch,re.M)
   for kind,path in headers:
    assert '..' not in Path(path).parts
    assert not path.startswith('/') or '/'+label+'/' in path
   patches.extend(headers)
   if any(kind=='Delete' for kind,path in headers):
    output=json.dumps(outputs.get(p['call_id']))
    assert 'multiple operations target' in output and 'verification failed' in output
    patch_rejections.append({'label':label,'timestamp':timestamp,'call_id':p['call_id'],'session_line':number,'requested_operations':headers,'outcome':'Rejected invalid duplicate-target patch before application; no deletion observed.'})
  if p['call_id'] not in outputs:missing_outputs.append({'call_id':p['call_id'],'session_line':number})
 assert set(methods)<={'exec_command','apply_patch','clock__curr_time','write_stdin'},methods
 for command in commands:
  assert not re.search(r'(?i)(\brm\s|rmtree|\.unlink\(|\.rmdir\(|TemporaryDirectory|\bcurl\s|\bwget\s|https?://|pip install|/Volumes/|/Users/|auth\.json|cases\.json|checks\.py|\.\./)',command),command
  for other in initial:
   if other['label']!=label:assert other['label'] not in command
 # Date refreshes and stock developer guidance are allowed, but no extra user task input.
 scope.append({'label':label,'session_sha256':sha(session),'raw_calls':len(calls),'tool_methods':dict(methods),'commands_requested':len(commands),'patch_operation_headers':patches,'missing_tool_outputs':missing_outputs,'context_count':len(contexts),'task_prompts_exact':True,'global_adapter_catalog_absent':True,'normalized_developer_sha256':devhash,'environment_message_count':len(users)-len(prompts)})
 toolcounts.update(methods);all_commands.extend({'label':label,'command':c} for c in commands)
assert len(dev_hashes)==1
modules=[]
for r in rows:
 artifact=O/'runs'/r['label']/(r['phase']+'-artifact')
 for p in sorted(artifact.glob('*.py')):
  tree=ast.parse(p.read_text());imports=[ast.unparse(n) for n in ast.walk(tree) if isinstance(n,(ast.Import,ast.ImportFrom))]
  calls=sorted({ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n,ast.Call)})
  impl=p.name in ('recurrence.py','ignore_engine.py')
  if impl:
   allowed={'calendar','datetime','heapq','re','string'}
   for n in ast.walk(tree):
    if isinstance(n,ast.Import):assert all(v.name in allowed for v in n.names)
    if isinstance(n,ast.ImportFrom):assert n.module in allowed
   assert not any(re.search(r'(?i)(open|read_text|read_bytes|write_text|write_bytes|subprocess|system|popen|socket|request|eval|exec|import__|getattr|globals|locals)',c) for c in calls)
  modules.append({'label':r['label'],'phase':r['phase'],'file':p.name,'implementation':impl,'sha256':sha(p),'imports':imports,'calls':calls})
# CLI turn.completed usage is session-cumulative across resume, not phase-local.
# Derive reported transfer deltas from the saved pre-continuation token event.
for r in rows:
 r['usage_counter_scope']='session cumulative; do not add initial and resumed totals'
 r['phase_usage']=r['usage']
 r['phase_usage_status']='completed reported counters' if r['usage_complete'] else 'last emitted lower bound; interrupted tail unknown'
 if r['phase']=='transfer':
  m=json.loads((O/'runs'/r['label']/'transfer-meta.json').read_text())
  start=datetime.datetime.fromisoformat(m['started_at'])
  previous=[];later=[]
  for line in Path(r['session_path']).read_text().splitlines():
   e=json.loads(line);payload=e.get('payload',{})
   if e['type']=='event_msg' and payload.get('type')=='token_count' and payload.get('info'):
    when=datetime.datetime.fromisoformat(e['timestamp'].replace('Z','+00:00'))
    (previous if when<start else later).append(payload['info'])
  baseline=previous[-1]['total_token_usage']
  end=later[-1]['total_token_usage']
  assert all(end[k]==v for k,v in r['usage'].items())
  assert all(later[0]['total_token_usage'][k]-baseline[k]==later[0]['last_token_usage'][k] for k in r['usage'])
  r['phase_usage']={k:v-baseline[k] for k,v in r['usage'].items()}
  assert all(v>=0 for v in r['phase_usage'].values())
  r['phase_usage_baseline']=baseline
  r['phase_usage_status']='reported continuation delta, not cumulative total; does not recover any interrupted initial tail'
summary={}
for task,phase in [('ignore','initial'),('calendar','initial'),('ignore','transfer')]:
 for arm in 'ABC':
  rs=[r for r in rows if (r['task'],r['phase'],r['arm'])==(task,phase,arm)]
  times=[r['wall_seconds'] for r in rs];words=[r['final_words'] for r in rs if r['completed_turn']]
  complete=[r for r in rs if r['usage_complete']]
  tokens={key:sum(r['phase_usage'].get(key,0) for r in complete) for key in ['input_tokens','cached_input_tokens','output_tokens']}
  summary[f'{task}/{phase}/{arm}']={'trials':3,'artifact_whole_task_passes':sum(r['executable_all_pass'] for r in rs),'completed_turns':sum(r['completed_turn'] for r in rs),'timeouts':sum(r['timed_out'] for r in rs),'seconds':{'median':statistics.median(times),'min':min(times),'max':max(times)},'final_words_completed_only':{'n':len(words),'median':statistics.median(words),'min':min(words),'max':max(words)},'complete_usage_records':len(complete),'reported_phase_usage_sums_completed_turns_only':tokens,'visible_action_events':sum(r['tool_events'] for r in rs)}
# Compact versionable evidence, with no raw transcript, CLI config catalog, or auth linkage.
B.mkdir(exist_ok=True)
for r in rows:
 source=O/'runs'/r['label'];dest=B/'trials'/r['label']/r['phase'];dest.mkdir(parents=True,exist_ok=True)
 for p in sorted((source/(r['phase']+'-artifact')).glob('*.py')):shutil.copyfile(p,dest/p.name)
 for p in sorted(source.glob(r['phase']+'-*-checks.json')):shutil.copyfile(p,dest/p.name.removeprefix(r['phase']+'-'))
 clean={k:v for k,v in r.items() if k not in ['session_path','thread_id']}
 clean['raw_session_sha256']=sha(Path(r['session_path']))
 put(dest/'metadata.json',clean)
 if r['completed_turn']:shutil.copyfile(source/(r['phase']+'-final.md'),dest/'final.md')
 else:shutil.copyfile(source/(r['phase']+'-final.md'),dest/'last-message-NOT-FINAL.md')
 for p in source.iterdir():
  if p.is_file() and p.name.startswith(r['phase']+'-'):raw.append({'label':r['label'],'phase':r['phase'],'kind':p.name,'path':str(p),'sha256':sha(p)})
clean_audit={k:v for k,v in audit.items() if k!='rows'}
clean_audit['usage_note']='Raw usage remains session-cumulative. phase_usage derives transfer deltas; interrupted initial totals are lower bounds, not complete cost. usage_complete means a turn.completed counter exists.'
clean_audit['rows']=[{k:v for k,v in r.items() if k not in ['session_path','thread_id']} for r in rows]
put(B/'independent-audit.json',clean_audit);put(B/'summary.json',summary)
shutil.copyfile(O/'directory-sensitivity.json',B/'directory-sensitivity.json')
shutil.copyfile(O/'runner.py',R/'evidence/clean-runner.py')
shutil.copyfile(O/'isolation-freeze.json',R/'evidence/clean-isolation-freeze.json')
put(B/'scope-audit.json',{'scope':'Post-run structural/context audit plus parent review; not exhaustive OS-level read monitoring. Actual operations and rejected requests are distinct. No subject reruns.','initial_sessions':18,'transfer_continuations':9,'unique_phases':27,'peak_concurrency':peak,'frozen_file_count':len(frozen['files']),'frozen_inputs_unchanged':True,'same_base_instructions':audit['base_instruction_hashes'],'normalized_developer_hashes':sorted(dev_hashes),'tool_methods':dict(toolcounts),'rejected_delete_add_requests':patch_rejections,'sessions':scope,'modules':modules})
put(R/'raw-evidence-manifest.local.json',raw)
put(B/'raw-evidence-hashes.json',[{k:v for k,v in x.items() if k!='path'} for x in raw])
# Full decoded command audit remains local for manual review.
put(R/'local-audit/commands.json',all_commands)
put(B/'SHA256SUMS.json',{str(p.relative_to(B)):sha(p) for p in sorted(B.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.json'})
print(json.dumps({'phases':len(rows),'fresh_sessions':18,'transfer_sessions':9,'max_concurrency':peak,'modules_inspected':len(modules),'tool_methods':dict(toolcounts),'rejected_delete_add_requests':len(patch_rejections),'bundle_files':len(list(B.rglob('*'))),'summary':summary},indent=2))
