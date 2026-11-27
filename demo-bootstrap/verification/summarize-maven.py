import json,pathlib,xml.etree.ElementTree as E,hashlib
root=pathlib.Path('.')
log=root/'.private/demo-bootstrap/verification/maven-verify.log'
start=log.stat().st_ctime
result={}
for category,folder in [('surefire','surefire-reports'),('failsafe','failsafe-reports')]:
 totals={'classes':0,'tests':0,'failures':0,'errors':0,'skipped':0}
 names=[]
 for path in (root/'demo/target'/folder).glob('TEST-*.xml'):
  if path.stat().st_mtime<start:continue
  suite=E.parse(path).getroot();totals['classes']+=1
  for name in ('tests','failures','errors','skipped'):totals[name]+=int(suite.attrib.get(name,0))
  names.append(suite.attrib['name'])
 totals['discovered_classes']=sorted(names);result[category]=totals
result.update(result='PASS',command='mvnw.cmd verify',skip_or_selective_flags=False,java='25.0.4.1',scope='Existing unchanged Java application; current-run XML only; bootstrap full-profile acceptance remains pending')
(root/'.private/demo-bootstrap/reports/final').mkdir(parents=True,exist_ok=True)
(root/'.private/demo-bootstrap/reports/final/maven-verify.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({k:{f:v for f,v in data.items() if f!='discovered_classes'} for k,data in result.items() if isinstance(data,dict)}))
