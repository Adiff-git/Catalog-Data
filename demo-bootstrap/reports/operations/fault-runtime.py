"""Private operational fault instrumentation; never part of released importer."""
import os,sys
from pathlib import Path
sys.path.insert(0,'/app')
import runtime,database,scenarios
from bootstrap import BootstrapError,atomic_json
fault=os.environ.get('VERIFY_FAULT','')
def interrupt(name):
 def decorate(original):
  def run(*args,**kwargs):
   result=original(*args,**kwargs)
   atomic_json(Path('/reports/acceptance')/(name+'.json'),{'result':'INJECTED','boundary':name})
   raise BootstrapError('VERIFICATION_INTERRUPTION','Controlled private operational interruption',5)
  return run
 return decorate
if fault=='reset-intent':runtime.begin_reset=interrupt(fault)(runtime.begin_reset)
elif fault=='reset-db':database.reset_database=interrupt(fault)(database.reset_database)
elif fault=='reset-cleanup':runtime.cleanup_reset_assets=interrupt(fault)(runtime.cleanup_reset_assets)
elif fault=='constraint':
 original=scenarios.resolved_graph
 def invalid(*args,**kwargs):
  changed=False
  for kind,row in original(*args,**kwargs):
   if kind=='product_variants' and not changed:
    row={**row,'base_price':-1};changed=True
   yield kind,row
 scenarios.resolved_graph=invalid
 import psycopg
 execute=psycopg.Connection.execute
 def observed(self,*args,**kwargs):
  try:return execute(self,*args,**kwargs)
  except psycopg.Error as error:
   atomic_json(Path('/reports/acceptance/constraint-error.json'),{'sqlstate':error.sqlstate,'constraint':error.diag.constraint_name})
   raise
 psycopg.Connection.execute=observed
elif fault=='commit-and-report':
 original=database.atomic_import
 def recovered_then_report_failure(*args,**kwargs):
  os.environ['BOOTSTRAP_FAULT']='AFTER_COMMIT'
  result=original(*args,**kwargs)
  assert result.get('commit_acknowledgement')=='RECOVERED' and result['initialized']
  atomic_json(Path('/reports/acceptance/commit-acknowledgement.json'),{'result':'PASS','initialized':True,'commit_acknowledgement':'RECOVERED','counts':result['summary']['counts'],'backend_ready':False})
  os.environ['BOOTSTRAP_FAULT']='REPORT_WRITE'
  return result
 database.atomic_import=recovered_then_report_failure
elif fault:raise RuntimeError('Unknown private fault')
try:runtime.main()
except BootstrapError as error:
 print(error.code+': '+str(error),file=sys.stderr);sys.exit(error.exit_code if hasattr(error,'exit_code') else 5)
