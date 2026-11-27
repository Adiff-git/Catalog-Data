import sys,os
from pathlib import Path
sys.path.insert(0,'/app')
import database,bcrypt
from bootstrap import atomic_json
with database.connect() as c:
 rows=c.execute('SELECT id,password FROM users WHERE password IS NOT NULL ORDER BY id').fetchall()
 assert [r['id'] for r in rows]==list(range(1,13))
 assert all(bcrypt.checkpw(os.environ['DEMO_BOOTSTRAP_PASSWORD'].encode(),r['password'].encode()) for r in rows)
 assert c.execute('SELECT COUNT(*) n FROM users WHERE password IS NULL').fetchone()['n']==488
atomic_json(Path('/reports/acceptance/final-credentials.json'),{'result':'PASS','fresh_designated_passwords_verified':12,'synthetic_passwordless_customers':488,'passwords_hashes_tokens_recorded':False,'authentication_sessions_created':0})
print('PASS: twelve fresh login hashes match configured private password; 488 synthetic customers remain passwordless')
