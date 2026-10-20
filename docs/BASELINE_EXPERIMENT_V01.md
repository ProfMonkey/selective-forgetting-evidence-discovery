# 基线 v0.1：预注册诊断与初步评估

本文件区分“找出为什么失败”和“报告方法表现”。两者不能混写。

## A. 机制诊断（不是论文级比较）

配置：baseline_*_controlled_noise_diagnostic.json

- 数据：S1=1,000、S2=10,000；controlled_noise + interface_acceptance。
- 固定的 36 个核心任务、支持集和划分不变；规模增大时只增加含公开目标端点的非证明竞争记录。
- K ∈ {2, 4, 8}；heldout_test；seed 固定为 20261020（两条基线确定性，不能称为随机性实验）。
- 分别运行两条基线；每个配置只登记一个方法，避免运行器把方法混写在同一结果中。

目标：检查随词面竞争增加，失败首先发生在 P（检索）、O（打开），还是完整支持集进入 C 的阶段。只按任务类型、支持长度和干扰标签分层；保留失败样例正文与事件日志供人工复核。

限制：该模式的用途是 interface_acceptance，所以结果只能支持“合成机制诊断”，不能作为论文主比较或自然语言鲁棒性结论。

## B. 正式初步评估

配置：baseline_*_s2_throughput_evaluation.json

- 数据：S2=10,000；throughput + method_evaluation。
- 同样的 K、split、超时和统计约定。
- 只使用 heldout_test；不根据 A 的结果回调这两条基线的任何参数。

目标：给出两条固定基线在符合平台 method_evaluation 门槛的数据上的首份可报告初评。它仍是合成数据结果，不是对真实记忆文本的泛化声明。

## 执行顺序

1. 分别生成并索引 controlled-noise 数据与 S2 throughput-evaluation 数据；两个数据根目录不得混用。
2. 对 A 的两份配置执行 freeze → run → report → replay。
3. 先读失败分层和具体样例，写出“失败条件—机制假设”，不改方法。
4. 对 B 的两份配置执行同样的 freeze → run → report → replay。
5. 只有出现跨任务、跨 K 稳定的失败模式，才提出一个针对性的候选改进；届时新增方法、预注册配置和消融，而不是修改本基线。

## 本地执行命令

先在仓库根目录安装当前分支：

```powershell
python -m pip install --no-build-isolation -e .
```

### A. controlled-noise 机制诊断

```powershell
evidence-platform generate 1000 --mode controlled_noise --purpose interface_acceptance --output artifacts/baseline-v01/datasets-controlled/1000
evidence-platform generate 10000 --mode controlled_noise --purpose interface_acceptance --output artifacts/baseline-v01/datasets-controlled/10000
evidence-platform index artifacts/baseline-v01/datasets-controlled/1000
evidence-platform index artifacts/baseline-v01/datasets-controlled/10000
```

两条基线必须各自冻结、运行：

```powershell
evidence-platform freeze configs/baseline_direct_controlled_noise_diagnostic.json --output artifacts/baseline-v01/direct-controlled-frozen.json
evidence-platform run artifacts/baseline-v01/direct-controlled-frozen.json --datasets artifacts/baseline-v01/datasets-controlled --output artifacts/baseline-v01/runs-direct-controlled

evidence-platform freeze configs/baseline_association_controlled_noise_diagnostic.json --output artifacts/baseline-v01/association-controlled-frozen.json
evidence-platform run artifacts/baseline-v01/association-controlled-frozen.json --datasets artifacts/baseline-v01/datasets-controlled --output artifacts/baseline-v01/runs-association-controlled
```

每条 run 命令会输出 run_directory。对每个实际目录分别执行 report 和 replay：

```powershell
evidence-platform report artifacts/baseline-v01/runs-direct-controlled/RUN_ID
evidence-platform replay artifacts/baseline-v01/runs-direct-controlled/RUN_ID --datasets artifacts/baseline-v01/datasets-controlled
```

### B. S2 throughput 正式初评

```powershell
evidence-platform generate 10000 --mode throughput --purpose method_evaluation --output artifacts/baseline-v01/datasets-evaluation/10000
evidence-platform index artifacts/baseline-v01/datasets-evaluation/10000
evidence-platform freeze configs/baseline_direct_s2_throughput_evaluation.json --output artifacts/baseline-v01/direct-s2-frozen.json
evidence-platform run artifacts/baseline-v01/direct-s2-frozen.json --datasets artifacts/baseline-v01/datasets-evaluation --output artifacts/baseline-v01/runs-direct-s2
```

AssociationExpansionBaseline uses the matching association config and a distinct frozen/run output path. Never reuse a run directory, and do not overwrite any completed artifact.
