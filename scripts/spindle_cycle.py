"""Five-batch research through one million records, frozen policies and gates.

python -m scripts.spindle_cycle --root artifacts/spindle-cycle-001
"""
import argparse
import csv
import json
import secrets
import shutil
import zipfile
import statistics
import subprocess
import sys
import time
from pathlib import Path
from evidence_platform.config import ExperimentConfig,freeze
from evidence_platform.contracts.schemas import IndexProtocol
from evidence_platform.controlled_generator import generate_controlled,MODE,DEFAULT,core
from evidence_platform.generator import validate
from evidence_platform.index import build_index,peak_memory_bytes
from evidence_platform.execution import source_hash
from scripts.chunked_execution import run_experiment
from evidence_platform.storage import ShardedMemoryStore
from evidence_platform.verifier import parse_facts
from evidence_platform.diagnostics import minimal_supports
from evidence_platform.prefix_evaluation import evaluate_run
from evidence_platform.research_reporting import write_csv
from evidence_platform.util import atomic_json,file_hash,read_json,digest
from scripts.research_cycle import verify_archives

METHODS={
 'direct':('DirectRetrievalBaseline','1.0.0',{}),
 'association':('AssociationExpansionBaseline','1.0.0',{}),
 'recursive':('RecursiveAssociationSearch','0.1.0',{}),
 'spindle':('SpindleSearch','0.1.0',{}),
 'no_bridge':('SpindleSearch','0.1.0',{'bridge_priority':0}),
 'undirected':('SpindleSearch','0.1.0',{'directional':0}),
 'skip_first':('SpindleSearch','0.1.0',{'blocked_open_ordinal':1}),
}
CONTROLS={'base':{},'interference':{'competitors':64},'long_path':{'length':6},
          'more_paths':{'paths':3},'more_branches':{'branches':3},
          'extra_cycle':{'extra_cycle':1},'duplicate':{'duplicate':1}}
PROTOCOL=IndexProtocol(max_offset_count=1000000)
OLD_FILES=('direct_retrieval.py','association_expansion.py','recursive_association.py')


def reference(folder,out):
    start=time.perf_counter();store=ShardedMemoryStore(folder);cases=[]
    try:
        # Full streaming validation binds every body; independent enumeration
        # then checks the small declared components, with a hard cap and no fallback.
        validation=validate(folder)
        checkpoint=read_json(folder/'checkpoint.json');control=read_json(folder/'control.json')
        expected,tasks,certificate=core(store.manifest.seed,checkpoint['private_identifier_key'],control)
        for row in expected.values():
            if store.get(row.memory_id)!=row:raise RuntimeError('CONTROL_CORE_BINDING')
        for task in tasks:
            t=store.truth(task.public.task_id)
            records=[store.get(mid) for mid in t.related_memory_ids]
            positive=[r for r in records if any(rel in ('link','alias','inverse_link') and a!=b for a,rel,b in parse_facts([r]))]
            result=minimal_supports(positive,t.goal_edges,18)
            if result['status']!='exact' or result['minimal_supports']!=sorted(sorted(s) for s in t.supports):raise RuntimeError('INDEPENDENT_SUPPORT_GATE:'+t.task_id)
            cases.append({'task_id':t.task_id,'kind':t.tags['interference'],'split':task.split,**result,'labels_match':True})
        value={'all_exact':True,'all_labels_match':True,'task_count':len(cases),
            'full_streaming_validation':validation,'core_bound_record_count':len(expected),
            'certificate_sha256':file_hash(folder/'support_certificate.json'),
            'scope':'exact under declared synthetic grammar: disjoint chains, dead branches/cycles, noninferential noise. Independent subset checks within each structurally isolated task; not natural-language completeness.',
            'elapsed_ms':(time.perf_counter()-start)*1000,'cases':cases}
        atomic_json(out,value);return value
    finally:store.close()


def run(root,skip_tests=False,reuse_datasets=None):
    root=Path(root).resolve();root.mkdir(parents=True,exist_ok=False);started=time.time()
    records=[];all_metrics=[];all_thresholds=[];gates={}
    old={n:file_hash(Path('src/evidence_platform/methods')/n) for n in OLD_FILES}
    frozen_source=source_hash();private_key=secrets.token_hex(32);seed=20261040
    reuse_datasets=Path(reuse_datasets).resolve() if reuse_datasets else None
    if reuse_datasets:
        private_key=read_json(reuse_datasets/'datasets/base/10000/checkpoint.json')['private_identifier_key']
    # Same core across scale; disjoint development/validation/test entities in each.
    atomic_json(root/'plan.json',{'base_remote_commit':'80a472dfcb8414b467ef554e8c11dd1ade70241e',
        'scales':[10000,100000,1000000],'controls':CONTROLS,'seed':seed,
        'methods':METHODS,'base_controls':DEFAULT,'high_budget':512,'budgets':[4,8,16,512],
        'timeout_ms':30000,'query_limit':1000,'index_protocol':PROTOCOL.to_dict(),
        'recursive_unchanged_guards':{'calls':200,'depth':32,'offset':1000},
        'spindle_guards':{'calls':1000,'depth':32,'offset':1000},
        'selection':'validation only: max mean support recall at K8/16, evidence recall, fewer opens, fewer retrieval calls, name',
        'source_sha256':frozen_source,'old_method_hashes':old,
        'scale_interpretation':'real full corpora and indexes; fixed 108 core tasks; 36 heldout tasks at each scale, not one million tasks',
        'memory_limit':'host bounded by environment; observed worker peak recorded, no new hard memory quota',
        'stopping':'no true recall feedback; high budget is resource-bounded, not unlimited'})
    def gate(name,**details):
        gates[name]={'passed':True,**details};atomic_json(root/'gates.json',gates);print(name+' passed',flush=True)
    def dataset(label,size,changes):
        base=root/'datasets'/label;folder=base/str(size)
        begin=time.perf_counter()
        existing=reuse_datasets/'datasets'/label/str(size) if reuse_datasets else None
        if existing is not None and existing.exists():
            shutil.copytree(existing,folder)
            if read_json(folder/'control.json')!={**DEFAULT,**changes}:raise RuntimeError('REUSE_CONTROL_MISMATCH')
            validate(folder);index=read_json(folder/'index_manifest.json')
            if index['protocol']!=PROTOCOL.to_dict():raise RuntimeError('REUSE_PROTOCOL_MISMATCH')
        else:
            generate_controlled(folder,size,seed,private_key,changes)
            validate(folder);index=build_index(folder,PROTOCOL)
        ref=reference(folder,root/(label+f'-{size}-reference.json'))
        atomic_json(root/(label+f'-{size}-preprocessing.json'),{'total_elapsed_ms':(time.perf_counter()-begin)*1000,
            'index':index,'peak_memory_bytes':peak_memory_bytes(),'shared_by_all_methods':True,
            'reused_data_and_index':bool(existing is not None and existing.exists()),
            'elapsed_scope':'copy plus validation/reference when reused; original generation and index times remain separately recorded' if existing is not None and existing.exists() else 'fresh generation, validation, index, reference',
            'generation_cost':read_json(folder/'generation_cost.json'),'reference_elapsed_ms':ref['elapsed_ms']})
        print(f'dataset {label} {size}: full validation/index/reference passed',flush=True)
        return base
    def experiment(stage,label,base,size,split,budgets,identity=None):
        if source_hash()!=frozen_source:raise RuntimeError('FROZEN_SOURCE_CHANGED')
        name,version,parameters=identity or METHODS[label]
        config=ExperimentConfig(f'{stage}-{label}-{size}',[size],budgets,[20261020],task_split=split,
            method_name=name,method_version=version,method_parameters=parameters,
            dataset_purpose='interface_acceptance',dataset_mode=MODE,timeout_ms=30000,
            query_limit_count=1000,index_protocol=PROTOCOL)
        configfile=root/'configs'/f'{stage}-{label}-{size}.json';configfile.parent.mkdir(exist_ok=True);freeze(config,configfile)
        out=run_experiment(configfile,base,root/'runs'/stage/label)
        rows,threshold=evaluate_run(out)
        # Resource truncations are valid observations; crashes and illegal access are not.
        unexpected=[r for r in rows if r['status'] in ('crash','illegal_access')]
        if unexpected:raise RuntimeError('UNEXPECTED_TASK_STATUS:'+str(unexpected[:1]))
        item={'stage':stage,'variant':label,'run':str(out.relative_to(root)),
              'dataset_root':str(base.relative_to(root)),'config':str(configfile.relative_to(root))}
        seal=root/'sealed_runs'/(out.name+'.zip');seal.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(seal.with_suffix('.tmp'),'x',zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(out.rglob('*')):
                if path.is_file():archive.write(path,str(path.relative_to(out)))
        seal.with_suffix('.tmp').replace(seal)
        item['sealed_archive']=str(seal.relative_to(root));item['sealed_sha256']=file_hash(seal)
        records.append(item);atomic_json(root/'run_index.json',records)
        for r in rows:all_metrics.append({'stage':stage,'variant':label,'run':item['run'],**r})
        for r in threshold:all_thresholds.append({'stage':stage,'variant':label,'run':item['run'],**r})
        write_csv(root/'metrics.csv',all_metrics);write_csv(root/'threshold_costs.csv',all_thresholds)
        print(f'{stage} {label} {size}: {len(rows)} tasks archived',flush=True)
        return rows,out
    try:
        if not skip_tests:
            for name,command in [('tests',[sys.executable,'-m','pytest','-q']),('contract_lint',[sys.executable,'scripts/contract_lint.py'])]:
                result=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
                (root/(name+'.txt')).write_text(result.stdout)
                if result.returncode:raise RuntimeError('TEST_GATE:'+name)
        base=dataset('base',10000,{})
        repeat=[]
        for stage in ('repeat-a','repeat-b'):
            rows,out=experiment(stage,'direct',base,10000,'development',[8]);repeat.append(read_json(out/'report.json'))
        stable=lambda r:[{k:v for k,v in g.items() if not k.startswith(('elapsed_','worker_peak_'))} for g in r['groups']]
        if stable(repeat[0])!=stable(repeat[1]):raise RuntimeError('BASELINE_REPEAT')
        gate('1_platform_and_data',tests_skipped=skip_tests,baseline_repeat=True,independent_reference=True)
        gate('2_method_definition',method_count=4,old_hashes_unchanged=old,spindle_version='0.1.0')
        for method in ('direct','association','recursive','spindle'):
            experiment('development',method,base,10000,'development',[4,8,16,512])
        for condition,change in CONTROLS.items():
            if condition=='base':continue
            controlled=dataset(condition,10000,change)
            for method in ('direct','association','recursive','spindle'):
                experiment('control-'+condition,method,controlled,10000,'development',[512])
        gate('3_high_budget_and_prefixes',thresholds=[.25,.5,.75,.9,1.],truth_feedback=False)
        # These are predeclared single changes, not post-test retuning.
        for method in ('no_bridge','undirected','skip_first'):
            experiment('ablation',method,base,10000,'development',[8,16])
        scores=[]
        for method in ('spindle','no_bridge','undirected'):
            rows,_=experiment('validation',method,base,10000,'validation',[8,16])
            positive=[r for r in rows if r['support_set_recall'] is not None]
            scores.append({'variant':method,'support':statistics.mean(r['support_set_recall'] for r in positive),
                'evidence':statistics.mean(r['evidence_recall'] for r in positive),
                'opens':statistics.mean(r['opens'] for r in rows),'calls':statistics.mean(r['retrieval_calls'] for r in rows)})
        winner=sorted(scores,key=lambda r:(-r['support'],-r['evidence'],r['opens'],r['calls'],r['variant']))[0]['variant']
        chosen=METHODS[winner]
        atomic_json(root/'method_freeze.json',{'selected_variant':winner,'identity':chosen,
            'scores':scores,'source_sha256':frozen_source,'test_not_run_yet':True,
            'old_method_hashes':old,'selection_rule':read_json(root/'plan.json')['selection']})
        gate('4_diagnosis_compression_and_freeze',single_factor_reruns=['bridge_priority=0','directional=0','blocked_open_ordinal=1'],selected_variant=winner)
        core_hash=None
        for size in (10000,100000,1000000):
            if size!=10000:base=dataset('base',size,{})
            current=read_json(base/str(size)/'dataset_manifest.json')['independent_variables']['core_sha256']
            if core_hash is None:core_hash=current
            if current!=core_hash:raise RuntimeError('SCALE_CORE_CHANGED')
            for method in ('direct','association','recursive','spindle'):
                experiment('heldout',method,base,size,'heldout_test',[4,8,16,512],chosen if method=='spindle' else None)
            # Reconcile the entire history before advancing the next scale.
            verify_archives(root,records)
            gate('5_scale_'+str(size),core_unchanged=True,full_corpus_count=size,heldout_tasks_per_method_budget=36,
                 replay_all_matched=True,policy_unchanged=True)
        for name,h in old.items():
            if file_hash(Path('src/evidence_platform/methods')/name)!=h:raise RuntimeError('OLD_METHOD_CHANGED')
        verify_extra(root,records)
        summarize(root,all_metrics,all_thresholds,records)
        atomic_json(root/'completion.json',{'status':'completed','maximum_scale':1000000,
            'valid_task_count':len(all_metrics),'run_count':len(records),'elapsed_seconds':time.time()-started,
            'source_sha256':frozen_source,'gates':gates,'all_archives_replayed':True})
        return root
    except BaseException as exc:
        atomic_json(root/'failure.json',{'type':type(exc).__name__,'error':str(exc),'passed_gates':gates})
        raise


def verify_extra(root,records):
    checked=[]
    for record in records:
        folder=root/record['run'];m=read_json(folder/'prefix_manifest.json')
        bundles=read_json(folder/'bundle_manifest.json')
        for name,h in bundles['bundles'].items():
            if file_hash(folder/'task_bundles'/name)!=h:raise RuntimeError('TASK_BUNDLE_HASH')
        if record.get('sealed_archive') and file_hash(root/record['sealed_archive'])!=record['sealed_sha256']:raise RuntimeError('SEALED_ARCHIVE_HASH')
        for section in ('source','exports'):
            for name,h in m[section].items():
                if file_hash(folder/name)!=h:raise RuntimeError('PREFIX_EXPORT_HASH:'+str(folder/name))
        checked.append(record['run'])
    atomic_json(root/'prefix_integrity.json',{'all_matched':True,'runs':checked})


def summarize(root,metrics,thresholds,records):
    groups=[]
    for stage,variant,scale,budget in sorted({(r['stage'],r['variant'],r['scale'],r['budget']) for r in metrics}):
        rows=[r for r in metrics if (r['stage'],r['variant'],r['scale'],r['budget'])==(stage,variant,scale,budget)]
        positive=[r for r in rows if r['support_set_recall'] is not None]
        high=[r for r in thresholds if (r['stage'],r['variant'],r['scale'],r['budget'])==(stage,variant,scale,budget) and r['metric']=='support_set_recall' and r['threshold']==1.]
        reached=[r for r in high if r['status']=='reached']
        groups.append({'stage':stage,'variant':variant,'scale':scale,'budget':budget,'task_count':len(rows),
            'recall_denominator':len(positive),'evidence_recall':statistics.mean(r['evidence_recall'] for r in positive),
            'support_set_recall':statistics.mean(r['support_set_recall'] for r in positive),
            'opens_mean':statistics.mean(r['opens'] for r in rows),'calls_mean':statistics.mean(r['retrieval_calls'] for r in rows),
            'elapsed_ms_mean':statistics.mean(r['elapsed_ms'] for r in rows),
            'worker_peak_max':max(r['worker_peak_bytes'] for r in rows),
            'full_support_reached_count':len(reached),'full_support_defined_count':len(positive),
            'first_full_opens_mean_reached_only':statistics.mean(r['first_opens'] for r in reached) if reached else None,
            'excess_opens_mean_reached_only':statistics.mean(r['excess_opens'] for r in reached) if reached else None,
            'noncompleted_count':sum(r['status']!='completed' for r in rows)})
    write_csv(root/'group_metrics.csv',groups)
    write_csv(root/'unreached.csv',[r for r in thresholds if r['status']=='not_reached' and r['threshold']==1.])
    lines=['# 四种搜索方法：高预算诊断、纺锤体验证与预算压缩','',
        '范围：完整生成并建立 1 万、10 万、100 万条数据库；固定 108 个核心任务，每个拆分 36 个。',
        '所有检索仅见 ID 与分数，正文必须合法打开。原三种方法文件保持不变。',
        '实验为可控结构机制研究，模式单独标记；不是自然语言表现或百万任务评估。','',
        '## 独立测试结果','',
        '| 规模 | 方法 | K | 证据召回 | 支持集召回 | 正文均值 | 检索均值 | 达到完整支持覆盖/正例 |',
        '|---:|---|---:|---:|---:|---:|---:|---:|']
    for r in groups:
        if r['stage']=='heldout':
            lines.append(f"|{r['scale']}|{r['variant']}|{r['budget']}|{r['evidence_recall']:.4f}|{r['support_set_recall']:.4f}|{r['opens_mean']:.2f}|{r['calls_mean']:.2f}|{r['full_support_reached_count']}/{r['full_support_defined_count']}|")
    lines+=['','## 如何解读','',
        '- 两种成本分别比较：固定 K 的独立运行，以及同一高预算轨迹的首次达标前缀。Association 的 K 改变种子数，不能用高预算前缀替代低预算重跑。',
        '- 正例与负例分母分开；完整支持集召回是所有标注最小支持集合的覆盖比例，不是只找到任一条路径。',
        '- 指标以实际合法打开 O 的逐前缀和最终提交 C 分别计算；所有完成方法均提交全部 O。资源截断前缀是观察结果，正式状态评分另见原平台报告。',
        '- 前沿耗尽不构成证据完备性证明，100% 只相对于独立核查过的合成参考集。',
        '- 三种旧规则原样保留。递归调用上限仍为200、深度32、偏移1000；纺锤体调用上限1000，深度32、偏移1000。平台统一允许最大偏移100万，本轮数据的局部候选数通常较小。不同内部上限不能隐藏，见停止原因。',
        '- 运行时间包括子进程启动、I/O和日志开销；内存为工作进程 ru_maxrss，前缀在 IPC 边界采样，不是连续峰值。',
        '- 候选返回数、观察实体/关系数对四方法统一记录；内部分析操作数只对纺锤体插桩，不可冒充跨方法统一运算量。',
        '- 所有规模保留同一核心和固定数量干扰，主要检验背景扩展。干扰与结构因素在1万条单因素对照；尚不代表结构难度在百万条也已完整验证。',
        '- 仅3个实例/类型/拆分，同一结构模板跨拆分复用；不能宣称自然语言泛化或统计显著优势。',
        '- 第一次实验未预设纺锤体胜出，验证集选型后不得依据测试结果改规则。',
        '', '## 文件入口','',
        '- metrics.csv / group_metrics.csv：任务级与分组效果和成本。',
        '- threshold_costs.csv：每任务两种覆盖指标的首次达标成本、未达标和额外访问。',
        '- runs/**/prefixes.csv：逐次正文访问曲线数据，可直接绘图。',
        '- runs/**/access_roles.csv / cases.md：观察性角色与具体轨迹，不等于因果必要性。',
        '- method_freeze.json：验证选型与测试前冻结身份。',
        '- archive_integrity.json / prefix_integrity.json：最终原始日志和派生文件完整性。',
        '- *-preprocessing.json：生成、验证、索引、独立诊断及存储成本。']
    (root/'summary.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    case_lines=['# 失败机制与消融说明','',
        '遗漏按未检索、已检索未打开、已打开未提交三层计数，不能仅凭零召回确定根因。',
        '导航线索只标记后续是否实际出现对应实体查询；它可能来自多个来源，不证明该正文必要。',
        'skip_first 是从头禁止第一次预定打开的真实反事实重跑，不是删除旧日志。它只测试该干预的结果，不能宣称所有非证据访问可省略。',
        'no_bridge 只关闭桥接优先级；undirected 只关闭方向性准入；所有其他规则保持一致。',
        '以下是1万条开发集结果，正式独立测试没有用于选择这些规则。','',
        '| 阶段 | 方法 | K | 证据召回 | 支持集召回 | 打开 | 调用 |',
        '|---|---|---:|---:|---:|---:|---:|']
    for r in groups:
        if r['stage'].startswith('control-') or r['stage'] in ('ablation','validation') or r['stage']=='development' and r['budget']==512:
            case_lines.append(f"|{r['stage']}|{r['variant']}|{r['budget']}|{r['evidence_recall']:.4f}|{r['support_set_recall']:.4f}|{r['opens_mean']:.2f}|{r['calls_mean']:.2f}|")
    (root/'cases.md').write_text('\n'.join(case_lines)+'\n',encoding='utf-8')
    atomic_json(root/'scale_decision.json',{'stop_at':1000000,'reason':'user requested completion through one million; no larger resources assumed',
        'next_experiment':'cross background scale with harder local structure only if a concrete mechanism warrants it',
        'no_billion_claim':True})
    atomic_json(root/'manifest.json',{'source_sha256':source_hash(),'plan_sha256':file_hash(root/'plan.json'),
        'run_count':len(records),'task_count':len(metrics),
        'exports':{n:file_hash(root/n) for n in ('summary.md','metrics.csv','group_metrics.csv','threshold_costs.csv','cases.md','method_freeze.json','scale_decision.json')},
        'run_index_sha256':file_hash(root/'run_index.json')})


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--skip-tests',action='store_true')
    parser.add_argument('--reuse-datasets',type=Path,help='reuse only fully validated data and their original key; never reuse method state')
    a=parser.parse_args();print(run(a.root,a.skip_tests,a.reuse_datasets))

if __name__=='__main__':main()
