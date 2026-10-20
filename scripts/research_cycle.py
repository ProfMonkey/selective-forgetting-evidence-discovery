"""Execute four gated research batches; freeze before opening held-out tasks.

python -m scripts.research_cycle --root artifacts/research-cycle-001
Existing output is refused. All runs use the parent-owned platform interface.
"""
import argparse
import csv
import json
import subprocess
import sys
import time
from pathlib import Path
from evidence_platform.config import ExperimentConfig,freeze
from evidence_platform.execution import run_experiment,source_hash
from evidence_platform.generator import generate,validate
from evidence_platform.index import build_index
from evidence_platform.diagnostics import diagnose_dataset
from evidence_platform.research_reporting import export_run,write_csv
from evidence_platform.replay import replay_verification
from evidence_platform.util import atomic_json,read_json,file_hash,digest


def verify_archives(root,records):
    """Recheck every earlier run immediately before final acceptance.

    Per-run checks cannot detect later truncation. Never update old expected
    hashes to make a damaged archive appear valid.
    """
    from evidence_platform.audit import audit_run,audit_log_checkpoint
    checked=[]
    for record in records:
        run=Path(root)/record['run'];metadata=read_json(run/'export_manifest.json')
        for section in ('source','exports'):
            for name,expected in metadata[section].items():
                if file_hash(run/name)!=expected:raise RuntimeError('RESULT_ARCHIVE_HASH:'+str(run/name))
        checkpoint=audit_log_checkpoint(run)
        if audit_run(run)!=checkpoint['task_count']:raise RuntimeError('RESULT_ARCHIVE_TASK_COUNT')
        replay=replay_verification(run,Path(root)/record['dataset_root'])
        checked.append({'run':record['run'],'task_count':checkpoint['task_count'],
                        'replay_all_matched':replay['all_matched']})
    value={'all_matched':True,'runs':checked,'task_count':sum(r['task_count'] for r in checked)}
    atomic_json(Path(root)/'archive_integrity.json',value)
    return value

BASELINE_SHA='7c77dce73f9d440eace8e7618123bfd38f51fbdd'
VARIANTS={
    'direct':('DirectRetrievalBaseline','1.0.0',{}),
    'association':('AssociationExpansionBaseline','1.0.0',{}),
    'recursive':('RecursiveAssociationSearch','0.1.0',{}),
    'no_recursion':('RecursiveAssociationSearch','0.1.0',{'recursive':0}),
    'all_relations':('RecursiveAssociationSearch','0.1.0',{'relation_filter':0}),
}


def run_cycle(root,skip_tests=False,seed_base=20261021):
    root=Path(root).resolve();root.mkdir(parents=True,exist_ok=False)
    records=[];gates={};started=time.time()
    atomic_json(root/'plan.json',{
        'upstream_baseline':BASELINE_SHA,'source_sha256':source_hash(),
        'development':{'seed':seed_base,'scale':1000,'mode':'controlled_noise','split':'development'},
        'validation':{'seed':seed_base+1,'scale':1000,'mode':'controlled_noise','split':'validation','selection_budget':8},
        'heldout':{'seed':seed_base+2,'scale':10000,'mode':'throughput','split':'heldout_test','budgets':[4,8,16]},
        'selection':'max complete support recall, then evidence recall, then fewer opens, then fewer calls; deterministic name tie break',
        'variants':VARIANTS,'high_budget':1000,
        'interpretation':'synthetic structural study; new instances of existing templates, not new template generalization'})

    def gate(name,details):
        gates[name]={'passed':True,**details};atomic_json(root/'gates.json',gates)
        print(name+' passed',flush=True)

    def dataset(stage,size,seed,mode,purpose):
        base=root/'datasets'/stage;folder=base/str(size)
        begin=time.perf_counter();generate(folder,size,seed,generation_mode=mode,purpose=purpose)
        validate(folder);meta=build_index(folder)
        atomic_json(root/(stage+'-preprocessing.json'),{
            'dataset_manifest_sha256':file_hash(folder/'dataset_manifest.json'),
            'generation_and_index_elapsed_ms':(time.perf_counter()-begin)*1000,
            'index':meta,'shared_by_all_methods':True,
            'reproduce_exactly':'Retain dataset and private checkpoint; same seed alone is insufficient for opaque entity regeneration.'})
        return base

    def experiment(stage,label,base,size,split,budgets,purpose,mode,identity=None):
        name,version,parameters=identity or VARIANTS[label]
        config=ExperimentConfig(stage+'-'+label,[size],budgets,[20261020],
            task_split=split,method_name=name,method_version=version,method_parameters=parameters,
            dataset_purpose=purpose,dataset_mode=mode,timeout_ms=15000,query_limit_count=1000)
        frozen=root/(stage+'-'+label+'.json');freeze(config,frozen)
        out=run_experiment(frozen,base,root/'runs'/stage/label)
        replay=replay_verification(out,base)
        with (out/'tasks.jsonl').open(encoding='utf-8') as stream:
            statuses={json.loads(line)['status'] for line in stream}
        if statuses!={'completed'}:raise RuntimeError('RUN_STATUS_GATE:'+str(statuses))
        result={'stage':stage,'variant':label,'run':str(out.relative_to(root)),
                'dataset_root':str(base.relative_to(root)),'replay_all_matched':replay['all_matched'],
                'config_sha256':read_json(frozen)['config_sha256']}
        records.append(result);atomic_json(root/'run_index.json',records)
        print(stage+' '+label+' completed: '+str(read_json(out/'run_manifest.json')['actual_task_count'])+' tasks',flush=True)
        return out

    try:
        if not skip_tests:
            for label,cmd in [('tests',[sys.executable,'-m','pytest','-q']),
                              ('contract_lint',[sys.executable,'scripts/contract_lint.py'])]:
                result=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
                (root/(label+'.txt')).write_text(result.stdout,encoding='utf-8')
                if result.returncode:raise RuntimeError('PLATFORM_CHECK:'+label)
        dev=dataset('development',1000,seed_base,'controlled_noise','interface_acceptance')
        # Rerun a baseline from scratch and compare deterministic evidence/cost
        # fields; elapsed time and resource peaks are deliberately excluded.
        first=experiment('platform','direct',dev,1000,'development',[4],'interface_acceptance','controlled_noise')
        second=experiment('platform-repeat','direct',dev,1000,'development',[4],'interface_acceptance','controlled_noise')
        def signature(out):
            fields=('task_id','status','opened_memory_ids','candidate_memory_ids','evidence_recall_at_k',
                    'submitted_candidate_precision','complete_support_set_recall','ledger','verification')
            return [{k:row[k] for k in fields} for row in map(json.loads,(out/'tasks.jsonl').read_text(encoding='utf-8').splitlines())]
        if signature(first)!=signature(second):raise RuntimeError('BASELINE_REPEAT_MISMATCH')
        gate('1_platform',{'baseline_repeat_matched':True,'tests_skipped':skip_tests,
                           'audit_and_bound_replay':True,'baseline_upstream_sha':BASELINE_SHA})

        reference=diagnose_dataset(dev/'1000',root/'reference','development')
        if not reference['all_exact'] or not reference['all_labels_match']:raise RuntimeError('REFERENCE_GATE')
        high=experiment('exploration','recursive',dev,1000,'development',[1000],'interface_acceptance','controlled_noise')
        gate('2_reference_and_exploration',{'reference_task_count':reference['task_count'],
              'labels_match_independent_enumeration':True,'high_budget_run':str(high.relative_to(root)),
              'coverage_requirement':'measured, not assumed; frontier exhaustion is not a completeness certificate'})

        for label in VARIANTS:
            experiment('compression',label,dev,1000,'development',[4,8,16],'interface_acceptance','controlled_noise')
        validation=dataset('validation',1000,seed_base+1,'controlled_noise','interface_acceptance')
        scores=[]
        for label in ('recursive','no_recursion','all_relations'):
            out=experiment('selection',label,validation,1000,'validation',[8],'interface_acceptance','controlled_noise')
            group=next(g for g in read_json(out/'report.json')['groups'] if set(g['group'])=={'scale','k'})
            scores.append({'variant':label,'support_set_recall':group['complete_support_set_recall'],
                           'evidence_recall':group['evidence_recall_at_k'],'opens':group['opened_unique_count_mean'],
                           'calls':group['retrieval_call_count_mean']})
        winner=sorted(scores,key=lambda s:(-s['support_set_recall'],-s['evidence_recall'],s['opens'],s['calls'],s['variant']))[0]['variant']
        frozen_source=source_hash()
        atomic_json(root/'method_freeze.json',{'selected_variant':winner,'identity':VARIANTS[winner],
            'validation_scores':scores,'source_sha256':frozen_source,'test_not_run_yet':True,
            'heldout_plan_sha256':file_hash(root/'plan.json')})
        gate('3_trace_and_compression',{'single_factor_ablations':['recursive=0','relation_filter=0'],
                                      'selected_variant':winner,'selection_split':'validation'})

        test=dataset('heldout',10000,seed_base+2,'throughput','method_evaluation')
        for label in ('direct','association','selected'):
            if source_hash()!=frozen_source:raise RuntimeError('FROZEN_SOURCE_CHANGED')
            experiment('heldout',label,test,10000,'heldout_test',[4,8,16],
                       'method_evaluation','throughput',VARIANTS[winner] if label=='selected' else None)
        if source_hash()!=frozen_source:raise RuntimeError('FROZEN_SOURCE_CHANGED')
        gate('4_independent_test',{'new_dataset_seed':seed_base+2,'source_unchanged':True,
                                 'all_runs_bound_replayed':True,'no_test_based_selection':True})
        verify_archives(root,records)
        aggregate(root,records)
        atomic_json(root/'completion.json',{'status':'completed','gates':gates,
                    'elapsed_seconds':time.time()-started,'run_count':len(records)})
        return root
    except BaseException as error:
        atomic_json(root/'cycle_failure.json',{'type':type(error).__name__,'error':str(error),'passed_gates':gates})
        raise


def aggregate(root,records):
    rows=[];cases=[]
    for record in records:
        for name,target in [('metrics.csv',rows),('cases.csv',cases)]:
            with (root/record['run']/name).open(encoding='utf-8-sig',newline='') as stream:
                target.extend({'stage':record['stage'],'variant':record['variant'],
                               'run':record['run'],**row} for row in csv.DictReader(stream))
    write_csv(root/'all_metrics.csv',rows);write_csv(root/'all_cases.csv',cases)
    selected=read_json(root/'method_freeze.json')['selected_variant']
    lines=['# 四批研究执行报告','',f'验证集选择：{selected}。保留基线实现，所有任务从空访问状态重新运行。',
           '全量诊断只用于开发集。独立测试是新 seed 与实体实例，仍沿用既有十二类模板。',
           '', '| 阶段 | 方法 | K | 有定义召回的任务数 | 证据召回 | 完整支持集召回 | 精度 | 正文均值 | 查询均值 |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for row in rows:
        if row['group_kind']!='scale,k' or row['stage'] in ('platform','platform-repeat','selection'):continue
        lines.append('| '+' | '.join(str(v) for v in (row['stage'],row['variant'],row['k'],
                     row['recall_denominator_count'],row['evidence_recall_at_k'],
                     row['complete_support_set_recall'],row['submitted_candidate_precision'],
                     row['opened_unique_count_mean'],row['retrieval_call_count_mean']))+' |')
    lines+=['','解释与限制：',
            '- 召回为空的负例单独评估，不能当作零召回并入均值。',
            '- 正向支持覆盖、否定证据、最终验证结果分别报告；contradiction 的召回满分不保证验证成功。',
            '- alternative 与 redundant 当前采用相同结构，不能当作两种独立机制的实证。',
            '- 这里只独立消融递归与关系线索筛选；端点拆分、轮转、补位共同构成诊断搜索器，未声称各自效果已隔离。',
            '- 高预算搜索可能提前耗尽可见前沿；不代表访问了全部正文或找齐证据。',
            '- trace.csv 的导航角色是事后轨迹说明，不是必要性或因果证明。',
            '- 完整动作保存在 events.jsonl；每个 run 的 summary.md、cases.csv、trace.csv 可追溯。',
            '- 此轮只覆盖 1k 开发/验证与 10k 测试，单个数据 seed；没有大规模性能或统计显著性结论。',
            '- 数据生成与索引成本见 *-preprocessing.json；全量诊断成本见 reference/reference.json，不计入在线方法收益。',
            '- 同覆盖成本只在离散实测预算点比较，见 coverage_cost.csv，不插值也不推断未测预算。',
            '- 若结果暴露问题，另起开发轮次；本轮测试集不得再次作为独立测试集。']
    (root/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    cost=[]
    for stage in ('compression','heldout'):
        groups=[r for r in rows if r['stage']==stage and r['group_kind']=='scale,k']
        for variant in sorted({r['variant'] for r in groups}):
            available=[r for r in groups if r['variant']==variant]
            for threshold in (.25,.5,.75,1.):
                eligible=[r for r in available if r['complete_support_set_recall'] and float(r['complete_support_set_recall'])>=threshold]
                best=min(eligible,key=lambda r:float(r['opened_unique_count_mean'])) if eligible else None
                cost.append({'stage':stage,'variant':variant,'support_recall_threshold':threshold,
                             'min_observed_open_mean':best['opened_unique_count_mean'] if best else None,
                             'budget':best['k'] if best else None,'status':'reached' if best else 'not_reached_at_tested_budgets'})
    write_csv(root/'coverage_cost.csv',cost)
    atomic_json(root/'results_manifest.json',{name:file_hash(root/name) for name in
        ('plan.json','method_freeze.json','run_index.json','gates.json','all_metrics.csv','all_cases.csv','coverage_cost.csv','REPORT.md')})


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--skip-tests',action='store_true',help='record explicitly; only when checks have already been run')
    parser.add_argument('--seed-base',type=int,default=20261021,help='development seed; validation and held-out use +1 and +2')
    args=parser.parse_args();print(run_cycle(args.root,args.skip_tests,args.seed_base))

if __name__=='__main__':main()
