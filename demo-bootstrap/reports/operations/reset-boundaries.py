"""Resume an already confirmed durable reset; never creates confirmation."""
import sys,os,subprocess
from pathlib import Path
sys.path.insert(0,'/app')
import database,runtime
from bootstrap import read_json,atomic_json,digest_bytes
from storage import OwnershipLedger,local_s3,object_metadata,inspect_checkpoints
root=Path('/catalog-checkpoints');out=Path('/reports/acceptance');ledger=OwnershipLedger(root);client=local_s3()
assert ledger.value['reset']['state']=='INTENDED' and ledger.value['reset']['database_state']=='NOT_RESET'
fixture=read_json(out/'nonowned-fixture.json');checks=[]
with database.connect(maintenance=True) as c:
 before=[dict(r) for r in c.execute('SELECT datname,oid::bigint FROM pg_database ORDER BY datname').fetchall()]
for fault in ('reset-db','reset-cleanup'):
 saved_args=sys.argv
 try:
  for stage in ('restore-plan','classify'):
   sys.argv=['runtime.py',stage];runtime.main()
 finally:sys.argv=saved_args
 env={**os.environ,'VERIFY_FAULT':fault};env.pop('BOOTSTRAP_FRESH_CONFIRMED',None)
 result=subprocess.run([sys.executable,'/reports/operations/fault-runtime.py','reset'],env=env)
 assert result.returncode==5
 ledger=OwnershipLedger(root)
 with database.connect() as c:
  assert database.metadata(c) is None and not database.business_population(c)
 checks.append({'boundary':fault,'interruption_exit':result.returncode,'database_empty':True,'saved_reset_state':ledger.value['reset']['state'],'saved_database_state':ledger.value['reset']['database_state']})
assert ledger.value['reset']['state']=='COMPLETED'
assert all(e['cleanup_state']=='DELETED' for e in ledger.value['assets'].values())
assert set(inspect_checkpoints(root))=={fixture['key']}
assert object_metadata(client,fixture['key'])['sha256']==fixture['sha256']
assert digest_bytes((root/fixture['checkpoint']).read_bytes())==fixture['checkpoint_sha256']
with database.connect(maintenance=True) as c:
 after=[dict(r) for r in c.execute('SELECT datname,oid::bigint FROM pg_database ORDER BY datname').fetchall()]
assert [r for r in before if r['datname']!='backend_demo']==[r for r in after if r['datname']!='backend_demo']
assert next(r['oid'] for r in before if r['datname']=='backend_demo')!=next(r['oid'] for r in after if r['datname']=='backend_demo')
atomic_json(out/'reset-boundaries.json',{'result':'PASS','checks':checks,'database_before':before,'database_after':after,'only_backend_demo_recreated':True,'nonowned_object_checkpoint_preserved':True,'owned_restore_sources_remaining':0,'requires_migration_and_import':True})
print('PASS: confirmed saved reset resumed across database and cleanup interruptions; only dedicated DB recreated, non-owned fixture preserved')
