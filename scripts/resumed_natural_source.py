"""Actual public source acquisition; no new protocol gold or formal tasks."""
from pathlib import Path
import urllib.request,json,hashlib,os,time
R=Path(__file__).resolve().parents[1];O=R/'artifacts/restored-execution-20261024/natural-source';O.mkdir(parents=True,exist_ok=False)
repo='hotpotqa/hotpot_qa';meta=json.load(urllib.request.urlopen('https://huggingface.co/api/datasets/'+repo,timeout=30));rev=meta['sha'];(O/'HF_METADATA.json').write_text(json.dumps(meta,indent=2));tree=json.load(urllib.request.urlopen('https://huggingface.co/api/datasets/'+repo+'/tree/'+rev+'/distractor',timeout=30));(O/'HF_TREE.json').write_text(json.dumps(tree,indent=2));name='distractor/validation-00000-of-00001.parquet';item=next(x for x in tree if x['path']==name);url='https://huggingface.co/datasets/'+repo+'/resolve/'+rev+'/'+name+'?download=true';p=O/'hotpot-validation.parquet';h=hashlib.sha256();size=0
with urllib.request.urlopen(url,timeout=90) as f,p.open('xb') as w:
 while True:
  b=f.read(1024*1024)
  if not b:break
  w.write(b);h.update(b);size+=len(b)
 w.flush();os.fsync(w.fileno())
expected=item['lfs']['oid'];assert h.hexdigest()==expected.removeprefix('sha256:');assert size==item['size'];(O/'SOURCE_MANIFEST.json').write_text(json.dumps({'repo':repo,'revision':rev,'path':name,'sha256':h.hexdigest(),'bytes':size,'official_lfs_verified':True,'license':'CC-BY-SA-4.0','license_authority':'https://hotpotqa.github.io/','not_complete_D01_gold':True},indent=2));print('verified',size,h.hexdigest(),flush=True)
import pyarrow.parquet as pq
rows=pq.read_table(p).to_pylist();parents=list(range(len(rows)))
def root(x):
 while parents[x]!=x:parents[x]=parents[parents[x]];x=parents[x]
 return x
seen={};ledger=[];errors=[]
for i,row in enumerate(rows):
 context=dict(zip(row['context']['title'],row['context']['sentences']));sf=row['supporting_facts']
 for title,k in zip(sf['title'],sf['sent_id']):
  if title in seen:parents[root(i)]=root(seen[title])
  else:seen[title]=i
  s=context.get(title);q={'qid':row['id'],'title':title,'sentence_index':k}
  if s is None or type(k) is not int or k<0 or k>=len(s):q.update(status='INVALID_REFERENCE_SPAN',quote=None);errors.append(q.copy())
  else:
   paragraph=''.join(s);start=sum(len(v) for v in s[:k]);end=start+len(s[k]);quote=paragraph[start:end];assert quote==s[k];q.update(status='VALID_SPAN' if quote else 'EMPTY_SPAN',quote=quote,start_codepoint=start,end_codepoint=end,start_utf8=len(paragraph[:start].encode()),end_utf8=len(paragraph[:end].encode()))
  ledger.append(q)
with (O/'SOURCE_SPANS.jsonl').open('x') as f:
 for q in ledger:f.write(json.dumps(q,ensure_ascii=False)+'\n')
components={}
for i,row in enumerate(rows):components.setdefault(str(root(i)),[]).append(row['id'])
(O/'DEPENDENCY_COMPONENTS.json').write_text(json.dumps(components));(O/'AUDIT.json').write_text(json.dumps({'questions':len(rows),'references':len(ledger),'invalid':errors,'valid_spans':sum(x['status']=='VALID_SPAN' for x in ledger),'support_title_components':len(components),'natural_complete_D01_truth':False,'formal_admission':False,'invalid_items_retained':True,'component_independence_not_certified':True},indent=2));print('audited',len(rows),len(ledger),'invalid',len(errors),flush=True)
