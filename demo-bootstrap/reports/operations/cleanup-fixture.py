import sys,re
from pathlib import Path
sys.path.insert(0,'/app')
from bootstrap import read_json,atomic_json,digest_bytes
from storage import local_s3,object_metadata,checkpoint_name
fixture=read_json(Path('/reports/acceptance/nonowned-fixture.json'));key=fixture['key']
assert re.fullmatch(r'images/user-upload/verification-[0-9a-f-]{36}\.webp',key)
assert fixture['checkpoint']==checkpoint_name(key)
path=Path('/catalog-checkpoints')/fixture['checkpoint'];client=local_s3()
assert object_metadata(client,key)['sha256']==fixture['sha256'] and digest_bytes(path.read_bytes())==fixture['checkpoint_sha256']
client.delete_object(Bucket='backend-demo-images',Key=key);assert object_metadata(client,key) is None
path.unlink()
atomic_json(Path('/reports/acceptance/fixture-cleanup.json'),{'result':'PASS','scope':'Only the uniquely named verification fixture created by this workflow; no user data cleanup','exact_fixture_key':key,'original_fixture_hash_verified':True,'object_and_checkpoint_removed':True})
print('PASS: only exact byte-verified workflow-created fixture removed')
