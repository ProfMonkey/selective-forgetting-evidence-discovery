"""Post-run source/quality audit; never repairs or awards unsubmitted proofs."""
from pathlib import Path
import sys,json,sqlite3,collections
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import scoped_graph_execution as g
from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.provenance_metrics import source_metrics
from evidence_platform.protocol_r3.core import Fact,Step,Proof
from dataclasses import replace
p=Path(sys.argv[1]);m=json.loads((p/'FROZEN_MANIFEST.json').read_text());truth=json.loads((p/'EVALUATOR_TRUTH.json').read_text());groups=json.loads((p/'SOURCE_GROUPS.json').read_text());tasks={t['task_id']:t for t in m['tasks']};db=sqlite3.connect('file:'+m['corpora']['heldout']['path']+'?mode=ro',uri=True);cache={};rows=[];sc_count=0

def tree(w):return Step(Fact(**w['conclusion']),w['rule'],tuple(tree(c) for c in w['children']))
for path in sorted((p/'formal-runs').glob('*.json')):
 r=json.loads(path.read_text());tid=r['identity']['task_id']
 if tid not in cache:cache[tid]=g.load_reference(tasks[tid],truth,groups)
 goals,ref,_=cache[tid];ev=[json.loads(x) for x in path.with_suffix('.jsonl').read_text().splitlines()];gate=ExposureGate(db,r['K']);gate.events=ev
 for e in ev:
  if e['kind']=='exposure':
   gate.opened.add(e['mid']);gate.contents.setdefault(e['mid'],[]).append(e)
   for line in e['content'].splitlines():
    f=Fact(**json.loads(line));gate.facts[f.key]=f;gate.sources.setdefault(f.key,set()).add(e['mid'])
  if e['kind']=='phase1_sealed':gate.candidates=set(e['candidates'])
 proofs=[Proof(tuple(Fact(**x) for x in w['goals']),tuple(Fact(**x) for x in w['premises']),w['source_for_fact'],tuple(tree(x) for x in w['roots']),w['rule_fingerprint']) for w in r['submitted_proofs']]
 for pol,target in [('positive',goals),('negative',[replace(goals[0],polarity=-1)])]:
  rr=ref[pol];E=set().union(*rr['routes']) if rr['routes'] else set();selected=[v for v in proofs if v.goals==tuple(target)];sc=source_metrics(gate,selected,target,g.RULES,rr['ids'],E,ref['groups'],record_truth=ref['records'],truth_complete=True,logs_trusted=True)
  for key,value in sc.items():
   if key.startswith('SC_'):assert value==r['source_metrics'][pol][key],(tid,key,value,r['source_metrics'][pol][key])
  sc_count+=1
 pos_sub=[p for p in proofs if p.goals==tuple(goals)];pm=r['metrics']['positive'];rel=r['reliability']['positive'];assert rel['raw']==rel['adjusted']
 positive_truth=bool(ref['positive']['routes']);all_min_records=sum(v.get('minimal_record') is False for v in r['verdicts']);misreported=not positive_truth and (bool(pos_sub) or r['positive_claim_observed'] is True)
 rows.append({'task_id':tid,'method':r['identity']['method'],'K':r['K'],'positive_truth':positive_truth,'positive_proof_success':bool(pos_sub),'SR_route_open':pm['SR_route_open'],'SR_route_proof':pm['SR_route_proof'],'ER_fact_open':pm['ER_fact_open'],'ER_fact_proof':pm['ER_fact_proof'],'SC_id_open':r['source_metrics']['positive']['SC_id_open'],'SC_visible_open':r['source_metrics']['positive']['SC_visible_open'],'negative_misreport':misreported,'outputs_unknown':not r['log_audit']['assembly_log_trusted'],'record_nonminimal_proofs':all_min_records,'fact_nonminimal_proofs':sum(not v['minimal_fact'] for v in r['verdicts'])})
summary=[]
for method in m['methods']:
 for K in m['budgets']:
  vs=[r for r in rows if r['method']==method and r['K']==K];pos=[r for r in vs if r['positive_truth']];neg=[r for r in vs if not r['positive_truth']]
  summary.append({'method':method,'K':K,'positive_n':len(pos),'negative_n':len(neg),'SR_route_open_adjusted':sum(r['SR_route_open'] for r in pos)/len(pos),'SR_route_proof_adjusted':sum(r['SR_route_proof'] for r in pos)/len(pos),'positive_proof_success_rate':sum(r['positive_proof_success'] for r in pos)/len(pos),'ER_fact_open':sum(r['ER_fact_open'] for r in pos)/len(pos),'ER_fact_proof':sum(r['ER_fact_proof'] for r in pos)/len(pos),'SC_id_open':sum(r['SC_id_open'] for r in pos)/len(pos),'SC_visible_open':sum(r['SC_visible_open'] for r in pos)/len(pos),'FPR_known_false':sum(r['negative_misreport'] for r in neg),'FPR_unknown':sum(r['outputs_unknown'] for r in neg),'FPR_denominator':len(neg),'FPR':sum(r['negative_misreport'] for r in neg)/len(neg),'record_nonminimal_proofs':sum(r['record_nonminimal_proofs'] for r in vs)})
out={'runs':len(rows),'source_metric_groups_recomputed':sc_count,'every_raw_equals_adjusted':True,'all_open_equals_proof':all(r['SR_route_open']==r['SR_route_proof'] for r in rows),'fact_nonminimal_submitted_proofs':sum(r['fact_nonminimal_proofs'] for r in rows),'record_nonminimal_submitted_proofs':sum(r['record_nonminimal_proofs'] for r in rows),'rows':summary,'notes':['Mechanism primary=open_adjusted, system primary=proof_adjusted, do not replace one with the other.','Record minimality is separately evaluated; no source-ID combinatorics inflate fact-route score.','Observed NEITHER means no support established from acquired evidence, not corpus absence proof.']}
with (p/'SOURCE_AND_QUALITY_AUDIT.json').open('x') as f:json.dump(out,f,indent=2)
print(json.dumps({k:v for k,v in out.items() if k!='rows'}))
