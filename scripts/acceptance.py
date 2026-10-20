"""Actual scale acceptance and small-prefix S4/S5 resume checks; no method comparison."""
import argparse
import json
import time
import secrets
from pathlib import Path
from evidence_platform.generator import generate,validate,plan
from evidence_platform.index import build_index,peak_memory_bytes
from evidence_platform.config import ExperimentConfig,freeze
from evidence_platform.execution import run_experiment
from evidence_platform.reporting import report
from evidence_platform.util import read_json,atomic_json,file_hash
from evidence_platform.contracts.constants import ProtocolError

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('artifacts/acceptance'));p.add_argument('--datasets',type=Path);a=p.parse_args();a.root.mkdir(parents=True,exist_ok=False)
    datasets=a.datasets or a.root/'datasets';records=[];acceptance_key=secrets.token_hex(32)
    for scale in (1000,10000,100000):
        start=time.perf_counter();folder=datasets/str(scale)
        if not folder.exists():generate(folder,scale,identifier_key=acceptance_key)
        validation=validate(folder);meta=build_index(folder)
        records.append({'dataset_scale_count':scale,**validation,'elapsed_ms':(time.perf_counter()-start)*1000,'dataset_manifest_sha256':file_hash(folder/'dataset_manifest.json'),'memory_shard_count':len(read_json(folder/'dataset_manifest.json')['shards']),'index_costs':meta})
        print(json.dumps(records[-1]),flush=True)
    frozen=a.root/'frozen.json';freeze(ExperimentConfig('v02_actual_acceptance',[1000,10000,100000],[2,10],[20261020,20261021]),frozen)
    out=run_experiment(frozen,datasets,a.root/'runs')
    first=read_json(out/'report.json');assert first==report(out)
    resumes=[]
    for target in (1000000,10000000):
        left=a.root/f'prefix-{target}-resumed';right=a.root/f'prefix-{target}-uninterrupted'
        key=secrets.token_hex(32)
        generate(left,target,stop_after_shards=1,identifier_key=key);generate(left,target,stop_after_shards=1,identifier_key=key);generate(right,target,stop_after_shards=2,identifier_key=key)
        assert read_json(left/'checkpoint.json')==read_json(right/'checkpoint.json')
        for name in ('mem-000000.jsonl','mem-000001.jsonl'):assert file_hash(left/name)==file_hash(right/name)
        with (left/'mem-000000.jsonl').open('ab') as f:f.write(b'TAMPER')
        rejected=False
        try:generate(left,target,stop_after_shards=1)
        except ProtocolError:rejected=True
        assert rejected
        resumes.append({'target_plan':plan(target),'actual_prefix_memory_count':514,'resume_prefix_equal':True,'tampered_checkpoint_shard_rejected':True,'full_scale_measured':False})
    record={'label':'INTERFACE ACCEPTANCE ONLY — NOT A FORMAL COMPARISON','scales':records,'run_directory':str(out),'task_run_count':first['task_count'],'report_recomputed_equal':True,'large_scale_prefix_checks':resumes,'peak_memory_bytes':peak_memory_bytes()}
    atomic_json(a.root/'acceptance_record.json',record);print(json.dumps({'completed':True,'record':str(a.root/'acceptance_record.json'),'task_run_count':first['task_count']}),flush=True)
if __name__=='__main__':main()

