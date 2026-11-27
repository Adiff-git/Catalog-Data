from pathlib import Path
import json
import database
from bootstrap import read_json
with database.connect() as c:
 marker=database.metadata(c)
 result={'state':marker['state'] if marker else 'NO_ATTEMPT','error_code':marker['error_code'] if marker else None}
 rows=c.execute("SELECT wait_event_type,wait_event,EXTRACT(EPOCH FROM clock_timestamp()-query_start)::int elapsed,query FROM pg_stat_activity WHERE application_name='demo-bootstrap' AND pid<>pg_backend_pid() AND state='active'").fetchall()
 result['active']=[{'wait':r['wait_event_type'],'event':r['wait_event'],'seconds':r['elapsed'],'phase':('transport' if r['query'].startswith('COPY') else 'verification' if 'review_stats AS' in r['query'] else 'catalog' if 'INSERT INTO categories' in r['query'] else 'people' if 'INSERT INTO users' in r['query'] else 'orders' if 'bootstrap_priced_items' in r['query'] else 'inventory/vouchers' if 'INSERT INTO inventory_reservations' in r['query'] else 'engagement' if 'INSERT INTO carts' in r['query'] else 'constraints' if 'SET CONSTRAINTS ALL IMMEDIATE' in r['query'] else 'SQL')} for r in rows]
 p=Path('/catalog-checkpoints/.bootstrap/ownership.json')
 if p.is_file():
  ledger=read_json(p);assets=list(ledger['assets'].values());result['assets_intended']=len(assets);result['assets_verified']=sum(e.get('upload_state')=='VERIFIED' for e in assets)
  result['assets_deleted']=sum(e.get('cleanup_state')=='DELETED' for e in assets)
  result['reset_state']=ledger.get('reset',{}).get('state')
  result['reset_database_state']=ledger.get('reset',{}).get('database_state')
 print(json.dumps(result))
