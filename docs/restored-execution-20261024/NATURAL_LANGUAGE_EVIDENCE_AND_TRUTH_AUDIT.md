# 实际来源与审核

HotpotQA官方页面https://hotpotqa.github.io/ 明示CC-BY-SA4.0。本次从hotpotqa/hotpot_qa固定revision实际下载distractor validation parquet，官方LFS核验，27452575字节、SHA256=c20b638ca82b21d04fe12e14ff417ad05153d4d215a65de54497fca4e972f7c6；revision与元数据在SOURCE_MANIFEST。

实际7405题、18005参考引用、18004可定位跨度、1无效引用。qid5ae61bfd5542992663a4f261的Jimmy Butler (basketball)第902句越界；保留原文和invalid项，不猜正确位置。每条有效引用记录码点与UTF8双坐标。支持标题共享分量6472，不是独立事件证明，不把题号直接当家族。

4次实际单模型候选审核，原文/来源/跨度/问题/模型/版本/原始prompt/output/Token/政策哈希均留存；全部UNJUDGED，正式准入0。不冒充独立模型或真人金标；不要求真人审核。作者QA支持句不等于冻结D01下所有最小规范事实路线的穷尽真值，typed目标解释未认证，自然SR的完整参考分母仍未建立。来源审计完成不等于自然语义门禁通过。