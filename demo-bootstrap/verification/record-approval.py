import json,pathlib
root=pathlib.Path('.private/demo-bootstrap/preparation/demo-v6-candidate')
summary=json.loads((root/'candidate.json').read_text(encoding='utf-8'))
assert summary['payload_digest']=='a884af94a3b96e9a39e747dd50bb69ac8d820208dfee901df9e5001612854e08'
path=root/'review/decisions.jsonl'
assert not path.exists()
reference='User approval in this conversation on 2026-11-27: I approve, continue implement; applies to the presented demo-v6 candidate review package.'
with path.open('x',encoding='utf-8',newline='\n') as stream:
 for pid in summary['required_review_product_ids']:
  row={'product_id':pid,'payload_digest':summary['payload_digest'],'decision':'APPROVE','reviewer_kind':'HUMAN','reviewer':'Project owner (conversation user)','reference':reference,'approval_basis':'EXPLICIT_USER_APPROVAL_OF_PRESENTED_CANDIDATE'}
  stream.write(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n')
print('Recorded',len(summary['required_review_product_ids']),'decisions against the exact user-approved candidate.')
