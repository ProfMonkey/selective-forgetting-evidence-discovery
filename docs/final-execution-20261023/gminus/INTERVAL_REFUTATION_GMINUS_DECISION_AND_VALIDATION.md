# Gminus区间反驳A：决定、实现与验收

状态：开发验证与只读审计；不是正式比较，不宣称协议整体冻结。原始文件、审批选择、失败和旧运行保持不变。

## 已记录的新决定与原文依据

用户本轮指令第一节明确选择A：对明确表示“区间内每个符合定义时点均成立”的全称命题，区间内一个合法、可信、实际提交并独立核验的局部反例足以反驳它。**仅否定处处成立，不推出处处不成立。** 本次不重新要求批准A，不扩大为协议整体冻结。

原文逐字副本：`evidence/gminus-20261023/EXECUTION_AUTHORIZATION.md`。已有时间及状态依据：`evidence/protocols/014.txt` P060–P076、P090起；`016-r3.md` §AP02/秒级结构轴、R07–R09、R12及§2.4。已重新读原文和`time_codec.py`，实际采用UTC**秒**，并非微秒；旧approved_operations注释中的microsecond纠正为second，未改时间数值/转换规则。

## 固定契约

版本`public-refutations-2-universal`；pipeline版本`integrated-development-5-universal-counterexamples`。规则文件`configs/final-execution-20261023/gminus/GMINUS_CONTRACT.json`的字节SHA256：`10df67ebd2e4d623d0bbb190eef4346c64442770615ff86a1e6bb892dcb738fd`。

公共登记在调用方法前固定：version、规则fingerprint、规范目标列表hash、逐目标`quantifier=forall,time_domain=utc-second,bounds=[)`，反驳条件id/scope/target_index。**不登记隐藏证据位置或答案**，不把有start/end当作forall。未知/非全称/时间域不匹配或无界目标返回BLOCKED；错误hash、版本、目标、规则或额外gold字段拒绝。

当前可执行域为有限、有界、结构化秒域区间；一般自然语言量词判断和无界区间未验收，不擅自补语义。原v1同点登记仍独立存在，旧区间登记仍安全阻断。

## 真实执行链

1. `pipeline.execute`在方法开始前核验公共登记并记录事件。方法只获PublicInput字符串及窄Port，不能得到reference字段；这是受信插件接口隔离，不是防恶意Python反射的操作系统沙箱。
2. 阶段一统一代理检索/正文暴露、K计费、封存C；C仍只能来自合法O，未改权限或预算。
3. 阶段二`interval_refutations.targets`只从**候选实际暴露事实**的允许规则闭包生成局部反例目标。对派生负区间与目标I非空交集取最早已声明秒单位[t,t+1)，保留原实体/方向/类型/极性/情境。不是全段否定，也不假定缺失为否定。
4. 组装器实际产生局部证明，经bind_receipts、gate.submit后核验。`verify_counterexample`独立核查登记/目标/日志/实际提交，再由`verify_submission`与独立scalar oracle核验来源、推导、最小性；不调用候选枚举器代替核验。
5. 评价器独立从reference枚举负路线，仅用于事后评分；`assembly_targets`来自C，不使用评价器的`negative_targets`。反例路线按规范前提集合去重，不因不同见证秒或来源重复加路线。OR负路线使用原有最小集合与ER/SR公式；正向指标路径没有加入反例奖励。局部反例记录`negative_everywhere=false`。
6. 无正向且有有效负证明为REFUTE_ONLY；正反同时有效为CONFLICT；有限搜索均未建立为观测NEITHER，不能宣称全库无证据。参考truth不完整时召回NA；**明确反例证明本身有效**与“参考集合是否枚举完整”分开。未知/缺步骤/未暴露证据不能借此获得有效证明。

## 本轮实际验收

- 先写测试，旧代码拒绝新版本的首红日志`artifacts/gminus-20261023/first-red.txt`保留。第一次全专项另有两项夹具忘先检索，触发既有Port限制，保留`unit-first.txt`；仅修正夹具先检索，没有放松代理。
- 当前R3 **170项通过**，全pytest **332项通过、0失败**，退出0。命令和原始日志见EVIDENCE_COMMANDS.json；这些是本轮新运行，不沿用旧314项当作新语义证据。
- `tests/r3/test_gminus_interval.py`18个测试方法，含边界、缺失/unknown、错误实体/对象/类型/方向/情境、非全称和错误精度、登记pin/version/规则/目标、必要alias、未经授权link、真实执行链、未暴露/未提交/错误receipt/伪造树/损坏日志、真值不完整NA及无界阻断。部分测试含多个subTest，不重复计算为独立样本。
- `interval-pilot-status-final`：10开发运行、6份证明，其中4反例证明、10签名/账本回放全部通过。含inside/left/right-outside/before-outside/conflict/positive-only/unknown/wrong-context/alias-necessary/no-exposure。
- `point-regression-status-final`：旧公共时点登记4运行/6证明回放通过。首版与状态修补前运行保留，最终交付source-fingerprints与当前src一致。最后另补两项边界测试：空但不完整reference不得标COMPLETE；阶段二日志损坏时反驳状态UNJUDGED，阶段一封存搜索仍可保留。

## 明确限制

proof模块的finite closure仍有100000操作/阶段deadline，oracle穷举有12核心事实/记录保护；正式1万背景需已审计分区证明，不可把全库直接穷举或关闭保护伪称找全。参考真值计算成本也必须记录。新试跑是微型工程任务，不是10,000条正式数据，不证明一般自然语言蕴含或算法研究收益。Gminus适用开发门禁通过不替代其他门禁。
