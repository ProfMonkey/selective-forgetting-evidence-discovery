"""AI evidence provenance connected to S exposure -> submission -> independent replay.
Uses actual recorded Work labels on tiny authored probes; grammar verifier is separate.
No general-NL gold, paid call, formal dataset or comparison ranking.
"""
import sys,json,sqlite3,hashlib,time,resource
from datetime import datetime,timezone
from pathlib import Path
from dataclasses import asdict
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import Fact,Rules,Proof,Step,digest
from evidence_platform.protocol_r3.ai_review import AIReviewRegistry,VERSION
from evidence_platform.protocol_r3.access import ExposureGate,encode
from evidence_platform.protocol_r3.summary_receipts import SummaryRegistry
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.oracle import minimal_routes
from evidence_platform.protocol_r3.receipts import verify_submission
from evidence_platform.protocol_r3.witness import audit_external

def main():
 started=time.monotonic();out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);controls=R/'artifacts/ai-review-20261023/quality-controls-v1';inputs={x['id']:x for x in json.loads((controls/'review_inputs.json').read_text())};reviews=json.loads((controls/'work_AI_REVIEW.json').read_text());judges={x['id']:x for x in reviews['entries']};ledgers={x['id']:x for x in json.loads((controls/'private_control_ledger.json').read_text())}
 prompt=(R/'configs/final-execution-20261023/ai-review/AI_REVIEW_PROMPT.md').read_text();policy={'version':VERSION,'human_requirement':'REMOVED','allowed_prompt_hashes':[digest(prompt)],'allowed_model_hashes':[],'validated_modes':['structured_fact','controlled_sentence_v1']};rows=[];counts=dict(runs=0,proofs=0,signatures=0,ledgers=0,formal=False,new_model_API_calls=0)
 for variant,cid,K in [('supported','C00',1),('explicit-negative-claim','C06',1),('polarity-rejected','C05',1),('missing-source','C07',1),('budget-zero','C00',0),('repeated-summary','C00',1),('AI-interpretation-before-search','C00',1)]:
  item=inputs[cid];review=judges[cid];text=item['source'];f=Fact(**item['target']);summary=encode([f]);rules=Rules();goals=[f];records={'m':[Fact(**x) for x in ledgers[cid]['facts']]};manifest={'version':'public-interpretations-1','parser_version':'controlled-english-literal-1','adjudication_reason':'typed single literal only, not general-NL interpretation enumeration','alternatives':[{'id':'literal','goals':[asdict(f)]}]}
  inp={'source_id':'m','source_version':item['source_id'],'source_hash':digest(text),'spans':[{'start':0,'end':len(text),'quote':text,'hash':digest(text)}],'target':manifest if variant=='AI-interpretation-before-search' else {'fact':asdict(f)},'normalized_facts':[asdict(f)],'context':f.context,'tense':'atemporal','quantifier':'not-inferred','polarity':f.polarity,'alternatives':manifest['alternatives'] if variant=='AI-interpretation-before-search' else [],'summary_content_hash':digest(summary),'language_mode':'controlled_sentence_v1'}
  model={'interface':reviews['interface'],'model_id':reviews['model_id'],'deployment_revision':None,'settings':{'temperature':None,'seed':None}}
  cert={'version':VERSION,'policy_hash':digest(policy),'input':inp,'input_hash':digest(inp),'review_provenance_type':'AI_SINGLE_REVIEW','model':model,'prompt_hash':digest(prompt),'output':{'decision':review['decision'],'reason':review['reason'],'fact_decisions':[{'fact_key':f.key,'status':review['decision'],'reason':review['reason']}]},'scope':'development','license_status':'CLEARED_FOR_SCOPE','created_at':datetime.now(timezone.utc).isoformat(),'review_history':[{'worksheet_input_hash':item['input_hash'],'recorded_review_hash':digest(review),'API_call':False,'model_inference_timestamp':None,'time_note':'created_at is certificate construction time, not measured model inference time'}]}
  ai=AIReviewRegistry(policy,policy_hash=digest(policy),certificates={'c':cert},trusted_hashes={'c':digest(cert)},source_reader=lambda sid,ver: text if (sid,ver)==('m',item['source_id']) else None)
  sk=digest(['s',f.key,'m']);sc={'version':'summary-quote-1','data_hash':digest(text),'summary_id':'s','fact_key':f.key,'source_id':'m','source_hash':digest(text),'start':0,'end':len(text),'span_hash':digest(text),'semantic_kind':'ai_reviewed_entailment_v1','ai_review_key':'c'};sr=SummaryRegistry({sk:sc},trusted_hashes={sk:digest(sc)},source_reader=lambda mid:text,data_hash=digest(text),ai_review_registry=ai)
  db=sqlite3.connect(':memory:');db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)');db.execute('CREATE TABLE bodies(mid TEXT,text TEXT)');db.execute('INSERT INTO docs VALUES(?,?)',('m',text));db.execute('INSERT INTO bodies VALUES(?,?)',('m',text));db.execute('CREATE TABLE offline_summaries(summary_id TEXT,content TEXT,origins TEXT)');db.execute('INSERT INTO offline_summaries VALUES(?,?,?)',('s',summary,json.dumps({f.key:['m']})))
  class Method:
   def run(self,public,port,K,seed):
    assert not hasattr(port,'reference') and not hasattr(port,'ai_review_registry') and not hasattr(public,'review_output')
    port.search(f.subject)
    try:
     port.open_summary('s')
     if variant=='repeated-summary':port.open_summary('s')
     stop='SUMMARY_USED'
    except (ValueError,RuntimeError) as e:port.trace(action='reviewed_summary_not_delivered',reason=str(e));stop='SUMMARY_NOT_DELIVERED'
    return {'candidates':list(port.opened),'stop':stop}
  ref={'split':'development','records':records,'groups':{'m':'controlled-source'},'positive':{'routes':minimal_routes(records['m'],goals,rules),'ids':{'m'},'complete':True},'negative':{'routes':frozenset(),'ids':set(),'complete':True}}
  conf={'policy_hash':digest(policy),'review_cert_hash':digest(cert),'K':K,'tier':'S','scope':'DEVELOPMENT_ONLY','registry_fingerprint':ai.fingerprint};identity={'task_id':variant,'run_id':variant,'method':'review-interface-client-NOT-formal-baseline','config_hash':digest(conf),'data_hash':digest(text),'protocol_hash':digest(policy)}
  args={'public_interpretations':manifest,'interpretation_review':{'registry':ai,'certificate_key':'c','manifest_hash':digest(manifest)}} if variant=='AI-interpretation-before-search' else {}
  report=execute(db,PublicInput(variant,f.subject+' member_of '+f.object,(f.subject,f.object)),goals,rules,Method(),K,0,identity,ref,str(out/(variant+'.jsonl')),summary_registry=sr,information_tier='S',registry_path=out/'trusted-runner-registry'/(variant+'.json'),**args)
  report['actual_configuration']=conf;(out/(variant+'.json')).write_text(json.dumps(report,indent=2));(out/(variant+'-certificate.json')).write_text(json.dumps({'policy':policy,'certificate':cert,'summary_certificate':sc,'source':text,'source_version':item['source_id'],'worksheet_review':review},indent=2))
  events=[json.loads(x) for x in (out/(variant+'.jsonl')).read_text().splitlines()];trusted=json.loads((out/'trusted-runner-registry'/(variant+'.json')).read_text());audit=audit_external(events,**report['checkpoints'],trusted_public_key=trusted['public_key'],expected_identity=identity);assert audit['assembly_log_trusted'];counts['signatures']+=1
  g=ExposureGate(db,K);g.events=events
  for e in events:
   if e['kind']=='offline_summary_exposure':
    for mid in e['source_ids']:g.opened.add(mid);g.contents.setdefault(mid,[]).append(e)
    for line in e['content'].splitlines():
     fact=Fact(**json.loads(line));g.facts[fact.key]=fact;g.sources.setdefault(fact.key,set()).update(e['origins'][fact.key])
   if e['kind']=='phase1_sealed':g.candidates=set(e['candidates'])
  assert g.candidates<=g.opened and len(g.opened)<=K and g.verify_log();counts['ledgers']+=1
  def tree(w):return Step(Fact(**w['conclusion']),w['rule'],tuple(tree(c) for c in w['children']))
  for wire,rc in zip(report['submitted_proofs'],report['receipts']):
   p=Proof(tuple(Fact(**x) for x in wire['goals']),tuple(Fact(**x) for x in wire['premises']),wire['source_for_fact'],tuple(tree(x) for x in wire['roots']),wire['rule_fingerprint']);assert any(p.wire() in e.get('proofs',[]) for e in events if e['kind']=='proof_submission');v=verify_submission(p,rc,g,goals,rules,records,summary_registry=sr);assert v.supported and v.minimal_fact;assert not rc['premises'][f.key]['real_annotation_evidence'];assert not rc['premises'][f.key]['formal_eligible'];counts['proofs']+=1
  expected=variant in ['supported','explicit-negative-claim','repeated-summary','AI-interpretation-before-search'];assert bool(report['submitted_proofs'])==expected,(variant,report)
  assert len(g.opened)==(1 if expected else 0)
  rows.append({'variant':variant,'goal_polarity':f.polarity,'opened':report['opened'],'proofs':len(report['submitted_proofs']),'phase1':report['phase1_stop'],'phase2':report['phase2_stop'],'SR':report['metrics']['positive'].get('SR_route_proof'),'formal':False});counts['runs']+=1
 counts.update(wall_seconds=time.monotonic()-started,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,cost_CNY=0)
 (out/'results.json').write_text(json.dumps(rows,indent=2));(out/'independent-replay.json').write_text(json.dumps(counts,indent=2));(out/'source-fingerprints.json').write_text(json.dumps({str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((R/'src').rglob('*.py'))},indent=2));print(json.dumps(counts))
if __name__=='__main__':main()
