"""v0.2.2 report/persistence acceptance, kept separate from historical v0.2.0 runs."""
import argparse
import json
import time
import secrets
from pathlib import Path
from evidence_platform.generator import generate,validate,plan
from evidence_platform.index import build_index,peak_memory_bytes
from evidence_platform.dataset_audit import measure_competition
from evidence_platform.config import ExperimentConfig,freeze
from evidence_platform.execution import run_experiment,source_hash
from evidence_platform.reporting import report
from evidence_platform.replay import replay_verification
from evidence_platform.util import read_json,atomic_json,file_hash
from evidence_platform.contracts.constants import ProtocolError

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();a.root.mkdir(parents=True,exist_ok=False)
    datasets=a.root/'datasets';scales=[];competition=[];acceptance_key=secrets.token_hex(32)
    for scale in (1000,10000,100000):
        start=time.perf_counter();folder=datasets/str(scale)
        generate(folder,scale,identifier_key=acceptance_key);valid=validate(folder);meta=build_index(folder)
        comp=measure_competition(folder);atomic_json(folder/'competition_audit.json',comp);competition.append(comp)
        record={'dataset_scale_count':scale,**valid,'elapsed_ms':(time.perf_counter()-start)*1000,
                'dataset_manifest_sha256':file_hash(folder/'dataset_manifest.json'),'index_costs':meta,'split_audit':read_json(folder/'split_audit.json')}
        scales.append(record);print(json.dumps({'scale':scale,'generated_and_indexed':True,'task_count':valid['task_count']}),flush=True)
    run_records=[];trajectories=[]
    for name in ('DummySearchMethod','TailAcceptanceStub'):
        frozen=a.root/(name+'-frozen.json')
        config=ExperimentConfig('v022_interface_acceptance',[1000,10000,100000],[2,10],[20261020],method_name=name)
        freeze(config,frozen);out=run_experiment(frozen,datasets,a.root/'runs')
        first=read_json(out/'report.json');assert first==report(out)
        replay=replay_verification(out,datasets)
        run_records.append({'method_name':name,'run_directory':str(out),'task_count':first['task_count'],'statistics_recomputed_equal':True,'verification_replay':replay})
        # Compare behavior only, never aggregate or rank acceptance scores across stubs.
        with (out/'tasks.jsonl').open() as f:
            trajectories.append({(r['dataset_scale_count'],r['open_budget_count'],r['seed'],r['task_id']):r['opened_memory_ids'] for r in map(json.loads,f)})
        print(json.dumps(run_records[-1]),flush=True)
    changed=sum(v!=trajectories[1][k] for k,v in trajectories[0].items());assert changed>0
    resumes=[]
    for target in (1000000,10000000):
        left=a.root/f'prefix-{target}-resumed';right=a.root/f'prefix-{target}-uninterrupted'
        key=secrets.token_hex(32)
        generate(left,target,stop_after_shards=1,identifier_key=key);generate(left,target,stop_after_shards=1,identifier_key=key);generate(right,target,stop_after_shards=2,identifier_key=key)
        assert read_json(left/'checkpoint.json')==read_json(right/'checkpoint.json')
        for name in ('mem-000000.jsonl','mem-000001.jsonl'):assert file_hash(left/name)==file_hash(right/name)
        with (left/'mem-000000.jsonl').open('ab') as f:f.write(b'TAMPER')
        try:generate(left,target,stop_after_shards=1)
        except ProtocolError:pass
        else:raise AssertionError('tampered shard accepted')
        resumes.append({'target_plan':plan(target),'prefix_memory_count':514,'resume_hash_equal':True,'tamper_rejected':True,'full_scale_measured':False})
    controlled=[];controlled_key=secrets.token_hex(32)
    for scale in (1000,10000,100000):
        folder=a.root/'controlled-noise'/str(scale);generate(folder,scale,generation_mode='controlled_noise',identifier_key=controlled_key);validate(folder);build_index(folder)
        measure=measure_competition(folder);atomic_json(folder/'competition_audit.json',measure);controlled.append(measure)
    fixed=controlled[0]['public_endpoint_matching_record_counts']
    for measurement in controlled[1:]:
        later=measurement['public_endpoint_matching_record_counts']
        assert fixed.keys()==later.keys() and all(later[k]>fixed[k] for k in fixed)
    first=competition[0]['public_endpoint_matching_record_counts']
    unchanged=[all(later['public_endpoint_matching_record_counts'][k]==n for k,n in first.items()) for later in competition[1:]]
    record={'label':'INTERFACE / SYSTEM-THROUGHPUT ACCEPTANCE ONLY; NO METHOD RANKING','source_sha256':source_hash(),
        'scales':scales,'runs':run_records,'task_run_count':sum(r['task_count'] for r in run_records),
        'method_switch_changed_trajectory_count':changed,'throughput_shared_tasks_local_competition_unchanged':unchanged,
        'throughput_competition':competition,'controlled_noise_competition':controlled,
        'large_scale_prefix_checks':resumes,'peak_memory_bytes':peak_memory_bytes(),
        'seed_claim':'Acceptance stubs do not use random seeds. No stochastic robustness claim.'}
    atomic_json(a.root/'acceptance_record.json',record)
    print(json.dumps({'completed':True,'task_run_count':record['task_run_count'],'record':str(a.root/'acceptance_record.json')}),flush=True)
if __name__=='__main__':main()

