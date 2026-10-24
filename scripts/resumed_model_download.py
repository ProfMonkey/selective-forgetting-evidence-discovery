from pathlib import Path
import urllib.request,json,hashlib,os,time
O=Path('/workspace/scratch/771c2e18286c/restored-flan-t5-base-7bcac572');O.mkdir(exist_ok=False);rev='7bcac572ce56db69c1ea7c8af255c5d7c9672fc2';repo='google/flan-t5-base';start=time.monotonic();meta=json.load(urllib.request.urlopen('https://huggingface.co/api/models/'+repo+'/revision/'+rev+'?blobs=true',timeout=30));(O/'OFFICIAL_METADATA.json').write_text(json.dumps(meta,indent=2));siblings={s['rfilename']:s for s in meta['siblings']};rows=[]
for name in ['README.md','config.json','generation_config.json','tokenizer.json','tokenizer_config.json','special_tokens_map.json','spiece.model','model.safetensors']:
 s=siblings[name];p=O/name;sha=hashlib.sha256();git=hashlib.sha1();n=0
 if not s.get('lfs'):git.update(('blob '+str(s['size'])+'\0').encode())
 url='https://huggingface.co/'+repo+('/resolve/' if s.get('lfs') else '/raw/')+rev+'/'+name+('?download=true' if s.get('lfs') else '')
 with urllib.request.urlopen(url,timeout=120) as f,p.open('xb') as out:
  while True:
   b=f.read(1024*1024)
   if not b:break
   out.write(b);sha.update(b);git.update(b);n+=len(b)
  out.flush();os.fsync(out.fileno())
 assert n==s['size'];actual=sha.hexdigest() if s.get('lfs') else git.hexdigest();expected=s['lfs']['sha256'] if s.get('lfs') else s['blobId'];assert actual==expected
 rows.append({'name':name,'bytes':n,'sha256':sha.hexdigest(),'official_hash_match':True});(O/'DOWNLOAD_MANIFEST.json').write_text(json.dumps({'revision':rev,'files':rows,'seconds':time.monotonic()-start},indent=2));print(name,n,'verified',flush=True)
assert 'license: apache-2.0' in (O/'README.md').read_text();print('complete',flush=True)
