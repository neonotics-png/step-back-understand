from pathlib import Path
import datetime, hashlib, json, os, subprocess
import dateutil
from dateutil.rrule import rrulestr
R=Path(__file__).resolve().parent
OR=Path('/private/tmp/neon-sbu-repeat-oracles-'+datetime.datetime.now().strftime('%Y%m%d%H%M%S'))
OR.mkdir(exist_ok=True)
CASES={'ignore':[], 'ignore-transfer':[], 'calendar':[]}

def git_expected(label,paths,rules,tracked=()):
    d=OR/label
    d.mkdir(exist_ok=False)
    subprocess.run(['git','init','-q',str(d)],check=True)
    for p in paths:
        target=d/p.rstrip('/')
        if p.endswith('/'):target.mkdir(parents=True,exist_ok=True)
        else:target.parent.mkdir(parents=True,exist_ok=True);target.touch()
    for base,body in rules.items():
        target=d/base/'.gitignore';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(body)
    env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
    args=['git','-c','core.excludesFile=/dev/null','-c','core.ignorecase=false','-C',str(d)]
    if tracked:subprocess.run(args+['add','-f','--']+list(tracked),env=env,check=True,capture_output=True)
    p=subprocess.run(args+['check-ignore','-z','--stdin'],input='\0'.join(paths)+'\0',text=True,capture_output=True,env=env)
    if p.returncode not in (0,1):raise RuntimeError(p.stderr)
    return p.stdout.split('\0')[:-1]

def ig(name,patterns,paths):
    c={'name':name,'args':[paths,patterns]};CASES['ignore'].append(c)
def tr(name,rules,paths,tracked=()):
    c={'name':name,'args':[paths,rules,list(tracked)]};CASES['ignore-transfer'].append(c)
ig('basenames','*.log\n',['a.log','a.txt','sub/a.log','deep/x/a.log','dir.log/','dir.log/file'])
ig('root-anchor','/build\n',['build/','build/a','sub/build/','sub/build/a','buildx/a'])
ig('slash-relative','docs/*.txt\n',['docs/a.txt','docs/sub/a.txt','x/docs/a.txt','docs/a.md'])
ig('excluded-parent','build/\n!build/keep.txt\n',['build/','build/keep.txt','build/x.txt','x/build/keep.txt'])
ig('reopen-parent','build/*\n!build/keep/\n',['build/','build/keep/','build/keep/a','build/lost/a','build/lost/','build/a'])
ig('directory-only','cache/\n',['cache/','cache/a','sub/cache','x/cache/','x/cache/a'])
ig('negation-order','*.log\n!keep.log\nkeep.log\n!sub/*.log\n',['keep.log','a.log','sub/a.log','sub/x/a.log'])
ig('literal-markers','\\#tag\n\\!important\n#ignored\n',['#tag','!important','ignored','sub/#tag','sub/!important'])
ig('trailing-space','plain   \nspace\\ \n',['plain','plain ','space','space ','x/space '])
ig('leading-space',' lead\n',['lead',' lead','sub/ lead'])
ig('starstar-head','**/temp\n',['temp/','temp/a','a/temp/','a/temp/x','a/b/temp','attempt'])
ig('starstar-middle','a/**/b\n',['a/b','a/x/b/','a/x/y/b','x/a/b','a/x/b/c','a/bc'])
ig('starstar-tail','abc/**\n',['abc/','abc/x/','abc/x/y','x/abc/y','abcd/x'])
ig('ordinary-double','ab**cd\n',['abcd','abxcd','ab/x/cd','x/abYYcd','abZZcd/','abZZcd/x'])
ig('questions','file?.[ch]\n',['file1.c','file2.h','file12.c','x/file3.h','file.c','filex.py'])
ig('negated-class','[!a-c]*.dat\n',['a.dat','bingo.dat','d.dat','x/Z.dat','x/c.dat'])
ig('posix-classes','[[:digit:]][[:alpha:]].txt\n',['1a.txt','9Z.txt','aa.txt','11.txt','x/2B.txt','1-.txt'])
ig('escaped-globs','a\\*b\nq\\?x\n',['a*b','acb','q?x','qxx','sub/a*b','sub/q?x'])
ig('case-and-dot','*.TMP\n.*\n',['a.TMP','a.tmp','.env','x/.env','x/.cache/','x/.cache/a'])
ig('duplicates','*.tmp\n',['a.tmp','a.txt','a.tmp','x/b.tmp','x/b.tmp'])
ig('directory-reinclusion','*\n!*/\n!*.py\n',['a.py','a.txt','src/','src/a.py','src/a.txt','src/deep/','src/deep/a.py'])
ig('negated-descendants','folder\n!folder/\nfolder/*\n!folder/good\n',['folder/','folder/good','folder/bad','x/folder/','x/folder/bad'])
# Deterministic systematic path grids, not independent trials.
for i,pat in enumerate(['a/*/z','a/**/z','**/z','[a-c]?/z','a/**','a?','*/z','a/**/b/*.log']):
 paths=[p for p in ['z','a/z','b/z','aa/z','ab/z','ad/z','a/x/z','a/x/y/z','x/a/z','a/b/n.log','a/x/b/n.log','a/x/b/y/n.log','a1/','aa/','a1/file']]
 ig('grid-%02d'%i,pat+'\n',paths)
tr('nested-reinclude',{'':'*.log\n','src':'!keep.log\n'},['a.log','src/a.log','src/keep.log','src/deep/keep.log','other/keep.log'])
tr('relative-anchor',{'src':'/build/\n'},['build/a','src/build/','src/build/a','src/deep/build/a','x/src/build/a'])
tr('blocked-rules',{'':'out/\n','out':'!keep.txt\n!*/\n','out/sub':'!*\n'},['out/','out/keep.txt','out/sub/','out/sub/ok','other/ok'])
tr('root-reopens',{'':'out/*\n!out/sub/\n','out/sub':'*.tmp\n!keep.tmp\n'},['out/a','out/sub/','out/sub/a.tmp','out/sub/keep.tmp','out/sub/b.txt'])
tr('depth-precedence',{'':'*.dat\n','a':'!*.dat\n','a/b':'*.dat\n!ok.dat\n'},['x.dat','a/x.dat','a/b/x.dat','a/b/ok.dat','a/c/x.dat','other/a/x.dat'])
tr('sibling-isolation',{'left':'*.tmp\n','right':'*.log\n'},['left/a.tmp','right/a.tmp','left/a.log','right/a.log','else/a.tmp'])
tr('own-directory',{'':'foo/\n','foo':'!foo\n!*/\n'},['foo/','foo/a','foo/sub/a'])
tr('tracked-under-parent',{'':'cache/\n*.tmp\n','cache':'*.txt\n'},['cache/','cache/a.txt','cache/b.txt','a.tmp','b.tmp'],['cache/a.txt','a.tmp'])
tr('nested-wildmatch',{'src':'**/temp/\n!**/temp/keep\n'},['src/temp/','src/temp/keep','src/x/temp/keep','temp/keep','src/x/a'])
tr('nested-dir-v-file',{'src':'cache/\n'},['src/cache/','src/cache/a','src/sub/cache','other/cache/'])
tr('duplicate-tracked',{'':'*.tmp\n'},['a.tmp','a.tmp','b.tmp','b.tmp'],['a.tmp'])
tr('empty-root',{'a/b':'[[:digit:]]*.log\n'},['1.log','a/1.log','a/b/1.log','a/b/x/2.log','a/b/a.log'])

def cal(name,start,rule,rdates=(),exdates=(),limit=100):
 dt=datetime.datetime.fromisoformat(start)
 rr=list(rrulestr(rule,dtstart=dt))
 assert rr and rr[0]==dt,(name,rr[:1],start)
 expected=sorted(({start}|{d.date().isoformat() for d in rr}|set(rdates))-set(exdates))[:limit]
 CASES['calendar'].append({'name':name,'args':[start,rule,list(rdates),list(exdates),limit],'expected':expected})
cal('daily','2024-01-01','FREQ=DAILY;COUNT=5')
cal('daily-interval-until','2024-01-01','INTERVAL=3;UNTIL=20240110;FREQ=DAILY')
cal('daily-filter','2024-01-01','FREQ=DAILY;BYDAY=MO,WE;COUNT=8')
cal('daily-month-days','2024-01-01','FREQ=DAILY;BYMONTHDAY=1,-1;COUNT=7')
cal('weekly-default','2024-01-03','FREQ=WEEKLY;INTERVAL=2;COUNT=5')
cal('weekly-multiple','2024-01-01','FREQ=WEEKLY;BYDAY=MO,WE,FR;COUNT=8')
cal('weekly-MO','1997-08-05','FREQ=WEEKLY;INTERVAL=2;COUNT=8;BYDAY=TU,SU;WKST=MO')
cal('weekly-SU','1997-08-05','FREQ=WEEKLY;INTERVAL=2;COUNT=8;BYDAY=TU,SU;WKST=SU')
cal('month-end-skip','2024-01-31','FREQ=MONTHLY;COUNT=6')
cal('monthly-interval','2024-01-31','FREQ=MONTHLY;INTERVAL=2;COUNT=7')
cal('last-day','2024-01-31','FREQ=MONTHLY;BYMONTHDAY=-1;COUNT=5')
cal('both-ends','2024-01-01','FREQ=MONTHLY;BYMONTHDAY=1,-1;COUNT=7')
cal('last-Friday','2024-01-26','FREQ=MONTHLY;BYDAY=-1FR;COUNT=6')
cal('second-Tuesday','2024-01-09','FREQ=MONTHLY;BYDAY=2TU;COUNT=5')
cal('ordinal-mixture','2024-01-01','FREQ=MONTHLY;BYDAY=1MO,-1FR;COUNT=9')
cal('last-business','2024-01-31','FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1;COUNT=8')
cal('second-and-fourth','2024-01-08','FREQ=MONTHLY;BYDAY=MO;BYSETPOS=2,4;COUNT=8')
cal('intersect-not-union','2024-01-01','FREQ=MONTHLY;BYMONTHDAY=1,2,3,4,5,6,7;BYDAY=MO;COUNT=8')
cal('leap-day','2024-02-29','FREQ=MONTHLY;BYMONTH=2;BYMONTHDAY=29;COUNT=3')
cal('negative-monthday','2024-01-30','FREQ=MONTHLY;BYMONTHDAY=-2;COUNT=5')
cal('month-filter','2024-01-15','FREQ=MONTHLY;BYMONTH=1,4,7,10;COUNT=8')
cal('until-inclusive','2024-01-31','FREQ=MONTHLY;BYMONTHDAY=-1;UNTIL=20240430')
cal('until-between','2024-01-31','FREQ=MONTHLY;BYMONTHDAY=-1;UNTIL=20240429')
cal('set-count-before-exclude','2024-01-01','FREQ=DAILY;COUNT=3',['2023-12-25','2024-01-03','2025-01-01'],['2024-01-01','2024-01-02'])
cal('duplicates','2024-01-01','FREQ=DAILY;COUNT=2',['2024-01-01','2024-01-03','2024-01-03'])
cal('limit-after-sets','2024-01-01','FREQ=DAILY;COUNT=8',['2023-12-31'],['2024-01-01','2024-01-02'],3)
cal('zero-limit','2024-01-01','FREQ=DAILY;COUNT=3',limit=0)
cal('all-excluded','2024-01-01','FREQ=DAILY;COUNT=2',exdates=['2024-01-01','2024-01-02'])
cal('weekly-position','2024-01-05','FREQ=WEEKLY;BYDAY=MO,WE,FR;BYSETPOS=-1;COUNT=6')
cal('monthly-duplicate-position','2024-02-05','FREQ=MONTHLY;BYDAY=1MO;BYSETPOS=1,-1;COUNT=4')
cal('weekly-bymonth','2024-01-01','FREQ=WEEKLY;BYDAY=MO;BYMONTH=1,3;COUNT=9')
for w in ['MO','TU','WE','TH','FR','SA','SU']:
 cal('week-start-'+w,'2024-01-03','FREQ=WEEKLY;INTERVAL=3;COUNT=9;BYDAY=WE,SU;WKST='+w)
# Validate all virtual trees before creating any oracle repository.
conflicts=[]
for group in ('ignore','ignore-transfer'):
 for c in CASES[group]:
  paths=c['args'][0]
  fs={x for x in paths if not x.endswith('/')}
  ds={x.rstrip('/') for x in paths if x.endswith('/')}
  for x in paths:
   ds.update(str(p) for p in Path(x.rstrip('/')).parents if str(p)!='.')
  if fs & ds: conflicts.append((c['name'],sorted(fs & ds)))
assert not conflicts,conflicts
for c in CASES['ignore']:
 c['expected']=git_expected(c['name'],c['args'][0],{'':c['args'][1]})
for c in CASES['ignore-transfer']:
 c['expected']=git_expected('transfer-'+c['name'],*c['args'])
# Independent hand anchors for oracle calibration, from simple calendar arithmetic / RFC examples.
anchors={'month-end-skip':['2024-01-31','2024-03-31','2024-05-31','2024-07-31','2024-08-31','2024-10-31'], 'last-Friday':['2024-01-26','2024-02-23','2024-03-29','2024-04-26','2024-05-31','2024-06-28'],'set-count-before-exclude':['2023-12-25','2024-01-03','2025-01-01']}
for c in CASES['calendar']:
 if c['name'] in anchors:assert c['expected']==anchors[c['name']],c
assert next(c for c in CASES['ignore'] if c['name']=='excluded-parent')['expected']==['build/','build/keep.txt','build/x.txt','x/build/keep.txt']
(R/'cases.json').write_text(json.dumps(CASES,indent=2)+'\n')
(R/'oracle.json').write_text(json.dumps({'git':subprocess.check_output(['git','--version'],text=True).strip(),'dateutil':dateutil.__version__,'oracle_root':str(OR),'anchors':anchors,'counts':{k:len(v) for k,v in CASES.items()}},indent=2)+'\n')
print({k:len(v) for k,v in CASES.items()})
