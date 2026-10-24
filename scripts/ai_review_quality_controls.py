"""Authored controlled-language probes. Gold from scalar formal ledger, NOT AI.
Work-review labels are separately recorded from real conversational judgement.
No claims about general natural-language accuracy or independent families.
"""
import json,sys
from pathlib import Path
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.oracle import entails

def prepare(out):
 out.mkdir(parents=True,exist_ok=False);items=[];gold=[]
 for group,(a,b) in enumerate([('Alice','Team'),('Dana','Club'),('Robin','Lab')]):
  base=Fact(a,'member_of',b,context='controlled-english-v1',time_kind='timeless')
  for typ in range(8):
   source=replace(base,polarity=-1) if typ in (5,6) else base;target=base
   if typ==1:target=replace(target,subject='Other')
   if typ==2:target=replace(target,object='Other')
   if typ==3:target=replace(target,subject=b,object=a)
   if typ in (4,6):target=replace(target,polarity=-1)
   text=f'{source.subject} is '+('not ' if source.polarity==-1 else '')+f'a member of {source.object}.'
   fs=[source]
   if typ==7:text='No source supplied.';fs=[]
   inp=dict(id=f'C{len(items):02}',source_id='control-'+str(group)+'-'+str(typ),source=text,target=asdict(target),scope='authored_controlled_grammar_probe_no_method_results')
   items.append({**inp,'input_hash':digest(inp)});gold.append(dict(id=inp['id'],gold=entails(fs,[target],Rules()),gold_provenance='RULE_GENERATED_FORMAL_LEDGER_SEPARATE_SCALAR_ORACLE',facts=[asdict(f) for f in fs]))
 probes=[('Lee told Dana that he worked at Lab.','Lee works at Lab.'),('A book by Morgan was written during summer.','Morgan personally wrote the book.'),('Alice used to work at Lab.','Alice currently works at Lab.'),('A mentors B. B mentors C.','A mentors C.')]
 for i,(s,t) in enumerate(probes):
  inp=dict(id=f'N{i:02}',source_id=f'natural-probe-{i}',source=s,target={'text':t},scope='exploratory_ambiguity_probe_no_trusted_general_NL_gold');items.append({**inp,'input_hash':digest(inp)})
 (out/'review_inputs.json').write_text(json.dumps(items,indent=2));(out/'private_control_ledger.json').write_text(json.dumps(gold,indent=2));print(json.dumps(items,indent=2))

def score(out):
 inp=json.loads((out/'review_inputs.json').read_text());reviews=json.loads((out/'work_AI_REVIEW.json').read_text());gold={x['id']:x for x in json.loads((out/'private_control_ledger.json').read_text())};byid={x['id']:x for x in inp};assert len(reviews['entries'])==len(inp)
 errors=judged=abstain=0
 for r in reviews['entries']:
  assert r['input_hash']==byid[r['id']]['input_hash'] and r['decision'] in ['SUPPORTED','UNSUPPORTED','UNJUDGED','AMBIGUOUS']
  if r['id'] not in gold:continue
  if r['decision'] in ('UNJUDGED','AMBIGUOUS'):abstain+=1;continue
  judged+=1;errors+=(r['decision']=='SUPPORTED')!=gold[r['id']]['gold']
 report=dict(reviewed=len(inp),trusted_control_gold_items=len(gold),adjudicated_controls=judged,control_errors=errors,control_error_rate=errors/judged if judged else None,control_abstentions=abstain,control_abstention_rate=abstain/len(gold),natural_probes=4,natural_gold_accuracy=None,general_NL_accuracy=None,independent_model_comparison=None,formal_validation=False,reason='Controlled synthetic grammar only; Work deployment revision and sampling configuration unavailable; no general-NL gold.')
 (out/'quality_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
if __name__=='__main__':
 out=Path(sys.argv[2]);prepare(out) if sys.argv[1]=='prepare' else score(out)
