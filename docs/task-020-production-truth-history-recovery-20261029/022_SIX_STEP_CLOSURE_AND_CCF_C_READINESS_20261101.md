# Task 022 — 六步闭环审计与 CCF-C 投稿准备状态

Date: 2026-11-01  
Repository: `ProfMonkey/selective-forgetting-evidence-discovery`  
Branch: `work/task-020-production-truth-history-recovery-20261029`  
Audited implementation head before this report: `6879bd1612f1f43d447cde268432ea3a2ab6db34`  
Scope: read-only evidence reconciliation plus paper-preparation decisions. No formal protocol, metric, historical result, heldout data, or production search algorithm is changed by this report.

## Executive decision

**The six workstreams have been consolidated into one auditable status, but they are not all complete and the project is not CCF-C submission-ready.** The archive recovery and one bounded production-truth audit are complete; several protocol items are only valid in a structured subdomain; the latest durability changes still lack runtime execution; no strong modern paper baseline has passed full admission; no new independent heldout confirmation has been run.

Do not translate this report into “all gates passed”. The purpose is to prevent old blockers, later recovery evidence, and unexecuted latest patches from being mixed together.

## 1. Exact status of the six requested workstreams

| Workstream | Current verdict | Evidence-backed result | What is still required |
|---|---|---|---|
| 1. Run current code/tests and repair failures | **NOT COMPLETE** | Historical recovered snapshot had R3 220/220 and root 8/8 in an earlier run; R09 repair later reported 240 tests + 42 subtests. | The current branch head includes later durability and event-envelope patches. Their regression tests have not been executed on this exact head. Full repository pytest previously timed out around 61%; SQLite ResourceWarnings remain. |
| 2. Production generator and independent truth | **BOUNDED PASS** | Exact source commit `060b1aa...`; real generator produced 1,000 memories / 36 tasks; production validate PASS; independent oracle checked 4,416 subsets, 0 mismatches. | Extend beyond the one throughput/interface_acceptance configuration and the limited fragment: directed link reachability, alias equivalence, inverse-link reversal. Do not call this universal D01 or real-world truth validation. |
| 3. Recover and audit historical archives | **PASS for recovered archive scope** | Five outer SHA-256 values matched; 240 inner ZIP hashes/integrity checks passed; 21,540 streams, 2,188,460 events, zero chain/log/identity/metric mismatches; 60 explicit NOT_APPLICABLE_UNKNOWN_TIME cells. | Preserve the originals and manifests. The 60 NA cells remain NA; they are not missing runs and must not be imputed. This is archive replay/audit, not a fresh search rerun. |
| 4. Close R07/R09/R12/R13/R16 and formal rule contract | **PARTIAL** | R07 structured UTC/date codec; R09 development fail-closed allowlists; R12 bounded explicit counterexample/refutation; R13 schema-pinned structured interpretation manifests; R16 configured source-span/reviewed-summary receipts. | R07 no general natural-language time parser; R09 no frozen evidence-backed relation/time authorization catalog and production migration; R12 no complete approved cross-rule semantics; R13 no parser completeness; R16 no universal semantic entailment verifier. D01 remains DRAFT_PENDING_FORMAL_APPROVAL. |
| 5. Strong reproducible baseline and final confirmation | **NOT COMPLETE** | Official sources and versions were inventoried; several methods were honestly blocked by unavailable checkpoints, dependencies, indexes, or unresolved code/license. A historical base IRCoT adaptation and Yen path reference are not native strong-system admission. | At least one competitive method must run under identical information visibility, unique-body budget, candidate rules, and proof verification. Official reproduction and local adaptation must remain separate. Freeze family split/preregistration before untouched heldout confirmation. |
| 6. Manuscript and reproducibility package | **PREPARATION PARTIAL** | A defensible paper direction and evidence inventory exist; this report freezes a cautious scope and claim boundary. | Need complete related-work comparison, full reproducibility bundle, current exact-commit test evidence, strong baseline, preregistration, independent confirmation, final manuscript and independent technical review. |

## 2. Reconciliation of apparently contradictory history reports

Some earlier files say the production source and historical archives were missing. Those are interim reports and are superseded by `020_RECOVERY_RECHECK.md` plus the machine-readable audit summaries:

- `020_INDEPENDENT_PRODUCTION_TRUTH_AUDIT.json`
- `020_HISTORICAL_LOG_AUDIT_SUMMARY.json`
- `020_FINAL_STATUS.json`

Controlling recovery facts:

1. The raw streams are named `report.jsonl` inside each family ZIP, not a top-level `events.jsonl`. This naming mismatch contributed to the earlier false missing-log diagnosis.
2. The four raw volumes and evidence ZIP were recovered from the user's Library; all five outer hashes match their historical manifest declarations.
3. All 240 inner family ZIPs match the final archive manifest.
4. The production generator was actually executed on a bounded configuration and compared against an independent finite oracle.
5. Earlier “not found / BLOCKED_IMPORT” documents describe an earlier environment attempt. They must not be used as the final recovery verdict.

The historical proof audit covers SOURCE/R03/R04/R05 observed proof applications and receipt linkage. It does not certify unobserved D01 rules or arbitrary real-world truth.

## 3. Latest code changes: review status, not test status

The latest implementation commit before this report is `6879bd1612f1f43d447cde268432ea3a2ab6db34`. It includes:
- durable delivery chain/canonical JSONL checks;
- performance-log failure handling and persistence checks;
- atomic runner-registry publication and best-effort rollback after final directory-sync failure;
- a pinned `requirements-test.lock` referenced by CI;
- rejection of caller-supplied reserved event envelope fields (`seq`, `phase`, `kind`, `previous`, `hash`) in audit and performance writers.

Regression tests were added for these cases. **They have not been run on this exact commit.** GitHub Actions were not triggered. A static read of GitHub blobs is not a substitute for Python execution. A direct clone attempt from the available execution container failed at DNS resolution; no remote shell/Codespace execution capability was available in this work session.

Do not merge these durability patches to `main` until the exact-head tests pass and the changes receive review. A test file existing in Git is not a passing test.

## 4. Recommended paper scope: narrow and defensible

The strongest currently defensible framing is a **structured, pre-normalized evidence-support discovery and evaluation protocol under partial observation and a unique-body access budget**.

Do not claim arbitrary natural-language understanding. A structured input scope avoids pretending that R07/R13/R16 general-language parsing is solved. The paper must state that canonical facts, relation types, time intervals, polarity, context, and interpretation status are supplied under a versioned annotation contract.

Working title:

**Auditable Discovery of Minimal Evidence Supports under Partial Observation and Fixed Access Budgets**

Potential contribution claims, all conditional on final validation:

1. A task model separating partially observed candidate discovery from proof verification, with each unique body access charged exactly once.
2. A benchmark/evaluation contract that distinguishes complete minimal support-family coverage, fact coverage, proof validity, and source provenance.
3. A reproducible audit trail connecting candidate exposure, body access, submitted proof, and independent verification.
4. A comparative study of search policies that reports budget-dependent trade-offs and negative results rather than assuming one policy wins.

Do not claim:
- that Spindle/boundary-priority is statistically superior;
- that the benchmark is complete relative to the real world;
- that all D01 rules are universally validated;
- that hashes or AI review prove semantic entailment;
- that a local adaptation is an official reproduction;
- that archived summary statistics constitute a fresh experiment.

## 5. Draft abstract (scope-limited; not submission-ready)

We study the discovery of minimal evidence supports when a system can inspect only a limited number of record bodies. The setting separates candidate retrieval from charged body access and from independent proof verification. We formulate evaluation measures that distinguish coverage of minimal support routes, coverage of facts participating in those routes, proof validity, and source-level provenance. We use a versioned structured-fact benchmark and preserve event-level evidence linking retrieval, access, and submitted certificates. Historical archive audits recover and verify 240 family archives and 21,540 executed run streams, while a bounded independent truth audit checks 36 production-generated tasks across 4,416 subsets with no observed support-set mismatch in the declared rule fragment. Comparative development results show budget-dependent differences among search policies, but the available family-level uncertainty does not establish stable superiority of the proposed Spindle variants over the strongest included control. The results therefore motivate an auditable evaluation framework for support discovery under partial observation, rather than a claim of a universally superior search algorithm. The scope is limited to structured, pre-normalized facts and the explicitly validated rule fragment.

## 6. Required experiment and artifact plan before submission

### 6.1 Runtime and software quality
- Obtain a reproducible execution environment for the exact final source commit.
- Run all newly added durability/event-envelope regression tests.
- Run the full R3 suite, root suite, then full repository suite; if timeout occurs, profile test duration and split only by deterministic test modules, preserving a complete aggregate run record.
- Resolve SQLite ResourceWarnings and rerun affected tests.
- Record Python version, OS, dependency lock hash, exact commands, exit codes, stdout/stderr, and commit SHA.
- Do not use GitHub Actions unless separately authorized; use a reproducible local/managed execution environment with actual logs.

### 6.2 Rule and truth domain
- Freeze a versioned structured input schema and relation/time authorization catalog.
- For the claimed paper domain, enumerate each admitted rule and each relevant pairwise/cross-rule interaction.
- Build an independently implemented oracle that does not call production assembler/closure/verification code.
- Exhaustively cross-check small domains and use adversarial/property-based tests for larger domains.
- Keep unsupported combinations as UNKNOWN/NOT_APPLICABLE; never coerce them to false or complete.
- Either exclude free-text interpretation from the paper scope or separately validate parser recall/completeness with a justified annotation protocol.

### 6.3 Baseline admission
For each baseline, publish:
- paper citation, official repository, exact commit, license;
- official reproduction command/config/checkpoint and whether it was actually run;
- local adaptation changes, clearly separated from official reproduction;
- visible information, index construction, candidate-generation policy, unique-body charging, and proof output contract;
- exact failure reasons and missing resources.

At least one competitive baseline must be genuinely executable under the same information and cost contract. BM25/RRF/Yen/BFS controls alone are not sufficient evidence that a modern learned retrieval system was fairly compared.

### 6.4 Confirmatory design
- Freeze family-level train/development/validation/test split before heldout access.
- Preregister primary metric, target comparison, effect-size threshold, family-level resampling/interval method, multiplicity correction, stopping rule, NA policy and crash policy.
- Do not tune on heldout.
- Run the full planned matrix once; retain every planned task, NA, failure, crash, retry and raw event stream.
- Have a separate script recompute metrics from raw artifacts and independently replay proof receipts.
- Report confidence intervals and paired family-level effects; do not infer superiority from point estimates.

### 6.5 Paper package
- Main manuscript, related-work table, formal definitions, algorithm pseudocode, benchmark/data statement, limitations and ethics statement.
- Claim-to-evidence matrix mapping every sentence-level contribution claim to code, tests, raw evidence and statistical result.
- Reproducibility package with exact source commit, environment lock, configs, archive hashes, raw logs, receipts, analysis scripts and commands.
- Independent technical review of the final artifact.

## 7. Go/no-go decision

**Current decision: NO-GO for CCF-C submission. GO for a narrowly scoped structured-protocol paper preparation and the remaining validation work.**

The project has substantial infrastructure and archive evidence. The remaining blockers are not cosmetic:
- exact-head runtime verification is absent for recent durability patches;
- formal rule package and relation/time authorization catalog are not frozen;
- no fully admitted strong modern baseline;
- no new untouched-heldout confirmation;
- manuscript and complete reproducibility package are not finished.

A CCF-C submission becomes defensible only after these blockers are resolved and the final claim is supported by the corresponding evidence. This document does not mark any gate as passed merely because a plan or test has been written.
