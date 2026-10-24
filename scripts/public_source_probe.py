"""Free, bounded source acquisition probe; not formal data or gold annotation."""
from pathlib import Path
import urllib.request,json,hashlib,time,concurrent.futures
OUT=Path('artifacts/scoped-formal-20261023/public-source-probe');OUT.mkdir(exist_ok=False)
def get(q):
 url=f'https://www.wikidata.org/wiki/Special:EntityData/{q}.json';beg=time.monotonic();r={'entity':q,'url':url,'formal_eligible':False,'license_scope':'Wikidata structured entity data CC0; https://www.wikidata.org/wiki/Wikidata:Licensing','gold_status':'NOT_JUDGED_NO_ROUTE_COMPLETENESS_CLAIM'}
 try:
  req=urllib.request.Request(url,headers={'User-Agent':'EvidenceDiscoveryResearch/1.0 (bounded source feasibility audit)'})
  with urllib.request.urlopen(req,timeout=12) as response:raw=response.read(2*1024*1024+1);r['HTTP_status']=response.status
  if len(raw)>2*1024*1024:raise RuntimeError('BOUNDED_RESPONSE_LIMIT')
  data=json.loads(raw);entity=data['entities'][q];(OUT/(q+'.json')).write_bytes(raw);r.update(status='ACQUIRED',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),revision=entity.get('lastrevid'),claims=len(entity.get('claims',{})))
 except Exception as error:r.update(status='ACQUISITION_FAILED',error=repr(error))
 r['seconds']=time.monotonic()-beg;return r
rows=list(concurrent.futures.ThreadPoolExecutor(max_workers=3).map(get,['Q90','Q142','Q46']))
(OUT/'SOURCE_AUDIT.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
