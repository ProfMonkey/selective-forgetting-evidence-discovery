# Task 020 — consolidated final decision (supersedes earlier interim blockers)

Date: 2026-10-31  
Branch: `work/task-020-production-truth-history-recovery-20261029`

## Executive decision

**Task 020's historical recovery and bounded audit work is substantially complete. The overall research project and a CCF-C submission are NOT complete or submission-ready.**

This document supersedes the stale interim status in the original `020_FINAL_DECISION.md`. The later `020_RECOVERY_RECHECK.md` and its machine-readable audit summaries are the controlling evidence for recovery status. Earlier reports saying the archives and production source were still unavailable describe an earlier attempt, not the final recovery result.

## A. Repository integrity

- Task 019 had omitted 17 entries relative to its declared Task 018 baseline.
- Task 020 restored the original Task 018 blobs; the recursive tree comparison recorded zero missing baseline paths.
- The repair is on this task branch only. `main` was not changed.
- Do not merge this branch automatically: the later log-hardening commits still need runtime tests and review.

## B. Production truth audit — bounded PASS, not universal PASS

Actual production generator execution was subsequently completed using the recovered source package:

- Reference source commit: `060b1aa59813a06befdee814406c329cf683cf7e`.
- Production generator: 1,000 memory records, 36 tasks, `throughput/interface_acceptance`.
- Production `validate()`: PASS.
- Independent finite oracle: 4,416 subsets checked across 36 generated tasks; zero support-set mismatches.
- Independent rule fragment: directed `link` reachability, alias equivalence, inverse-link reversal.

**Scope limitation:** this does not certify all D01 rules, all production configurations, all possible rule combinations, or completeness relative to real-world facts. It is not a universal production truth certificate.

## C. Historical confirmation archives — recovered and content-audited

The four raw confirmation volumes and the evidence ZIP were recovered from the user's Library. All five outer SHA-256 hashes match the historical manifest. The four raw volumes contain 240 family ZIPs; all 240 inner archive sizes and hashes match the final archive manifest and all inner ZIP integrity checks pass.

Content-level audit:

- 240 family archives; 216,051 inner files.
- 21,600 planned slots: 21,540 executed/replayed, plus 60 explicitly classified `NOT_APPLICABLE_UNKNOWN_TIME` cells. These 60 are NA, not missing runs.
- 21,540 `report.jsonl` streams and 2,188,460 event records.
- Zero event sequence, previous-hash, or content-hash-chain errors.
- Zero report-log SHA mismatches, terminal checkpoint mismatches, registration/row/report identity mismatches, or reported-metric mismatches.
- The stream is named `report.jsonl` inside each family ZIP, not a top-level `events.jsonl`. That filename mismatch contributed to the earlier false “logs missing” diagnosis.

Archived proof audit:

- 21,540 proof files; 29,756 submitted proof trees and receipts.
- 152,634 proof nodes: 86,803 SOURCE, 50,124 R03, 8,784 R04, 6,923 R05.
- All SOURCE leaves match frozen synthetic task truth; all checked roots match declared goals; all observed R03/R04/R05 applications passed the independent checker.
- 86,803 receipt premises were cross-checked against immutable exposure events; zero linkage errors.

**Scope limitation:** this verifies archived artifact integrity and the observed SOURCE/R03/R04/R05 proof applications only. It does not prove omitted rules, all D01 combinations, or real-world truth.

## D. Historical result interpretation

The archive-level K=16 descriptive means (503 complete positive tasks per method) reproduce the prior published summary to rounding:

| Method | SR route open | ER fact open | SR route proof | ER fact proof |
|---|---:|---:|---:|---:|
| Spindle | 88.224% | 95.409% | 88.224% | 89.574% |
| Rank-aware v1 | 93.506% | 97.300% | 93.506% | 93.985% |
| Boundary-priority v3 | 94.334% | 97.533% | 94.334% | 94.869% |
| Budget-focus v3 | 92.097% | 96.703% | 92.097% | 92.240% |
| Candidate-window v3 | 91.617% | 96.851% | 91.617% | 92.309% |
| Rank-best | 92.879% | 97.544% | 92.879% | 93.421% |

These are archived descriptive means, not a fresh search rerun. Previously reported family-level uncertainty intervals remain controlling: the boundary-priority K=16 point estimate is highest, but the preregistered comparisons did not establish stable superiority. No “Spindle wins” claim is justified.

## E. Protocol and code status

- R09's development-layer fail-closed repair is recorded and its scoped R3 suite passed: 240 tests plus 42 subtests. A versioned, evidence-backed relation authorization catalog and production migration remain absent.
- R07 structured UTC-second/calendar-date behavior is tested; a general natural-language time parser and complete interpretation metadata contract remain absent.
- R12 explicit refutation/interval counterexample checks pass only in bounded structured scope; the complete D01 package is not formally approved.
- R13 structured interpretation manifests and pinned review handling exist; no general parser completeness guarantee exists.
- R16 configured source-span and reviewed-summary pathways are tested; no universal natural-language entailment verifier exists.
- The complete repository test suite has not been certified: previous whole-repository pytest timed out. Some tests emit unclosed SQLite ResourceWarnings.
- The later durability patches in commits after the original Task 020 recovery work (durable event-file verification, final-newline rejection, parent-directory fsync, performance-log and runner-registry persistence) have been committed, but their new regression tests have **not** been executed in a Python runtime. They must not be called passing yet.
- No formal confirmation experiment was run in this continuation; no CI/Actions were triggered by these changes.

## F. CCF-C submission decision

**Not ready to submit.** The current evidence supports a careful benchmark/protocol-and-audit paper direction, not a claim that the Spindle search algorithm is a statistically superior new method.

Before submission, the project still needs:

1. Freeze and publish the exact formal rule/annotation contract, including relation/time authorization catalogs and UNKNOWN semantics.
2. Define the paper's target task and admissible input contract. Either build and validate a natural-language interpretation pipeline, or explicitly narrow the paper to structured, pre-normalized claims. Do not imply arbitrary-language coverage.
3. Complete independent truth validation for every rule admitted by the paper's claimed domain, including exhaustive small-instance cross-checks and adversarial combinations.
4. Run the full test suite and all newly added durability regressions on the exact final commit; fix resource leaks and any failures.
5. Establish at least one genuinely competitive, reproducible baseline under the identical observation, unique-body budget, candidate visibility, and proof-verification contract. Separate official reproduction from local adaptation.
6. Freeze the final family-level train/development/validation/test split, preregistration, primary metric, multiplicity correction, effect-size interval, and stopping rule before accessing heldout.
7. Conduct the final independent confirmation on the untouched heldout families. Report every planned task, NA, failure, crash, and denominator.
8. Provide a reproducibility bundle: source commit, environment lock, data and archive hashes, run configs, raw logs, proof receipts, analysis scripts, and exact commands.
9. Write the manuscript with a related-work table and a claim-to-evidence matrix. Compare against CROG, IRCoT, Think-on-Graph, HippoRAG 2, LightRAG, provenance semirings, query completeness, and resilience without equating incompatible metrics.
10. Obtain an independent technical review of the final artifact before submission. This is a publication-quality check, not fabricated annotation or a substitute for evidence.

## G. Recommended defensible paper framing

Working title:

**Auditable Discovery of Complete Minimal Evidence Supports under Partial Observation and Fixed Access Budgets**

Primary contribution candidate:
- a clearly specified partial-observation / unique-body-access model;
- a benchmark with explicit minimal support-family ground truth;
- an auditable evaluation protocol separating support-route coverage, fact coverage, proof validity, and source provenance;
- a comparative study of search policies, including negative results and family-level uncertainty.

The Spindle/boundary-priority algorithm should be presented as an evaluated candidate, not as a proven winner. The contribution's novelty remains conditional on a complete related-work comparison and a final independent experiment.

## Final status

- Historical archive recovery and bounded audit: **PASS**.
- 1,000-record / 36-task production-generator check in the declared rule fragment: **PASS, scoped**.
- Universal D01 truth correctness: **NOT ESTABLISHED**.
- Latest durability-patch runtime tests: **NOT RUN**.
- Full repository test suite: **NOT CERTIFIED**.
- Confirmatory superiority of Spindle: **NOT ESTABLISHED**.
- CCF-C paper: **NOT SUBMISSION-READY**.

This is the terminal project status for this execution. Do not hide the remaining limitations or mark them complete by documentation alone.
