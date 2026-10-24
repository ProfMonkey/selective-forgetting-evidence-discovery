# 三种多事实失败根因与修复

状态：P0闭环开发证据；非正式比较结果。历史报告与失败不覆盖。

## 根因与首次失败
原始证据：artifacts/final-execution-20261023/legacy-pilot-v1中association/recursive/spindle的multi_fact报告与jsonl。共同错误为MULTIFACT_LEGACY_PARSER_NOT_ADMITTED；发生在已付费open后、候选提交前，属于桥接序列化适用域错误，不是预算超限、实体归并、搜索推理、组装或verifier错误。三条TECH_ERROR历史保留，不因9条成功回放而移除。

## 最小修改
- methods/body_facts.py保留原“ | JSON三元组”默认解码，并允许显式fact_decoder hook。
- Association只在原种子正文中按正文顺序读取所有事实的实体；新打开的扩展正文仍不产生第二轮cue，ceil(K/2)不变。
- Recursive仍沿原队列/轮转/深度/关系过滤，只对当前正文每条三元组执行原扩展逻辑。
- Spindle仍保留双端、directional、fairness、depth、关系过滤和bridge_priority=0；每条已呈现事实依次进入原关系处理。图相遇仍不代表目标真值或停止。
- MultiFactBridge直接传已付费原JSON正文，完整事实解析且不重命名关系；一次来源记录仍一次唯一预算。忽略时间/极性作为旧式导航线索不等于在证明中忽略；证明/评分仍用完整Fact与独立规则。一般自然文本不是这个解析器的已验收域。

新适配身份必须标r3-all-facts-v2；不能把它当成历史旧二进制原封不动。旧LegacyBridge拒绝多事实的行为保留为历史兼容，正式候选采用明确版本的新桥。标准proof最小性/冗余/来源与阶段污染回归仍运行。

## 回归与独立工程案例
先写test_p0_multifact.py并保留缺类失败；第一次实现后测试错误地要求旧Association一定找回第二条，它的原排序/去重可以使预算未填满。按检索规则核对后将断言改为完整解析/不多计费/不伪造候选，没有为了强制召回改变搜索算法，原失败保留。

另外test_p0_independent_cases.py使用4组未用于原始调试的手写工程案例×3方法×K0/1/2/4，涵盖多事实合取、共享路线、alias、环、冲突及时间不相交；48个子场景全部完成、预算/签名可信、实际证明核验通过。它们不是48个独立统计家族。无效凭据、冗余证明、阶段二违规及歧义门禁使用同轮全套中的原契约，未删除困难任务。

修复后20现有开发类型×4方法×五档预算共400运行，phase1失败0；独立回放400份签名/账本、262份实际证明及指标通过。method-pilot-v1为首轮，v2及delivery补齐源码hash和最终回归绑定，均保留；重复运行不增加独立任务或家族数。此为工程回归，不能声称推广或论文胜负。

|方法|K|phase1|SR_route_proof正向|实际正文|
|---|---:|---|---:|---:|
|direct|4|COMPLETED|1.0|2|
|direct|8|COMPLETED|1.0|2|
|direct|16|COMPLETED|1.0|2|
|direct|32|COMPLETED|1.0|2|
|direct|64|COMPLETED|1.0|2|
|association|4|COMPLETED|1.0|2|
|association|8|COMPLETED|1.0|2|
|association|16|COMPLETED|1.0|2|
|association|32|COMPLETED|1.0|2|
|association|64|COMPLETED|1.0|2|
|recursive|4|COMPLETED|1.0|2|
|recursive|8|COMPLETED|1.0|2|
|recursive|16|COMPLETED|1.0|2|
|recursive|32|COMPLETED|1.0|2|
|recursive|64|COMPLETED|1.0|2|
|spindle|4|COMPLETED|1.0|2|
|spindle|8|COMPLETED|1.0|2|
|spindle|16|COMPLETED|1.0|2|
|spindle|32|COMPLETED|1.0|2|
|spindle|64|COMPLETED|1.0|2|

上表仅原失败multi_fact开发案例；各档均SR=1且打开2来源。其他类型可能无参考真值/SR为NA或搜索未覆盖，完成≠满召回。完整20类型结果/失败分母在原runs和报告，不只展示好看行。修复提交号由交付VERSION.json锚定，源码差异与本地bundle同时交付。
