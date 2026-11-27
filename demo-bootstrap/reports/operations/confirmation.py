import tempfile,subprocess,os,json,shutil
from pathlib import Path
import sys
sys.path.insert(0,'/app')
from bootstrap import atomic_json
with tempfile.TemporaryDirectory() as directory:
 root=Path(directory);(root/'scripts').mkdir();(root/'bin').mkdir();(root/'.env.local').write_text('# no secrets\n')
 shutil.copyfile('/startup-script',root/'scripts/start-dev.sh')
 docker=root/'bin/docker'
 docker.write_text('''#!/bin/bash
printf '%s\\n' "$*" >> "$TRACE"
case "$*" in
 "context inspect"*) echo unix:///var/run/docker.sock ;;
 "info --format"*) echo private-verification-daemon ;;
 *"validate-compose --format timeouts"*) cat >/dev/null; printf '600\\t600\\t600\\n' ;;
 "create "*) exit 99 ;;
esac
''');docker.chmod(0o755)
 git=root/'bin/git';git.write_text('#!/bin/bash\necho c5dcfaabdf61b244783d46a1403107e19cd2b02c\n');git.chmod(0o755)
 checks=[]
 for name,args,stdin in [('invalid-argument',['--yes'],'RESET backend_demo\n'),('missing-confirmation',['--fresh'],''),('wrong-confirmation',['--fresh'],'yes\n'),('environment-not-confirmation',['--fresh'],'')]:
  trace=root/'trace';trace.write_text('')
  env={k:v for k,v in os.environ.items() if not k.startswith(('PG','AWS_')) and k not in {'DB_URL','DATABASE_URL'}}
  env.update(PATH=str(root/'bin')+':'+env['PATH'],TRACE=str(trace),BOOTSTRAP_FRESH_CONFIRMED='1')
  run=subprocess.run(['bash',str(root/'scripts/start-dev.sh'),*args],input=stdin,text=True,capture_output=True,env=env,timeout=30)
  assert run.returncode==2,(name,run.returncode)
  assert not any(line.startswith('create ') for line in trace.read_text().splitlines())
  checks.append({'case':name,'exit_code':run.returncode,'lock_or_mutation_reached':False,'result':'PASS'})
atomic_json(Path('/reports/acceptance/confirmation.json'),{'result':'PASS','scope':'Unmodified public Bash script in Linux helper; Docker/Git CLI stubs; no actual lifecycle claim','checks':checks,'native_host_lifecycle':'DEFERRED_BY_USER'})
print('PASS: exact confirmation rejection and no environment bypass; no daemon effects')
