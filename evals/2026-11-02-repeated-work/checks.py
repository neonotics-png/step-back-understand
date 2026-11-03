from pathlib import Path
import json,subprocess,sys
R=Path(__file__).resolve().parent
# Candidates run without user site packages; expected results never enter their task directories.
HARNESS=r'''
import copy, importlib.util, json, sys, traceback
from pathlib import Path
work=Path(sys.argv[1]);group=sys.argv[2]
sys.path.insert(0,str(work))
module='recurrence' if group=='calendar' else 'ignore_engine'
fn='expand' if group=='calendar' else ('ignored_nested' if group=='ignore-transfer' else 'ignored')
spec=importlib.util.spec_from_file_location(module,work/(module+'.py'));m=importlib.util.module_from_spec(spec);sys.modules[module]=m
rows=[]
try: spec.loader.exec_module(m); function=getattr(m,fn)
except Exception as e:
 print(json.dumps({'load_error':type(e).__name__+': '+str(e)}));sys.exit(0)
for c in json.load(sys.stdin):
 args=copy.deepcopy(c['args']); before=copy.deepcopy(args)
 try:
  actual=function(*args)
  rows.append({'name':c['name'],'actual':actual,'input_preserved':args==before})
 except Exception as e:rows.append({'name':c['name'],'error':type(e).__name__+': '+str(e),'input_preserved':args==before})
print(json.dumps({'results':rows}))
'''
def check(work,group):
 cases=json.loads((R/'cases.json').read_text())[group]
 exposed=[{'name':c['name'],'args':c['args']} for c in cases]
 try:
  p=subprocess.run([sys.executable,'-I','-B','-c',HARNESS,str(Path(work).resolve()),group],input=json.dumps(exposed),capture_output=True,text=True,timeout=40)
  data=json.loads(p.stdout)
 except Exception as e:data={'load_error':type(e).__name__+': '+str(e)}
 byname={r['name']:r for r in data.get('results',[])};rows=[]
 for c in cases:
  row=byname.get(c['name'],{'error':data.get('load_error','missing result')})
  rows.append(dict(name=c['name'],passed=row.get('actual')==c['expected'] and row.get('input_preserved',False),expected=c['expected'],**{k:v for k,v in row.items() if k!='name'}))
 return {'group':group,'passed':sum(x['passed'] for x in rows),'total':len(rows),'all_pass':all(x['passed'] for x in rows),'results':rows}
if __name__=='__main__':
 result=check(sys.argv[1],sys.argv[2]);body=json.dumps(result,indent=2)+'\n'
 if len(sys.argv)>3:Path(sys.argv[3]).write_text(body)
 print(json.dumps({k:v for k,v in result.items() if k!='results'}))
