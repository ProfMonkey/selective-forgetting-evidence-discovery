# 复现

首轮执行提交：`c99d03d156b62f6320a835e0c87a968c4b06cdd0`。后续执行提交：`8782c8b2471962b86f574ecddb3898bb77d7e363`。两份FROZEN_PLAN在对应方法分数前提交；后续为有时间顺序的开发扩展，不伪装成首轮预注册或新确认性实验。

```bash
PYTHONPATH=src:/path/rank-v1-deps:/path/rank-v1-package python -m pytest -q
PYTHONPATH=src:/path/rank-v1-deps python scripts/spindle_k16_loss_forensics.py
PYTHONPATH=src:/path/rank-v1-deps python scripts/spindle_k16_v2_development.py
PYTHONPATH=src:/path/rank-v1-deps python scripts/spindle_k16_v2_analysis.py
PYTHONPATH=src:/path/rank-v1-deps python scripts/spindle_age_fair_development.py
PYTHONPATH=src:/path/rank-v1-deps python scripts/spindle_age_fair_analysis.py
```

实际环境承接v1：Python3.12、pytest8.3.5、cryptography46.0.3、networkx3.4.2。原数据和三份development SQLite哈希见配置；不重新生成。原数据包见上一轮下载清单。脚本DATA常量可显式指向已核对数据目录。OUT必须换为新目录，拒绝覆盖首次家族ZIP。

原始包内每个家族有PLAN、ROWS、RESOURCE及签名报告/日志/来源凭据；first_stage每家族120单元，age_fair_extension每家族30单元。RAW_MANIFEST给出SHA256。独立验证用current_matrix.replay，不是只相信CSV。保留所有NOT_APPLICABLE。

源码与Git历史通过唯一科研仓库交付；数据、原始运行和结果包单独交付，不复制Git仓库到数据文件中。
