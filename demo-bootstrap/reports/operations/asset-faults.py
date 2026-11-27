import sys,os,tempfile,io
from pathlib import Path
sys.path.insert(0,'/app')
import boto3
from botocore.config import Config
from PIL import Image
from bootstrap import BootstrapError,digest_bytes,atomic_json
from storage import OwnershipLedger,ensure_asset,checkpoint_name,read_checkpoint
client=boto3.client('s3',endpoint_url='http://127.0.0.1:4566',region_name='us-east-1',aws_access_key_id='test',aws_secret_access_key='test',config=Config(signature_version='s3v4',s3={'addressing_style':'path'},retries={'total_max_attempts':1},proxies={}))
client.create_bucket(Bucket='backend-demo-images');buffer=io.BytesIO();Image.new('RGB',(3,2),'blue').save(buffer,format='PNG');data=buffer.getvalue()
image={'sha256':digest_bytes(data),'bytes':len(data),'content_type':'image/png','width':3,'height':2,'product_id':'controlled-probe','source_identity':'controlled-probe'}
checks=[]
for fault in ('AFTER_ASSET_INTENTION','AFTER_ASSET_WRITE','AFTER_CHECKPOINT_WRITE'):
 with tempfile.TemporaryDirectory() as d:
  root=Path(d);ledger=OwnershipLedger(root,allow_new_empty=True);key='images/demo-bootstrap/'+fault.lower()+'.png'
  ledger.begin_attempt(fault,'a'*64,'2026-11-27T00:00:00+00:00');os.environ['BOOTSTRAP_FAULT']=fault
  try:ensure_asset(client,ledger,key,image,data)
  except BootstrapError as e:assert e.code=='INJECTED_FAULT'
  else:raise AssertionError('Fault did not interrupt')
  del os.environ['BOOTSTRAP_FAULT'];saved=OwnershipLedger(root)
  assert saved.value['assets'][key]['upload_state']=='INTENDED'
  has_checkpoint=(root/checkpoint_name(key)).exists();assert has_checkpoint==(fault=='AFTER_CHECKPOINT_WRITE')
  ensure_asset(client,saved,key,image,data)
  assert OwnershipLedger(root).value['assets'][key]['upload_state']=='VERIFIED'
  assert read_checkpoint(root/checkpoint_name(key))[1]==data
  checks.append({'fault':fault,'result':'PASS','durable_intention_before_retry':True,'checkpoint_before_retry':has_checkpoint,'same_content_retry_verified':True})
atomic_json(Path('/reports/acceptance/asset-faults.json'),{'result':'PASS','scope':'Actual signed S3 in isolated owned ephemeral LocalStack, no application bucket/DB access','checks':checks})
print('PASS: intention, object-write and checkpoint-write interruptions recover with durable ownership and identical content')
