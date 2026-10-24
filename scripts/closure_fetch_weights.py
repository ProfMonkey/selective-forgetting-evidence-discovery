from pathlib import Path
import json,urllib.request,hashlib,os,shutil,time
R=Path(__file__).resolve().parents[1];W=R.parent;M=W/'closure-flan-t5-base';M.mkdir(exist_ok=False);src=W/'closure-inputs/unpacked/model-manifest-and-tokenizer'
for p in src.iterdir():
 if p.is_file():shutil.copy2(p,M/p.name)
meta=json.loads((M/'OFFICIAL_METADATA.json').read_text());s=next(s for s in meta['siblings'] if s['rfilename']=='model.safetensors');h=hashlib.sha256();n=0;start=time.monotonic();rev='7bcac572ce56db69c1ea7c8af255c5d7c9672fc2';url='https://huggingface.co/google/flan-t5-base/resolve/'+rev+'/model.safetensors?download=true'
with urllib.request.urlopen(url,timeout=120) as f,(M/'model.safetensors').open('xb') as out:
 while True:
  b=f.read(1024*1024)
  if not b:break
  out.write(b);h.update(b);n+=len(b)
 out.flush();os.fsync(out.fileno())
assert n==s['size'] and h.hexdigest()==s['lfs']['sha256'];(R/'evidence/closure-20261024/MODEL_RESTORED.json').write_text(json.dumps({'revision':rev,'bytes':n,'sha256':h.hexdigest(),'official_lfs_verified':True,'seconds':time.monotonic()-start,'metadata_tokenizer_from_validated_delivery':True},indent=2));print('weight hash verified',n,flush=True)
