"""No model install/download/call: record real native prerequisites and blockers."""
import importlib.util,json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path('src').resolve()))
from evidence_platform.protocol_r3.ircot_adapter import IRCoTLAdapter,MissingGenerator
from evidence_platform.protocol_r3.baselines import PublicInput

def main():
 out=Path('artifacts/p0-p1-20261023/baseline-preflight.json')
 if out.exists():raise ValueError('NO_OVERWRITE')
 modules={m:bool(importlib.util.find_spec(m)) for m in ('torch','transformers','sentence_transformers')}
 cache=Path.home()/'.cache/huggingface/hub';models=sorted(p.name for p in cache.glob('models--*')) if cache.exists() else []
 try:IRCoTLAdapter().run(PublicInput('preflight','public question',()),None,4)
 except MissingGenerator as e:adapter=str(e)
 rows=[]
 for r in json.loads(Path('evidence/P0_BASELINE_READS_20261023.json').read_text()):
  c=r['response'].get('content','');conditions=[x.strip() for x in c.splitlines() if any(y in x.lower() for y in ('flan-t5','checkpoint','torch','download','default fca-ms encoder','requires','lookup'))]
  rows.append({'repo':r['repo'],'sha':r['sha'],'readme_sha256':hashlib.sha256(c.encode()).hexdigest(),'prerequisite_lines':conditions,'native_run':'TOY_ONLY_NO_MODEL' if '/BFR-' in r['repo'] else 'NOT_RUN_PREREQUISITES_BLOCKED','strict_K_admission':'BLOCKED','models_used':[]})
 report={'scope':'PREREQUISITE_CHECK_NOT_MODEL_REPRODUCTION','modules':modules,'cached_models':models,'ircot_adapter_actual_guard':adapter,'candidates':rows,'paid_calls':0,'downloads':0,'BFR_example_log':'bfr-native-example.txt','BFR_published_status':'arXiv preprint, no peer-reviewed venue verified','formal_strong_baseline_admitted':False}
 out.write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='candidates'}))
if __name__=='__main__':main()
