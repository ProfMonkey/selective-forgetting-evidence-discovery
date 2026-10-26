# Boundary v3: runtime hot-path analysis and semantics-preserving optimization

Date: 2026-10-26. Scope: optimization branch; **no new method-performance confirmation**.

## Why v3 costs more time than v1 and Rank-best

The *prior* independent confirmation on 720 authored structured tasks (K=16) reported:

| Method | Acquisition seconds/task | Pipeline seconds/task | Mean queries/task |
|---|---:|---:|---:|
| Rank-best | 0.02961 | 0.05521 | 12.500 |
| Rank-aware v1 | 0.05369 | 0.08433 | 11.057 |
| Boundary priority v3 | 0.06254 | 0.09645 | 11.046 |

Boundary v3 makes almost the same number of calls and paid-body opens as v1. **The observed extra wall time is not attributable to more queries.**

Source inspection identified an *algorithmic hot spot*:
- `observed_boundary_states` previously computed graph reachability starting at **every observed vertex**, followed by repeated membership scans for every active query. That can scale substantially worse than linear in the size of the observed graph.
- `run()` previously recomputed that expensive SCC-equivalent graph summary **at every body-selection step**, even if the latest opened body added no new navigation edge.
- The method still constructs complete per-selection candidate state and signed/auditable trace events, also present as potential costs; these are not deleted. The present optimization targets the *specific v3-only boundary computation* without changing the selection policy.

This is a source-level diagnosis supported by isolated microbenchmarks. **No production cProfile / before-and-after end-to-end run has yet established the exact share of overhead from each source.** The old confirmation timing also used shared workers and caches, not an isolated benchmark.

## Code changes

1. Replaced all-vertices repeated transitive closure with **iterative Kosaraju SCC condensation**, calculating sink/source status by component in **O(V + E + Q)** time for `Q` active query lookups. Retains UNKNOWN semantics, left/right overlap, alias-derived two-way edges and cycles.
2. Cache boundary-state mapping until **new observed navigation edges** change the graph. Merely receiving candidate IDs/rank metadata, opening a body with no navigational edge, or rereading a duplicate edge does not invalidate the mapping.
3. Keep weights (1.5 vs 1.0), RRF, tie breaks, fairness, budgets, stop rules, logging, truth isolation and candidate selection unchanged. Do not change previous v3 result files, source commits or primary statistical analyses.

## Checks performed NOW

A standalone pure-function differential check in Python 3.13.5 compared old vs optimized boundary semantics for:
- 4,096 four-node directed graphs × 3 left/right configurations = **12,288** exhaustive state mappings;
- **2,000** random graphs (1–24 vertices).

All compared maps matched.

Illustrative isolated timings, **not pipeline times** (250 repetitions, Python 3.13.5, shared host; timings fluctuate):

| Observed vertices | Old closure per call | SCC per call | Isolated speed ratio |
|---:|---:|---:|---:|
| 8 | ~0.044 ms | ~0.013 ms | ~3.3× |
| 16 | ~0.190 ms | ~0.028 ms | ~6.9× |
| 32 | ~0.501 ms | ~0.055 ms | ~9.1× |
| 64 | ~1.440 ms | ~0.122 ms | ~11.8× |

This acceleration applies **only to the isolated boundary-state computation**, not the entire search/pipeline. Do not advertise 6× overall speedup.

Added repository regression tests `tests/test_boundary_v3_runtime_optimization.py` covering frozen semantic differential checking, 4-node exhaustive and randomized graphs, unchanged selected candidates, no unnecessary recomputation, and correct cache invalidation on newly opened edges. **These new repository tests are committed but have NOT been executed in the current workspace**; the source/dataset was accessible through authenticated GitHub file reads, not as a full local checkout.

## Required performance acceptance before adopting

Run locally or in a Work environment with the complete authenticated checkout and appropriate immutable data:

```bash
python -m pytest -q tests/test_boundary_v3_runtime_optimization.py tests/test_spindle_scheduling_v3.py tests/test_spindle_rank_aware.py
python -m pytest -q
```

Then run a **separate diagnostic paired benchmark** (no tuning):
- Pin the exact old vs optimized source and the exact same tasks, bodies, indices, hardware, worker count, method order, and code-level logging.
- Include K=4, 8, 16, 32, 64 and task-family strata, with repeated order balancing and warm-up.
- Record `perf_counter` or cProfile hotspots separately for SCC/graph update, candidate fusion/scoring, FTS search, body exposure, signed trace serialization and independent verification.
- Compare **exact ordered opened IDs and all submitted proofs**, query/open counts and SR/ER on the same tasks. Any mismatch is a correctness failure, not a statistical effect; repair before adopting.
- Report acquisition time, total pipeline time, and overhead/variance, not only isolated SCC microbenchmarks.
- Existing confirmation data is **already exposed**. It can be used to measure implementation equivalence and speed, but cannot generate a new independent efficacy claim.
- Do not rerun the entire 21,600-cell matrix unless a correctness audit identifies an affected experiment; a small predeclared paired diagnostic sample is sufficient to profile hotspots. If equal outputs and lower wall time are observed across repeats, keep the optimization as a performance-only release.

No CI was triggered; no tests or performance results were invented.

## Version discipline

This branch starts from previous confirmation delivery commit `91330f64a16ae0ef3675198112277de3a2b1df99`. Previous frozen v3 is not modified retroactively. The new code represents an implementation optimization and should receive its own source/version identity for future measurements; it does not change the historical v3 confirmation result.
