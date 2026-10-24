"""IRCoT interleaving candidate adapter. No fake/default language model.

Not admitted until a real pinned generator, approved prompt and original-example
checks are supplied. Never substitutes entity expansion for sentence generation.
"""
import re

class MissingGenerator(RuntimeError):pass

class IRCoTLAdapter:
    def __init__(self,generator=None,identity=None,per_step=2,max_reason_steps=10):
        self.generator=generator;self.identity=identity;self.per_step=per_step;self.max_reason_steps=max_reason_steps

    def run(self,task,port,K,seed=0):
        if self.generator is None:raise MissingGenerator('BLOCKED_REAL_GENERATOR_REQUIRED')
        required=('model_version','tokenizer_version','prompt_hash','context_limit','temperature','max_output_tokens')
        if not self.identity or any(self.identity.get(k) is None for k in required):raise MissingGenerator('BLOCKED_UNPINNED_CONFIGURATION')
        query=task.query;documents=[];sentences=[];reason='NATIVE_REASONING_LIMIT'
        for step in range(self.max_reason_steps):
            hits=port.search(query,self.per_step,0)
            for h in hits:
                if h['memory_id'] in port.opened:continue
                if len(port.opened)>=K:break
                documents.append({'source_id':h['memory_id'],'text':port.open(h['memory_id'])})
            if len(port.opened)>=K:reason='BODY_BUDGET';break
            # Input consists only of public question and actually paid documents.
            sentence=self.generator(question=task.query,documents=tuple(documents),sentences=tuple(sentences),seed=seed,identity=self.identity)
            if not isinstance(sentence,str) or not sentence.strip():reason='GENERATION_EMPTY';break
            sentences.append(sentence)
            port.trace(action='reason_step',sentence=sentence,generator=self.identity)
            if re.search(r'\banswer is\s*:',sentence,re.I):reason='NATIVE_ANSWER_STOP';break
            query=sentence
        port.trace(action='stop',reason=reason,policy='ircot_l_candidate')
        return {'candidates':list(port.opened),'stop':reason,'reference_complete_claim':False}

class BudgetedIRCoT:
 """Explicit R3 mechanism adaptation, not native paper reproduction.
 Restores official retrieval batch/cap and optional-colon answer detector.
 Sentence boundary is declared regex adaptation, not uninstalled spaCy model.
 """
 def __init__(self,generator,identity,per_step=6,max_steps=10,native_paragraph_cap=15):
  self.generator=generator;self.identity=identity;self.per_step=per_step;self.max_steps=max_steps;self.native_paragraph_cap=native_paragraph_cap
 def run(self,task,port,K,seed=0):
  if self.generator is None or not self.identity.get('model_version'):raise MissingGenerator('PINNED_REAL_GENERATOR_REQUIRED')
  documents=[];sentences=[];query=task.query;reason='NATIVE_REASONING_LIMIT';limit=min(K,self.native_paragraph_cap)
  for step in range(self.max_steps):
   if len(documents)>=limit:reason='BODY_BUDGET' if K<=self.native_paragraph_cap else 'NATIVE_PARAGRAPH_CAP';break
   for hit in port.search(query,self.per_step,0):
    mid=hit['memory_id']
    if mid in port.opened:continue
    if len(documents)>=limit:break
    documents.append({'source_id':mid,'text':port.open(mid)})
   text=self.generator(question=task.query,documents=tuple(documents),sentences=tuple(sentences),seed=seed,identity=self.identity)
   if not isinstance(text,str) or not text.strip():reason='GENERATION_EMPTY';break
   # Declare rather than hide regex vs official spaCy segmentation difference.
   sentence=re.split(r'(?<=[.!?])\s+(?=[A-Z])',text.strip(),maxsplit=1)[0];sentences.append(sentence)
   port.trace(action='reason_step',sentence=sentence,raw_generation=text,model=self.identity,segmentation='regex-first-sentence-v1')
   if re.search(r'\banswer is\s*:?',sentence,re.I):reason='NATIVE_ANSWER_STOP';break
   query=sentence
  port.trace(action='stop',reason=reason,native_cap=self.native_paragraph_cap,actual_K=K,policy='ircot-r3-budgeted-v1')
  return {'candidates':list(port.opened),'stop':reason,'reference_complete_claim':False}
