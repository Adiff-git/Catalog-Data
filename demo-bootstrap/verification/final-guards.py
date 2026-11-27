import copy,os
from pathlib import Path
from bootstrap import BootstrapError,read_json
from database import validate_completion_proof,connect
c=read_json(Path('/candidate/candidate.json'))
a={'artifact_digest':'a'*64,'scope':c}
p={'contract_version':'demo-bootstrap-initial-proof-v1','artifact_digest':'a'*64,'ownership_ledger_sha256':'b'*64,
 'counts':{'products':c['products'],'product_variants':c['variants'],'product_reviews':c['review_total'],'orders':c['total_orders'],'order_items':c['total_items']},
 'verification':{'review_count_groups':[300,300,525,300,75],'average_rating_groups':[60,120,300,420,300],'status_counts':c['status_counts'],'sale_groups':[900,300,150,75,75],'ownership_errors':0}}
validate_completion_proof(p,a)
for bad in ({'probe':True},{**p,'counts':{}}):
 try:validate_completion_proof(bad,a)
 except BootstrapError as e:assert e.code=='METADATA_INCOMPLETE'
 else:raise AssertionError('incomplete saved proof accepted')
os.environ['PGHOST']='forbidden.invalid'
try:connect()
except BootstrapError as e:assert e.code=='UNSAFE_OVERRIDE'
else:raise AssertionError('ambient host override accepted')
print('PASS: saved initial-proof shape/count guards and PostgreSQL overrides rejected before connecting; no database writes')
