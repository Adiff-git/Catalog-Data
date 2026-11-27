import json,pathlib,hashlib
root=pathlib.Path('.').resolve();out=root/'.private/swagger-ui'
baseline=json.loads((root/'.private/demo-bootstrap/reports/setup/baseline.json').read_text(encoding='utf-8-sig'))
drift=[]
for name,expected in baseline['source_files'].items():
 path=root/'data/Catalog-Data'/name
 if hashlib.sha256(path.read_bytes()).hexdigest()!=expected['sha256']:drift.append(name)
assert not drift
paths=['demo/pom.xml',*['demo/src/main/resources/db/migration/'+path.name for path in (root/'demo/src/main/resources/db/migration').glob('V*__*.sql')]]
assert all(hashlib.sha256((root/name).read_bytes()).hexdigest()==baseline['tracked_files'][name]['sha256'] for name in paths)
secret_values={}
for line in (root/'.env.local').read_text(encoding='utf-8-sig').splitlines():
 if '=' not in line or line.lstrip().startswith('#'):continue
 key,value=line.split('=',1);value=value.strip().strip('"').strip("'")
 if key in {'LOCAL_DB_PASSWORD','JWT_SECRET','DEMO_BOOTSTRAP_PASSWORD'} and len(value)>=8:secret_values[key]=value
files=[root/'README.md',root/'demo/src/main/java/com/example/demo/documentation/OpenApiConfiguration.java',root/'demo/src/main/java/com/example/demo/auth/config/AuthSecurityConfiguration.java']
files+=list(out.glob('*.json'))+list(out.glob('*.log'))
for path in files:
 content=path.read_text(encoding='utf-8-sig',errors='replace')
 assert not any(value in content for value in secret_values.values()),'Private credential value found; values omitted'
report={'result':'PASS','source_files_unchanged':len(baseline['source_files']),'existing_dependencies_unchanged':True,'applied_migrations_unchanged':True,'new_dependencies':0,'configured_private_values_found_in_outputs':0,'dataset_reset':False}
(out/'scope.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
