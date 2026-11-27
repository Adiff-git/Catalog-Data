import json,pathlib
root=pathlib.Path('.').resolve()
volumes=[]
for source,target,readonly in [('.private/demo-bootstrap/artifacts/demo-v1','/artifact',True),('data/Catalog-Data','/source',True),('demo/src/main/resources/db/migration','/migrations',True),('scripts/start-dev.sh','/startup-script',True),('.private/demo-bootstrap/reports','/reports',False)]:
 volumes.append({'type':'bind','source':(root/source).as_posix(),'target':target,'read_only':readonly,'bind':{'create_host_path':False}})
volumes.append({'type':'volume','source':'checkpoints','target':'/catalog-checkpoints','volume':{'nocopy':True}})
config={'services':{'bootstrap':{'image':'backend-swe-demo-bootstrap:local','user':'10001:10001','env_file':[(root/'.private/demo-bootstrap/verification/demo.env').as_posix()],'environment':{'BOOTSTRAP_DAEMON_ID':'${BOOTSTRAP_DAEMON_ID:?}'},'networks':['default','storage'],'volumes':volumes,'entrypoint':['python','/app/runtime.py'],'labels':{'demo-bootstrap.role':'private-verification-helper'}}},'networks':{'default':{'external':True,'name':'backend-swe-demo_default'},'storage':{'external':True,'name':'backend-swe-demo_storage-private'}},'volumes':{'checkpoints':{'external':True,'name':'backend-swe-demo_product-checkpoints'}}}
(root/'.private/demo-bootstrap/verification/helper.compose.json').write_text(json.dumps(config,indent=2),encoding='utf-8')
