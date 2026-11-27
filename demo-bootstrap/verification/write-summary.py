import json,pathlib,hashlib,re
root=pathlib.Path('.')
final=root/'.private/demo-bootstrap/reports/final'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
candidate=read(root/'.private/demo-bootstrap/preparation/demo-v6-candidate/candidate.json')
summary={'state':'PENDING_GENUINE_GENERATED_ROW_REVIEW','completed_tasks':42,'total_tasks':60,
 'candidate_payload_digest':candidate['payload_digest'],'required_human_reviews':len(candidate['required_review_product_ids']),
 'candidate_counts':{k:candidate[k] for k in ('products','variants','enriched_products','fallback_products','review_total','status_counts','total_orders','total_items')},
 'business_imported':False,'application_database_reset':False,'source_files_unchanged':1512,
 'actual_migration_state':'V1-V30 successful; migrated empty/baseline target; temporary existing backend stopped',
 'passed_checks':['source Git-blob/manifest/1500-image integrity','actual ICU/pg_trgm/Flyway checksums','all candidate canonical option maps','empty import SQL/deferred flush/rollback','full offline graph replay','isolated signed S3 upload/recovery/archive/exact cleanup','saved proof and PostgreSQL override guards','Bash syntax/invalid arguments','unrestricted Maven verification'],
 'maven':{'unit_slice_tests':724,'integration_tests':758,'failures':0,'errors':0,'skipped':0},
 'unexecuted_checks':['native Linux/WSL2 lifecycle (user-deferred)','genuine row review/final release approval','full persisted normal/repeat/fresh/recovery/concurrency/negative-state acceptance','frontend journeys'],
 'usage_scope':read(root/'.private/demo-bootstrap/preparation/demo-v6-candidate/usage-scope.json'),
 'next':'Record actual human review for the exact candidate; then database validation, freeze/detached release and full-profile acceptance. Never invent reviewer decisions.'}
(final/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
(final/'storage-primitives.json').write_text(json.dumps({'result':'PASS','scope':'Isolated temporary S3 only; not full-profile reset acceptance','checks':['interrupted upload and same-content retry','root/archive restore-source control','exact ledger-owned cleanup','non-owned object/checkpoint preservation','owned reimport','live checkpoint conflict refusal'],'application_bucket_touched':False,'database_reset':False,'storage_source_sha256':hashlib.sha256((root/'tools/demo-bootstrap/storage.py').read_bytes()).hexdigest()},indent=2),encoding='utf-8')
assert len(re.findall(r'^- \[[xX]\] T\d+', (root/'specs/014-demo-data-bootstrap/tasks.md').read_text(encoding='utf-8'),re.M))==42
print('Checkpoint recorded: 42/60; genuine review/release/full-profile acceptance pending.')
