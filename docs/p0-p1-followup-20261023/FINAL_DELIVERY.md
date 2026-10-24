# P0–P1剩余缺口收尾交付

状态：研发收尾与审批材料。所有既有A/B和单项审批状态保留；D01规则包、D13和整体协议未冻结。新增建议未获批准，不启动正式数据或正式方法比较。

## 本轮实际结果
- R12：未定义反向时不再假称NEITHER/SUPPORT_ONLY；保留NEGATIVE_UNJUDGED。完整合取反驳规则仍待批准，PARTIAL。
- R13：显式多解释条件诊断、公开选择匹配、未知/歧义分离通过；自由文本解释器没有完成，PARTIAL。
- R16：结构化摘要到独立证书、原文hash/跨度/事实键的核验路径已实现；一般自然语言蕴含没有完成，PARTIAL。
- 统计：9情景×400组、四种区间候选及符号检验；另做固定N与B探索性敏感性。未改变原点估计、冻结权重、正式B10000/MC100000、Holm或主指标。候选不是已经采用的新方案。
- 资源：IRCoT base/large模型与tokenizer revision、下载文件SHA/体积明确；MDR两个编码器只做HEAD，二进制hash仍缺。真实模型运行0、强论文公平准入0。
- 全候选：五基础L链路可执行；旧Direct/Association/Recursive/Spindle只是旧schema，不能按名字算新接口通过。
- 正式数据：1200候选五层配额算术通过；正式任务0、目录/依赖/真值/版本待补，split未完成。发现额外corpus排他约束需说明审批地位。

## 实际验收
专项**119项通过**。完整pytest最终**281项通过、失败0**，51.87秒，进程RSS高水位108093440字节；使用隔离临时合成夹具，旧测试内部的heldout_test/freeze标签仅为测试接口，不是正式研究保留任务或协议冻结。

首轮全套收集失败是新启动器缺repo根路径；第二轮33失败+6错误主要由启动器缺__main__保护导致multiprocessing重复执行，另有本地包metadata未安装；修正启动器并在独立测试目录安装本项目后最终通过。原失败日志完整保留，不改测试预期，不用重跑掩盖记录。依赖新增为小型pytest及其依赖/本项目测试安装，不是重型模型环境。

30条选择性pipeline回归覆盖三类既有开发案例×五基础×K8/16，约1.063秒；为本轮行为改变而运行，独立回放逐份核验本轮40份证明、30份签名与账本，并复算指标，没有重跑全部500。旧500条绑定与363证明数审计通过；上一完整proof/指标replay仍引用原记录。

跨stratum依赖不报错的先失败用例保留，修复后通过；多标签同族仍合法保留。stat/corpus/semantic问题没有靠删场景、调阈值或伪造真值解决。

## 下一步需要研究者决定什么
资源申请优先A：官方IRCoT-base CPU端口（约0.994GB指定文件，整体网络约1.5—3GB估计、2CPU/并发1/6GiB地址空间/磁盘8GiB/单任务1200秒/批3600秒，全部待批准）。B保留large；C是checkpoint hash仍缺的MDR。不是请求购买服务器，费用申请0。本轮新包络未启用。

FUP-R12、解析/摘要标注方案、统计推断解释/数据家族设计、corpus隔离政策及原AP10具体数值等在各分项文件提供推荐与备选。无需重选已经确定A/B。最终冻结与正式启动仍BLOCKED。

## 操作与版本
唯一仓库保持ProfMonkey/selective-forgetting-evidence-discovery。起点本地f69ea66d30ccc4d053ed13d44b185dc9851ca51a；当前独立分支work/p0-p1-followup-20261023。远端work/trace-diagnosis-v0-1仍ba04e5cb3660da968fb8a667be2431a1ba9496d7，10分支与7草稿PR只读核对。不推送、不触发CI、不强推/合并/改可见性。

没有付费、没有模型权重下载、没有正式数据生成、没有正式实验、没有整体冻结。只下载元数据/响应头和小型测试依赖。模型资源估计不是实际模型测量。

复查命令（输出换新目录）：
```bash
python scripts/development_checks.py unit --output artifacts/NEW/unit.txt
python scripts/development_checks.py followup-statistics --output artifacts/NEW/statistics
python scripts/development_checks.py followup-sensitivity --output artifacts/NEW/sensitivity
python scripts/development_checks.py followup-pipeline --output artifacts/NEW/pipeline
python scripts/followup_full_tests.py artifacts/NEW/full-suite
```
full_tests使用../followup-test-deps隔离测试依赖；移交后按锁文件安装测试依赖并设置路径，不声称跨平台已验收。其Linux resource/affinity守卫沿原2GiB、2CPU、600秒包络；模型新申请数值从未运行。

