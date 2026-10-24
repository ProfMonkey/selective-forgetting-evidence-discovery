"""Retrospective exact-parent reproducer, not falsely dated before the repair."""
import subprocess,types,sys,json,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path('src').resolve()))
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.access import ExposureGate,encode
from evidence_platform.protocol_r3.provenance_metrics import source_metrics
parent='ca908a48a861ab704a4066fc06ebd39ddf9be9ec'
code=subprocess.check_output(['git','show',parent+':src/evidence_platform/protocol_r3/provenance_metrics.py'],text=True)
m=types.ModuleType('evidence_platform.protocol_r3._parent_provenance');m.__package__='evidence_platform.protocol_r3';exec(compile(code,'immutable-parent-provenance','exec'),m.__dict__)
a=Fact('A','r','B');z=Fact('Z','noise','Y');db=sqlite3.connect(':memory:');db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)');db.execute('INSERT INTO bodies VALUES(?,?)',('merged',encode([a,z])));g=ExposureGate(db,4);g.authorized.add('merged');g.expose_many([('merged',0,len(encode([a])))]);g.seal(['merged'])
args=(g,[],[a],Rules(),{'merged'},{a.key},{'merged':['g1','g2']})
old=m.source_metrics(*args,record_truth={'merged':[a,z]})
cert={'version':'fact-source-attribution-1','assignments':{'merged':{a.key:['g1'],z.key:['g2']}}}
new=source_metrics(*args,record_truth={'merged':[a,z]},attribution_certificate=cert,trusted_attribution_hash=digest(cert))
assert old['SC_visible_open']==1 and new['SC_visible_open']==.5
p=Path('artifacts/p0-p1-20261023/parent-source-reproducer.json')
with p.open('x') as f:json.dump({'parent_commit':parent,'scope':'RETROSPECTIVE_REPRODUCTION_ON_IMMUTABLE_PARENT','expected_fact_attributed_visible_coverage':.5,'parent_actual':old['SC_visible_open'],'fixed_actual':new['SC_visible_open'],'source_identity_unchanged':True},f,indent=2)
print(p)
