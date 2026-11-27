import io,os,tempfile
from pathlib import Path
import boto3
from botocore.config import Config
from PIL import Image
from bootstrap import BUCKET,BootstrapError,digest_bytes
from storage import OwnershipLedger,ensure_asset,save_checkpoint,reconcile_restore_sources,begin_reset,cleanup_reset_assets,checkpoint_name,read_checkpoint,preflight_checkpoints
client=boto3.client('s3',endpoint_url='http://127.0.0.1:4566',region_name='us-east-1',aws_access_key_id='test',aws_secret_access_key='test',config=Config(signature_version='s3v4',s3={'addressing_style':'path'},retries={'total_max_attempts':1},proxies={}))
client.create_bucket(Bucket=BUCKET)
buf=io.BytesIO();Image.new('RGB',(3,2),'blue').save(buf,format='PNG');data=buf.getvalue()
image={'sha256':digest_bytes(data),'bytes':len(data),'content_type':'image/png','width':3,'height':2,'product_id':'isolated-probe','source_identity':'isolated-probe'}
key='images/demo-bootstrap/probe.png';unowned='images/user-upload/unrelated.png'
with tempfile.TemporaryDirectory() as d:
 p=Path(d);ledger=OwnershipLedger(p,allow_new_empty=True);ledger.begin_attempt('probe','a'*64,'2026-11-27T00:00:00.000000+00:00')
 os.environ['BOOTSTRAP_FAULT']='AFTER_ASSET_WRITE'
 try:ensure_asset(client,ledger,key,image,data)
 except BootstrapError as e:assert e.code=='INJECTED_FAULT'
 else:raise AssertionError('fault did not interrupt')
 assert ledger.value['assets'][key]['upload_state']=='INTENDED' and not (p/checkpoint_name(key)).exists()
 del os.environ['BOOTSTRAP_FAULT'];ensure_asset(client,ledger,key,image,data)
 client.put_object(Bucket=BUCKET,Key=unowned,Body=data,ContentType='image/png');save_checkpoint(p,unowned,'image/png',data)
 nonowned=(p/checkpoint_name(unowned)).read_bytes()
 reconcile_restore_sources(ledger,set())
 assert not (p/checkpoint_name(key)).exists()
 assert (p/ledger.value['assets'][key]['archived_checkpoint']).is_file()
 reconcile_restore_sources(ledger,{key})
 assert (p/checkpoint_name(key)).is_file()
 reconcile_restore_sources(ledger,set())
 preflight_checkpoints(client,ledger)
 reset=begin_reset(client,ledger,reset_id='isolated-reset',artifact_digest='a'*64)
 assert reset['keys']==[key]
 reset['database_state']='RECREATED';ledger.save() # Pure isolated asset-state exercise; no database reset.
 cleanup_reset_assets(client,ledger)
 assert client.get_object(Bucket=BUCKET,Key=unowned)['Body'].read()==data
 assert (p/checkpoint_name(unowned)).read_bytes()==nonowned
 assert ledger.value['assets'][key]['cleanup_state']=='DELETED'
 assert not (p/ledger.value['assets'][key]['archived_checkpoint']).exists()
 ledger.begin_attempt('new-probe','a'*64,'2026-11-28T00:00:00.000000+00:00');ensure_asset(client,ledger,key,image,data)
 assert ledger.value['assets'][key]['cleanup_state']=='RETAIN'
 client.put_object(Bucket=BUCKET,Key=unowned,Body=b'conflict',ContentType='image/png')
 try:preflight_checkpoints(client,ledger)
 except BootstrapError as e:assert e.code=='CHECKPOINT_LIVE_CONFLICT'
 else:raise AssertionError('unowned live conflict was masked')
print('PASS: upload interruption/retry, root/archive restore control, exact owned cleanup, non-owned preservation, reimport, and live checkpoint conflict refusal')
