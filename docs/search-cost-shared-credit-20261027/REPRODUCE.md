# 独立复现（Python 3.12）

方法代码在结果前冻结于 c951cb9e41c33b54d3dc6b2bec7bf5947ea242dc。最终结果提交只补证据、事后解释脚本和报告；旧方法及本次候选不再更改。使用最终交付提交的干净检出，按 DELIVERY.json 校验两个下载包 SHA256。

```bash
python -m pip install pytest==8.3.5 networkx==3.4.2 cryptography==50.0.2 numpy==2.3.5
python -m pip install --no-build-isolation -e .
export PYTHONPATH=.:src:scripts
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m pytest -q
python scripts/contract_lint.py
```

## 仅恢复已保存运行并独立重算（不重新搜索）

1. 将 `search_cost_development_20261027.zip` 解压到仓库根目录，得到 `artifacts/search-cost-20261027/development-attempt0` 下的原始家族 ZIP 和 ROWS。
2. 将 `search_cost_diagnostics_20261027.zip` 解压到仓库相邻的 `cost-delivery` 目录。它的 `current_cost` 是原始分析参考，不覆盖仓库中将要新计算的结果。
3. 将其中的已验收原包解压到相邻 `cost-original-evidence/extracted`。

```bash
unzip -q /download/search_cost_development_20261027.zip -d .
unzip -q /download/search_cost_diagnostics_20261027.zip -d ../cost-delivery
mkdir -p ../cost-original-evidence/extracted
unzip -q ../cost-delivery/historical_runtime/accepted_runtime_20261026.zip -d ../cost-original-evidence/extracted
```

按已有manifest恢复原始开发数据和每个家族原始成员；拒绝覆盖任何不同字节的文件：

```bash
python - <<'PY'
from pathlib import Path
import json,zipfile,hashlib
from search_cost_diagnose import OLD,DATA,restore_bound_files
from search_cost_development import RUN,sha
p=json.loads((OLD/'PLAN.json').read_text())
expected={**p['data_files'],**{n+'.sqlite':h for n,h in p['corpora'].items()}}
restore_bound_files(OLD/'inputs/controlled_data_and_truth_20261025.zip',DATA,expected)
completed=json.loads((RUN/'COMPLETE.json').read_text())
for family in completed['families']:
    source=RUN/'raw'/(family['family']+'.zip')
    assert sha(source)==family['archive']['sha256']
    target=RUN/'runs'/family['family']
    with zipfile.ZipFile(source) as z:
        inventory=json.loads(z.read('INVENTORY.json'))
        assert z.testzip() is None
        for name in z.namelist():
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            raw=z.read(name)
            if name in inventory:assert hashlib.sha256(raw).hexdigest()==inventory[name]['sha256']
            dest=target/name;dest.parent.mkdir(parents=True,exist_ok=True)
            if dest.exists():assert dest.read_bytes()==raw,('NO_OVERWRITE',dest)
            else:
                with dest.open('xb') as f:f.write(raw)
PY
```

从原始签名日志重放全部已执行任务，重新核验实际正文、提交证明、SR/ER，以及候选/分支成本；不写原日志：

```bash
python - <<'PY'
import json,sqlite3
from search_cost_development import RUN,CONFIG,validate,Reader,boundary_audit
from search_cost_diagnose import DATA,cost_one
from current_matrix import replay,reference
plan=json.loads((CONFIG/'FROZEN_PLAN.json').read_text());validate(plan)
tasks={t['task_id']:t for t in json.loads((DATA/'TASKS.json').read_text())}
truth=json.loads((DATA/'TRUTH.json').read_text());checked=0
for row in json.loads((RUN/'ROWS.json').read_text()):
    if row['status']!='EXECUTED_REPLAYED':continue
    t=tasks[row['task_id']];assert t['split']=='development'
    rp=RUN/row['report'];db=sqlite3.connect('file:'+str((DATA/(t['corpus']+'.sqlite')).resolve())+'?mode=ro',uri=True)
    result=replay(rp,db,reference(t,truth[t['task_id']]),rp.parent/'registry.json');db.close()
    assert result['metrics_recomputed']
    cost=cost_one(rp,truth[t['task_id']],t);assert cost['counts']==row['counts']
    if row['method']=='spindle_boundary_priority_v3':boundary_audit(Reader(rp.parent.parent),dict(run_id=rp.parent.name,K=row['K'],opened=row['opened']))
    checked+=1
assert checked==14380
print('INDEPENDENTLY_REPLAYED',checked)
PY
python scripts/search_cost_analyze.py
python scripts/search_cost_postmortem.py
```

新的汇总与 `../cost-delivery/current_cost/DEVELOPMENT_SUMMARY.json`、`K16_MECHANISM_CASES.json` 等原始参考对照。成本诊断旧样本的完整复算可另运行：

```bash
python scripts/search_cost_diagnose.py
python scripts/search_cost_branch_credit.py
```

不要重复覆盖已存在的派生结果；用另一个干净检出或另一个输出副本重新复算。

## 从头重新执行开发搜索

必须另用干净检出，不能与上面恢复的原始运行目录混用。准备相邻原始数据及历史诊断输入后，直接使用Git内已经冻结的配置，不再次prepare选样：

```bash
python scripts/search_cost_development.py run
python scripts/search_cost_analyze.py
python scripts/search_cost_postmortem.py
```

如需重新测量三既有方法的独占CPU互斥成本分解，在相邻OLD原始证据可用时单独执行 `python scripts/search_cost_components.py`。其输出必须与旧INVARIANT完全相等。所有命令逐条等待完成，独占输出目录，不覆盖历史。重新搜索会产生新密钥和身份，签名字节/耗时不要求相同；策略轨迹、证明内容和SR/ER在同输入/实现下应可复现。不会使用任何确认集调参。
