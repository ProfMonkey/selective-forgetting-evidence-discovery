"""Development-only lexical index resource rebuild; never replaces formal corpus."""
from pathlib import Path
import sqlite3,json,time,tempfile,resource,hashlib,platform
R=Path(__file__).resolve().parents[1];A=R/'artifacts/continuation-20261025';B=R/'artifacts/closure-20261024/new-benchmark-v2';m=json.loads((B/'MANIFEST.json').read_text());c=m['corpora']['development-0'];p=R/c['path'];assert hashlib.sha256(p.read_bytes()).hexdigest()==c['sha256'];start=time.monotonic()
with tempfile.TemporaryDirectory(prefix='development-index-profile-') as d:
 src=sqlite3.connect('file:'+str(p.resolve())+'?mode=ro',uri=True);out=Path(d)/'index.sqlite';db=sqlite3.connect(out);db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)');db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)');n=0
 for mid,text in src.execute('SELECT mid,text FROM bodies'):
  db.execute('INSERT INTO docs VALUES(?,?)',(mid,text));db.execute('INSERT INTO bodies VALUES(?,?)',(mid,text));n+=1
 db.commit();db.close();src.close();result={'scope':'DEVELOPMENT_ONLY_INDEX_REBUILD_NOT_ORIGINAL_GENERATION_TIME','records':n,'source_hash':c['sha256'],'seconds':time.monotonic()-start,'sqlite_bytes':out.stat().st_size,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'cache_condition':'fresh process; OS cache warm after source hash; not certified cold disk','cold_cache_dropped':False,'formal_corpus_replaced':False,'platform':platform.platform(),'sqlite_version':sqlite3.sqlite_version,'amortization_auxiliary':{'formula':'one_time_preprocessing / deployment_request_count + mean_online_cost','deployment_request_count':None,'not_primary_metric':True}}
assert n==10000;(A/'PREPROCESSING_PROFILE.json').write_text(json.dumps(result,indent=2));print(result)
