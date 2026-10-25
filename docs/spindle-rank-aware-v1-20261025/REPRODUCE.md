# 复现与完整性

执行源码提交：`51492234321239542802975d04304b169abdda4b`。开发计划先行提交：`0d549367cea60ef3ae0e2bd40472b9e3182bd545`。最终交付提交另见 DELIVERY_VERSION.json。基底为远端实际核对的 `257e6009d48f5da496070e8d2579ed5e806eaf52`，树 `c7dea554799542fe14622df5a1b2fff3bc12fda3`。

1. 从源码包恢复完整仓库副本，使用独立环境；安装项目及上述实际测试依赖。
2. 数据保持原 720 个 development 任务/240 家族；恢复 3 个 development SQLite、TASKS/FAMILIES/TRUTH/MANIFEST，路径可在脚本常量 DATA 显式配置。完整原数据仍通过上一轮 controlled_data_and_truth_20261025.zip 获取，不重新生成或换名。
3. 核对冻结开发清单中的 SHA256。方法只收到 PublicInput 和统一 Port，参考答案只交评估器。
4. 原 artifacts 只读保留；新实验必须更换 OUT 目录，脚本拒绝覆盖同名家族包。运行主脚本后执行报告脚本。
5. raw 包内每家族 90 个计划单元，ROWS.json、PLAN.json、RESOURCE.json；实际运行目录有 registration.json、report.json、report.jsonl、registry.json、report.json.delivery 签名/内容寻址副本。
6. 通过 RAW_ARCHIVE_MANIFEST.json 对每个家族 ZIP 校验 SHA256；ACCOUNTING.json 必须无缺失、无重复、无隐匿失败。独立重算使用 current_matrix.replay，并非信任 CSV。

原临时工作目录丢失，因此从实际远端 Git 树逐 blob 验证恢复，未声称在仍存活的旧工作区继续。恢复期间的工具地址/本地 Git 字符串处理错误不代表实验失败，已改为确切 ref API、NUL 路径、强制纳入既有受忽略追踪证据与精确提交字节复原；原始实验日志未重建或伪造。
