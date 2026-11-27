import argparse,json,pathlib,urllib.request,urllib.error
p=argparse.ArgumentParser();p.add_argument('--final',action='store_true');args=p.parse_args()
base='http://127.0.0.1:18081';checks=[]
client=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def call(method,path,body=None,token=None,expected=200):
 headers={'Content-Type':'application/json'}
 if token:headers['Authorization']=token
 request=urllib.request.Request(base+path,data=None if body is None else json.dumps(body).encode(),headers=headers,method=method)
 try:
  with client.open(request,timeout=90) as response:status=response.status;data=response.read();response_headers=response.headers
 except urllib.error.HTTPError as response:status=response.code;data=response.read();response_headers=response.headers
 checks.append({'method':method,'path':path,'status':status,'expected':expected})
 assert status==expected,'Unexpected HTTP status; body and credential values deliberately omitted'
 return data,response_headers
for path in ('/swagger-ui/index.html','/swagger-ui/swagger-ui-bundle.js','/swagger-ui/swagger-initializer.js','/v3/api-docs/swagger-config'):
 call('GET',path)
raw,_=call('GET','/v3/api-docs');document=json.loads(raw)
assert document['info']['title']=='Backend SWE API'
assert document['components']['securitySchemes']['bearerAuth']['scheme']=='bearer'
assert 'bearerAuth' in document['paths']['/api/me']['get']['security'][0]
assert not document['paths']['/api/products']['get'].get('security')
assert {r['name'] for r in document['paths']['/api/products']['get']['parameters']}=={'page','size','q','categoryId','brandId','minPrice','maxPrice','sort','specFilters'}
assert 'Authorization' in document['paths']['/api/auth/login']['post']['responses']['200']['headers']
if args.final:
 assert 'bearerAuth' in document['paths']['/api/products/{id}/images']['post']['security'][0]
 assert 'requestBody' not in document['paths']['/api/me/wishlist/{productId}']['post']
 assert 'productId' in {r['name'] for r in document['paths']['/api/products/{productId}/reviews']['get']['parameters']}
raw,_=call('GET','/api/products?page=1&size=1&sort=price-asc')
product=json.loads(raw)['items'][0]['id']
call('GET','/api/products/'+product+'/reviews?page=0&size=1&hasComment=true')
call('GET','/api/me',expected=401)
call('POST','/v3/api-docs',expected=401)
env={}
for line in pathlib.Path('.env.local').read_text(encoding='utf-8-sig').splitlines():
 if '=' in line and not line.lstrip().startswith('#'):
  key,value=line.split('=',1);env[key.strip()]=value.strip().strip('"').strip("'")
raw,headers=call('POST','/api/auth/login',{'identifier':'demo_browse','password':env['DEMO_BOOTSTRAP_PASSWORD']})
tokens=json.loads(raw);authorization=headers['Authorization'];assert authorization.startswith('Bearer ')
try:
 call('GET','/api/me',token=authorization)
 call('GET','/api/me/orders?page=0&size=1&sort=placedAt%2Cdesc',token=authorization)
 call('GET','/api/me/wishlist?page=0&size=1',token=authorization)
finally:call('POST','/api/auth/logout',{'refreshToken':tokens['refreshToken']},expected=204)
report={'result':'PASS','scope':'Live Swagger HTML/assets/schema plus actual normal login and authenticated data query; no browser rendering claim',
 'final_metadata':args.final,'base_url':base,'documented_paths':len(document['paths']),'checks':checks,'credentials_tokens_or_response_bodies_saved':False,
 'server_urls':[s['url'] for s in document.get('servers',[])]}
path=pathlib.Path('.private/swagger-ui')/('live-final.json' if args.final else 'live-initial.json')
path.write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({'result':'PASS','checks':len(checks),'documented_paths':len(document['paths']),'final_metadata':args.final}))
