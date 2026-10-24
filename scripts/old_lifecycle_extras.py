from pathlib import Path
import json,collections
root=Path('.');rows=[]
for batch in ['benchmark-v2','graph-frame-v1']:
 p=root/'artifacts/scoped-formal-20261023'/batch
 for f in sorted((p/'formal-runs').glob('*.jsonl')):
  events=[json.loads(x) for x in f.read_text().splitlines()];queries=[(e['query'],tuple(e['ids'])) for e in events if e['kind']=='retrieval'];created=[e['native'] for e in events if e.get('action')=='native_policy_trace' and e['native'].get('kind')=='branch_created'];selections=[e['native'] for e in events if e.get('action')=='native_policy_trace' and e['native'].get('kind')=='branch_selected'];rows.append({'batch':batch,'run_id':f.stem,'retrieval_calls':len(queries),'distinct_query_texts':len({q for q,ids in queries}),'exact_repeated_query_and_results':len(queries)-len(set(queries)),'derived_branches_created':sum(bool(e.get('parent_memory_id')) for e in created),'root_branches_created':sum(not e.get('parent_memory_id') for e in created),'original_immediate_activation':bool(created),'activation_events':'NOT_AVAILABLE_ORIGINAL_HAS_NO_PENDING_QUEUE','selected_queries':[e['query'] for e in selections],'bridge_priority':0 if 'spindle' in f.stem else None,'bridge_priority_causal_effect':'INACTIVE_IN_FROZEN_SPINDLE_NOT_IDENTIFIABLE_FROM_REPLAY'})
(root/'artifacts/method-diagnosis-20261024/old-audit/QUERY_BRANCH_LIFECYCLE.json').write_text(json.dumps(rows));print('lifecycle',len(rows))
