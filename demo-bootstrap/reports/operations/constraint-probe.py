"""Inject one invalid staging value; existing actual CHECK must roll it back."""
import sys,os
from pathlib import Path
sys.path.insert(0,'/app')
import database,runtime,scenarios,psycopg
from bootstrap import load_artifact,atomic_json,digest_file,read_json,BootstrapError
from storage import OwnershipLedger
root=Path('/artifact');manifest=load_artifact(root);ledger=OwnershipLedger(Path('/catalog-checkpoints'))
assert manifest['importer_compatibility']['importer_digest']==runtime.importer_digest()
assert all(e['cleanup_state']=='RETAIN' and e['upload_state']=='VERIFIED' for e in ledger.value['assets'].values())
original=scenarios.resolved_graph;error_info={}
def invalid(*args,**kwargs):
 changed=False
 for kind,row in original(*args,**kwargs):
  if kind=='product_variants' and not changed:row={**row,'base_price':-1};changed=True
  yield kind,row
scenarios.resolved_graph=invalid
execute=psycopg.Connection.execute
def observe(self,*args,**kwargs):
 try:return execute(self,*args,**kwargs)
 except psycopg.Error as error:
  error_info.update(sqlstate=error.sqlstate,constraint=error.diag.constraint_name);raise
psycopg.Connection.execute=observe
with database.connect() as c:
 runtime.check_history(c,manifest);before=database.metadata(c)
 assert before['state']=='FAILED' and before['error_code']=='INJECTED_FAULT' and not database.business_population(c)
 assert before['anchor_at'].isoformat()!=read_json(Path('/reports/acceptance/first-initial.json'))['anchor']
 atomic_json(Path('/reports/acceptance/after-catalog-rollback.json'),{'result':'PASS','fault':'AFTER_CATALOG','state':before['state'],'error_code':before['error_code'],'business_rows_after_rollback':0,'fresh_anchor_is_new':True,'anchor':before['anchor_at'].isoformat()})
 attempt=database.prepare_attempt(c,manifest,runtime.importer_digest(),ledger)
 try:database.atomic_import(c,root,manifest,attempt,os.environ['DEMO_BOOTSTRAP_PASSWORD'],ownership_digest=digest_file(ledger.path))
 except BootstrapError as e:assert e.code=='IMPORT_FAILED'
 else:raise AssertionError('Invalid price was accepted')
assert error_info['sqlstate']=='23514' and error_info['constraint']
with database.connect() as c:
 after=database.metadata(c);assert after['state']=='FAILED' and not database.business_population(c)
 assert before['anchor_at']==after['anchor_at'] and before['attempt_id']==after['attempt_id']
atomic_json(Path('/reports/acceptance/constraint-failure.json'),{'result':'PASS','scope':'Real full-artifact graph transport with one private invalid staging price; no artifact changes or disabled safeguards','actual_error':error_info,'business_rows_after_rollback':0,'anchor_preserved':True,'attempt_preserved':True,'anchor':after['anchor_at'].isoformat()})
print('PASS: real enabled price CHECK rejected invalid staging; all business inserts rolled back, saved anchor retained')
scenarios.resolved_graph=original;psycopg.Connection.execute=execute
# Deliberately withhold the authoritative attempt identity after a controlled
# rollback. The importer must report unknown and stop, never retry automatically.
metadata=database.metadata
with database.connect() as c:
 attempt=database.prepare_attempt(c,manifest,runtime.importer_digest(),ledger)
 database.metadata=lambda connection: metadata(connection) if connection is c else None
 os.environ['BOOTSTRAP_FAULT']='AFTER_CATALOG'
 try:
  try:database.atomic_import(c,root,manifest,attempt,os.environ['DEMO_BOOTSTRAP_PASSWORD'],ownership_digest=digest_file(ledger.path))
  except BootstrapError as e:assert e.code=='COMMIT_UNKNOWN'
  else:raise AssertionError('Unknown outcome was accepted')
 finally:
  database.metadata=metadata;os.environ.pop('BOOTSTRAP_FAULT',None)
with database.connect() as c:
 after=database.metadata(c);assert after['state']=='IMPORTING' and not database.business_population(c)
 assert before['anchor_at']==after['anchor_at'] and before['attempt_id']==after['attempt_id']
atomic_json(Path('/reports/acceptance/unknown-commit.json'),{'result':'PASS','scope':'Private fault withholds authoritative identity after controlled rollback, not a claim of real network outage','error_code':'COMMIT_UNKNOWN','automatic_retry':False,'marker_not_falsely_completed_or_failed':True,'actual_business_rows_after_authoritative_inspection':0,'anchor_preserved':True})
print('PASS: withheld authoritative identity reports COMMIT_UNKNOWN and stops; independent read proves empty rollback before explicit retry')
