import json,pathlib,os
reports=pathlib.Path('.private/demo-bootstrap/reports')
read=lambda name:json.loads((reports/name).read_text(encoding='utf-8-sig'))
before=read('acceptance/before-final-normal.json');after=read('acceptance/after-final-normal.json');latest=read('latest.json')
assert before==after,'Final normal changed public-table hashes, sequences or anchor'
assert latest['backend_ready'] and latest['initialization']['action']=='skipped' and latest['counts']['imported_this_run']==0
result={'result':'PASS','artifact_digest':after['artifact_digest'],'anchor':after['anchor'],'all_public_table_digests_unchanged':True,'sequences_unchanged':True,'imported_this_run':0,'backend_ready':True,'scope':'Actual recovered final tooling release; original backend configuration restored after deliberate exit42'}
path=reports/'acceptance/final-normal-preservation.json';temporary=path.with_suffix('.tmp')
with temporary.open('w',encoding='utf-8') as stream:json.dump(result,stream,indent=2);stream.flush();os.fsync(stream.fileno())
os.replace(temporary,path);print(json.dumps(result))
