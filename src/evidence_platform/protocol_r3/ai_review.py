"""Prospective AI-review amendment. Pins attest provenance, not natural-language truth.
Trusted offline registry is NOT supplied to a search method. Never counts AI as humans.
"""
import copy,json,re
from dataclasses import asdict
from .core import Fact,digest
VERSION='ai-evidence-review-1'
TYPES={'AI_SINGLE_REVIEW','AI_RECHECK','DETERMINISTIC_VERIFICATION','UNJUDGED'}
DECISIONS={'SUPPORTED','UNSUPPORTED','UNJUDGED','AMBIGUOUS','CONFLICT'}
INPUT_FIELDS={'source_id','source_version','source_hash','spans','target','normalized_facts','context','tense','quantifier','polarity','alternatives','summary_content_hash','language_mode'}

def assess_review_readiness(evidence):
 """Quality requirements replace person counts; not a universal formal start guard."""
 required=('policy_active','evidence_complete','quality_validated','model_locked','license_checked','heldout_isolated')
 missing=[x.upper() for x in required if evidence.get(x) is not True]
 return {'version':VERSION,'human_requirement':'REMOVED','status':'BLOCKED' if missing else 'PASS','reasons':missing,
         'human_counts_used_for_admission':False,'scope':'REVIEW_GATE_ONLY'}

def deterministic_fact(text,mode):
 if mode=='structured_fact':
  try:return Fact(**json.loads(text))
  except (ValueError,TypeError,json.JSONDecodeError):return None
 if mode=='controlled_sentence_v1':
  # Explicitly limited authored grammar, not a general English entailment model.
  m=re.fullmatch(r'([A-Za-z][A-Za-z0-9_-]*) is (not )?a member of ([A-Za-z][A-Za-z0-9_-]*)\.',text)
  if m:return Fact(m[1],'member_of',m[3],-1 if m[2] else 1,context='controlled-english-v1',time_kind='timeless')
 return None

class AIReviewRegistry:
 def __init__(self,policy,*,policy_hash,certificates,trusted_hashes,source_reader):
  if digest(policy)!=policy_hash or policy.get('version')!=VERSION or policy.get('human_requirement')!='REMOVED':raise ValueError('AI_POLICY_PIN_OR_VERSION')
  self.policy=copy.deepcopy(policy);self.policy_hash=policy_hash;self.certs=copy.deepcopy(certificates);self.pins=dict(trusted_hashes);self._read=source_reader
  self.fingerprint=digest({'version':VERSION,'policy_hash':policy_hash,'pins':self.pins})
 def check(self,key,*,expected_fact=None,summary_content_hash=None,target_hash=None,scope='development'):
  c=self.certs.get(key)
  if c is None or self.pins.get(key)!=digest(c):raise ValueError('AI_REVIEW_PIN')
  required={'version','policy_hash','input','input_hash','review_provenance_type','model','prompt_hash','output','scope','license_status','created_at','review_history'}
  if set(c)!=required or c['version']!=VERSION or c['policy_hash']!=self.policy_hash:raise ValueError('AI_REVIEW_SCHEMA')
  if c['scope']!=scope:raise ValueError('AI_REVIEW_SCOPE')
  if c['review_provenance_type'] not in TYPES:raise ValueError('AI_REVIEW_PROVENANCE')
  inp=c['input'];o=c['output']
  def forbidden(x):
   if isinstance(x,dict):return bool(set(x)&{'method_name','SR_route','gold_routes','expected_winner','heldout_label'}) or any(forbidden(v) for v in x.values())
   if isinstance(x,list):return any(forbidden(v) for v in x)
   return False
  if forbidden(inp):raise ValueError('AI_REVIEW_INPUT_OR_FORBIDDEN_FIELDS')
  if set(inp)!=INPUT_FIELDS or digest(inp)!=c['input_hash']:raise ValueError('AI_REVIEW_INPUT_OR_FORBIDDEN_FIELDS')
  if c['prompt_hash'] not in self.policy.get('allowed_prompt_hashes',[]):raise ValueError('AI_REVIEW_PROMPT_PIN')
  if not c['created_at'] or not isinstance(c['review_history'],list) or not c['review_history']:raise ValueError('AI_REVIEW_HISTORY')
  if not isinstance(c['model'],dict) or not {'interface','model_id','deployment_revision','settings'}<=set(c['model']):raise ValueError('AI_MODEL_METADATA')
  if o.get('decision') not in DECISIONS or not o.get('reason') or not isinstance(o.get('fact_decisions'),list):raise ValueError('AI_REVIEW_OUTPUT')
  if target_hash is not None and digest(inp['target'])!=target_hash:raise ValueError('AI_REVIEW_TARGET')
  if summary_content_hash is not None and inp['summary_content_hash']!=summary_content_hash:raise ValueError('AI_REVIEW_SUMMARY_BINDING')
  text=self._read(inp['source_id'],inp['source_version'])
  if not isinstance(text,str) or digest(text)!=inp['source_hash']:raise ValueError('AI_REVIEW_SOURCE_HASH')
  if not inp['spans']:raise ValueError('AI_REVIEW_SPANS_REQUIRED')
  quoted=[]
  for span in inp['spans']:
   if set(span)!={'start','end','quote','hash'}:raise ValueError('AI_REVIEW_SPAN_SCHEMA')
   lo,hi=span['start'],span['end']
   if type(lo) is not int or type(hi) is not int or not 0<=lo<hi<=len(text):raise ValueError('AI_REVIEW_SPAN')
   q=text[lo:hi]
   if q!=span['quote'] or digest(q)!=span['hash']:raise ValueError('AI_REVIEW_SPAN_HASH')
   quoted.append(q)
  facts=[Fact(**f) for f in inp['normalized_facts']]
  if len({f.key for f in facts})!=len(facts):raise ValueError('AI_DUPLICATE_FACT')
  declared={x.get('fact_key'):x for x in o['fact_decisions']}
  if len(declared)!=len(o['fact_decisions']) or set(declared)!={f.key for f in facts}:raise ValueError('AI_FACT_DECISION_BINDING')
  if any(x.get('status') not in DECISIONS or not x.get('reason') for x in declared.values()):raise ValueError('AI_FACT_STATUS')
  if expected_fact is not None and expected_fact.key not in declared:raise ValueError('AI_EXPECTED_FACT_MISSING')
  # Independently check declared grammar. Unrestricted text NEVER passes by hash alone.
  parsed=[deterministic_fact(q,inp['language_mode']) for q in quoted]
  actual={f.key for f in parsed if f is not None};wanted={expected_fact.key} if expected_fact else {f.key for f in facts}
  supported=o['decision']=='SUPPORTED' and bool(wanted) and all(declared[k]['status']=='SUPPORTED' for k in wanted)
  semantic_verified=supported and wanted<=actual
  if c['license_status']!='CLEARED_FOR_SCOPE':semantic_verified=False
  fixed_model=c['review_provenance_type']=='DETERMINISTIC_VERIFICATION' or bool(c['model'].get('deployment_revision')) and digest(c['model']) in self.policy.get('allowed_model_hashes',[])
  formal_eligible=semantic_verified and scope=='formal_candidate' and fixed_model and inp['language_mode'] in self.policy.get('validated_modes',[])
  return {'version':VERSION,'certificate_hash':digest(c),'input_hash':c['input_hash'],'review_provenance_type':c['review_provenance_type'],
          'decision':o['decision'],'semantic_verified':semantic_verified,'formal_eligible':formal_eligible,'model_locked':fixed_model,
          'real_annotation_evidence':False,'verification_scope':inp['language_mode'] if semantic_verified else 'PROVENANCE_ONLY_SEMANTICS_UNJUDGED',
          'source_id':inp['source_id'],'source_version':inp['source_version'],'source_hash':inp['source_hash'],'spans':copy.deepcopy(inp['spans']),
          'fact_keys':sorted(wanted),'support_spans':[copy.deepcopy(s) for s,f in zip(inp['spans'],parsed) if f is not None and f.key in wanted],'registry_fingerprint':self.fingerprint}
