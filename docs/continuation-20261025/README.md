# 2026-10-25 fixed structured experiment continuation

Method/executor foundation: `f7a52620a8fe52326c4a582101b4871239633ea4`.
Official-core live IRCoT executor: `850ca3ce4bec8471acac87de2b4d6138135999f3`.

This is an explicitly labelled rerun after the prior workspace's raw formal
records could not be recovered, not reconstruction of those old records.
The same recovered data and method parameters are retained; no heldout-score
tuning occurred. It is not a new unseen-test claim or a whole-protocol freeze.

Actual frozen matrix: 240 retained tasks × 31 method configurations × 5 body
budgets, deterministic seed 0. All 37,200 cells are accounted: 36,250 executed
and independently replayed, 950 frozen not-applicable cells, zero missing or
duplicate cells. The original candidate dataset has 1,200 tasks in 400 cores,
with family-isolated 720/240/240 splits. N is 10,000 memory records per corpus.

415 actual software checks passed. Gold-only checks include 2,390 independent
scalar/antichain comparisons and all connected corpus interference facts.
IRCoT produced 2,868 logical calls through 717 real live shared computations,
with paid exposure preceding every prompt and matching signed call hashes.
This is a disclosed budget/task/backend/prompt adaptation, not a complete
replication of the native paper or a claim of strongest-system coverage.

The frozen scope is DESCRIPTIVE_ONLY_NO_P_OR_CI. Primary K16/noncopy multi-route
SR is 1.0 for spindle, recursive and rank-best on 45 tasks. Secondary complete
positive SR at K16 is .8856707317, .7997967480 and .9242886179 respectively.
K8 primary-layer SR is .6166666667, .5555555556 and .4962962963 respectively;
this sensitivity result is not promoted post hoc to the primary claim.

Core code lives in Git. Frozen data, raw signatures, receipts, reports and
checksummed per-task archives are delivered separately, not committed as bulk
source assets. Original configuration/validation snapshot:
https://chatgpt.com/library?file_id=libfile_b361177f4b2c8191bb91d04d50033f87&account_id=personal
Data checkpoint:
https://chatgpt.com/library?file_id=libfile_8dea44bb1ee88191a9214b3f19926749&account_id=personal

Reproduction entry points:
- `scripts/continuation_durable_batches.py`: task-sized controlled runs.
- `scripts/continuation_native.py`: official participants with live independent
  K runs; any physical sharing is limited to identical simultaneous inputs.
- `scripts/continuation_analysis.py`: full frozen-cell reconciliation.
- `scripts/continuation_model_audit.py`: source/core/prompt/response audit.
- `scripts/continuation_report.py`, `continuation_extra_outputs.py`: reports.

The per-task-188 coordinator exit1 occurred after all 150 not-applicable cells
had been archived; an optional progress-index copy failed. The original exit
is preserved and only the derived index/save was repaired. No search was rerun
or rescored for that repair. Dependency failures and check-script errors are
also retained as engineering evidence, not disguised as research successes.

Broader natural-language gold, original five-layer completeness, independent
pure-copy single-factor experiments and general-population statistical
calibration remain outside this completed restricted scope. Do not silently
remove those outstanding items or call the project publication-ready.
