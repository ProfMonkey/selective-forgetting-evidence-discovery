from pathlib import Path
import json,sys,sqlite3
from dataclasses import asdict
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
import difficulty_development as d
from current_matrix import rununit
from evidence_platform.protocol_r3.core import Fact,Rules
A=R/'artifacts/recovery-current-20261024';O=A/'reproducibility-controls';O.mkdir(exist_ok=False);B=R/'artifacts/method-diagnosis-20261024/difficulty-v2';m=json.loads((B/'FROZEN_DEVELOPMENT_MANIFEST.json').read_text());w=next(w for w in m['cases'] if w['metadata']['mechanism']=='chain_budget' and w['metadata']['level']==0);g=Fact(**w['goal']);records={mid:[Fact(**f) for f in fs] for mid,fs in w['records'].items()};rules=Rules(frozenset({'link'}),version='diagnostic-explicit-point-link-1');ref=d.truth_reference(g,records,rules);t={'task_id':'repro-control-new-id-chain0','family_id':'original-chain-family','split':'development','variant':0,'stratum':'chain','goal':asdict(g),'query':g.subject+' reaches '+g.object,'endpoints':[g.subject,g.object],'complete':True};db=sqlite3.connect('file:'+str((B/'corpus.sqlite').resolve())+'?mode=ro',uri=True);original=json.loads((A/'paired-replacement/RESULTS.json').read_text());out=[]
for name in ['direct','recursive','spindle','paid_fca','paid_yen']:
 row=rununit(O,t,ref,db,rules,name,16,m['data_hash']);prior=next(r for r in original if r['method']==name and r['K']==16);r=json.loads((R/row['report_path']).read_text());p=json.loads((R/prior['report_path']).read_text());fields=['opened','candidate_ids','metrics','submitted_proofs'];match={k:r[k]==p[k] for k in fields};out.append({'method':name,'same_frozen_corpus_goal_query_endpoints':True,'new_opaque_run_and_task_label_only':True,'not_independent_research_task':True,'matches':match,'all_match':all(match.values()),'new_report':row['report_path'],'prior_report':prior['report_path']});assert out[-1]['all_match']
(O/'RESULT.json').write_text(json.dumps({'controls':len(out),'passed':sum(r['all_match'] for r in out),'source_change_between_attempts':'delivery relocation verification only; algorithms unchanged','rows':out},indent=2));print('five fixed-seed reproducibility controls agree')
