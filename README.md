# 关联证据发现统一实验平台（底座 v0.1）

本仓库当前只有**研究基础设施**：固定样例、可重复数据生成器、受控访问门、窄范围结构化验证器、运行记录及测试。没有 BM25、方法 C、六种方法或正式算法比较；也没有进行删除或恢复实验。

## 快速使用

在仓库根目录使用 Python 3.10+，无第三方运行依赖。

PowerShell：

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
python -m evidence_platform.cli generate tiny --output data/generated/tiny
python -m evidence_platform.cli validate data/generated/tiny --record results/platform/tiny-validation.json
python -m evidence_platform.cli generate 1000 --seed 20261020 --output data/generated/s1000
python -m evidence_platform.cli validate data/generated/s1000 --record results/platform/s1000-validation.json
python -m evidence_platform.cli generate 5000 --seed 20261020 --output data/generated/s5000
python -m evidence_platform.cli validate data/generated/s5000 --record results/platform/s5000-validation.json
```

macOS/Linux 将第一行改为 `export PYTHONPATH=src`。目标目录若已非空，生成命令会拒绝覆盖；记录路径若已存在，校验命令也会拒绝覆盖。重复运行请换一个运行编号或目录名。`data/generated/` 和 `results/` 不提交；仓库附带小型固定样例 `data/fixtures/tiny/`。大数据保留生成器、固定种子及校验值即可重建。命令应从仓库根目录执行。

## 数据与可信边界

- `public.json`：记忆和任务；`truth.json`：按唯一的 `shared_project_same_id_v1` 规则穷举的证明对；`manifest.json`：生成参数、条数和两个文件的 SHA-256。读入时先校验哈希，再重算全部证明。
- 手工样例有 17 条记忆：M1/M2 与 M3/M4 是两套证明；M5/M6 同城、M7/M8 同名不同 ID、M9 缺前提、M10 弱关联均非证明。M11～M17 只用于图路径和访问轨迹测试；路径相遇**不**是共同项目的语义证明。
- 生成集分别有严格的 1,000/5,000 条，12/30 个任务、每任务两套植入的证明；含多跳搜索线索、假相遇和循环。生成后完整穷举同项目 ID 证明；这种“穷尽”仅限本版结构化规则，不代表自然语言、外部知识或真实记忆系统中的全部恢复方式。清单记录开发/验证/留出任务 ID；划分仅防止同一规模内的明显重用，不能替代将来对模板泛化的独立测试。
- 访问门只接收公开记忆；真值由独立评价调用，不能传给未来方法。Python 的对象私有属性不是恶意代码隔离：本平台只管诚实接入的实验代码，不提供操作系统级安全沙箱。若要审计不可信插件，应另起进程并约束文件系统权限。
- 检索提供者尚未实现。测试里的 `StubProvider` 返回预设 ID，仅验收公共接口；不得把它列为参赛方法。因此 5,000 条校验不是检索索引的性能测试。

## 下一步与接手入口

先读 [接口与交接说明](docs/plans/PLATFORM_HANDOFF.md)。新增一个正式方法时先确定同一协议下的检索后端及其索引权限/成本，再实现算法接口；不能在方法中复制预算与裁判。平台校验耗时是基础设施负载数字，不是搜索成绩。
