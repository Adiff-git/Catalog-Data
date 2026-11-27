import sys
from pathlib import Path
sys.path.insert(0,'/app')
from bootstrap import read_json,atomic_json,digest_bytes
from storage import local_s3,OwnershipLedger,inspect_checkpoints,object_metadata
import database
root=Path('/catalog-checkpoints');out=Path('/reports/acceptance');fixture=read_json(out/'nonowned-fixture.json');ledger=OwnershipLedger(root)
assert ledger.value['reset']['state']=='COMPLETED' and 'attempt' not in ledger.value
assert all(e['cleanup_state']=='DELETED' for e in ledger.value['assets'].values())
assert set(inspect_checkpoints(root))=={fixture['key']}
client=local_s3();objects=[]
for page in client.get_paginator('list_objects_v2').paginate(Bucket='backend-demo-images'):objects.extend(r['Key'] for r in page.get('Contents',[]))
assert objects==[fixture['key']]
assert object_metadata(client,fixture['key'])['sha256']==fixture['sha256']
assert digest_bytes((root/fixture['checkpoint']).read_bytes())==fixture['checkpoint_sha256']
with database.connect() as c:assert database.metadata(c) is None and not database.business_population(c)
atomic_json(out/'storage-recreation.json',{'result':'PASS','owned_objects_resurrected':0,'owned_root_checkpoints':0,'nonowned_object_restored_from_checkpoint':True,'nonowned_checkpoint_bytes_unchanged':True,'previous_attempt_retired':True,'business_database_still_empty':True})
print('PASS: recreated LocalStack restores only the non-owned fixture; no deleted owned content resurrected')
