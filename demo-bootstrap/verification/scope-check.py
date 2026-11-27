import pathlib,json,hashlib
root=pathlib.Path('.').resolve();base=json.loads((root/'.private/demo-bootstrap/reports/setup/baseline.json').read_text(encoding='utf-8-sig'))
allowed={'.env.example','.gitignore','README.md','.dockerignore'}
drift=[]
for name,expected in base['tracked_files'].items():
 p=root/name
 if name not in allowed and (not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected['sha256']):drift.append(name)
source_drift=[]
for name,expected in base['source_files'].items():
 p=root/'data/Catalog-Data'/name
 if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected['sha256']:source_drift.append(name)
assert not drift and not source_drift,(drift,source_drift)
report={'result':'PASS','protected_tracked_drift':drift,'source_drift':source_drift,'source_files_unchanged':len(base['source_files']),
 'human_candidate_approval':'APPROVED_BY_USER','release':'demo-v3',
 'native_host_bash':'DEFERRED_BY_USER','frontend_acceptance':'UNEXECUTED','full_profile_acceptance':'SEE_CURRENT_OPERATIONAL_EVIDENCE'}
p=root/'.private/demo-bootstrap/reports/final/scope-checkpoint.json';p.write_text(json.dumps(report,indent=2),encoding='utf-8')
print('PASS: protected tracked files and all',len(base['source_files']),'original source files unchanged')
