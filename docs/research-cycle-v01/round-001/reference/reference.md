# 全量诊断参考

正文扫描：1000 条；任务：12；耗时：73.6 ms。
参考集表示正向最小支持集合；完整正文中的否定证据另行报告。
超过分量上限会明确返回未完成；这不是自然语言证据完备性证明。

| 类型 | 分量大小 | 最小支持集数 | 标注一致 | 完整正文可恢复 |
|---|---:|---:|---|---|
| missing | 2 | 0 | True | False |
| redundant | 5 | 2 | True | True |
| same_name | 3 | 0 | True | False |
| contradiction | 1 | 1 | True | False |
| alternative | 5 | 2 | True | True |
| cycle | 4 | 1 | True | True |
| multi_end | 4 | 1 | True | True |
| multi_hop | 3 | 1 | True | True |
| false_meeting | 3 | 0 | True | False |
| alias | 4 | 1 | True | True |
| reverse | 3 | 1 | True | True |
| direct | 1 | 1 | True | True |
