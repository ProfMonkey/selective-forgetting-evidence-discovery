"""Exact matrix reconciliation. No best-run selection or missing-case deletion."""
from pathlib import Path
import sys,json,zipfile,collections,hashlib,statistics,time
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from evidence_platform.protocol_r3.runbook import digest,validate_checkpoint
A=R/'artifacts/continuation-20261025';C=R/'configs/closure-20261024';B=R/'artifacts/closure-20261024/new-benchmark-v2'
def load_rows():
 plan=json.loads((C/'RUN_MATRIX.json').read_text());expected={x['cell_id']:x for x in plan['cells']};observed={};bad=[];archives=sorted((A/'archives').glob('*.zip'))+sorted(A.glob('native-[01]/native-task-*.zip'))
 for p in archives:
  with zipfile.ZipFile(p) as z:
   local=json.loads(z.read('plan.json'));cp=validate_checkpoint(p,digest(local))
   for cell in local['cells']:
    cid=cell['cell_id'];assert cid in expected and cell==expected[cid],('UNFROZEN_CELL',cid)
    if cid in observed:raise ValueError('DUPLICATE_CELL_NO_OUTCOME_SELECTION:'+cid)
    attempts=[r for r in cp['accounting']['attempts'] if r['cell_id']==cid];done=[r for r in attempts if r['state'] in ('VERIFIED','NOT_APPLICABLE')];assert len(done)==1,(cid,attempts)
    result={**cell,'archive':str(p.relative_to(R)),'run_id':done[0]['run_id'],'status':done[0]['state']}
    if result['status']=='NOT_APPLICABLE':result.update(SR=None,proof_SR=None,ER=None)
    else:
     r=json.loads(z.read('attempts/'+result['run_id']+'/report.json'));assert r['formal_admission'] and r['identity']['protocol_hash']==cell['protocol_hash'];result.update(SR=r['reliability']['positive']['adjusted']['search'],proof_SR=r['reliability']['positive']['adjusted']['proof'],ER=r['metrics']['positive'].get('ER_fact_open'),source_coverage=r['source_metrics']['positive'].get('SC_id_open'),opened=r['opened'],queries=r['retrieval_calls'],acquisition_seconds=r['acquisition_seconds'],pipeline_seconds=r['total_seconds'],phase1_stop=r['phase1_stop'],phase2_stop=r['phase2_stop'],gold_state=r['reference_state'],positive_claim=r['positive_claim_observed'],positive_raw=r['metrics']['positive'],negative_raw=r['metrics']['negative'],negative_adjusted=r['reliability'].get('negative'),proofs=len(r['submitted_proofs']))
    observed[cid]=result
 return plan,list(observed.values()),sorted(set(expected)-set(observed))
def main():
 O=A/'analysis';O.mkdir(exist_ok=True);plan,rows,missing=load_rows();(O/'PER_CELL.json').write_text(json.dumps(rows));(O/'MATRIX_ACCOUNTING.json').write_text(json.dumps({'expected':len(plan['cells']),'recorded':len(rows),'missing':missing,'states':dict(collections.Counter(r['status'] for r in rows)),'complete':not missing,'no_duplicate_or_unfrozen_cell':True},indent=2));tasks={t['task_id']:t for t in json.loads((B/'TASKS.json').read_text())};summary=[]
 for method in sorted({x['method'] for x in plan['cells']}):
  for K in [4,8,16,32,64]:
   chosen=[r for r in rows if r['method']==method and r['K']==K];positive=[r for r in chosen if r['status']=='VERIFIED' and r['SR'] is not None];main=[r for r in positive if tasks[r['task_id']]['variant']==0 and tasks[r['task_id']]['positive_routes']>1];neg=[r for r in chosen if r['status']=='VERIFIED' and r['gold_state'] in ['REFUTE_ONLY','NEITHER']];expected_count=sum(c['method']==method and c['K']==K for c in plan['cells']);full=len(chosen)==expected_count
   summary.append({'method':method,'K':K,'expected_cells':expected_count,'recorded_cells':len(chosen),'complete_K_cohort':full,'positive_n':len(positive),'SR_positive_macro':statistics.mean(r['SR'] for r in positive) if full and positive else None,'proof_SR_positive_macro':statistics.mean(r['proof_SR'] for r in positive) if full and positive else None,'primary_noncopy_multiroute_n':len(main),'primary_SR':statistics.mean(r['SR'] for r in main) if full and main else None,'negative_n':len(neg),'FPR_explicit_positive_claim':sum(r['positive_claim'] is True for r in neg)/len(neg) if full and neg else None,'mean_opened_all_applicable':statistics.mean(r['opened'] for r in chosen if r['status']=='VERIFIED') if full and any(r['status']=='VERIFIED' for r in chosen) else None,'method_failure_n':sum(r.get('phase1_stop','COMPLETED')!='COMPLETED' or r.get('phase2_stop','COMPLETED')!='COMPLETED' for r in chosen)})
 (O/'AGGREGATE.json').write_text(json.dumps(summary,indent=2));print('ACCOUNTED',len(rows),'MISSING',len(missing),'COMPLETE',not missing,flush=True)
if __name__=='__main__':main()
