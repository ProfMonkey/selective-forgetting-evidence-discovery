# Task 020 — D01 rule-by-rule coverage audit

Date: 2026-10-29  
Repository: `ProfMonkey/selective-forgetting-evidence-discovery`  
Source rule matrix: `configs/formal-preparation/RULE_CONFORMANCE_MATRIX.json`, blob `3f32550fca92fa877e8f867e025a112f797ce803`, read at source commit `91330f64a16ae0ef3675198112277de3a2b1df99`.

## Executive result

The audit covers the 17 entries `D01-R00` through `D01-R16`: R00 is the versioning/publication meta-rule, and R01–R16 are the 16 substantive rules. The formal rule package remains `DRAFT_PENDING_FORMAL_APPROVAL`; this audit does not change the recorded approval status.

Existing matrix conclusion counts for these 17 entries: {"通过（仅结构化开发契约）":12,"部分通过":5}.

Historical proof-tree inspection covered only rule applications actually present in archived submitted proofs: `SOURCE`, `R03`, `R04`, and `R05`. It cannot be used to mark R00–R16 all passed. In particular, an absent rule application is “not exercised in archived proofs”, not “passed”.

## D01 rule-by-rule matrix

| Rule | Existing status | Named implementation/test evidence | Proof trees | Remaining gap from source matrix |
|---|---|---|---|---|
| D01-R00 规则版本固定与公开 | 通过（仅结构化开发契约） | `test_R00_wrong_rule_fingerprint` | Not observed | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R01 只使用显式、有限、单调规则 | 通过（仅结构化开发契约） | `test_R01_monotonic_finite_no_explosion` | Not observed | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R02 目标的合取子目标必须全部满足 | 通过（仅结构化开发契约） | `test_R02_missing_conjunct / test_10_interval_and_conjunction` | Not observed | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R03 关系传递只按类型授权 | 通过（仅结构化开发契约） | `test_01_type` | Observed, bounded check only | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R04 反向关系必须显式声明 | 通过（仅结构化开发契约） | `test_11_inverse_conversion` | Observed, bounded check only | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R05 别名仅按显式、可追溯证据建立 | 通过（仅结构化开发契约） | `test_03_alias` | Observed, bounded check only | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R06 关系类型转换只按明示规则 | 通过（仅结构化开发契约） | `test_11_inverse_conversion` | Not observed | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R07 目标时点的有效期约束 | 部分通过 | `test_R07_second_domain_point_boundary; time codec checks: test_09_time, test_21_time_timezone_date, test_22_dst` | Not observed | 秒级点由[t,t+1)测试；原生instant目标、模糊时间与完整元数据未接入。 |
| D01-R08 区间目标必须有完整时间覆盖 | 通过（仅结构化开发契约） | `test_10_interval_and_conjunction` | Not observed | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R09 时间未知不自动等于全时段有效 | 部分通过 | `test_09_time; test_09_time, test_21_time_timezone_date, test_22_dst` | Not observed | unknown/timeless分离已测；明确无界端点及关系字典授权未完整实现。 |
| D01-R10 证明必须非空并有证据根基 | 通过（仅结构化开发契约） | `test_R10_no_source_proof / test_13_cycle_empty` | Not observed | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R11 循环不能自我证明 | 通过（仅结构化开发契约） | `test_R11_cycle_has_no_arbitrary_support` | Not observed | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R12 正向与显式反向主张分开推导 | 部分通过 | `test_12_conflict` | Not observed | 原子目标正反分开且冲突不使正证明失效；合取反驳规则未定义，不取所有子目标反向作为默认。 |
| D01-R13 目标歧义必须显式处理 | 部分通过 | `test_12_conflict (state only)` | Not observed | 只能接收外部ambiguous标志；未实现目标多解释集合、裁决和条件证明接口。 |
| D01-R14 记录级包含关系最小性 | 通过（仅结构化开发契约） | `test_R14_inclusion_minimal_not_shortest / test_20_record_minimality` | Not observed | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R15 记录最小性与事实路线最小性分开 | 通过（仅结构化开发契约） | `test_02_sources / test_20_record_minimality` | Not observed | 结构化开发域通过；正式关系/解析/版本包仍待批准与真实数据验收。 |
| D01-R16 来源与文本跨度必须可追溯 | 部分通过 | `test_R16_receipt_exact_span_and_wrong_goal` | Not observed | 结构JSON实际片段凭据已接入新pilot；旧方法/S摘要凭据与独立可信封存未完整接入。 |

## Actual test execution on the recovered source snapshot

- `tests/r3`: **220 passed, 0 failed**.
- `tests` root suite: **8 passed, 0 failed**.
- Combined: **228 passed, 0 failed**.
- The checked local source snapshot matches the source commit for these five critical files by Git blob SHA: `src/evidence_platform/protocol_r3/path_truth.py`, `tests/r3/test_preparation.py`, `tests/r3/test_followup_rules.py`, `tests/r3/test_contracts.py`, and `tests/test_platform.py`.
- Python emitted `ResourceWarning` messages about unclosed SQLite connections during part of the R3 suite; tests still passed. This is a cleanup-quality issue worth tracking, not a rule-correctness failure established by this run.
- No CI was triggered; no formal performance experiment was run; no production algorithm, frozen dataset, metric, or historical result was modified.

## What this audit can and cannot conclude

### Supported
1. The recovered code's existing R3 suite passes locally under Python 3.13.5.
2. The source rule matrix has been converted into a rule-by-rule gap register without changing its statuses.
3. The archived confirmation proof trees were internally consistent for the specific SOURCE/R03/R04/R05 cases checked by the independent proof audit.
4. Known blockers are now explicit per rule rather than being hidden behind a global “tests passed” label.

### Not supported
1. “All 16 substantive rules are fully implemented and formally accepted.”
2. “Every possible combination of D01 rules has been independently enumerated.”
3. “The natural-language interpretation, interval-refutation, and semantic summary paths are fully validated.”
4. “The benchmark is complete relative to real-world facts.”
5. “The method has confirmed superiority.”

## Required closure order

1. Keep D01 package approval status unchanged until the authorized rule package and interpretation/parser versions are actually frozen.
2. Resolve R07/R09 time semantics and metadata gaps; test explicit boundary counterexamples.
3. Resolve R12's conjunctive and interval refutation semantics without converting missing evidence into refutation.
4. Close R13's complete interpretation-set / ambiguity pipeline against a frozen parser/annotation contract.
5. Close R16 beyond exact structured quotations only if a defensible independent semantic-review contract is available; hashes alone do not prove entailment.
6. Exercise every declared rule in an independently implemented oracle and add interaction tests for the cross-rule combinations in scope.
7. Only after the rule package, truth, baselines, and statistical protocol pass their separate gates should any new confirmatory experiment be considered.

## Machine-readable companion

`020_D01_RULE_COVERAGE_MATRIX.json` preserves each source matrix row's current conclusion, implementation/test reference, known gap, and whether that rule appeared in archived proof trees. No approval or conclusion is upgraded by this report.
