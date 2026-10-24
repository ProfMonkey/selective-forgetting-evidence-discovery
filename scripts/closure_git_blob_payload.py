"""Read Git object bytes for authenticated content-addressed publication."""
from pathlib import Path
import subprocess,json,base64,sys
R=Path(__file__).resolve().parents[1]
if sys.argv[1]=='list':
 rows=[]
 for line in subprocess.check_output(['git','ls-tree','-rl','HEAD'],cwd=R,text=True).splitlines():
  meta,path=line.split('\t',1);mode,kind,sha,size=meta.split();rows.append({'path':path,'mode':mode,'type':kind,'sha':sha,'size':int(size)})
 (R/'evidence/closure-20261024/GIT_PUBLICATION_INPUT.json').write_text(json.dumps({'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),'tree':subprocess.check_output(['git','rev-parse','HEAD^{tree}'],cwd=R,text=True).strip(),'entries':rows},indent=2));print(json.dumps({'count':len(rows),'unique':len({x['sha'] for x in rows})}))
elif sys.argv[1]=='entries':
 p=json.loads((R/'evidence/closure-20261024/GIT_PUBLICATION_INPUT.json').read_text());start=int(sys.argv[2]);print(json.dumps(p['entries'][start:start+30]))
elif sys.argv[1]=='chunk':
 sha=sys.argv[2];assert len(sha)==40 and all(c in '0123456789abcdef' for c in sha);b=subprocess.check_output(['git','cat-file','blob',sha],cwd=R);offset=int(sys.argv[3]);print(json.dumps({'offset':offset,'total':len(b),'data':base64.b64encode(b[offset:offset+12000]).decode()}))
