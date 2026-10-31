# CCF-C manuscript preparation dossier

Date: 2026-10-31  
Repository: `ProfMonkey/selective-forgetting-evidence-discovery`

This dossier is a writing and evidence plan, not a claim that the work has been accepted or is ready for submission.

## 1. Recommended manuscript identity

**Title:** Auditable Discovery of Complete Minimal Evidence Supports under Partial Observation and Fixed Access Budgets

**Research question:** Given a fixed set of canonical targets, a finite reference database, partial metadata visibility, and a hard budget on unique body openings, how well can a retrieval policy discover the complete family of inclusion-minimal evidence supports, while every submitted proof remains independently auditable?

This is narrower and more defensible than “reliable selective forgetting” or “a universally superior graph search algorithm.”

## 2. Contributions that may be claimed only with cited evidence

C1. **Problem formulation.** Formalize unique-body exposure budget, visible metadata versus opened body, minimal fact-support routes, record-level support families, proof submission, and three-valued completeness/unknown outcomes.

C2. **Evaluation protocol.** Separate SR (complete support-route coverage), ER (fact/source coverage), proof validity, minimality, provenance, and log integrity. Explain why answer accuracy or one gold chain recall is not the same target.

C3. **Benchmark and audit artifacts.** The archived benchmark includes 240 families / 720 tasks in the six-method confirmation package; the archive audit recovered 21,540 runs and 60 explicit NA slots. The bounded generator audit covers a separate 1,000-memory / 36-task interface-acceptance configuration. Never merge these denominators or imply the small generator check validates the full confirmation benchmark.

C4. **Empirical comparison.** Report all six methods and all budgets from the frozen archived result tables, but label them historical structured confirmation data. State that boundary-priority v3 has the best K16 descriptive point estimate but no established stable family-level superiority.

C5. **Auditability and failure accounting.** Report archive hash checks, event-chain checks, proof-tree checks and receipt-to-exposure linkage checks with exact scope. Distinguish internal consistency from external truth.

## 3. Claims that must NOT be made

- “Spindle significantly outperforms all baselines.”
- “The method guarantees discovery of every real-world support.”
- “All D01 rules and combinations are formally verified.”
- “Natural-language claims are universally interpreted correctly.”
- “A cryptographic hash/signature proves semantic truth.”
- “The 60 NA cells are completed runs.”
- “The 1,000-memory/36-task generator check certifies the 240-family confirmation benchmark.”
- “The current implementation has a complete full-suite pass.”
- “The work is already CCF-C level or guaranteed to be accepted.”

## 4. Proposed paper structure

1. Introduction: evidence discovery under partial observation; distinguish answer retrieval from complete support-family discovery.
2. Problem and threat model: database scope, visibility, body-access budget, unique-body charging, adversary/noise model, task-family unit.
3. Formal definitions: facts, inference rules, support route, inclusion minimality, record support, SR/ER, proof receipt, UNKNOWN.
4. Benchmark construction: task families, generator, frozen truth, split protocol, source groups, limits of synthetic semantics.
5. Methods: Spindle and variants; Rank-best and external baselines. Give exact pseudocode and cost accounting.
6. Experimental protocol: budget levels, family pairing, primary endpoint, uncertainty, multiple comparisons, exclusions/NA.
7. Results: per-budget overall + family/stratum results; coverage/cost curves; confidence intervals; failure taxonomy.
8. Auditability: event-chain, receipts, proof-tree semantic checks, independent replay.
9. Related work: multi-hop RAG, graph retrieval, coverage-aware retrieval, provenance, query completeness, resilience/selective deletion.
10. Limitations and threats to validity.
11. Conclusion.

## 5. Related-work positioning requirements

Use the existing `docs/spindle-novelty-audit-20261027/LITERATURE_REVIEW.md` as the current starting point. It already identifies direct precedents for:
- IRCoT and multi-hop retrieval;
- Think-on-Graph / Think-on-Graph 2.0;
- HippoRAG / HippoRAG 2;
- LightRAG;
- CROG and coverage-aware graph reasoning;
- graph-hop retrieval and multi-chain reasoning;
- Reciprocal Rank Fusion;
- provenance semirings and conjunctive-query resilience;
- query-completeness and evidence-certificate work.

For every closest work, manuscript must compare: (a) access unit and budget, (b) partial-observation assumptions, (c) objective (answer, gold chain, semantic coverage, all minimal support routes), (d) proof/receipt verification, (e) data/annotation completeness, and (f) theoretical guarantee. Do not claim novelty from renaming RRF, bidirectional search, graph expansion, or coverage.

## 6. Mandatory tables/figures

- Table 1: formal task/notation and budget accounting.
- Table 2: closest prior work comparison across six dimensions above.
- Table 3: frozen benchmark composition by family, stratum, variant, and split.
- Table 4: all methods × budgets: SR-open, ER-open, SR-proof, ER-proof, cost, failures, NA.
- Table 5: family-level paired effect sizes and intervals; multiplicity-adjusted comparisons.
- Table 6: proof/log audit counts and exact checker scope.
- Figure 1: protocol and trust boundary diagram.
- Figure 2: SR/ER versus unique body openings.
- Figure 3: per-family paired difference distribution, not only aggregate bars.
- Figure 4: accuracy/cost tradeoff and runtime decomposition.
- Appendix: schemas, pseudocode, config hashes, test matrix, negative results, full task-level outputs.

## 7. Experiments still required before submission

E1. Full exact-commit regression: run all tests including newly added persistent-log, final-newline, parent-directory fsync, performance-gate, and runner-registry tests. Capture environment and stdout/stderr hashes. Resolve SQLite ResourceWarnings and the full-suite timeout; do not silently drop slow tests.

E2. Rule-domain certification: define the exact subset of D01 claimed by the paper. For every admitted rule, implement an independently written oracle and exhaustive small-graph/property tests, including cross-rule compositions. Unsupported rule combinations must return UNKNOWN/BLOCKED.

E3. Baseline admission: reproduce at least one strong external method from official source/config. If local adaptation is required, label it as adapted, document every deviation, and enforce the same information and unique-body access budget. A baseline that only shares a name is not an official reproduction.

E4. Final data lock: freeze family IDs, task counts, split hashes, source groups, gold route sets, NA rules, and analysis plan before heldout is touched.

E5. Confirmatory experiment: execute the preregistered heldout run once after all gates pass. Keep all failures and logs; no post-hoc tuning or denominator changes. Report family-clustered uncertainty and adjusted p-values/effect sizes.

E6. Ablations: isolate RRF, boundary priority, rank-aware weighting, fairness scheduling, candidate window, and stopping rules. Keep only ablations that answer a prespecified mechanism question; do not stack features because they improve a development point estimate.

E7. Natural-language scope decision: either (A) build a frozen parser/interpretation benchmark with independent adjudication and coverage accounting, or (B) explicitly restrict the paper to structured/canonical input and remove natural-language generality claims. Option B is the lower-risk path.

## 8. Release/reproducibility package

- Exact Git commit and source archive SHA-256.
- Python/runtime/container lock and OS metadata.
- Dataset, split, task-family, truth, and source archive hashes.
- Frozen configs and baseline versions.
- Raw append-only logs, terminal checkpoints, receipts, and proof trees.
- Independent audit scripts and outputs.
- One-command reproduction instructions.
- Full task-level CSV/JSON and analysis notebooks/scripts.
- Limitations and known-issues file.

## 9. Venue strategy

First identify candidate CCF-C venues whose scope matches information retrieval, data management, knowledge representation, or AI systems. Check the current CCF catalogue and each venue's current call for papers, page limits, artifact policy, and deadline at submission time. Do not state a venue is CCF-C based on memory or an outdated list. A venue fit is not a quality guarantee.

## 10. Go/no-go gate

Do not submit until all are true:
- formal input/rule domain is frozen and accurately described;
- exact final commit passes full regression;
- at least one strong baseline is admitted fairly;
- independent truth checks cover every claimed rule in scope;
- heldout confirmation is complete with preregistered analysis;
- paper claims match family-level uncertainty, including negative results;
- reproducibility package can be independently run from a clean environment;
- related-work novelty comparison is complete.

Current decision: **NO-GO for submission. GO for writing a scoped problem/benchmark/protocol manuscript draft, provided it clearly labels the remaining empirical and formal gates.**
