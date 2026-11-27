import argparse,json,pathlib,xml.etree.ElementTree as ET
p=argparse.ArgumentParser();p.add_argument('phase',choices=['full','targeted-final']);args=p.parse_args()
root=pathlib.Path('.').resolve();out=root/'.private/swagger-ui';log=out/(args.phase+'-verify.log')
assert '[INFO] BUILD SUCCESS' in log.read_text(encoding='utf-8-sig',errors='replace')
started=log.stat().st_birthtime
result={}
for kind in ('surefire','failsafe'):
 suites=[]
 for file in (root/'demo/target'/(kind+'-reports')).glob('TEST-*.xml'):
  if file.stat().st_mtime<started:continue
  node=ET.parse(file).getroot()
  suites.append({'name':node.attrib['name'],**{key:int(node.attrib.get(key,0)) for key in ('tests','failures','errors','skipped')}})
 assert suites,kind
 result[kind]={'classes':len(suites),**{key:sum(s[key] for s in suites) for key in ('tests','failures','errors','skipped')},'discovered_classes':[s['name'] for s in suites]}
 assert all(result[kind][key]==0 for key in ('failures','errors','skipped'))
result.update(result='PASS',command='mvnw.cmd verify' if args.phase=='full' else 'mvnw.cmd clean -Dtest=AuthConfigurationTest,CatalogSecurityBaselineTest -Dit.test=AuthenticationFlowIT,BehaviorIT verify',
 unrestricted=args.phase=='full',report_freshness='XML modification times on/after the creation of this Windows run log; raw logs retained',
 source_scope='full-run-source.json' if args.phase=='full' else 'final-source.json')
(out/(args.phase+'-verify.json')).write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k not in ('surefire','failsafe')}|{k:{f:v for f,v in result[k].items() if f!='discovered_classes'} for k in ('surefire','failsafe')}))
