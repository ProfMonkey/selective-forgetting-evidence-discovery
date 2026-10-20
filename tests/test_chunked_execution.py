import json
from evidence_platform.generator import generate
from evidence_platform.index import build_index
from evidence_platform.config import ExperimentConfig,freeze
from evidence_platform.replay import replay_verification
from evidence_platform.audit import audit_log_checkpoint
from evidence_platform.util import read_json,file_hash
from scripts.chunked_execution import run_experiment


def test_immutable_task_bundles_and_final_stream_replay(tmp_path):
    data=tmp_path/'datasets';generate(data/'1000',1000,43,identifier_key='b'*64);build_index(data/'1000')
    conf=ExperimentConfig('atomic-writer',[1000],[4],[43],task_split='development',
        method_name='SpindleSearch',method_version='0.1.0',timeout_ms=15000)
    frozen=tmp_path/'config.json';freeze(conf,frozen)
    out=run_experiment(frozen,data,tmp_path/'runs')
    manifest=read_json(out/'bundle_manifest.json')
    assert manifest['task_count']==12
    for name,h in manifest['bundles'].items():assert file_hash(out/'task_bundles'/name)==h
    reconstructed=b''.join(__import__('evidence_platform.util',fromlist=['canonical']).canonical(
        json.loads(p.read_text())['task']) for p in sorted((out/'task_bundles').iterdir()))
    assert reconstructed==(out/'tasks.jsonl').read_bytes()
    assert audit_log_checkpoint(out)['task_count']==12
    assert replay_verification(out,data)['all_matched']
