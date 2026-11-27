import sys,json,uuid
from pathlib import Path
sys.path.insert(0,'/app')
import runtime,database
from bootstrap import read_json,atomic_json,digest_bytes,BootstrapError
from storage import local_s3,OwnershipLedger,checkpoint_name,save_checkpoint,object_metadata,preflight_checkpoints
out=Path('/reports/acceptance');root=Path('/catalog-checkpoints');client=local_s3();ledger=OwnershipLedger(root)
image=read_json(Path('/artifact/assets/images.json'))[0];key=image['object_key'];data=(Path('/source')/image['source_path']).read_bytes()
assert object_metadata(client,key)['sha256']==image['sha256']
with database.connect() as c:before=database.metadata(c)
assert before['state']=='COMPLETED'
fixture_path=out/'nonowned-fixture.json'
if fixture_path.exists():
 fixture=read_json(fixture_path);assert object_metadata(client,fixture['key'])['sha256']==digest_bytes(data)
else:
 unowned='images/user-upload/verification-'+str(uuid.uuid4())+'.'+key.rsplit('.',1)[-1]
 assert object_metadata(client,unowned) is None
 client.put_object(Bucket='backend-demo-images',Key=unowned,Body=data,ContentType=image['content_type'],IfNoneMatch='*')
 save_checkpoint(root,unowned,image['content_type'],data)
 fixture={'key':unowned,'sha256':digest_bytes(data),'checkpoint':checkpoint_name(unowned),'checkpoint_sha256':digest_bytes((root/checkpoint_name(unowned)).read_bytes())}
 atomic_json(fixture_path,fixture)
checks=[]
def stage(name):
 saved=sys.argv;sys.argv=['runtime.py',name]
 try:runtime.main()
 finally:sys.argv=saved
# Delete only a byte-verified ledger-owned required object, then real normal repair.
assert key in ledger.value['assets']
client.delete_object(Bucket='backend-demo-images',Key=key)
assert object_metadata(client,key) is None
stage('import');assert object_metadata(client,key)['sha256']==image['sha256']
checks.append({'case':'missing-required-owned-object','result':'PASS','repair':'normal completed import stage; no database import'})
# Conflict must be detected before any checkpoint restore can overwrite it.
client.put_object(Bucket='backend-demo-images',Key=key,Body=b'controlled-verification-conflict',ContentType=image['content_type'])
try:
 try:stage('live-preflight')
 except BootstrapError as e:assert e.code=='CHECKPOINT_LIVE_CONFLICT'
 else:raise AssertionError('Conflict accepted')
 assert object_metadata(client,key)['sha256']==digest_bytes(b'controlled-verification-conflict')
 checks.append({'case':'conflicting-owned-object','result':'PASS','preserved_until_controlled_restore':True})
finally:client.put_object(Bucket='backend-demo-images',Key=key,Body=data,ContentType=image['content_type'])
# Corrupt our non-owned fixture checkpoint only; production must block, not delete.
path=root/fixture['checkpoint'];original=path.read_bytes();path.write_bytes(b'{"corrupt":true}')
try:
 try:stage('checkpoint-preflight')
 except BootstrapError as e:assert e.code=='CORRUPT_CHECKPOINT'
 else:raise AssertionError('Corrupt unrelated checkpoint accepted')
 assert path.read_bytes()==b'{"corrupt":true}'
 checks.append({'case':'corrupt-nonowned-checkpoint','result':'PASS','not_deleted':True})
finally:path.write_bytes(original)
stage('live-preflight')
with database.connect() as c:assert database.metadata(c)==before
assert object_metadata(client,fixture['key'])['sha256']==fixture['sha256']
assert digest_bytes((root/fixture['checkpoint']).read_bytes())==fixture['checkpoint_sha256']
atomic_json(out/'storage-checks.json',{'result':'PASS','checks':checks,'anchor_preserved':True,'completion_metadata_unchanged':True,'nonowned_fixture_preserved':True})
print('PASS: completed repair, live conflict and corrupt non-owned checkpoint guards; original controlled bytes restored')
