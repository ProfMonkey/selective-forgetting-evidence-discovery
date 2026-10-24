# 最终一次性执行交付

状态：最终一次性执行授权下的真实开发交付；正式门禁未全部通过，不是正式实验结果。

## 实际结果
1. 六项方向、AP10八项选择已落实为真实审批记录；原始A/B未改，整体未冻结。
2. R12补登记时点反驳接口，R13/R16补两人/第三人审查记录和自然正文语义证书绑定；原文未定义的区间反驳与真实人工标注仍PARTIAL，不能虚构。
3. 统计沿用全部9情景/400组证据与敏感性；适用校准没有通过，生产定义/权重/Holm未改。禁止正式显著性/强推广声称。
4. 已免费下载并校验唯一获准Flan-T5-base；CPU适配v2实际2任务/7次生成/2套证明独立回放。真实模型链路完成，原生完整复现NOT_RUN，正式强准入0。
5. 原四类已桥接，12任务运行：9完成/3多事实TECH_ERROR；9证明独立回放。失败不删除，三关联类不因此正式准入。五基础及其它候选状态明列。
6. 1200仍目标候选，正式任务0、实际家族未知、真值未生成、split未建立；全局60/20/20目标配置已改720/240/240且保留OOD不入开发。
7. 十门禁仅工程产物路径1项PASS，其余PARTIAL/BLOCKED；正式实验未启动，不能伪装完成。
8. 无正式运行指纹，因为运行0；存在模型revision/hash、开发配置/日志/证明/签名/账本和可恢复脚本。
9. 费用0、只下载获准base权重及CPU依赖，无其它模型、无云/API、无GitHub推送、无CI。

## 测试与命令
专项最新139项通过（unit-ood-after.txt）；全套最新301项、失败0、51.624秒，RSS107,065,344字节，见full-suite-delivery/result.json。首次红灯日志以及多事实真实失败保留，不用新输出覆盖。此前281项是历史证据，不假称每一轮重新开发。

```bash
python scripts/development_checks.py unit --output artifacts/UNIQUE/unit.txt
python scripts/followup_full_tests.py artifacts/UNIQUE/full-suite
python scripts/final_ircot_pilot.py artifacts/UNIQUE/ircot
python scripts/p0_replay.py --directory artifacts/UNIQUE/ircot --output artifacts/UNIQUE/ircot/replay.json
FOLLOWUP_OUTPUT_DIR=artifacts/UNIQUE/legacy PYTHONPATH=src python scripts/final_legacy_pilot.py
PYTHONPATH=src python scripts/final_execution_documents.py
```

脚本输出目录都须全新；原模型下载脚本不覆盖既有模型目录。CPU依赖在独立目录，锁文件与下载计划/安装原始日志保留。模型权重不塞进86MB级源码包，按固定清单重取；未假称跨平台环境验收。

## Git与操作
本轮起点6faaeff8abe392d334f368a284770e3d0b3f2196，独立分支work/final-execution-20261023。远端重新只读核对：10分支，7开draftPR，研究分支ba04e5cb3660da968fb8a667be2431a1ba9496d7；CI配置存在pull_request自动触发。未推送，提供本地提交与bundle。历史为本地快照导入，不是完整上游克隆。所有最后提交号以交付VERSION.json为准。

## 最小解除顺序
先提供真实独立解释/摘要标注与区间反驳定义；工程侧将公共反驳登记、全部事实解析与自然文本暴露—证明链接全。冻结有竞争力的真实IRCoT适配并完成官方示例流程/敏感性及同K准入；确定新方法/主要对照/声明族。准备真实家族目录元数据和匹配设计校准；这些通过后才能按AP10-8生成正式数据、封存split和启动五档比较。已批准的AP10比例/重复/主要K/免费base权限不需重问。
