from pathlib import Path
import sys,json,sqlite3
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.baselines import PublicInput,LexicalSearch
from evidence_platform.protocol_r3.pipeline import execute
out=ROOT/'artifacts/recovery-current-20261024/ambiguity-control';out.mkdir(exist_ok=False);a=Fact('A','link','B',1,0,1);b=Fact('A','link','C',1,0,1);rules=Rules();m={'version':'public-interpretations-1','parser_version':'explicit-two-controlled-alternatives','adjudication_reason':'Unresolved declared alternatives; no selection','alternatives':[{'id':'one','goals':[a.__dict__]},{'id':'two','goals':[b.__dict__]}]};identity={'task_id':'new-ambiguity-control-20261024','run_id':'new-ambiguity-control-20261024','method':'bm25','config_hash':digest('probe'),'data_hash':digest('no-body-access'),'protocol_hash':rules.fingerprint};ref={'split':'development'}
r=execute(sqlite3.connect(':memory:'),PublicInput('new-ambiguity-control-20261024','new-ambiguity-control-20261024',('A','B')),[a],rules,LexicalSearch(),16,0,identity,ref,str(out/'events.jsonl'),public_interpretations=m);assert r['status']=='BLOCKED_AMBIGUOUS_TARGET' and r['metrics'] is None;(out/'RESULT.json').write_text(json.dumps(r,indent=2));print(r['status'])
