import sys,json
from pathlib import Path
from decimal import Decimal
sys.path.insert(0,'/app')
import database,runtime
from bootstrap import read_json,load_artifact,atomic_json
manifest=load_artifact(Path('/artifact'));recipe=read_json(Path('/artifact/scenarios/recipe.json'))
with database.connect() as c:
 database.capability_probe(c,migrated=True);runtime.check_history(c,manifest);marker=database.metadata(c)
 database.validate_completion_proof(marker['verification_summary'],manifest)
 rows=c.execute('''WITH r AS (SELECT product_id,COUNT(*) n,SUM(rating) total,AVG(rating::numeric) raw_average,
 ROUND(AVG(rating::numeric),2) calculated_average FROM product_reviews GROUP BY product_id),
 s AS (SELECT i.product_id,COUNT(*) n,SUM(i.quantity) units FROM order_items i JOIN orders o ON o.id=i.order_id
 WHERE o.status='COMPLETED' GROUP BY i.product_id)
 SELECT p.id,COALESCE(r.n,0) review_count,COALESCE(r.total,0) rating_sum,r.raw_average,r.calculated_average,
 COALESCE(s.n,0) completed_items,COALESCE(s.units,0) completed_units FROM products p
 LEFT JOIN r ON r.product_id=p.id LEFT JOIN s ON s.product_id=p.id ORDER BY p.id''').fetchall()
 stats=[];tiers={}
 for row in rows:
  pid=str(row['id']);expected=recipe['products'][pid];tier=expected['tier']
  assert row['review_count']==expected['review_count'] and row['rating_sum']==sum(expected['ratings']) and row['completed_items']==expected['completed_items']
  values=tiers.setdefault(tier,{'products':0,'completed_items':0,'completed_units':0})
  values['products']+=1;values['completed_items']+=row['completed_items'];values['completed_units']+=row['completed_units']
  stats.append({'product_id':pid,'tier':tier,**{k:(str(v) if isinstance(v,Decimal) else v) for k,v in row.items() if k!='id'}})
 total=sum(v['completed_items'] for v in tiers.values())
 assert {tier:v['products'] for tier,v in tiers.items()}=={'best-selling':75,'popular':225,'regular':600,'low-demand':450,'never-purchased':150}
 expected_targets={'best-selling':40,'popular':30,'regular':25,'low-demand':5,'never-purchased':0}
 for tier,v in tiers.items():
  share=Decimal(v['completed_items'])*100/Decimal(total);v['completed_item_percent']=str(share)
  assert abs(share-expected_targets[tier])<=2
 assert tiers['never-purchased']['completed_items']==0
 result={'result':'PASS','scope':'Actual fresh persisted whole dataset, before API activity','artifact_digest':manifest['artifact_digest'],'anchor':marker['anchor_at'].isoformat(),'counts':database.business_population(c),'verification':marker['verification_summary']['verification'],'timings_seconds':marker['verification_summary']['timings_seconds'],'product_tiers':tiers,'per_product_statistics':stats,'review_distribution_tolerance':0,'rating_distribution_tolerance':0,'source_integrity':'See final scope checkpoint; no source files modified'}
atomic_json(Path('/reports/us3/dataset-coverage.json'),result)
print(json.dumps({k:v for k,v in result.items() if k not in {'per_product_statistics','counts','verification'}}))
