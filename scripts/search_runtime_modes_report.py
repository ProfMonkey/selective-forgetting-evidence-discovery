"""Render the measured report after independent aggregation/verification."""
from pathlib import Path
import json,statistics
R=Path(__file__).resolve().parents[1];A=R/'artifacts/search-runtime-modes-20261027'

def main():
    groups=json.loads((A/'analysis/TIMING_GROUPS.json').read_text());pairs=json.loads((A/'analysis/PAIRED.json').read_text());components=json.loads((A/'analysis/COMPONENTS.json').read_text());integrity=json.loads((A/'FINAL_INTEGRITY.json').read_text())
    g=lambda n,m,k:next(x for x in groups if x['method']==n and x['mode']==m and x['K']==k)
    p=lambda n,m,b,bm,k:next(x for x in pairs if x['method']==n and x['mode']==m and x['baseline_method']==b and x['baseline_mode']==bm and x['K']==k)
    c=lambda n,m,k:next(x for x in components if x['method']==n and x['mode']==m and x['K']==k)
    pareto=[]
    for mode in ['audit','batch','memory']:
        for K in [4,8,16,32,64]:
            rows=[x for x in groups if x['mode']==mode and x['K']==K]
            front=[dict(method=a['method'],SR=a['SR'],mean_seconds=a['execute_seconds']['mean']) for a in rows if not any(b['SR']>=a['SR'] and b['execute_seconds']['mean']<=a['execute_seconds']['mean'] and (b['SR']>a['SR'] or b['execute_seconds']['mean']<a['execute_seconds']['mean']) for b in rows)]
            pareto.append(dict(mode=mode,K=K,point_estimate_frontier=front,scope='EXPOSED_DEVELOPMENT_DESCRIPTIVE_ONLY_NO_DEFAULT_SELECTION'))
    if not (A/'analysis/PARETO.json').exists():
        with (A/'analysis/PARETO.json').open('x') as f:json.dump(pareto,f,indent=2)
    lines=['# 时间与准确率双目标优化验收','',
      '本轮只实施 A 类无损实现与明确降低尾部耐久性的开发日志模式；没有实施 B 类有损策略，没有使用确认集调参。失败的 shared-credit 方法没有成为默认方法。','',
      '基线交付：`5017d4a2743a5d9ad6aa6784bb5e742db4c28c69`。日志模式冻结提交：`327f66d6316ea77eac54527eaaaaf7ce7162e2af`。RRF 单因素与最终运行配置冻结提交：`7754544425ddb276fdf4c89ad51fce52759e183f`。','',
      '## 样本、计时与完整性','',
      '8 个已暴露开发家族、24 个完整任务、每家族全部三个 variant，K=4/8/16/32/64。四种实现 × 三种日志模式 × 五档 K × 24 任务 × 四次重复 = 5,760 个正式计时单元，另有 24 个温启动单元。单工作进程固定 CPU 0；方法与模式组成 12 单元循环移位，奇数重复逆序。Python 3.12.14，Linux 6.18.55，原始环境记录随包。共享主机并不等于硬件独占，结果只说明本机这批配对诊断。','',
      '首次 1,080 单元剖析遗漏新子类事件包装，保留全部原始材料但不使用其高性能模式分项归因。修正后 1,440 单元剖析完整覆盖四种实现和三种模式；最终分项来自该轮。pstats 原始 inclusive 时间可能重叠，不求和。互斥 span 的和逐单元等于实测 execute 范围；函数 self-time 是另一种视角，不能再次叠加。','',
      f"最终独立核验 {integrity['verified_deliveries']:,} 份交付、{integrity['actual_proofs']:,} 份实际证明；完整事件、查询与返回 ID、正文打开及顺序、SR/ER、实际证明及收据、停止原因逐项一致。每单元独立重算指标并以真实正文复核证明；再次核验外部固定公钥、签名、哈希链、唯一计费、权限和两阶段隔离。RRF 调用减少机制另核验 {integrity['rrf_mechanism_verified_pairs']} 组。",'',
      'execute 包含搜索、完整日志、签名、组装、证明核验和公共指标。数据加载、DB 建连和输入哈希在计时前；交付持久化与独立重放单独计时。full accepted 为 execute + delivery + replay；一次性打包不计入某方法延迟。T_search 为 instrumented core + DB 检索 + 正文访问互斥时间，扣除日志；它不是无剖析器延迟。','',
      '## 日志模式的实际代价与保证','',
      '| 模式 | 事件与签名 | 同步语义 | 失败风险 |','|---|---|---|---|',
      '| audit | 全部保留，原 ExposureGate 写入 | 每事件 flush+fsync | 沿用原正式契约 |',
      '| batch | 全部保留 | 每事件写入 OS，32 事件同步，签名前强制同步 | 尚未同步尾部可能在断电时丢失 |',
      '| memory | 全部保留 | 内存缓冲，采集封存及终止签名前同步 | 进程崩溃也可能丢失未封存尾部 |','',
      'batch/memory 只允许 development，正式入口拒绝。同步失败令新 writer 进入不可继续的失败状态。SIGKILL 测进程终止，断电只模拟丢弃未同步尾部；未声称真实断电实验，也未新增父目录 fsync 等原 writer 不具备的耐久保证。截断/污染只读检查，不覆盖原日志；未签名的有效前缀不是成功运行。','',
      '### 边界 v3：无剖析器 execute（ms）','',
      '| K | audit 均值 | audit 中位 | audit P95 | batch 均值 | batch 降幅 | memory 均值 | memory 降幅 |',
      '|---:|---:|---:|---:|---:|---:|---:|---:|']
    for K in [4,8,16,32,64]:
        a,b,m=[g('optimized_boundary',mode,K) for mode in ['audit','batch','memory']]
        lines.append(f"| {K} | {a['execute_seconds']['mean']*1000:.3f} | {a['execute_seconds']['median']*1000:.3f} | {a['execute_seconds']['p95']*1000:.3f} | {b['execute_seconds']['mean']*1000:.3f} | {(1-b['execute_seconds']['mean']/a['execute_seconds']['mean'])*100:.2f}% | {m['execute_seconds']['mean']*1000:.3f} | {(1-m['execute_seconds']['mean']/a['execute_seconds']['mean'])*100:.2f}% |")
    lines+=['','K=16 家族聚类配对区间（8 家族重采样 10,000 次，种子 2026102704；重复和 variant 不当作独立家族）：','']
    for mode in ['batch','memory']:
        z=p('optimized_boundary',mode,'optimized_boundary','audit',16);lo,hi=z['family_bootstrap_reduction_interval'];a=g('optimized_boundary','audit',16);b=g('optimized_boundary',mode,16)
        reduction=1-b['full_accepted_seconds']['mean']/a['full_accepted_seconds']['mean']
        lines.append(f"- {mode}：execute 均值降低 {z['mean_time_reduction']*100:.2f}%，描述性家族区间 [{lo*100:.2f}%, {hi*100:.2f}%]；包含交付与独立重放的 full accepted 均值降低 {reduction*100:.2f}%。")
    lines+=['','全部 60 个 method×mode×K 组的均值、中位、P95、标准差、最小/最大、日志大小见 `TIMING_GROUPS.json`；逐任务重复见 `TASK_RESULTS.csv`；全部 720 个结构×variant×模式×方法×K 分层见 `STRATA.json`。','',
      '## 互斥模块耗时（K=16，ms）','','| 实现/模式 | core | 检索 DB | 正文 | 日志构建/IO | JSON/哈希 | fsync | 签名 | 验签 | 公共评估/runner |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name,mode in [('optimized_boundary','audit'),('optimized_boundary','batch'),('optimized_boundary','memory'),('lossless_boundary','audit'),('rank_aware_v1','audit'),('rank_best','audit')]:
        z=c(name,mode,16)['exclusive_mean_seconds'];keys=['search_core_exclusive','retrieval_database_exclusive','body_access_exclusive','audit_recording_and_IO_exclusive','log_serialization_hash_exclusive','fsync_persistence_exclusive','ed25519_sign_exclusive','ed25519_verify_exclusive','public_evaluation_runner']
        lines.append('| '+name+'/'+mode+' | '+' | '.join(f"{z.get(k,0)*1000:.3f}" for k in keys)+' |')
    lines+=['','图、RRF、证明与评估函数的 self-time 分解和实际调用次数在 `COMPONENTS.json`、`RRF_FUNCTIONS.json`，逐函数原始 self/inclusive 时间和 pstats 随包。proof_and_evaluation_self 不代表完整证明验证墙钟，完整验证包含在公共评估 span 与独立重放中；没有把重叠函数累计时间当作额外模块加总。','',
      '单独列出 K=16 的实际 `receipts.verify_submission` profiler inclusive 核验函数锚点（ms，已包含在上表中，不能再次相加）：','']
    profiles=json.loads((A/'attempt1/profile/ROWS.json').read_text())
    for name in ['optimized_boundary','lossless_boundary','rank_aware_v1','rank_best']:
        vals=[]
        for row in profiles:
            if row['method']!=name or row['mode']!='audit' or row['K']!=16:continue
            fs=json.loads((A/'attempt1'/row['report']).with_name('PROFILE_FUNCTIONS.json').read_text())
            vals.append(sum(f['cumulative_seconds'] for f in fs if f['function']=='verify_submission' and f['file'].endswith('/receipts.py'))*1000)
        lines.append(f"- {name}：每任务均值 {statistics.mean(vals):.3f} ms。该函数内部子调用已计入，未与其累计时间重复求和。")
    lines+=['','## 同模式下四种实现的开发结果（audit）','','| K | 实现 | SR | ER | 查询均值 | 正文均值 | execute 均值 ms | 中位 ms | P95 ms |','|---:|---|---:|---:|---:|---:|---:|---:|---:|']
    for K in [4,8,16,32,64]:
        for name in ['optimized_boundary','lossless_boundary','rank_aware_v1','rank_best']:
            z=g(name,'audit',K);t=z['execute_seconds']
            lines.append(f"| {K} | {name} | {z['SR']:.6f} | {z['ER']:.6f} | {z['queries']:.3f} | {z['opened']:.3f} | {t['mean']*1000:.3f} | {t['median']*1000:.3f} | {t['p95']*1000:.3f} |")
    lines+=['',
      '## 单因素无损 RRF 复用','',
      '保留已经验收的 SCC/边界缓存，不再微调。只消除同一决策中获胜候选在写审计事件时的第二次 RRF 计算。每次决策仍按当前 ranks/weights 重新计算全部候选；不跨查询、图或公平轮次复用分数。原策略文件不变，新类独立配置，未注册成默认方法。AST 回退差分证明除此之外类实现一致，600 随机用例含 focus/window/boundary、分页、图变化、深度/查询/offset 守卫和七档 K 全事件相同。','',
      '| K | 原边界 audit 均值 ms | RRF 复用 audit 均值 ms | execute 降幅 | 家族区间 | SR | ER |','|---:|---:|---:|---:|---|---:|---:|']
    for K in [4,8,16,32,64]:
        a=g('optimized_boundary','audit',K);b=g('lossless_boundary','audit',K);z=p('lossless_boundary','audit','optimized_boundary','audit',K);lo,hi=z['family_bootstrap_reduction_interval']
        lines.append(f"| {K} | {a['execute_seconds']['mean']*1000:.3f} | {b['execute_seconds']['mean']*1000:.3f} | {z['mean_time_reduction']*100:.2f}% | [{lo*100:.2f}%, {hi*100:.2f}%] | {b['SR']:.6f} | {b['ER']:.6f} |")
    a,b=[c(n,'audit',16)['exclusive_mean_seconds'] for n in ['optimized_boundary','lossless_boundary']]
    search=lambda z:sum(z.get(k,0) for k in ['search_core_exclusive','retrieval_database_exclusive','body_access_exclusive'])
    lines+=['',f"K=16 正式模式 instrumented T_search：原边界 {search(a)*1000:.3f} ms，复用 {search(b)*1000:.3f} ms，点估计降低 {(1-search(b)/search(a))*100:.2f}%。这是单轮 instrumented 小样本，不能推断稳定搜索加速。每成功打开减少一次 score 调用属实，但主要瓶颈没有转移到 RRF。",'',
      '## 取舍与推荐','',
      '同一日志模式和 K 下的 SR—execute 均值点估计帕累托清单见 `PARETO.json`。audit 的 K=4 为 Rank-best；K=8 为边界 v3、v1、Rank-best；K=16 为 v1、Rank-best；K=32/64 为 Rank-best。这是固定小样本点估计，不据此重新挑选正式默认方法；跨日志模式的耐久性不同，不能合并成同一约束下的算法前沿。','',
      '日志模式在相同准确率下改变的是系统/实验平台延迟与耐久性，不是搜索新方法。所有模式和 RRF 复用具有相同 SR、ER 与证明；各模式必须在各自耐久性约束下比较帕累托关系，不能用弱耐久模式替代正式审计。','',
      '正式运行保留已验收原边界 v3 + audit；开发诊断可以显式选择 batch 或 memory，并接受已声明的尾部丢失风险。RRF 复用作为独立 A 类消融保留，不将小样本速度点估计升级为默认方法优势。不继续设计调度策略；当前证据支持解决持久化成本，而没有支持有损方法收益。','',
      '“少量 SR 损失是否换得显著提速”：本轮未实施 B 类，新增损失阈值没有批准，因而没有这个实验证据；不能回答为有效。没有新确认集，也不建议将这项系统优化包装成下一代搜索方法进入独立确认。','',
      '## 测试、失败和复现','',
      '最终全库测试与专项、lint 原始日志随包；测试覆盖模式事件字节一致性、唯一预算与权限、签名前同步、同步失败拒绝继续、SIGKILL、截断、哈希污染、断电前缀模拟、正式入口拒绝弱耐久、真实流水线 profiler 子类覆盖、证明/指标重放。详见 `FAILURES.md`、`REPRODUCE.md`、最终交付索引和证据清单。全部旧分支、数据、失败日志和不可变归档保留；不触发 CI，不创建/合并 PR，不调用付费服务。','']
    path=R/'docs/search-runtime-modes-20261027/REPORT.md'
    with path.open('x') as f:f.write('\n'.join(lines))
    print(path)

if __name__=='__main__':main()
