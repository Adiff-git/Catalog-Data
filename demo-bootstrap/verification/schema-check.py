from pathlib import Path
import psycopg
from psycopg.types.json import Jsonb
import database
from bootstrap import atomic_json, canonical_bytes, require
from catalog import jsonl
from prepare import migration_contract
compat=migration_contract(Path('/migrations'))
with database.connect() as c:
 database.capability_probe(c,migrated=True)
 database.compare_history(database.migration_history(c),compat['migration_history'])
 database.validate_baseline(c,compat['baseline_records'])
 assert not database.business_population(c)
 normalized={}
 for variant in jsonl(Path('/candidate/catalog/variants.jsonl')):
  result=c.execute('SELECT catalog_option_map_v1(%s) AS options',(Jsonb(variant['option_combination']),)).fetchone()['options']
  key=(variant['product_id'],canonical_bytes(result))
  assert key not in normalized
  normalized[key]=True
 fingerprint=database.schema_fingerprint(c)
 assert len(fingerprint)==64
 with c.transaction():
  database.ensure_metadata_table(c)
  assert database.schema_fingerprint(c)==fingerprint
  c.execute('CREATE TEMP TABLE bootstrap_rows (kind text NOT NULL,body jsonb NOT NULL) ON COMMIT DROP')
  for script in ('catalog.sql','people.sql','vouchers.sql','orders.sql','inventory_vouchers.sql','engagement.sql'):
   c.execute((Path('/app/sql')/script).read_text())
  result=c.execute(Path('/app/sql/verify.sql').read_text()).fetchone()['verification']
  c.execute('SET CONSTRAINTS ALL IMMEDIATE')
  raise psycopg.Rollback()
 assert not database.business_population(c)
atomic_json(Path('/reports/schema-check.json'),{'result':'PASS','scope':'Actual V1-V30 history/ICU, every candidate option map, empty staging SQL and rollback only; no dataset acceptance','variants_checked':len(normalized),'sql_files':7,'business_rows_written':0})
print('PASS: actual Flyway checksums, candidate option maps, empty import SQL, deferred constraint flush and rollback')
