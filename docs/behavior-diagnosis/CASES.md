# 失败案例与可复查入口

## 停止案例

完整原始可见状态与未找回ID：stopping_failures.json。这些ID是离线评估字段，搜索器看不到。

- base / t_5765441d5c1539c63fc09372：打开10条后停；最后选择前有3个活动游标，nav_drought=3。SR=0.0。停止后遗漏2条参考证据。
- long / t_5765441d5c1539c63fc09372：打开10条后停；最后选择前有3个活动游标，nav_drought=3。SR=0.0。停止后遗漏2条参考证据。
- stress / t_095570980d9235a0440ae48d：打开11条后停；最后选择前有3个活动游标，nav_drought=3。SR=0.0。停止后遗漏3条参考证据。
- stress / t_8d4e42faf24e6773bc9cbdbe：打开14条后停；最后选择前有4个活动游标，nav_drought=3。SR=0.0。停止后遗漏1条参考证据。

## 调度案例（验证集）

- cache：base，种子20261101，reverse，t_102ae27a507026d8b0d49dbf，K8；原SR=1.0，新SR=0.0，差值=-1.0。在对应run的action_diagnosis.csv按任务ID过滤，比较分支query、序号与visible_state_before_selection；原始event记录真实排序。
- novelty：base，种子20261101，reverse，t_102ae27a507026d8b0d49dbf，K8；原SR=1.0，新SR=0.0，差值=-1.0。在对应run的action_diagnosis.csv按任务ID过滤，比较分支query、序号与visible_state_before_selection；原始event记录真实排序。

## 阅读顺序

先看直接gain，再看后续导航来源，再看独立重跑的paired差值；不能从非支持标签直接推出无用。预B低收益与B后尾部必须分开。
