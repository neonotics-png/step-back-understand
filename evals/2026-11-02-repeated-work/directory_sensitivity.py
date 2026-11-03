"""Post-hoc sensitivity only. Frozen primary result is never replaced."""
from pathlib import Path
import json
R=Path(__file__).resolve().parent
OUT=R/'attempts/clean-2307'
amb=json.loads((R/'evidence/directory-oracle-audit.json').read_text())['differences']
replacements={(x['group'],x['name']):x['directory_marker_normalized_expected'] for x in amb}
rows=[]
for p in sorted((OUT/'runs').glob('*/*-checks.json')):
 d=json.loads(p.read_text());parts=p.name.split('-');phase=parts[0]
 if d['group'] not in ['ignore','ignore-transfer']:continue
 normalized=[];unambiguous=[]
 for c in d['results']:
  k=(d['group'],c['name'])
  passed=c.get('input_preserved',False) and c.get('actual')==replacements.get(k,c['expected'])
  normalized.append(passed)
  if k not in replacements:unambiguous.append(c['passed'])
 rows.append(dict(label=p.parent.name,phase=phase,group=d['group'],frozen_passed=d['passed'],frozen_total=d['total'],unambiguous_passed=sum(unambiguous),unambiguous_total=len(unambiguous),normalized_passed=sum(normalized),normalized_total=len(normalized)))
result=dict(status='post-hoc sensitivity, not preregistered primary success',rows=rows)
(OUT/'directory-sensitivity.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(rows,indent=2))
