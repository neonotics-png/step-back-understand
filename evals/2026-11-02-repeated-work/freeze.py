from pathlib import Path
import datetime,hashlib,json,random
R=Path(__file__).resolve().parent
assert not (R/'freeze.json').exists(),'Do not overwrite a freeze'
orders=[['A','C','B'],['C','B','A'],['B','A','C']]
initial=[]
for rep,order in enumerate(orders,1):
 tasks=['ignore','calendar'] if rep%2 else ['calendar','ignore']
 for task in tasks:
  initial.extend([[task,a,rep,'initial'] for a in (order if task=='ignore' else list(reversed(order)))])
transfer=[["ignore",a,rep,"transfer"] for rep,order in enumerate(reversed(orders),1) for a in order]
protocol={
'objective':'Test frozen skill task execution on harder out-of-example compatibility tasks, with repeated fresh sessions and held-out transfer.',
'local_skill_commit':'71484e9','expected_skill_sha256':'13119b3344fd6ddb6f6839cbf66cee1ce992a14d184f2117ac513c811be5edf4',
'arms':{'A':'normal work','B':'generic relevant-background research','C':'explicit frozen skill'},
'model':'gpt-6-astra','effort':'ultra','initial_seconds':360,'transfer_seconds':240,'concurrency':2,'repetitions':3,
'initial_schedule':initial,'transfer_schedule':transfer,
'primary':'Whole-task pass rate over 3 fresh runs per task per arm; all hidden cases, unchanged inputs and scope compliance required. Transfer requires both new contract and original regression suite. Individual cases are not independent trials.',
'secondary':['per-case failure patterns','wall time','reported input, cached and output tokens','visible command/file-change events','final response words','observed source inspection'],
'decision':'No universal efficacy claim. A task-specific positive signal requires skill all-pass in >=2/3 runs and more whole-task passes than BOTH controls, without transfer regression. Mixed outcomes remain mixed. Ties, failures and overhead are reported. No post-hoc task replacement or skill tuning.',
'oracles':'Git 2.50.1 for ignore semantics; installed python-dateutil 2.9.0.post0 for RFC recurrence expected values, with hand-checked anchors. Oracle versions recorded in oracle.json. Known-output replay calibrates transport only, not independent implementation correctness.',
'limitations':['Synthetic small adapter fixtures with real source specifications, not production repositories or real users.','Model prior familiarity unknown; these tasks are new to this evaluation, not proven unfamiliar to model.','One model; three repetitions per task are descriptive, not a general capability estimate.','Parent created fixtures; executable scoring, no claim of blind qualitative review.','Prompt boundaries and write sandbox are not proof of absolute read isolation.','Fixed counterbalanced order and two concurrent runs; cache/server load confound time and cost.','PR explanation evidence concerns another revision and another outcome, not pooled with this trial.','No UI design interaction/human comprehension acceptance tested.'],
'stop':'Stop scheduling on runner/auth failure or frozen input drift. Timeouts and task failures retained; no repair feedback to subjects. No deletion, public posting, push, merge, skill activation, or deployment.'}
(R/'protocol.json').write_text(json.dumps(protocol,indent=2)+'\n')
files={}
for p in sorted(R.rglob('*')):
 if p.is_file() and not any(x in p.parts for x in ('__pycache__','runs','calibration')):
  files[str(p.relative_to(R))]=hashlib.sha256(p.read_bytes()).hexdigest()
assert files['frozen-skill.md']==protocol['expected_skill_sha256']
(R/'freeze.json').write_text(json.dumps({'frozen_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':files},indent=2)+'\n')
print(json.dumps({'frozen_files':len(files),'initial_runs':len(initial),'transfer_runs':len(transfer),'skill_sha256':files['frozen-skill.md']},indent=2))
