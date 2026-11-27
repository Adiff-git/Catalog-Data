import tempfile,sys
from pathlib import Path
sys.path.insert(0,'/app')
from storage import OwnershipLedger,cleanup_reset_assets
from bootstrap import atomic_json
with tempfile.TemporaryDirectory() as d:
 root=Path(d);ledger=OwnershipLedger(root,allow_new_empty=True)
 ledger.begin_attempt('old-attempt','a'*64,'2026-11-26T00:00:00+00:00')
 ledger.value['reset']={'state':'INTENDED','database_state':'RECREATED','keys':[]};ledger.save()
 save=ledger.save
 def fail():raise OSError('Controlled durable-write interruption')
 ledger.save=fail
 try:cleanup_reset_assets(None,ledger)
 except OSError:pass
 else:raise AssertionError('Expected interruption')
 interrupted=OwnershipLedger(root)
 assert interrupted.value['attempt']['id']=='old-attempt' and interrupted.value['reset']['state']=='INTENDED'
 cleanup_reset_assets(None,interrupted)
 completed=OwnershipLedger(root)
 assert completed.value['reset']['state']=='COMPLETED' and 'attempt' not in completed.value
 completed.begin_attempt('new-attempt','a'*64,'2026-11-27T00:00:00+00:00')
 assert OwnershipLedger(root).value['attempt']['id']=='new-attempt'
atomic_json(Path('/reports/acceptance/anchor-fix.json'),{'result':'PASS','scope':'Real atomic ledger writes in isolated temporary directory; no application resource mutation','incomplete_cleanup_retains_previous_attempt':True,'completed_cleanup_retires_previous_attempt_atomically':True,'new_attempt_allowed':True})
print('PASS: incomplete cleanup retains attempt; complete cleanup atomically retires it for a fresh anchor')
