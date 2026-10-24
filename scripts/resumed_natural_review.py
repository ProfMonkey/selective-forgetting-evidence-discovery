"""Candidate single-model review records; not independent gold or admission."""
from pathlib import Path
import os,json,time,hashlib,sys
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',OMP_NUM_THREADS='2',TOKENIZERS_PARALLELISM='false')
R=Path(__file__).resolve().parents[1]
def main():
 import torch,transformers,pyarrow.parquet as pq
 from transformers import AutoTokenizer,T5ForConditionalGeneration
 torch.set_num_threads(2);torch.set_num_interop_threads(1);A=R/'artifacts/restored-execution-20261024';S=A/'natural-source';O=A/'candidate-ai-review';O.mkdir(exist_ok=False);items=[json.loads(x) for x in (S/'SOURCE_SPANS.jsonl').read_text().splitlines()];items=sorted([x for x in items if x['status']=='VALID_SPAN'],key=lambda x:(x['qid'],x['title'],x['sentence_index']))[:4];questions={x['id']:x['question'] for x in pq.read_table(S/'hotpot-validation.parquet').to_pylist()};modeldir=R.parent/'restored-flan-t5-base-7bcac572';tok=AutoTokenizer.from_pretrained(modeldir,local_files_only=True);model=T5ForConditionalGeneration.from_pretrained(modeldir,local_files_only=True,use_safetensors=True).eval();policy=R/'configs/final-execution-20261023/ai-review/AI_REVIEW_POLICY.json';policysha=hashlib.sha256(policy.read_bytes()).hexdigest();rows=[]
 for item in items:
  prompt='Review whether this quoted source helps answer the question. Do not invent unstated relationships or timestamps. State uncertainty. This review is not a complete formal proof.\nQuestion: '+questions[item['qid']]+'\nSource title: '+item['title']+'\nExact quote: '+item['quote']+'\nAssessment:';raw=tok(prompt,return_tensors='pt');start=time.monotonic()
  with torch.inference_mode():y=model.generate(**raw,max_length=128,do_sample=False)
  row={'source_span':item,'question':questions[item['qid']],'target_typed_D01_fact':None,'prompt':prompt,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'existing_policy_sha256':policysha,'model':'google/flan-t5-base@7bcac572ce56db69c1ea7c8af255c5d7c9672fc2','torch':torch.__version__,'transformers':transformers.__version__,'temperature':0,'output':tok.decode(y[0],skip_special_tokens=True),'input_tokens':int(raw.input_ids.shape[1]),'output_tokens':int(y.shape[1]),'seconds':time.monotonic()-start,'status':'UNJUDGED','formally_admitted':False,'independent_cross_review':False};rows.append(row)
  with (O/'RECORDS.jsonl').open('a') as f:f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
 (O/'STATUS.json').write_text(json.dumps({'actual_model_calls':len(rows),'formally_admitted':0,'single_model_not_independent_gold':True,'all_unjudged':True,'reason':'no qualified open-natural-D01 target interpretation or exhaustive route gold; existing policy/model applicability not certified'},indent=2));print('candidate reviews',len(rows),'admitted0',flush=True)
if __name__=='__main__':main()
