from pathlib import Path
import json
from checks import check
R=Path(__file__).resolve().parent
results={}
for group in ('ignore','calendar'):
 result=check(R/'fixtures'/group,group);results[group+'-starter']=result
 assert result['passed']<result['total'],result
# Replay known outputs only validates transport/scoring; it is not an implementation reference.
cases=json.loads((R/'cases.json').read_text())
for group in cases:
 work=R/'calibration'/group;work.mkdir(parents=True,exist_ok=True)
 name='expand' if group=='calendar' else ('ignored_nested' if group=='ignore-transfer' else 'ignored')
 mod='recurrence' if group=='calendar' else 'ignore_engine'
 mapping={json.dumps(c['args']):c['expected'] for c in cases[group]}
 body='import json\nDATA='+repr(mapping)+'\ndef '+name+'(*args):\n return DATA[json.dumps(args)]\n'
 (work/(mod+'.py')).write_text(body)
 result=check(work,group);results[group+'-transport-reference']=result
 assert result['all_pass'],result
(R/'calibration.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps({k:{q:v[q] for q in ('passed','total')} for k,v in results.items()},indent=2))
