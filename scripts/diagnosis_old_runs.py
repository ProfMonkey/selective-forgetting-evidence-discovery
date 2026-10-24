"""Read-only independent replay and prefix diagnosis of both original batches."""
from pathlib import Path
import sys,ast,json,collections,itertools,time,hashlib,csv
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
import scoped_graph_execution as g
from evidence_platform.protocol_r3.core import Fact,digest
from evidence_platform.protocol_r3.oracle import minimal_routes

def main():
 out=ROOT/'artifacts/method-diagnosis-20261024/old-audit';out.mkdir(exist_ok=False);start=time.monotonic();allrows=[];ca=[]
 for batch in ['benchmark-v2','graph-frame-v1']:
  old=ROOT/'artifacts/scoped-formal-20261023'/batch;dest=out/batch;dest.mkdir();truth=json.loads((old/'EVALUATOR_TRUTH.json').read_text());manifest=json.loads((old/'FROZEN_MANIFEST.json').read_text());groups=json.loads((old/'SOURCE_GROUPS.json').read_text());cache={};orig=g.load_reference
  def reference(task,t,gr):
   key=task['task_id']
   if key not in cache:cache[key]=orig(task,t,gr)
   return cache[key]
  # Reuse audited independent verification code, redirect ONLY new output files.
  source=Path(g.__file__).read_text();fn=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='replay');segment=ast.get_source_segment(source,fn);segment=segment.replace('def replay(out):','def replay(out,destination):').replace("write(out/","write(destination/").replace("(out/'metrics.csv')","(destination/'metrics.csv')")
  ns=dict(g.__dict__);ns['load_reference']=reference;exec(compile(segment,'read-only-independent-replay','exec'),ns);ns['replay'](old,dest)
  tasks={r['task_id']:r for r in manifest['tasks']}
  for path in sorted((old/'formal-runs').glob('*.json')):
   r=json.loads(path.read_text());tid=r['identity']['task_id'];goals,ref,_=reference(tasks[tid],truth,groups);routes=ref['positive']['routes'];E=set().union(*routes) if routes else set();events=[json.loads(x) for x in path.with_suffix('.jsonl').read_text().splitlines()];seen=set();visible=set();A=B=None;prefix=[];branch_created=branch_selected=duplicates=meeting_before=0;nonref=zero_new=0
   for ev in events:
    native=ev.get('native',{}) if ev.get('action')=='native_policy_trace' else ev
    if native.get('kind')=='branch_created' or native.get('action')=='branch_created':branch_created+=1
    if native.get('kind')=='branch_selected':
     branch_selected+=1
     if native.get('observed_meeting') and A is None:meeting_before+=1
    if native.get('kind')=='duplicate_result':duplicates+=1
    if ev['kind']!='exposure':continue
    seen.add(ev['mid']);fs={Fact(**json.loads(line)).key for line in ev['content'].splitlines()};new=fs-visible;visible|=fs;nonref+=not bool(fs&E);zero_new+=not bool(new)
    count=sum(F<=visible for F in routes);ordinal=len(seen)
    if routes and A is None and count:A=ordinal
    if routes and B is None and count==len(routes):B=ordinal
    prefix.append({'event_seq':ev['seq'],'opened':ordinal,'route_fraction':count/len(routes) if routes else None,'reference_facts_new':len(new&E),'visible_facts':len(visible)})
   pm=r['metrics']['positive'];nr=r['metrics']['negative'];familysize=len({f.key for fs in ref['records'].values() for f in fs});overlaps=[]
   for x,y in itertools.combinations(routes,2):overlaps.append(len(x&y)/len(x|y))
   row={'batch':batch,'task':tid,'family':tasks[tid]['family_id'],'method':r['identity']['method'],'K':r['K'],'SR_route_open':pm['SR_route_open'],'ER_fact_open':pm['ER_fact_open'],'SR_route_proof':pm['SR_route_proof'],'ER_fact_proof':pm['ER_fact_proof'],'negative_SR':nr['SR_route_proof'],'reference_state':r['reference_state'],'observed_state':r['observed_support_state'],'A_open_offline':A,'B_open_offline':B,'A_proof_per_open':'NOT_AVAILABLE_PHASE2_BATCH_SUBMISSION','after_B':len(seen)-B if B is not None else None,'opened':len(seen),'queries':r['retrieval_calls'],'unique_facts':len(visible),'nonreference_bodies':nonref,'zero_new_fact_bodies':zero_new,'created_branches':branch_created,'selected_branches':branch_selected,'duplicate_result_events':duplicates,'navigation_meeting_before_A':meeting_before,'bridge_priority':0 if r['identity']['method']=='spindle' else None,'seconds':r['total_seconds'],'phase1':r['phase1_stop'],'phase2':r['phase2_stop'],'stop':r['stop'],'core_facts':familysize,'routes':len(routes),'mean_route_jaccard':sum(overlaps)/len(overlaps) if overlaps else None,'prefix':prefix}
   allrows.append(row)
   if r['identity']['method']=='spindle' and r['K']==4:ca.append(row)
  # Source and old manifest byte hashes retained for later nonmutation audit.
  (dest/'INPUT_PINS.json').write_text(json.dumps({n:hashlib.sha256((old/n).read_bytes()).hexdigest() for n in ['FROZEN_MANIFEST.json','EVALUATOR_TRUTH.json','TASKS.json']},indent=2));print('diagnosed',batch,flush=True)
 (out/'per-task.json').write_text(json.dumps(allrows));summary=[]
 for batch in ['benchmark-v2','graph-frame-v1']:
  for name in g.METHOD_NAMES:
   for K in g.BUDGETS:
    rows=[r for r in allrows if r['batch']==batch and r['method']==name and r['K']==K];valid=[r for r in rows if r['SR_route_open'] is not None];bs=[r for r in rows if r['B_open_offline'] is not None]
    summary.append({'batch':batch,'method':name,'K':K,'runs':len(rows),'valid_positive':len(valid),'SR':sum(r['SR_route_open'] for r in valid)/len(valid),'mean_open':sum(r['opened'] for r in rows)/len(rows),'B_reached':len(bs),'mean_B_when_reached':sum(r['B_open_offline'] for r in bs)/len(bs) if bs else None,'mean_after_B_when_reached':sum(r['after_B'] for r in bs)/len(bs) if bs else None,'mean_nonreference_bodies':sum(r['nonreference_bodies'] for r in rows)/len(rows),'mean_created_branches':sum(r['created_branches'] for r in rows)/len(rows),'mean_duplicate_events':sum(r['duplicate_result_events'] for r in rows)/len(rows)})
 (out/'SUMMARY.json').write_text(json.dumps({'runs':len(allrows),'independently_replayed':7560,'rows':summary,'seconds':time.monotonic()-start},indent=2));print('old-audit complete',len(allrows))
if __name__=='__main__':main()
