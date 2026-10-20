# 平台 v0.2.1 接口与运行规则

> 后续研究语义和新指标登记见 [统一契约 v1.0](../research/UNIFIED_CONTRACT_v1.md)。本页描述冻结运行行为；新增 C 召回、precision、支持组合召回尚未接入，不改变旧 O 召回字段。

契约唯一来源为 contracts 下的 schema/constants/access_protocol/metric_definitions 与 terminology.md。保留阶段一召回、阶段二独立验证边界。合成三元组直接存在正文中，词汇前缀变化不代表同义改写或自然语言语义检索。

## 模块与输入输出

| 模块 | 输入 → 输出 | 约束与测试 |
|---|---|---|
| generator / dataset_audit | 规模、seed、mode、purpose → 分片、manifest、split_audit | 类型覆盖与实际实体/证据/家族隔离；S1用途限制、人工hop案例 |
| storage / index | ID→正文；公开query→分页ID/固定分数 | 平台持有；文本索引不读真值；父进程验证索引哈希后，I/O服务只读使用 |
| methods/registry | 名称、版本、参数→规范化MethodIdentity与工厂 | 显式注册，不接受配置传任意模块路径；未知参数失败 |
| worker / transport | 公开任务、身份、seed、K、令牌 → 有界JSON消息 | 不用pickle解码方法消息；最大65,536字节；所有读写带同一截止时间 |
| io_service | 平台请求→磁盘查询/读取结果 | 独立可终止进程，方法不接收服务句柄或数据路径 |
| contracts/access_protocol | search/open/submit→授权、正文、候选快照 | 预算唯一实现；C只由显式提交变更 |
| execution | 冻结配置→独立run目录和完整日志 | 调用注册器，核对执行身份；记录实际耗时和阈值 |
| verifier | 仅C中的正文与统一目标→结构判定与诊断 | 独立于方法；维持旧非单调规则，不自行补证据 |
| audit / reporting | 日志、排程→核对/复算 | O/C/ledger/身份对账；从归档C正文重新核对判定；不混合规模/预算/难度成主要排名 |
| replay | run + 相同原始数据/真值→逐任务重放记录 | 绑定版本与manifest；判定输入仅C（完整性校验另扫描全库），拒绝错误判定，即使日志哈希已同步更新 |

## 方法接口

```python
class AcceptanceStub:
    def run(self, task, access, seed, open_budget_count):
        ids = []
        for hit in access.search(task.query_text, min(100, max(1, open_budget_count))):
            access.open(hit['memory_id'])
            ids.append(hit['memory_id'])
            access.submit(ids)  # 可选的受审计、替换式阶段性提交
        return MethodOutput(task.task_id, ids)  # 最终返回也是一次正式提交
```

`submit`只检查字段、task和C⊆O，不调用验证器、不返回成功与否。每次合法提交完整替换C，不是累计并集。没有提交时C为空。方法异常退出时保留最近已合法提交的C；预算拒绝本身不改变C。捕获异常后正常返回的合法输出可以再次替换C。非法最终输出不覆盖之前合法C，原始非法输出另留痕。

K依旧为本任务首次合法打开数上限。用满但无超额请求=completed；真正正文预算拒绝=budget_exhausted；正常查询调用上限=resource_limit；错令牌/未授权读取/伪造候选=illegal_access。超时/崩溃/非法按冻结规则零计分，仍保留O、C、实际成本与未计分raw_verification；预算/资源耗尽按实际O和C计分。

## 超时边界

`timeout_ms`是阶段一共同截止时间：计入I/O服务与方法进程启动、平台检索、正文读取、方法执行、完整JSON消息收发。磁盘操作不在监督父进程同步执行。超时终止方法与I/O服务、关闭连接；后续任务使用新进程。

清理采用每进程250ms grace，必要时kill后再有限等待；独立阶段二验证不包含在阶段一阈值内。日志分别记录phase_one_elapsed_ms、cleanup_elapsed_ms、verification_elapsed_ms；elapsed_ms是全部实际时间，不能用阈值替代。OS调度、日志文件系统故障和不可中断内核I/O不属于硬实时保证；合作式模式不防御恶意派生进程。

## 冻结、日志和实验纪律

配置包含模式用途对应的数据manifest、规模、独立K、seed、split、索引协议、安全上限、计分版本、实际方法版本和参数。正式配置SHA256后才能运行；方法参数先规范化后冻结。每任务新令牌、门与进程，不复用已读正文/语义状态。物理OS I/O缓存统一允许。

日志包含实际MethodIdentity；父进程核对worker终态身份，report再核对config/manifest/task/event身份。数据与日志SHA256是损坏检测，不是计算正确性或防恶意研究者篡改证明。

报告各组保留scale/K/seed；难度和干扰分层也保留这些键。seed重复对确定性桩只作配置独立性检查，不宣称随机鲁棒性。没有把不同桩、规模与预算做总排名。

实验运行恢复仍未实现：中断目录保留，partial/running日志不作为完整结果。生成checkpoint是另一个功能。测试集调参后须新实验版本；旧结果与本版不混排。

## v0.2.2 报告与失败诊断补充

既有数据、验证器、预算与schema协议仍为0.2.1。report_v0.2.2同时汇总`positive_support_exists_rate`与`raw_positive_support_exists_rate`，以及显式目标否定/正向支持与目标否定并存的原始、计分比率。所有这些比率以组内全部排程任务为分母；计分结果继续将crash/timeout/illegal_access记false。候选冲突检查仅覆盖alias规范化后的目标not_link，不能据此宣称整个关系集合一致。方法可提交全部O，无须先筛矛盾；阶段二不补读C外证据。公式、人工预期与版本比较见[修正记录](../revision-022/REVISION.md)。

运行setup、执行或持久化异常会在独立尝试目录保存failure.json；有manifest时标incomplete，report拒绝。SQLite构建必须关闭连接、通过完整性与文件身份检查再发布；失败临时库和唯一诊断保留，不自动清除后重试。报告SQL失败亦保留临时库与诊断，后续明确拒绝复用。整盘不可写或SIGKILL无法保证诊断落盘，未完成manifest仍拒绝；不承诺掉电/多写者耐久性。历史两次异常的根因仍未确认。
