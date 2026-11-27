from collections import Counter,defaultdict
from datetime import datetime,timezone
from pathlib import Path
import hashlib
from bootstrap import atomic_json,canonical_bytes,read_json
from scenarios import resolved_graph,validate_review_choices
from catalog import jsonl
root=Path('/candidate');anchor=datetime(2026,11,27,3,tzinfo=timezone.utc)
recipe=read_json(root/'scenarios/recipe.json');rules=read_json(root/'rules/distributions.json')
validate_review_choices(recipe,rules)
counts=Counter();statuses=Counter();review_n=Counter();review_sum=Counter();defaults=Counter();cart_items=defaultdict(set);wishlist=set();events=set();redemptions=Counter();password_accounts=0
hashes=[]
for replay in range(2):
 h=hashlib.sha256()
 current_order=None;current_item=None
 for kind,row in resolved_graph(root,anchor,'private-operational-dry-run'):
  if replay==0:
   counts[kind]+=1
   if kind=='users':
    if row['password'] is not None:
     assert row['password'].startswith('$2b$10$');password_accounts+=1
   elif kind=='addresses':defaults[row['user_id']]+=int(row['is_default'])
   elif kind=='orders':
    current_order=row;statuses[row['status']]+=1
    assert datetime.fromisoformat(row['placed_at'])<=anchor
   elif kind=='order_items':
    current_item=row
    assert 1<=row['quantity']<=999 and row['order_id']==current_order['id']
   elif kind=='product_reviews':
    assert row['order_item_id']==current_item['id'] and row['author_id']==current_order['customer_id'] and current_order['status']=='COMPLETED'
    assert datetime.fromisoformat(current_order['completed_at'])<=datetime.fromisoformat(row['created_at'])<=anchor
    review_n[row['product_id']]+=1;review_sum[row['product_id']]+=row['rating']
   elif kind=='cart_items':
    assert row['product_variant_id'] not in cart_items[row['cart_id']]
    cart_items[row['cart_id']].add(row['product_variant_id'])
   elif kind=='wishlist_items':
    pair=(row['user_id'],row['product_id']);assert pair not in wishlist;wishlist.add(pair)
   elif kind=='user_behavior_events':
    pair=(row['customer_id'],row['client_event_id']);assert pair not in events;events.add(pair)
   elif kind=='voucher_redemptions':redemptions[row['voucher_id']]+=1
  safe=dict(row)
  if kind=='users':safe['password']='<BCrypt salt excluded>' if row['password'] else None
  h.update(canonical_bytes([kind,safe])+b'\n')
 hashes.append(h.hexdigest())
assert hashes[0]==hashes[1]
assert counts['users']==500 and password_accounts==12 and counts['addresses']==512 and all(v==1 for v in defaults.values())
assert statuses==Counter(recipe['status_counts']) and counts['product_reviews']==recipe['review_total']
assert len(cart_items)==300 and all(2<=len(v)<=6 for v in cart_items.values())
assert len(wishlist)==3500 and len(events)==360 and redemptions==Counter({7:20,8:1})
for pid,r in recipe['products'].items():
 assert review_n[pid]==r['review_count'] and review_sum[pid]==sum(r['ratings'])
atomic_json(Path('/reports/graph-replay.json'),{'result':'PASS','scope':'Full offline resolved graph only; not persisted dataset acceptance','counts':dict(counts),'status_counts':dict(statuses),'replays':2,'graph_digest_excluding_bcrypt_salt':hashes[0],'review_groups':[300,300,525,300,75],'rating_groups':[60,120,300,420,300]})
print('PASS: full graph chronology/ownership/counts, exact review choices, distinct carts, voucher exhaustion, and deterministic replay excluding BCrypt salts')
