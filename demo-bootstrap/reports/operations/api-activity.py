"""Real API acceptance, credentials/tokens held in memory only."""
import sys,json,os,urllib.request,urllib.error,uuid
from pathlib import Path
sys.path.insert(0,'/app')
from bootstrap import read_json,atomic_json
base='http://backend:8080';checks=[]
def request(method,path,body=None,token=None,expected=(200,),extra=None):
 headers={'Content-Type':'application/json',**(extra or {})}
 if token:headers['Authorization']=token
 req=urllib.request.Request(base+path,data=json.dumps(body).encode() if body is not None else None,headers=headers,method=method)
 try:
  with urllib.request.urlopen(req,timeout=90) as r:status=r.status;raw=r.read();response_headers=r.headers
 except urllib.error.HTTPError as r:status=r.code;raw=r.read();response_headers=r.headers
 checks.append({'method':method,'path':path,'status':status,'expected':list(expected),'pass':status in expected})
 if status not in expected:
  atomic_json(Path('/reports/acceptance/api-activity.json'),{'result':'FAIL','checks':checks})
  raise RuntimeError('Unexpected HTTP status; response content deliberately omitted')
 return (json.loads(raw) if raw else None),response_headers
sessions={};address_ids={}
for account in read_json(Path('/artifact/scenarios/demo-accounts.json')):
 body,h=request('POST','/api/auth/login',{'identifier':account['username'],'password':os.environ['DEMO_BOOTSTRAP_PASSWORD']})
 token=h['Authorization'];assert token
 if not token.startswith('Bearer '):token='Bearer '+token
 sessions[account['id']]=(token,body['refreshToken'])
 profile,_=request('GET','/api/me',token=token)
 addresses,_=request('GET','/api/me/addresses',token=token);assert len(addresses)==2
 assert sum(bool(row['isDefault']) for row in addresses)==1
 address_ids[account['id']]=next(row['id'] for row in addresses if row['isDefault'])
 request('GET','/api/me/cart',token=token)
 request('GET','/api/me/wishlist?page=0&size=10',token=token)
 request('GET','/api/me/orders?page=0&size=10',token=token)
fixture=read_json(Path('/reports/acceptance/api-fixtures.json'))
token=sessions[1][0]
request('PUT','/api/me',{'displayName':'Demo activity preserved'},token)
request('PUT',f"/api/me/cart/items/{fixture['cart_item_id']}/quantity",{'quantity':fixture['new_quantity']},token)
request('POST','/api/me/wishlist/'+fixture['wishlist_product_id'],token=token,expected=(200,201,204))
for path in ['/api/products?page=0&size=10','/api/products?page=1&size=10','/api/products/'+fixture['review_product_id'],'/api/products/'+fixture['review_product_id']+'/reviews?page=0&size=10','/api/products/'+fixture['review_product_id']+'/rating-summary']:
 request('GET',path)
for sort in ('price-asc','price-desc','name-asc','name-desc'):
 request('GET','/api/products?page=0&size=10&sort='+sort)
review_path=f"/api/me/orders/{fixture['review_order_id']}/items/{fixture['review_item_id']}/reviews"
request('POST',review_path,{'rating':4,'comment':'Private course operational review'},sessions[9][0],expected=(201,))
request('POST',review_path,{'rating':4},sessions[9][0],expected=(409,))
request('POST',f"/api/me/orders/{fixture['cancel_order_id']}/cancel",{'reason':'Private course verification'},sessions[8][0],expected=(204,))
request('DELETE','/api/me/cart/voucher',token=sessions[4][0],expected=(204,))
checkout_key='course_verification_'+uuid.uuid4().hex
receipt,_=request('POST','/api/me/cart/checkout',{'addressId':address_ids[4]},sessions[4][0],expected=(201,),extra={'Idempotency-Key':checkout_key})
replay,_=request('POST','/api/me/cart/checkout',{'addressId':address_ids[4]},sessions[4][0],expected=(201,),extra={'Idempotency-Key':checkout_key})
assert replay==receipt
request('GET','/api/me/orders/'+str(receipt['order']['id']),token=sessions[4][0])
# Logout prevents later token cleanup jobs from changing the repeat-run snapshot.
for token,refresh in sessions.values():request('POST','/api/auth/logout',{'refreshToken':refresh},token,expected=(200,204))
atomic_json(Path('/reports/acceptance/api-activity.json'),{'result':'PASS','scope':'Real backend API; frontend unavailable','designated_accounts_authenticated':12,'checks':checks,'credentials_recorded':False,'frontend':'UNEXECUTED'})
print(json.dumps({'result':'PASS','designated_accounts_authenticated':12,'checks':len(checks),'frontend':'UNEXECUTED'}))
