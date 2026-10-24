from pathlib import Path
import json,sqlite3
R=Path(__file__).resolve().parents[1];B=R/'artifacts/recovery-current-20261024/new-benchmark';O=R/'artifacts/restored-execution-20261024';m=json.loads((B/'MANIFEST.json').read_text());tasks=[x for x in json.loads((B/'TASKS.json').read_text()) if x['variant']==0 and x['complete'] and x['positive_routes']>1 and x['split']!='heldout'];dbs={};rows=[]
for t in tasks:
 c=m['corpora'][t['corpus']]
 if t['corpus'] not in dbs:dbs[t['corpus']]=sqlite3.connect('file:'+str((R/c['path']).resolve())+'?mode=ro',uri=True)
 n=dbs[t['corpus']].execute('select count(*) from bodies where text like ?',('%"context":"'+t['goal']['context']+'"%',)).fetchone()[0];rows.append({'task_id':t['task_id'],'family_id':t['family_id'],'split':t['split'],'actual_context_records':n})
(O/'CONTEXT_BOUND_AUDIT.json').write_text(json.dumps({'scope':'READ_ONLY_POST_HOC_METADATA_NOT_NEW_SEARCH_OR_CONFIRMATION','tasks':len(rows),'record_counts':sorted({x['actual_context_records'] for x in rows}),'retained_tasks_not_read':True,'rows':rows},indent=2));print(len(rows),sorted({x['actual_context_records'] for x in rows}))
