# 实际执行记录

工作目录 `/workspace/scratch/21b6407fe524/selective-forgetting-evidence-discovery`。

- 开始及推送前：GitHub API读取原分支ref、PR #1；起点17ed78f8bf9038497e21b33bc135d316d2b4246f，draft=true、merged=false；本地git status核对。
- 阅读docs/revision-021/REVISION.md、旧失败JSON、验证器、runner、report/replay、SQLite构建与现有测试。
- `/workspace/scratch/21b6407fe524/.venv311/bin/python /tmp/investigate022.py`：只读检查历史931日志和50399行临时库；结果persistence-investigation.json。脚本未对历史库写入。
- `/workspace/scratch/21b6407fe524/.venv311/bin/python -m pytest -q`：97 passed，50.60s，Python 3.11.17；输出tests-python311.txt。
- `/workspace/scratch/21b6407fe524/.venv/bin/python -m pytest -q --basetemp=/tmp/v022-tests312`：97 passed，53.42s，Python 3.12.14；输出tests-python312.txt。
- 两个解释器各执行`python scripts/contract_lint.py`，exit0（无输出）；`git diff --check` exit0。
- `/workspace/scratch/21b6407fe524/.venv311/bin/python /tmp/manual022.py`：重用独立人工测试参数，捕获验证器实际布尔结果；manual-case-results.json九例全部预期=实测。
- 初次及收尾尝试`python -m pip install --no-build-isolation -e .`失败：两个现有venv均无pip（install-pip-unavailable.txt）。完整本地排程使用当前editable源码，安装metadata当时仍0.2.1；源码指纹另行绑定，未将失败安装写为成功。
- `/workspace/scratch/21b6407fe524/.venv311/bin/python scripts/acceptance_revision.py --root /tmp/evidence-v022-acceptance`：全新目录、一次完整验收（最终结果见DELIVERY与acceptance_record.json）。

开发阶段保留的测试失败：新增raw/scored聚合测试曾尝试覆盖已冻结的配置，正确触发FileExistsError（development-test-failure.txt）。改为独立crash-frozen.json后通过；属于测试编排问题，未修改冻结配置的拒绝覆盖行为。之后新增SQLite文件替换/报告只读测试，最终全套97项通过。局部回归输出targeted-tests-fixed.txt为18项阶段性结果，不冒充最终测试数。

本轮没有重跑第二轮完整本地验收。GitHub标准CI在最终提交后另行自动执行相同测试矩阵和完整验收，结果链接记录在PR与DELIVERY。


收尾发现并修正公开__version__发布标识后（包源码仅此一行变化），实际执行：

- `uv pip install --python /workspace/scratch/21b6407fe524/.venv311/bin/python --no-build-isolation --no-deps -e .`，exit0。
- `uv pip install --python /workspace/scratch/21b6407fe524/.venv/bin/python --no-build-isolation --no-deps -e .`，exit0；两环境版本均0.2.2，安装输出已保存。
- `.../.venv311/bin/python -m pytest -q --basetemp=/tmp/v022-final311`：**98 passed, 52.67s**。
- `.../.venv/bin/python -m pytest -q --basetemp=/tmp/v022-final312`：**98 passed, 56.06s**。增加了版本一致性测试并加强人工支持集覆盖断言；final输出为最终计数，初期97项输出保留。
- 双Python再次运行`python scripts/contract_lint.py`、`git diff --check`，均exit0。
- `.../.venv311/bin/python /tmp/post022.py`：断言包源码与完整排程时仅__init__.py一行版本不同；对两份report逐字复算相等，对原始数据/真值绑定的1872任务重放全部一致。源码旧/新指纹与逐文件映射见source-provenance.json，输出post-metadata-check.txt。
- `.../.venv311/bin/python /tmp/archive022.py`：949个原产物逐文件哈希相同后归档；任务/事件/ledger各936×2对账一致；原失败文件哈希未变。

本地数据生成与搜索排程只完整执行一次；收尾重做的是发现版本不一致后的单元/契约/复算/重放检查。GitHub CI从最终提交重新安装0.2.2并执行独立完整排程，确切结果在PR交付记录绑定。
