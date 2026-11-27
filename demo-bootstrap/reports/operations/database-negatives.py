"""Controlled negative guards in rollback-only transactions on owned target."""
import sys,copy,os
from pathlib import Path
sys.path.insert(0,'/app')
import database,runtime
from bootstrap import load_artifact,BootstrapError,atomic_json
manifest=load_artifact(Path('/artifact'));checks=[]
def rejected(name,operation,code):
 try:operation()
 except BootstrapError as error:
  assert error.code==code,(name,error.code)
  checks.append({'case':name,'result':'PASS','error_code':error.code})
 else:raise AssertionError(name+' incorrectly accepted')
with database.connect() as c:
 before=database.metadata(c)
 assert before['state']=='COMPLETED'
 for label,statement,code in [
  ('foreign-nonempty-without-marker','DELETE FROM bootstrap_import_runs','FOREIGN_DATA'),
  ('changed-completion-artifact',"UPDATE bootstrap_import_runs SET artifact_sha256=repeat('0',64)",'DATASET_INCOMPATIBLE'),
  ('incomplete-completion-proof',"UPDATE bootstrap_import_runs SET verification_summary='{}'::jsonb",'METADATA_INCOMPLETE')]:
  try:
   with c.transaction():
    c.execute(statement)
    rejected(label,lambda:database.classify(c,manifest,runtime.importer_digest()),code)
    raise RuntimeError('ROLLBACK_CONTROLLED_FIXTURE')
  except RuntimeError as e:assert str(e)=='ROLLBACK_CONTROLLED_FIXTURE'
 for label,statement in [
  ('failed-flyway',"UPDATE flyway_schema_history SET success=false WHERE version='30'"),
  ('pending-flyway',"DELETE FROM flyway_schema_history WHERE version='30'"),
  ('changed-flyway-checksum',"UPDATE flyway_schema_history SET checksum=checksum+1 WHERE version='30'")]:
  try:
   with c.transaction():
    c.execute(statement);rejected(label,lambda:runtime.check_history(c,manifest),'MIGRATION_FAILED' if label=='failed-flyway' else 'MIGRATION_INCOMPATIBLE')
    raise RuntimeError('ROLLBACK_CONTROLLED_FIXTURE')
  except RuntimeError as e:assert str(e)=='ROLLBACK_CONTROLLED_FIXTURE'
 assert database.metadata(c)==before
 runtime.check_history(c,manifest)
 collation=c.execute("SELECT collversion FROM pg_collation WHERE collnamespace='pg_catalog'::regnamespace AND collname='und-x-icu'").fetchone()['collversion']
 try:
  with c.transaction():
   c.execute("UPDATE pg_collation SET collversion='controlled-verification-mismatch' WHERE collnamespace='pg_catalog'::regnamespace AND collname='und-x-icu'")
   rejected('actual-collation-version-mismatch',lambda:database.capability_probe(c,migrated=True),'ICU_INCOMPATIBLE')
   raise RuntimeError('ROLLBACK_CONTROLLED_FIXTURE')
 except RuntimeError as e:assert str(e)=='ROLLBACK_CONTROLLED_FIXTURE'
 assert c.execute("SELECT collversion FROM pg_collation WHERE collnamespace='pg_catalog'::regnamespace AND collname='und-x-icu'").fetchone()['collversion']==collation
 database.capability_probe(c,migrated=True)
atomic_json(Path('/reports/acceptance/database-negatives.json'),{'result':'PASS','fixture_scope':'Only exact operational metadata/Flyway rows; all fixture mutations rolled back; business rows untouched','checks':checks})
print('PASS: actual database negative guards; all fixtures rolled back and original proof/history/collation restored')
