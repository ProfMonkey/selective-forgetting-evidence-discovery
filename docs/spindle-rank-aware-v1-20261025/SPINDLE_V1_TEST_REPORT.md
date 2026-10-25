# 本地测试与开发复核证据

- 初次全套：436 通过、1 失败。失败为恢复环境未安装项目 metadata；实际安装本项目后修复，未改旧测试断言。
- 第二次全套：437 通过、1 失败。新增条件惩罚夹具含多个事实但用旧默认单事实解析器，只观测到一条边，无法触发 degree>=3；改为显式全事实测试解码器，生产方法本来就经 MultiFactBridge.decode。没有改生产阈值以通过测试。
- 最终完整套件：440 passed，退出码 0，原始输出 full-final.txt。包含候选融合、重复计费、双端公平、rank7 alias、死分支、无隐藏输入、所有 K 与查询守卫、条件性 hub、真实平台多事实访问账本等 25 项新检查。
- 全部主开发运行 21,570 次均保存签名报告、证明、账本和原始日志，原独立 replay 检查预算、实际证明及 SR/ER。归档再次验证 CRC、日志哈希、行清单与开发身份。
- 另选 chain/multiroute 各字典序第一开发家族，完整 180 次重跑，候选 ID、提交证明、覆盖和预算一致，不加入主比较分母。
- 历史六份指定案例只读重算通过，没有运行新方法于 heldout。
- 第一版分析脚本有括号未闭合 SyntaxError，原日志保留；改正后重生成派生报告，未重跑方法、改分数或覆盖首次失败。

命令：

```bash
PYTHONPATH=src:/path/rank-v1-deps:/path/rank-v1-package python -m pytest -q
PYTHONPATH=src:/path/rank-v1-deps python scripts/spindle_rank_v1_development.py
PYTHONPATH=src:/path/rank-v1-deps python scripts/spindle_v1_diagnose.py
PYTHONPATH=src:/path/rank-v1-deps python scripts/spindle_v1_report.py
```

实测依赖 cryptography 46.0.3、pytest 8.3.5、networkx 3.4.2；与 pyproject 可选 r3 钉住 50.0.2 的安装建议不同，本轮如实记录实际开发环境，不宣称完成干净的正式环境复现。源码、数据、规则语义和所有方法使用同一实际环境，签名均实际核验通过。
