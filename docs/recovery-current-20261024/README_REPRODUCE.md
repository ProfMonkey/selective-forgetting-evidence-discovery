# 复核和重跑

1. 原始目录、失败、NA与新运行分开。先将主包中的`historical-base.zip`解压，取其`formal-preparation`；再将本轮主包的同名目录覆盖其新版本源码和新材料；最后将8个`raw-heldout-worker-*.zip`解压到同一父目录。所有分片路径均以`formal-preparation/`开头。
2. 安装Python3.12、`cryptography==50.0.2`、`networkx==3.5`、`pytest==8.3.5`；平台本体无付费API依赖。FCA官方MIT核已在vendor/bfr，不需要模型权重。
3. `PYTHONPATH=src python -c "from evidence_platform.protocol_r3.durable_delivery import verify_delivery; ..."`读取指定report路径，可逐项验证活文件、备份、manifest和SQLite。此操作不重跑算法、不改变成绩。独立语义重放入口为`scripts/current_matrix.py`中的`replay(report_path, readonly_corpus_db, reference, runner_registry_path)`，必须使用相应冻结规则/任务真值/注册表。
4. SHA清单与每分片CRC/逐成员hash验证结果在`ARCHIVE_VALIDATION`；不要仅看ZIP能够打开。
5. 重跑必须更换输出目录和run_id。`current_benchmark.py`、`current_matrix.py`故意拒绝复用既有目录，不应通过删除旧文件绕开。优先在新检出副本中将输出根改为新的实验ID，并将该改动纳入新源码/配置哈希。
6. 正式范围是预先固定的作者生成结构化benchmark描述性子范围。当前不允许把新成绩写入旧报告，不运行旧保留集调参，不把自然语言未裁定任务删掉冒充完整协议通过。
7. 原生IRCoT/MDR/Efficient权重和完整系统条件未具备，本包不包含或下载大型权重。不要将FCA付费池适配或Yen参考标为原论文完整复现。

实际运行入口和退出码见`evidence/recovery-current-20261024/MATRIX_COMMANDS.json`、原始固定计划及每个worker的manifest。原运行源码提交与交付文档提交分别记录。
