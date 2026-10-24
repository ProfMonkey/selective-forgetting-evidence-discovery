"""Bind supplied historical AI audit to actual packet. Deterministic truth separate.
No model/API is invoked by this script. Narrative judgements originate from supplied
AI review and current Work recheck, never presented as independent human gold.
"""
import json,hashlib,sys,ast,shutil
from pathlib import Path
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.oracle import entails,minimal_routes

def main():
 out=Path(sys.argv[1]);out.mkdir(exist_ok=False,parents=True);E=R/'evidence/ai-review-20261023';E.mkdir(exist_ok=True)
 incoming=R.parents[1]/'ai-review-inputs/科研 r1';names=['关联证据发现_全部21项AI审核总报告_20261023.md','关联证据发现_21项AI逐项审核结果_20261023.json']
 for name in names:shutil.copyfile(incoming/name,E/name)
 prior=json.loads((incoming/names[1]).read_text());old={x['blind_id']:x for x in prior['entries']};packet=R/'artifacts/gminus-20261023/human-handoff-v2';items=json.loads((packet/'reviewer_A/items.json').read_text());mapping={x['blind_id']:x for x in json.loads((packet/'private_mapping.json').read_text())};catalog={x['task_id']:x for x in json.loads((R/'artifacts/p0-closure-20261023/catalog-v1/catalog.json').read_text())}
 fn=next(n for n in ast.parse((R/'scripts/r3_development.py').read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='cases');ns=dict(Fact=Fact,Rules=Rules,replace=replace);exec(compile(ast.Module(body=[fn],type_ignores=[]),'already-existing-developer-rules','exec'),ns);cases={c['task_id']:c for c in ns['cases']()}
 rows=[];rulemap={};checks=[]
 model={'interface':'ChatGPT Work conversation recheck, not an API invocation','model_id':'deployment identifier not exposed to this session','deployment_revision':None,'settings':{'temperature':None,'seed':None,'reproducibility':'not guaranteed'}}
 for item in items:
  bid=item['blind_id'];p=item['input'];history=old[bid];assert digest(p)==item['item_hash']==history['item_hash'];row={'blind_id':bid,'item_hash':item['item_hash'],'review_provenance_type':'AI_RECHECK','model':model,'prompt_hash':digest((R/'configs/final-execution-20261023/ai-review/AI_REVIEW_PROMPT.md').read_text()),'review_history':[{'review_kind':'AI_RECHECK','prior_entry_hash':digest(history),'API_call':False,'exact_inference_timestamp':None}],'prior_AI_entry_hash':digest(history),'prior_AI_judgement':history,'raw_input':p,'audit_scope':'development_only','formal_truth_eligible':False,'gold_provenance':'RULE_GENERATED_WITH_SEPARATE_SCALAR_VERIFICATION' if bid in mapping else 'AI_REVIEWED_UNJUDGED_SEMANTICS','method_results_visible_in_review_packet':False,'full_conversation_blinding_guaranteed':False}
  if bid in mapping:
   tid=mapping[bid]['original_task_id'];c=cases[tid];cat=catalog[tid];facts=[];spans=[]
   assert p['explicit_goal_fields']==[asdict(g) for g in c['goals']]
   for source in p['sources']:
    text=source['text'];assert hashlib.sha256(text.encode()).hexdigest()==source['source_sha256'];offset=0
    for line in text.splitlines(keepends=True):
     f=Fact(**json.loads(line));facts.append(f);spans.append({'source_id':source['source_id'],'source_version':'b9d33ac-existing-development-packet','start':offset,'end':offset+len(line),'quote':line,'fact_key':f.key,'source_sha256_utf8':source['source_sha256'],'source_core_digest':digest(text)});offset+=len(line)
   goals=c['goals'];rules=c['rules'];routes=minimal_routes(facts,goals,rules);assert routes==frozenset(frozenset(x) for x in cat['truth']['routes'])
   assert rules.fingerprint==cat['truth']['rule_fingerprint']
   positive=entails(facts,goals,rules);neg=entails(facts,[replace(goals[0],polarity=-goals[0].polarity)],rules) if len(goals)==1 else None
   rd={'transitive':sorted(rules.transitive),'inverse':rules.inverse,'conversions':rules.conversions,'alias':rules.alias,'interval_coverage':sorted(rules.interval_coverage),'version':rules.version,'fingerprint':rules.fingerprint,'scope':'existing_development_configuration_NOT_new_formal_relation_authorization'};rulemap[tid]=rd
   row.update(task_id=tid,review_status='CONDITIONALLY_SUPPORTED' if positive else 'UNSUPPORTED',reason=history['ai_reason'],evidence_spans=spans,normalized_facts=[asdict(f) for f in facts],frozen_rule_dependency=rd,deterministic_check={'positive_entails':positive,'explicit_opposite_predicate_entails':neg,'opposite_is_not_registered_Gminus':True,'minimal_fact_routes':[sorted(x) for x in sorted(routes,key=lambda x:sorted(x))],'complete_only_within_finite_developer_core':True},missing=['no_formal_family_sampling_frame','no_general_NL_interpretation_completeness_evidence','no_explicit_universal_target_registry'],may_be_used_as_complete_formal_truth=False)
   if tid=='dev-05':assert len(goals)==2;row['correction']='Two conjunctive goals already present; never add a duplicate second goal.'
   if tid=='dev-11':assert max(f.start for f in facts)>=min(f.end for f in facts) and not positive;row['correction']='Different chain premises have empty common time; not same-fact interval coverage.'
   if tid in ('dev-14','dev-15'):row['Gminus_status']='UNJUDGED_TARGET_QUANTIFIER_NOT_DECLARED; negative fact is not automatic universal refutation'
  else:
   source=p['source_text'];assert hashlib.sha256(source.encode()).hexdigest()==p['source_sha256'];assert p['proposed_facts']==[]
   clauses=[('album_attribution','Walls and Bridges is the fifth studio album by English musician John Lennon.','CONDITIONALLY_SUPPORTED','Walls and Bridges','studio_album_by','John Lennon'),('temporal_background','Written, recorded and released during his 18-month separation from Yoko Ono, the album captured Lennon in the midst of his "Lost Weekend".','CONDITIONALLY_SUPPORTED','Walls and Bridges','described_as_written_recorded_released_during','his 18-month separation from Yoko Ono'),('writer_identity','Walls and Bridges is the fifth studio album by English musician John Lennon.','UNJUDGED','John Lennon','wrote','Walls and Bridges')]
   atoms=[]
   for aid,quote,status,s,r,o in clauses:
    lo=source.index(quote);f=Fact(s,r,o,context='source-ircot-example-not-formal-ontology',time_kind='timeless');atoms.append(dict(atom_id=aid,status=status,normalized_fact_proposal=asdict(f),fact_key=f.key,source_id=p['source_id'],source_version=p['source_commit']+':'+p['source_path'],source_sha256_utf8=p['source_sha256'],source_core_digest=digest(source),spans=[dict(start=lo,end=lo+len(quote),quote=quote,hash=digest(quote))],reason='Explicit album/background wording; ontology and pronoun/time normalization remain proposals.' if status!='UNJUDGED' else 'Album by Lennon plus passive written does not independently establish that Lennon personally wrote the album.'))
   row.update(task_id=None,review_status='UNJUDGED',reason='UNJUDGED_AUTHORSHIP; original whole summary not entailed as a verified complete proposition',atoms=atoms,source_license_status='UNVERIFIED_DERIVED_WIKIPEDIA_ATTRIBUTION_AND_SHAREALIKE',missing=['writer attribution evidence','frozen relation dictionary for proposed facts','absolute time normalization where required','external text license/release audit','validated unrestricted NL semantic reviewer'],may_be_used_as_complete_formal_truth=False,original_summary_unchanged=True)
  rows.append(row)
 assert len(rows)==21 and len(mapping)==20
 supplied={str((incoming/n).name):hashlib.sha256((incoming/n).read_bytes()).hexdigest() for n in names}
 result={'version':'ai-review-21-reconciled-1','previous_AI_materials':supplied,'n_items':21,'structured':20,'natural_summary':1,'review_provenance':'AI_RECHECK_of_supplied_AI_single_session_plus_deterministic_source_checks','new_API_calls':0,'exact_review_model_revision':None,'independent_human_reviewers':0,'human_requirement':'REMOVED_PROSPECTIVELY','formal_tasks':0,'reviewed_does_not_mean_entailed':True,'entries':rows}
 (out/'AI_REVIEW_21_CASES.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));(out/'DEVELOPMENT_RULE_DICTIONARY.json').write_text(json.dumps(rulemap,indent=2));print(json.dumps({'items':21,'structured_deterministic_checks':20,'natural_summary_status':'UNJUDGED_AUTHORSHIP','formal_tasks':0,'new_model_calls':0}))
if __name__=='__main__':main()
