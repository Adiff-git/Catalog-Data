import pathlib,json,re
root=pathlib.Path('.').resolve()
values={}
for line in (root/'.env.local').read_text(encoding='utf-8-sig').splitlines():
 if not line.strip() or line.lstrip().startswith('#') or '=' not in line:continue
 key,value=line.split('=',1);key=key.strip();value=value.strip().strip('\"').strip("'")
 if key in {'LOCAL_DB_PASSWORD','JWT_SECRET','DEMO_BOOTSTRAP_PASSWORD','GOOGLE_CLIENT_SECRET','VERIFICATION_HMAC_KEY','VERIFICATION_ENCRYPTION_KEY','SMTP_PASSWORD'} and len(value)>=8 and not value.startswith(('GENERATE_','${')):values[key]=value
paths=[root/p for p in ('README.md','.env.example','.gitignore','compose.bootstrap.yaml','scripts/start-dev.sh')]
for folder in ('tools/demo-bootstrap','specs/014-demo-data-bootstrap','.private/demo-bootstrap/reports'):
 paths.extend(p for p in (root/folder).rglob('*') if p.is_file() and p.suffix in {'.py','.sql','.json','.jsonl','.md','.txt','.log','.yaml','.yml','.lock','.sh'} and 'source-literal' not in p.parts and '__pycache__' not in p.parts)
findings=[]
for path in paths:
 content=path.read_text(encoding='utf-8-sig',errors='replace')
 for key,value in values.items():
  if value in content:findings.append({'file':path.relative_to(root).as_posix(),'secret_key':key})
report={'result':'FAIL' if findings else 'PASS','scanned_files':len(paths),'configured_secret_values_checked':len(values),'findings':findings,'secret_values_recorded':False,'scope':'Scoped public tooling/docs/config examples and private operational reports; actual credential files/backups intentionally excluded'}
(root/'.private/demo-bootstrap/reports/final/secret-scan.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
assert not findings,'Configured secret value appeared in scoped output; inspect filenames only in private report'
print('PASS: no configured private secret values in',len(paths),'scoped code/document/report files')
