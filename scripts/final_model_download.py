"""Authorized, pinned FLAN-T5-base only. No other weights or paid services."""
from pathlib import Path
import urllib.request,json,hashlib,shutil,time
R=Path(__file__).resolve().parents[1];O=R/'artifacts/final-execution-20261023/model-download-v1';O.mkdir(exist_ok=False)
M=R.parent/'flan-t5-base-7bcac572';M.mkdir(exist_ok=False)
rev='7bcac572ce56db69c1ea7c8af255c5d7c9672fc2';root='https://huggingface.co/google/flan-t5-base/resolve/'+rev+'/'
meta=json.loads((R/'evidence/final-execution-20261023/model-metadata.json').read_text());assert meta['sha']==rev
names=['README.md','config.json','generation_config.json','model.safetensors','tokenizer_config.json','tokenizer.json','special_tokens_map.json','spiece.model']
files={x['rfilename']:x for x in meta['siblings']};size=sum(files[x]['size'] for x in names)
report={'revision':rev,'expected_bytes':size,'disk_before':shutil.disk_usage(M).free,'files':[],'cost_currency':'CNY','paid_cost':0,'model_directory':str(M),'status':'RUNNING'}
def save(): (O/'report.json').write_text(json.dumps(report,indent=2))
assert report['disk_before']>size+8*1024**3
save()
try:
 # License first, then only the named required files. No snapshot wildcard.
 for name in names:
  if name=='model.safetensors':
   assert 'apache-2.0' in (M/'README.md').read_text().lower()
  expected=files[name]['size'];h=hashlib.sha256();n=0;t=time.monotonic();dest=M/name
  with urllib.request.urlopen(root+name,timeout=45) as response,dest.with_suffix(dest.suffix+'.partial').open('xb') as out:
   while True:
    b=response.read(1024**2)
    if not b:break
    n+=len(b)
    if n>expected:raise RuntimeError('EXCEEDS_PINNED_SIZE')
    if shutil.disk_usage(M).free<2*1024**3:raise RuntimeError('DISK_SAFETY_FLOOR')
    out.write(b);h.update(b)
  if n!=expected:raise RuntimeError('SIZE_MISMATCH')
  if files[name].get('lfs') and h.hexdigest()!=files[name]['lfs']['sha256']:raise RuntimeError('LFS_SHA_MISMATCH')
  if not files[name].get('lfs'):
   data=dest.with_suffix(dest.suffix+'.partial').read_bytes();blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
   if blob!=files[name]['blobId']:raise RuntimeError('GIT_BLOB_MISMATCH')
  dest.with_suffix(dest.suffix+'.partial').rename(dest)
  report['files'].append({'name':name,'size':n,'sha256':h.hexdigest(),'seconds':time.monotonic()-t});save();print('verified',name,n,flush=True)
 report['status']='PASS_PINNED_DOWNLOAD'
except Exception as e:report['status']='BLOCKED_DOWNLOAD';report['error']=type(e).__name__+': '+str(e).split('?')[0];print(report['error'],flush=True)
finally:save()
