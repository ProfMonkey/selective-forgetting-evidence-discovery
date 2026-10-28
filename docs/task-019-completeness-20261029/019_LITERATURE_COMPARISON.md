# 019_LITERATURE_COMPARISON — 证书原型的已有研究对照

## 结论

有限域内精确枚举全部最小支持集，不是本原型首创。why-provenance 把答案解释为足以推出答案的输入子集；why-minimal provenance 涉及包含关系最小解释。查询完整性研究讨论部分完整数据库上的答案何时可被证明完整。机制 A 应定位为工程验证器，而非新理论贡献。

## 可核查文献

1. Simon Razniewski & Werner Nutt, “Completeness of Queries over Incomplete Databases,” PVLDB 4(11):749–760, 2011. DOI: https://doi.org/10.14778/3402707.3402715. 正式发表，研究不完整数据库上的查询完整性条件。
2. Alan Nash, Luc Segoufin & Victor Vianu, “Views and Queries: Determinacy and Rewriting,” ACM TODS 35(3), Article 21, 2010. DOI: https://doi.org/10.1145/1806907.1806913. 正式发表，研究可观察视图是否足以唯一决定查询结果。
3. Todd J. Green, Grigoris Karvounarakis & Val Tannen, “Provenance Semirings,” PODS 2007:31–40. DOI: https://doi.org/10.1145/1265530.1265535. 正式发表，以代数标注表达关系查询来源，涵盖 why-provenance。
4. Marco Calautti, Ester Livshits, Andreas Pieris & Markus Schneider, “The Complexity of Why-Provenance for Datalog Queries,” Proc. ACM Manag. Data 2(2), 2024. DOI: https://doi.org/10.1145/3651146. 正式发表，研究 Datalog why-provenance 的数据复杂度。
5. Marco Calautti, Mostafa Milani & Andreas Pieris, “Diverse Why-Provenance for Datalog Queries,” arXiv:2610.24707, 2026-10-17. https://arxiv.org/abs/2610.24707. 预印本，研究从 why-provenance 中选择少量多样解释；摘要指出完整解释集合可能很大、枚举成本高。
6. Marco Calautti, Ester Livshits, Andreas Pieris & Markus Schneider, “Computing the Why-Provenance for Datalog Queries via SAT Solvers,” AAAI 2024:10459–10466. DOI: https://doi.org/10.1609/aaai.v38i9.28914. 正式发表，展示用 SAT 增量计算解释。

## 严格差异

- 机制 A 与有限域支持解释/why-minimal provenance 高度重叠；新增价值是可复现、失败关闭和三态语义，不是新算法。
- 机制 B 的带外信任根可认证“谁对哪个范围作了什么声明”，但不自动证明数据真值或现实世界完整。HMAC 是测试夹具，不是新密码学机制。
- 当前预算模型仅在访问预算耗尽时返回 UNKNOWN；未证明更低复杂度或更强语义保证。
- 目前没有足够证据主张原创方法论文。若继续研究预算感知停止，应提出 sound 的未探索前沿上界，并与 query-completeness/why-provenance 直接比较。
