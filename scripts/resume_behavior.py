"""Continue only frozen scale tests after an interrupted dataset preparation.
Never changes selection or rereads heldout results to tune a policy.
"""
import argparse,time,uuid,zipfile
from pathlib import Path
from evidence_platform.util import read_json,atomic_json,file_hash
from evidence_platform.execution import source_hash
from evidence_platform.config import ExperimentConfig,freeze
from evidence_platform.controlled_generator import generate_controlled,MODE
from evidence_platform.generator import validate
from evidence_platform.index import build_index
from evidence_platform.prefix_evaluation import evaluate_run
from evidence_platform.research_reporting import write_csv
from scripts.chunked_execution import run_experiment
from scripts.spindle_cycle import PROTOCOL,reference,verify_extra
from scripts.research_cycle import verify_archives
from scripts.behavior_cycle import actions,summarize,CONTROLS,SEEDS

def run(root):
    root=Path(root).resolve();records=read_json(root/'run_index.json');frozen=read_json(root/'method_freeze.json');gates=read_json(root/'gates.json');start=time.time()
    if source_hash()!=frozen['source_sha256']:raise RuntimeError('FROZEN_SOURCE_CHANGED')
    verify_extra(root,records);verify_archives(root,records)
    metrics=[];thresholds=[]
    for rec in records:
        rs,ts=evaluate_run(root/rec['run'])
        meta={k:rec[k] for k in ('stage','variant','seed','condition')}
        metrics.extend({**meta,**r} for r in rs);thresholds.extend({**meta,**r} for r in ts)
    session=uuid.uuid4().hex;seed=SEEDS[0];key=read_json(root/'datasets'/f'{seed}-stress'/'10000'/'checkpoint.json')['private_identifier_key'];base=root/'datasets'/('scale-recovery-'+session)
    original_core=read_json(root/'datasets'/f'{seed}-stress'/'10000'/'dataset_manifest.json')['independent_variables']['core_sha256']
    cells={'A_baseline':{},'B_stop':frozen['stop_parameters'],'C_schedule':frozen['schedule_parameters'],'D_joint':{**frozen['stop_parameters'],**frozen['schedule_parameters']}}
    atomic_json(root/'recovery.json',{'original_failure':read_json(root/'failure.json'),'scope':'Original failed preparation retained and excluded. Fresh unique scale directory, same seed/key/core/parameters. No tuning or search-code change. All prior runs hash/replay checked before continuing.','session':session,'source_sha256':source_hash()})
    for size in (100000,1000000):
        folder=base/str(size);returned=generate_controlled(folder,size,seed,key,CONTROLS['stress'])
        if read_json(folder/'dataset_manifest.json')!=returned:raise RuntimeError('GENERATOR_MANIFEST_REPLACED')
        validate(folder);build_index(folder,PROTOCOL);reference(folder,root/f'recovery-reference-{size}.json')
        if read_json(folder/'dataset_manifest.json')['independent_variables']['core_sha256']!=original_core:raise RuntimeError('SCALE_CORE_CHANGED')
        print(f'dataset {size} complete, hash/index/reference checked',flush=True)
        for label,params in cells.items():
            config=ExperimentConfig(f'scale-{size}-{label}',[size],[8,16,512],[42],task_split='heldout_test',method_name='AdaptiveSpindleSearch',method_version='0.2.0',method_parameters={'bridge_priority':0,**params},dataset_mode=MODE,dataset_purpose='interface_acceptance',timeout_ms=30000,query_limit_count=1000,index_protocol=PROTOCOL)
            cfg=root/'configs'/f'recovered-scale-{size}-{label}.json';freeze(config,cfg)
            out=run_experiment(cfg,base,root/'runs'/'scale'/label);rs,ts=evaluate_run(out)
            if any(r['status']!='completed' for r in rs):raise RuntimeError('TASK_STATUS')
            actions(out,label);seal=root/'sealed_runs'/f'{out.name}.zip'
            with zipfile.ZipFile(seal,'x',zipfile.ZIP_DEFLATED) as z:
                for p in sorted(out.rglob('*')):
                    if p.is_file():z.write(p,str(p.relative_to(out)))
            rec={'stage':'scale','variant':label,'seed':seed,'condition':'stress','scale':size,'run':str(out.relative_to(root)),'dataset_root':str(base.relative_to(root)),'config':str(cfg.relative_to(root)),'sealed_archive':str(seal.relative_to(root)),'sealed_sha256':file_hash(seal)}
            records.append(rec);atomic_json(root/'run_index.json',records);meta={k:rec[k] for k in ('stage','variant','seed','condition')}
            metrics.extend({**meta,**r} for r in rs);thresholds.extend({**meta,**r} for r in ts)
            write_csv(root/'metrics.csv',metrics);write_csv(root/'threshold_costs.csv',thresholds)
            print(f'scale {size} {label}: {len(rs)} checked',flush=True)
        verify_extra(root,records);verify_archives(root,records)
        print(f'scale {size}: all archives and dataset-bound replay passed',flush=True)
    old=read_json(root/'protocol.json')['old_method_hashes']
    if any(file_hash(Path('src/evidence_platform/methods')/n)!=h for n,h in old.items()):raise RuntimeError('OLD_METHOD_CHANGED')
    gates['5_independent_test_and_scale']={'passed':True,'maximum_database_size':1000000,'seeds':2,'all_replayed':True,'scale_recovered':True};atomic_json(root/'gates.json',gates)
    summarize(root,metrics,thresholds,records)
    atomic_json(root/'completion.json',{'status':'completed_after_recovery','run_count':len(records),'task_budget_records':len(metrics),'source_sha256':source_hash(),'maximum_scale':1000000,'recovery_elapsed_seconds':time.time()-start,'gates':gates,'failed_preparation_excluded':True})
    print('ALL SIX BATCHES COMPLETED',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root');a=p.parse_args();run(a.root)
