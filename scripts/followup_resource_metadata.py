"""Small metadata GET and HEAD only; never GET model weights or install packages."""
from pathlib import Path
import urllib.request,json,hashlib,platform,shutil,time
OUT=Path('evidence/followup-20261023');OUT.mkdir(exist_ok=True)
rows=[]
for model in ('google/flan-t5-large','google/flan-t5-base','FacebookAI/roberta-base'):
 url='https://huggingface.co/api/models/'+model+'?blobs=true'
 try:
  with urllib.request.urlopen(url,timeout=15) as r:
   data=r.read(2_000_001)
   if len(data)>2_000_000:raise ValueError('METADATA_SIZE_LIMIT')
  obj=json.loads(data);row={'model':model,'revision':obj['sha'],'files':obj.get('siblings',[]),'metadata_url':url,'metadata_sha256':hashlib.sha256(data).hexdigest()}
  (OUT/(model.replace('/','--')+'.json')).write_text(json.dumps(row,indent=2));rows.append(row)
 except Exception as e:rows.append({'model':model,'status':'BLOCKED_METADATA','error':repr(e)})
heads=[]
for name in ('q_encoder.pt','doc_encoder.pt'):
 url='https://dl.fbaipublicfiles.com/mdpr/models/'+name
 try:
  with urllib.request.urlopen(urllib.request.Request(url,method='HEAD'),timeout=10) as r:
   heads.append({'name':name,'status':r.status,'content_length':r.headers.get('Content-Length'),'ETag':r.headers.get('ETag'),'last_modified':r.headers.get('Last-Modified'),'model_sha256':None,'caution':'ETag is not treated as SHA256 or immutable model revision'})
 except Exception as e:heads.append({'name':name,'status':'BLOCKED_HEAD','error':repr(e),'model_sha256':None})
(OUT/'MDR_CHECKPOINT_HEAD.json').write_text(json.dumps(heads,indent=2))
print(json.dumps({'models':[{'model':x['model'],'revision':x.get('revision'),'status':x.get('status','METADATA_ONLY')} for x in rows],'mdr':heads,'nvidia_smi_present':shutil.which('nvidia-smi') is not None,'weights_downloaded':False}))
