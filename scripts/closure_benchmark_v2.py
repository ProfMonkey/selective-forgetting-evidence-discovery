"""Repair identifier/context shortcuts before formal admission; no score selection."""
from pathlib import Path
import json,secrets,hmac,hashlib,os
R=Path(__file__).resolve().parents[1];A=R/'artifacts/closure-20261024';old=A/'new-benchmark';assert (old/'MANIFEST.json').exists();P=A/'private';P.mkdir(exist_ok=False);key=secrets.token_bytes(32);p=P/'identifier-key.bin'
with p.open('xb') as f:f.write(key);f.flush();os.fsync(f.fileno())
p.chmod(0o600)
def mac(x):return hmac.new(key,json.dumps(x,sort_keys=True,separators=(',',':')).encode(),hashlib.sha256).hexdigest()
s=(R/'scripts/current_benchmark.py').read_text().replace("O=R/'artifacts/recovery-current-20261024/new-benchmark'", "O=R/'artifacts/closure-20261024/new-benchmark-v2'").replace('2026102418','2026102438').replace('2026102419','2026102439')
a=s.index(' for h in strata:');b=s.index(' tasks=[];truth=',a);s=s[:a]+" families=json.loads((R/'artifacts/closure-20261024/new-benchmark/FAMILIES.json').read_text())\n assert len(families)==400\n"+s[b:]
s=s.replace("digest([fam['family_id'],v,'fresh-v1'])", "mac([fam['family_id'],v,'closed-private-v2'])").replace("digest([tid,i])", "mac([tid,i])").replace("ctx='C'+digest(tid)[:18]", "ctx='controlled-world'")
s=s.replace("digest([tid,i,'mid'])", "mac([tid,i,'mid'])").replace("digest([tid,'copy'])", "mac([tid,'copy'])").replace("digest([tid,j])", "mac([tid,j])").replace("digest([tid,j,'noise'])", "mac([tid,j,'noise'])")
s=s.replace("'method_scores_read':False", "'method_scores_read':False,'private_identifier_key_sha256':'"+hashlib.sha256(key).hexdigest()+"','structure_reused_before_formal_scores':True,'context_repair':'one shared target context; no per-task lookup bucket'")
(R/'evidence/closure-20261024/NEW_GENERATOR_V2_DERIVED.py').write_text(s)
exec(compile(s,str(R/'scripts/closure_benchmark_v2.py'),'exec'),{'__name__':'__main__','__file__':str(R/'scripts/closure_benchmark_v2.py'),'mac':mac})
