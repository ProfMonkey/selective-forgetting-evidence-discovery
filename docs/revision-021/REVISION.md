# 平台 v0.2.1 修正记录：逐项复现、协议与验收

本轮以远端 `71e0a25b1a32ce9528b870661c5696305c7853e8` 为起点。开始时重新核对唯一目标仓库、private状态、草稿PR #1、原任务分支和本地改动；未发现额外远端提交或用户未提交工作。没有新建项目或操作echo-trace。

## 问题分类与证据

| 项 | 实测/检查结论与分类 | 修正文件与必要性 | 验收证据 |
|---|---|---|---|
| 1 基线 | 原测试51通过仍有下列缺口；不是测试通过即研究正确 | 先保留原实测再改源码 | baseline-tests.txt、reproduction.json、blocking-reproduction.json |
| 2 划分 | **已复现设计缺陷**：原S1各划分只有4种不同类型；全覆盖说法不成立 | generator、dataset_audit、schema：首块每类型3个独立实例；mode/purpose与覆盖门槛 | split_audit：split×12类型表；实际正文实体与元数据绑定、家族/证据/实体跨split重叠测试；S1仍限制接口用途 |
| 3 矛盾 | **已复现且符合旧规则，属协议解释问题**：正向子集true，加入否定false，recoverable仍true；不把标签擅改false | 保留verifier的非单调候选验证；新增独立子集、否定、冲突及全上下文诊断，raw与计分分开 | 旧reproduction与人工fixture；正向/否定/两者/缺失/替代支持手工预期 |
| 4 注册 | **已确认实现缺陷**：config只允许Dummy，runner固定Dummy | registry、config、worker、execution：name/version/parameters校验和实际实例化，所有记录核对身份 | 两桩配置切换轨迹不同；未知方法/版本/参数、伪造执行身份拒绝 |
| 5 超时 | **已实测实现缺陷**：250ms阈值下慢search/read实际856/875ms，父进程同步阻塞 | transport、io_service、execution：有界非阻塞JSON+共同截止时间，磁盘服务可终止；记录阶段/清理/验证实际成本 | post-fix-probes：350ms慢search/read/start约352ms完成清理，半截帧500ms约502ms；测试后无存活子进程，后续任务正常 |
| 6 O/C | **已确认实现缺陷**：超预算退出把O自动当C，正常路径却只用显式C | access_protocol、worker、execution、audit：替换式阶段提交，异常仅保留上次合法C | 用满、超额、捕获后空返回、未提交退出、提交后异常退出；O=1时C可分别为1或0，无自动扩大 |
| 7 资源 | **已复现状态分类缺陷**：达到合法调用上限抛IllegalAccess | constants/access/worker/report：新增resource_limit；正文预算、超时与真越权分离 | QueryLimit/CaughtQueryLimit为resource_limit；错令牌/未授权/伪造仍illegal_access |
| 8 重放 | **已确认验证缺口**：原report重算recall/覆盖却信任成功布尔 | reporting、replay、schema：归档C自校验+原始dataset/truth/版本绑定的独立重放，只读C | 同步更新日志哈希后故意翻转结论仍被拒；实际三档run执行replay，补充读取数为0 |
| 9 规模 | **原风险已通过本轮审计检验，不能预写成抗噪故障**：固定任务的端点竞争在throughput扩容时可保持不变 | generator/dataset_audit/config：throughput只讲吞吐；独立controlled_noise模式固定任务、增加相关干扰，模式冻结 | 实测共享任务命中文档数；controlled_noise同36任务竞争随规模增加。两模式不混合归因 |
| 9b 语言/标签 | **能力限制+标签缺陷**：前缀变化不是同义改写；multi_end/alias把3条支持记为3跳 | 真实语言能力不扩展；hop按规范化有向图距离，联合支持/alias分别计数，无路径N/A | 手工2跳/3支持/1别名与多端2跳/3支持断言；人工事实案例独立于生成器 |
| 10 安全/复现 | **保留限制**：没有OS文件系统隔离；确定性桩不使用seed | 保持cooperative_subprocess/false，固定协议/依赖/源码指纹；按规模预算难度保留分层 | threat model文档；双Python测试；源码内容与远端文件逐项对应；不声称恶意插件或自然语言/千万规模通过 |
| 额外日志终态 | **真实验收新观察**：首轮发出936但持久化931，原因未确定；report已拒绝 | execution：终态fsync、文件身份、持久化条数与事件对账后才允许completed | rejected-run.json保留失败；额外注入丢日志尾部测试要求incomplete，绝不补写推测结果或丢弃失败任务 |

原始同步阻塞的数值和修正后的数值使用不同阈值，不能直接冒充加速比；它们分别证明旧阈值未覆盖同步I/O，以及新阈值覆盖人工慢服务。普通OS调度不是硬实时保证。

## 保留的矛盾语义与研究决策边界

本轮**不改变**候选验证的已有非单调语义，也不为让指标好看把否定事实删掉。recoverable=存在正向支持子集；related_facts_conflicted/full_context_recoverable回答全相关事实问题；verification_success回答当前C在一致性规则下的问题。

阶段二新增positive_support_exists、goal_denial_present、candidate_conflicted。对于“正向+否定”的C，verification_success=false，但positive_support_exists=true。这不能解释成秘密无法恢复。搜索方法可以提交全部O，平台不会偷偷要求它先筛除否定；独立验证器负责同时提供这些诊断。

正确拒绝/错误接受仍以“recoverable=false、无正向恢复子集”为负例分母。矛盾任务若存在正向支持，就不属于此负例分母。若第一个正式研究把“任何子集可恢复风险”作为目标，应在正式实验前选择并冻结相应主终点；不能拿非单调候选一致性成功率当唯一风险指标，也不能事后把诊断换名为原成功率。

## 超时与候选规则

阶段一截止包括两个进程的启动、平台请求服务、方法和完整消息收发；I/O服务阻塞可被终止。清理grace和阶段二在阈值外，分别计真实时间，elapsed_ms包含它们。异常处理保留最后合法C，未提交则空；捕获拒绝后返回空集合能明确清空C。Recall从不改用C。

query_limit达到时是resource_limit，按实际O/C计分；crash/timeout/illegal零计分，但raw_verification和实际O/C/成本保留。submit只审核ID，不调用验证器。

## 校验层次、重放与版本可比性

日志哈希/排程/ledger核对 ≠ 统计复算 ≠ 原始数据验证重放。当前report会用归档C正文再次核对结论，但无原始数据时仍只叫自校验。replay绑定原dataset_manifest和原lookup内容、从原数据取得同一真值，仅把C交给验证器，重新计算raw与计分判定；全库完整性校验会扫描其它记录，不能把补证据为0解释成总I/O只读C。原始lookup若用不同SQLite重建而字节改变，应先建立可审查的新重放来源记录，不能忽略绑定校验。

新数据分配、版本化模式、C异常语义与状态规则使新旧结果**不可直接合并比较**。基础候选关系判定保留，不等于整个实验协议可比。旧v0.2.0数据、checkpoint、报告与失败目录都保留；当前schema明确拒绝旧文件。新controlled_noise只是合成词面竞争，不是自然语言研究结果。

## 是否阻碍第一个正式方法

受信任方法可以在开发集上按注册接口接入；预算、候选、超时、日志和重放规则已有测试。正式效果比较前仍须冻结研究主终点（尤其矛盾/恢复风险）、选定数据模式与用途、验证统计功效。S1与固定36任务的controlled_noise目前只用于验收，不能充当充分方法评估。OS严格沙箱仅阻碍恶意插件安全比较，不是本轮受信任开发接入的前置任务。

百万/千万全量性能、真实自然语言、多写者/掉电耐久性、恶意派生进程隔离均未验证。首次日志尾缺失根因未确定；本轮补的是终态完整性与失败拒绝，不声称已证明宿主文件系统不会再丢写。

本轮另一次100k索引写入出现SQLite只读错误，重开可写、短探针未复现；见index-failure.json。最终在独立临时目录完整运行并逐文件哈希归档，未确认两次文件持久化异常的共同根因。
