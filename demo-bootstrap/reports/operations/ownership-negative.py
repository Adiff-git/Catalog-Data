import sys
from pathlib import Path
sys.path.insert(0,'/app')
import runtime,database
from bootstrap import BootstrapError,atomic_json,digest_bytes
path=Path('/catalog-checkpoints/.bootstrap/ownership.json');backup=path.with_name('ownership.verification-backup.json')
assert path.is_file() and not backup.exists();before=path.read_bytes()
with database.connect() as c:marker=database.metadata(c);assert marker['state']=='COMPLETED'
path.rename(backup)
try:
 saved=sys.argv;sys.argv=['runtime.py','checkpoint-preflight']
 try:runtime.main()
 except BootstrapError as e:assert e.code=='OWNERSHIP_MISSING'
 else:raise AssertionError('Missing ownership accepted')
 finally:sys.argv=saved
 assert not path.exists() and backup.read_bytes()==before
finally:
 assert not path.exists();backup.rename(path)
assert path.read_bytes()==before
with database.connect() as c:assert database.metadata(c)==marker
atomic_json(Path('/reports/acceptance/ownership-negative.json'),{'result':'PASS','error_code':'OWNERSHIP_MISSING','ledger_exactly_restored':True,'ledger_sha256':digest_bytes(before),'no_adoption_or_database_change':True})
print('PASS: missing ownership fails closed; exact controlled ledger restored, completion metadata unchanged')
