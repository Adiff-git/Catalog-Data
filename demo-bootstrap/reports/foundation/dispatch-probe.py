import os, tempfile
from pathlib import Path
import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from bootstrap import dispatch_normal, BootstrapError, SOURCE_REVISION
from database import ensure_metadata_table
from storage import OwnershipLedger
artifact={'dataset_id':'operational-probe','dataset_version':'1','artifact_digest':'a'*64,'importer_compatibility':{'migration_history':[{'version':'1','type':'SQL','script':'V1__probe.sql','checksum':123,'success':True}], 'migration_fingerprint':{'probe':True},'baseline_records':{}}}
with psycopg.connect(host='127.0.0.1',dbname='backend_demo',user='backend',password=os.environ['POSTGRES_PASSWORD'],autocommit=True,row_factory=dict_row) as c:
 c.execute('CREATE TABLE flyway_schema_history (installed_rank integer, version text, description text, type text, script text, checksum integer, success boolean)')
 c.execute("INSERT INTO flyway_schema_history VALUES (1,'1','probe','SQL','V1__probe.sql',123,true)")
 with tempfile.TemporaryDirectory() as d:
  ledger=OwnershipLedger(Path(d),allow_new_empty=True)
  first=dispatch_normal(c,artifact,'b'*64,ledger)
  second=dispatch_normal(c,artifact,'b'*64,ledger)
  assert first['attempt_id']==second['attempt_id'] and first['anchor']==second['anchor'] and second['resumed']
  c.execute("UPDATE bootstrap_import_runs SET state='COMPLETED',completed_at=now(), verification_summary=%s WHERE id=1",(Jsonb({'probe':True}),))
  c.execute('CREATE TABLE user_activity (value text)')
  c.execute("INSERT INTO user_activity VALUES ('preserve')")
  saved=ledger.path.read_bytes()
  assert dispatch_normal(c,artifact,'b'*64,ledger)['action']=='skipped'
  assert ledger.path.read_bytes()==saved
  assert c.execute('SELECT value FROM user_activity').fetchone()['value']=='preserve'
  c.execute('UPDATE flyway_schema_history SET checksum=124')
  try: dispatch_normal(c,artifact,'b'*64,ledger)
  except BootstrapError as e: assert e.code=='MIGRATION_INCOMPATIBLE'
  else: raise AssertionError('changed history accepted')
print('PASS: persisted attempt/anchor reuse; completed activity preserved; changed history rejected')
