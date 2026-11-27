import argparse,json,hashlib,os,sys
from pathlib import Path
from datetime import datetime
from psycopg import sql
from psycopg.types.json import Jsonb
sys.path.insert(0,'/app')
import database,runtime
from bootstrap import load_artifact,read_json,atomic_json,require,BootstrapError,digest_file,canonical_bytes
from catalog import jsonl
from storage import OwnershipLedger,local_s3,save_checkpoint,checkpoint_name,object_metadata,read_checkpoint
p=argparse.ArgumentParser();p.add_argument('mode',choices=['initial','snapshot','fixtures','make-fixture','inventory']);p.add_argument('--name',default='current');a=p.parse_args()
root=Path('/artifact');out=Path('/reports/acceptance');manifest=load_artifact(root)
with database.connect() as c:
 database.capability_probe(c,migrated=True);runtime.check_history(c,manifest)
 if a.mode=='initial':
  marker=database.metadata(c);database.validate_completion_proof(marker['verification_summary'],manifest)
  recipe=read_json(root/'scenarios/recipe.json')
  c.execute('CREATE TEMP TABLE bootstrap_rows(kind text,body jsonb)')
  with c.transaction():
   c.execute('SET TRANSACTION READ ONLY')
   with c.cursor().copy('COPY bootstrap_rows(kind,body) FROM STDIN') as cp:
    for r in jsonl(root/'provenance/fields.jsonl'):cp.write_row(('original_variants',Jsonb({'id':r['original_variant_id'],'sku':r['original_sku'],'base_price':r['original_base_price']})))
    for pid,r in recipe['products'].items():cp.write_row(('coverage',Jsonb({'product_id':pid,**{k:r[k] for k in ('tier','review_count','completed_items')},'expected_rating_sum':sum(r['ratings'])})))
    for vid,n in read_json(root/'scenarios/promotions.json')['available_stock'].items():cp.write_row(('stock',Jsonb({'variant_id':vid,'available':n})))
   v=c.execute(Path('/app/sql/verify.sql').read_text()).fetchone()['verification']
   assert all(value==0 for key,value in v.items() if key.endswith('_errors'))
   assert v['review_count_groups']==[300,300,525,300,75] and v['average_rating_groups']==[60,120,300,420,300]
   assert v['status_counts']==recipe['status_counts'] and v['review_total']==83561
   counts=database.business_population(c)
  result={'result':'PASS','scope':'Actual persisted full initial dataset','artifact_digest':manifest['artifact_digest'],'anchor':marker['anchor_at'].isoformat(),'counts':counts,'verification':v,'timings':marker['verification_summary'].get('timings_seconds',{})}
 elif a.mode=='snapshot':
  hashes={};counts={}
  with c.transaction():
   c.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
   for t in c.execute("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename").fetchall():
    name=t['tablename'];h=hashlib.sha256();n=0
    pk=c.execute("SELECT a.attname FROM pg_index i JOIN pg_class cl ON cl.oid=i.indrelid JOIN pg_namespace ns ON ns.oid=cl.relnamespace CROSS JOIN LATERAL unnest(i.indkey) WITH ORDINALITY k(num,ord) JOIN pg_attribute a ON a.attrelid=cl.oid AND a.attnum=k.num WHERE ns.nspname='public' AND cl.relname=%s AND i.indisprimary ORDER BY k.ord",(name,)).fetchall()
    assert pk
    query=sql.SQL('SELECT row_to_json(t)::text AS body FROM public.{} t ORDER BY {}').format(sql.Identifier(name),sql.SQL(',').join(sql.Identifier(r['attname']) for r in pk))
    with c.cursor(name='snapshot_rows') as cursor:
     cursor.execute(query)
     for r in cursor:h.update(r['body'].encode()+b'\n');n+=1
    hashes[name]=h.hexdigest();counts[name]=n
   seq={}
   for r in c.execute("SELECT sequencename FROM pg_sequences WHERE schemaname='public' ORDER BY sequencename").fetchall():
    seq[r['sequencename']]=dict(c.execute(sql.SQL('SELECT last_value,is_called FROM public.{}').format(sql.Identifier(r['sequencename']))).fetchone())
  marker=database.metadata(c)
  result={'result':'PASS','artifact_digest':manifest['artifact_digest'],'anchor':marker['anchor_at'].isoformat(),'table_digests':hashes,'counts':counts,'sequences':seq}
 elif a.mode=='fixtures':
  wish=c.execute('SELECT p.id FROM products p WHERE NOT EXISTS(SELECT 1 FROM wishlist_items w WHERE w.user_id=1 AND w.product_id=p.id) ORDER BY p.id LIMIT 1').fetchone()
  cart=c.execute('SELECT i.id,i.quantity FROM cart_items i JOIN carts c ON c.id=i.cart_id WHERE c.user_id=1 ORDER BY i.id LIMIT 1').fetchone()
  eligible=c.execute("SELECT o.id order_id,i.id item_id,i.product_id FROM orders o JOIN order_items i ON i.order_id=o.id WHERE o.customer_id=9 AND o.status='COMPLETED' AND NOT EXISTS(SELECT 1 FROM product_reviews r WHERE r.order_item_id=i.id) ORDER BY i.id LIMIT 1").fetchone()
  pending=c.execute("SELECT id FROM orders WHERE customer_id=8 AND status='PENDING' ORDER BY id LIMIT 1").fetchone()
  result={'wishlist_product_id':str(wish['id']),'cart_item_id':cart['id'],'new_quantity':2 if cart['quantity']!=2 else 3,'review_order_id':eligible['order_id'],'review_item_id':eligible['item_id'],'review_product_id':str(eligible['product_id']),'cancel_order_id':pending['id']}
 elif a.mode=='inventory':
  marker=database.metadata(c)
  result={'state':marker['state'] if marker else None,'database_names':[dict(r) for r in c.execute('SELECT datname,oid::bigint FROM pg_database ORDER BY datname').fetchall()]}
 else:
  raise RuntimeError('Fixture creation uses a separate controlled storage step')
atomic_json(out/(a.name+'.json'),result)
print(json.dumps({k:v for k,v in result.items() if k not in {'table_digests','sequences','verification','counts'}},default=str))
