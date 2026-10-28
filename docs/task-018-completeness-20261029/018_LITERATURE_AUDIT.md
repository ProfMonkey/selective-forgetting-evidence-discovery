# 018_LITERATURE_AUDIT — 相关理论与创新性审计

## 结论

本轮没有发现已充分证实的新方法贡献。查询答案完整性、view determinacy、why-provenance、支持子集枚举复杂度、数据库 resilience、规则证书和部分观察下的概率验证都已有直接近邻。不能把“包含极小支持”“有效 proof 不等于全部 proof”“未见事实可能存在”“支持集证书”单独包装成首创。

## 直接相关文献

1. Simon Razniewski & Werner Nutt, “Completeness of Queries over Incomplete Databases,” PVLDB 4(11), 749–760, 2011. [原文 PDF](https://www.vldb.org/pvldb/vol4/p749-razniewski.pdf)。研究不完整数据库下哪些查询答案可被证明完整。覆盖“完整性需要范围/断言”，但不是预算化全部最小支持族。
2. Amihai Motro, “Completeness Information and its Application to Query Processing,” VLDB 1986；以及 “Integrity = Validity + Completeness,” TODS 14(4), 480–502, 1989. [DOI](https://doi.org/10.1145/76902.76904)。完整性元信息与查询处理的经典基础。
3. Dan Nash, Luc Segoufin & Victor Vianu, “Views and Queries: Determinacy and Rewriting,” ACM TODS 35(3), Article 21, 2010. [ACM](https://dl.acm.org/doi/10.1145/1806907.1806913)。若两个世界在可见 view 上相同却对目标查询输出不同，则 view 不确定该查询；我们的支持族反例是这个概念的应用。
4. Todd J. Green, Grigoris Karvounarakis & Val Tannen, “Provenance Semirings,” PODS 2007. [作者论文](https://web.cs.ucdavis.edu/~green/papers/pods07.pdf)。用代数表达替代推导和联合依赖；替代支持与 provenance 不是新主题。
5. Marco Calautti, Ester Livshits, Andreas Pieris & Markus Schneider, “The Complexity of Why-Provenance for Datalog Queries,” 2023. [arXiv:2303.12773](https://arxiv.org/abs/2303.12773)。研究输入事实子集作为查询解释及其复杂度；递归 Datalog 的 why-provenance 有内在困难。
6. Marco Calautti, Mostafa Milani & Andreas Pieris, “Diverse Why-Provenance for Datalog Queries,” arXiv 预印本，2026-10-17. [arXiv:2610.24707](https://arxiv.org/abs/2610.24707)；[实现 artifact](https://github.com/mostafamilani/datalog-div-prov)。把“从 why-provenance 中挑少量多样解释”形式化为优化问题，并指出其困难性。它不是隐藏支持族完整性证明，但直接覆盖替代解释枚举。
7. Yukun Yang, “Minimum-Cost Robust Evidence Certificates for Horn Reasoning under Correlated Source Failures,” arXiv 预印本，2026-10-19. [原文](https://arxiv.org/html/2610.25865v1)。研究有限 Horn 规则下，在来源域撤回时仍保有支持的最低成本证书，包含记录/事实区分与最小支持。它的证书目标是故障鲁棒性，不是隐藏数据下证明所有支持已找齐。
8. Luise Ge & Brendan Juba, “Query-Driven Learning for Lifted Reasoning,” arXiv 预印本，2026-10-26. [arXiv:2610.34747](https://arxiv.org/abs/2610.34747)。在 bounded-concealment 假设下研究部分观察、空间受限 lifted proof 和 PAC-validity 保证；不是有限记录支持族精确枚举，但足以否定“部分观察下验证”这一宽泛问题是全新主题。
9. Ariel Freire, Wolfgang Gatterbauer, Neil Immerman & A. Meliou, “The Complexity of Resilience and Causality for Relational Queries,” VLDB Journal 25, 233–259, 2016. [arXiv](https://arxiv.org/abs/1508.01557)。研究删除输入后答案是否失效及最小删除/韧性，与支持族有紧密联系，但不是预算内找齐所有支持。
10. Raymond Reiter, “On Closed World Data Bases,” 1978. 闭世界假设的经典工作。只有在明确封闭域内，未出现才可能按该域语义解释；开放世界缺失不能自动变成否定。

## 覆盖对照

- 最小支持族定义：why-provenance/Horn support 已覆盖，非新。
- 完整支持枚举：已有 provenance、SAT 枚举与复杂度研究，非新。
- 不可区分性：是 view determinacy/open-world 理论的直接应用，非新定理。
- 证书：已有 provenance 和 Horn 鲁棒证书近邻；必须明确证书对象与量词顺序的区别。
- 可能增量：将完整支持族完整性证书绑定到唯一正文访问预算、候选/打开/proof 分层、记录级与事实级支持分离，并给出可验证的停止条件。当前尚未证明该组合具备首创性。

文献事实与我们的推论分开：上面关于论文研究对象的描述是原论文内容；将支持族当作集合值查询、以及任务 018 的具体 W1/W2 构造，是本项目的应用推论；“语义前沿上界比已有 completeness reasoning 更强”仍是假设，未证明。
