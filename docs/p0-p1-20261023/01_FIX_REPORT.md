# P0-01 三类修复与边界

状态：仅开发验收与审批候选；不批准D01规则包、D13、正式参数或协议冻结。保留全部既有A/B，不编造AP12原题。

## 真实反例先于修复
`artifacts/p0-p1-20261023/pre-fix-regressions.txt`记录67项检查中3项失败：unknown目标被已知区间覆盖；两条timeless占位区间不交导致合法组合失败；缺封存证据仍默认可信。修复后同一回归保留并通过。没有删掉失败日志。来源问题另在修复后调用不可变父提交的原函数作回溯复现：旧SC_visible=1，具体事实归属下应为1/2，修复后为1/2；parent-source-reproducer.json明确标为回溯验证，不伪造测试先后。

## 时间
core.Fact.covers拒绝unknown目标，timeless占位规范为[0,1)而不参与有效期交集；combine中双timeless保持timeless。显式无界区间用None表示边界，只有time_codec.fact_fields(kind='unbounded')可将输入缺边界解释为无界，普通interval缺边界拒绝。不可将未知结束时间推成永久。
instant与calendar_date是公开输入编码，进入规范推理域后为UTC秒级左闭右开区间；时点为[t,t+1)，日期按本地午夜至次日午夜，保留原始输入由调用配置负责。DST不确定/不存在必须拒绝，允许显式fold。相邻区间只在Rules.interval_coverage授权时拼接。情境/极性/关系类型约束保留。
推理器、独立标量oracle和证明核验器分别增加手算预期断言；不是仅要求三者彼此一致。规则版本改为development-typed-rules-2-timefix，旧结果不改写。自由文本时间解析仍未实现；未知目标保守BLOCKED，不发明存在量词时间解释。

## 封存
score_run默认不再信任封存。新增RunnerWitness，由运行器持有Ed25519私钥，方法Port不拿密钥。封存绑定run/task/method/config/protocol/data、阶段、事件计数和哈希、来源暴露事件指纹。独立公钥注册表用于持久日志复核；不能相信方法附送的自签公钥。缺失、伪造、异运行、截尾和篡改均检查。阶段二损坏保留独立封存的阶段一；阶段一污染使下游无效。
这是合作式Python运行器的证据认证，不是恶意同进程反射/任意文件读写的安全沙箱，也不保证硬盘fsync/断电恢复。

## 来源
SC_id公式与参考U保持原样。SC_visible在多来源记录中改用独立固定的fact-source-attribution-1证书，以(mid,fact_key)->来源组确定实际可见归属；证书hash须由受信标注清单预先钉住。无证书且记录只有单来源组时归属唯一；多来源缺失或不可信归属时可见指标NA，不删除来源组掩盖问题。
例：合并记录涉及G1/G2，a来自G1、z来自G2，只见a且E_ref={a}，SC_id=1而SC_visible=1/2。不是把整条记录G2也奖励给a。候选只计保留内容；proof只计实际提交且符合相应最小性的来源。来源替换不改事实路线。该证书实现限可信结构化标注，任意自然语言摘要蕴含仍未验收。

## 证据
新增测试见test_p0_regressions.py、test_p0_conformance.py；最终汇总unit-delivery.txt（98项）。真实受限Python MemoryError两案例重跑保留在real-memory-faults-v2，不能称宿主OOM-kill/CUDA OOM通过。

