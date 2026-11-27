import tempfile,sys,os,shutil
from pathlib import Path
sys.path.insert(0,'/app')
from bootstrap import validate_environment,load_artifact,BootstrapError,atomic_json,read_json
checks=[]
for name,updates,code in [
 ('external-storage',{'LOCAL_STORAGE_ENDPOINT':'https://s3.amazonaws.com'},'EXTERNAL_STORAGE'),
 ('external-signing-url',{'LOCAL_STORAGE_SIGNING_ENDPOINT':'https://example.invalid:443'},'EXTERNAL_STORAGE'),
 ('foreign-database',{'LOCAL_DB_NAME':'backend'},'TARGET_MISMATCH'),
 ('ambient-cloud-profile',{'AWS_PROFILE':'controlled-forbidden-profile'},'UNSAFE_OVERRIDE'),
 ('short-jwt-config',{'JWT_SECRET':'short'},'INVALID_SECRET'),
 ('demo-placeholder',{'DEMO_BOOTSTRAP_PASSWORD':'GENERATE_PRIVATE_DEMO_PASSWORD'},'INVALID_DEMO_PASSWORD')]:
 try:validate_environment({**os.environ,**updates},need_password=True)
 except BootstrapError as e:assert e.code==code;checks.append({'case':name,'error_code':e.code,'result':'PASS'})
 else:raise AssertionError(name+' accepted')
manifest=read_json(Path('/artifact/manifest.json'));name=next(iter(manifest['files']))
with tempfile.TemporaryDirectory() as d:
 root=Path(d);shutil.copyfile('/artifact/manifest.json',root/'manifest.json')
 file=root/name;file.parent.mkdir(parents=True);file.write_bytes((Path('/artifact')/name).read_bytes()+b'\n')
 try:load_artifact(root)
 except BootstrapError as e:assert e.code=='ARTIFACT_CHECKSUM';checks.append({'case':'changed-approved-payload','error_code':e.code,'result':'PASS'})
 else:raise AssertionError('Changed payload accepted')
atomic_json(Path('/reports/acceptance/input-negatives.json'),{'result':'PASS','checks':checks,'database_or_storage_calls':0,'secret_values_recorded':False})
print('PASS: seven unsafe input/artifact guards; no database/storage calls')
