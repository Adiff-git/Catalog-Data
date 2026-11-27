import io, tempfile
from pathlib import Path
import boto3
from botocore.config import Config
from PIL import Image
from bootstrap import BUCKET, BootstrapError, digest_bytes
from storage import OwnershipLedger, ensure_asset
client=boto3.client('s3',endpoint_url='http://127.0.0.1:4566',region_name='us-east-1',aws_access_key_id='test',aws_secret_access_key='test',config=Config(signature_version='s3v4',s3={'addressing_style':'path'},retries={'total_max_attempts':1},proxies={}))
client.create_bucket(Bucket=BUCKET)
buf=io.BytesIO(); Image.new('RGB',(3,2),'blue').save(buf,format='PNG'); data=buf.getvalue()
image={'sha256':digest_bytes(data),'bytes':len(data),'content_type':'image/png','width':3,'height':2,'product_id':'operational-probe','source_identity':'operational-probe'}
key='images/demo-bootstrap/probe.png'
with tempfile.TemporaryDirectory() as d:
 ledger=OwnershipLedger(Path(d),allow_new_empty=True)
 ledger.begin_attempt('probe','a'*64,'2026-11-27T00:00:00.000000+00:00')
 assert ensure_asset(client,ledger,key,image,data)['object']=='uploaded'
 assert ensure_asset(client,ledger,key,image,data)['object']=='skipped'
 client.delete_object(Bucket=BUCKET,Key=key)
 assert ensure_asset(client,ledger,key,image,data,repair=True)['object']=='repaired'
 client.put_object(Bucket=BUCKET,Key=key,Body=b'conflict',ContentType='image/png')
 try: ensure_asset(client,ledger,key,image,data,repair=True)
 except BootstrapError as e: assert e.code=='OBJECT_CONFLICT'
 else: raise AssertionError('conflicting content overwritten')
 assert client.get_object(Bucket=BUCKET,Key=key)['Body'].read()==b'conflict'
 unowned='images/demo-bootstrap/unowned.png'
 client.put_object(Bucket=BUCKET,Key=unowned,Body=data,ContentType='image/png')
 try: ensure_asset(client,ledger,unowned,image,data)
 except BootstrapError as e: assert e.code=='OBJECT_CONFLICT'
 else: raise AssertionError('unowned content adopted')
print('PASS: signed conditional upload, checkpoint readback, identical skip, missing repair, conflict preservation, unowned refusal')
