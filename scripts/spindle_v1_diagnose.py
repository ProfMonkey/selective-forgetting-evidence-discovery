"""Offline forensic diagnostics; never imported by a search policy."""
from pathlib import Path
import sys,json,sqlite3,hashlib,collections,zipfile
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from current_matrix import reference,replay
from evidence_platform.protocol_r3.core import Fact
from evidence_platform.protocol_r3.scoped_formal import source_fingerprint
O=R/'artifacts/spindle-rank-aware-v1-20261025';B=R.parent/'rank-v1-recovery/controlled_data_and_truth_20261025/artifacts/closure-20261024/new-benchmark-v2'

def trace_stats(report,events,truth):
 opened=[];queries=[];dead=duplicate=selections=0;contexts=[]
 for e in events:
  if e['kind']=='retrieval':
   dead+=int(not(set(e['ids'])-set(opened)));duplicate+=sum(mid in opened for mid in e['ids']);queries.append(e)
  elif e['kind']=='exposure':opened.append(e['mid'])
  elif e['kind']=='method_action':
   n=e.get('native',{});selections+=int(n.get('kind')=='branch_selected')
   if n.get('kind')=='open_context':contexts.append(n)
 missing={k for route in truth['positive']['routes'] for k in route}
 visible={Fact(**json.loads(line)).key for e in events if e['kind']=='exposure' for line in e['content'].splitlines() if line.strip()};missing-=visible
 alias=[m for m,fs in truth['records'].items() if any(f['relation']=='alias' for f in fs)]
 missing_records={m:[f for f in fs if Fact(**f).key in missing] for m,fs in truth['records'].items() if any(Fact(**f).key in missing for f in fs)}
 return {'unique_open_count':len(set(opened)),'open_order':opened,'retrieval_count':len(queries),'dead_retrievals':dead,'already_opened_retrieval_hits':duplicate,'branch_selections':selections,'selected_without_open':max(0,selections-len(contexts)),'alias_ids':alias,'alias_open_ordinals':{mid:opened.index(mid)+1 for mid in alias if mid in opened},'alias_visible_rankings':[{'id':mid,'query':q['query'],'rank':q['ids'].index(mid)+1,'seq':q['seq']} for q in queries for mid in alias if mid in q['ids']],'missing_reference_fact_keys':sorted(missing),'missing_fact_sources':missing_records,'log_sha256_verified':hashlib.sha256(('\n'.join(json.dumps(e,sort_keys=True) for e in events)+'\n').encode()).hexdigest()==report['log_sha256']}

def main():
 tasks={t['task_id']:t for t in json.loads((B/'TASKS.json').read_text())};truth=json.loads((B/'TRUTH.json').read_text());out=[]
 db=sqlite3.connect('file:'+str((B/'heldout-0.sqlite').resolve())+'?mode=ro',uri=True)
 for case in sorted((R.parent/'rank-v1-recovery/cases').iterdir()):
  if not case.is_dir():continue
  for p in case.glob('attempts/*/report.json'):
   r=json.loads(p.read_text());name=r['identity']['method'];tid=r['identity']['task_id']
   if r['K']!=16 or name not in ['spindle','rank_best','spindle_hub_v1']:continue
   checked=replay(p,db,reference(tasks[tid],truth[tid]),p.parent/'registry.json');events=[json.loads(s) for s in p.with_suffix('.jsonl').read_text().splitlines()]
   out.append({'task_id':tid,'method':name,'K':16,'SR':r['metrics']['positive']['SR_route_open'],'ER':r['metrics']['positive']['ER_fact_open'],'report_original':str(p),'report_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'independent_replay':checked,**trace_stats(r,events,truth[tid])})
 assert len(out)==6
 (O/'HISTORICAL_CASE_AUDIT.json').write_text(json.dumps(out,indent=2));print('replayed historical cases',len(out))

if __name__=='__main__':main()
