# Reproduction

Use Python 3.12 with the repository's locked test dependencies, on an isolated
worker. Checkout this branch and install the package in editable mode. Do not
create a PR or push main. Repository workflows trigger on main or PR only.

Extract `cost-data/` from the delivered evidence bundle beside the checkout,
or bind the existing exact development files listed by `PLAN_V2.json`.
No hidden test data or paid services are needed. Do not overwrite existing
attempts. Reproduction creates new run identities and signatures; identical
strategy events and outcome invariants are expected, not identical keys or
wall times.

```bash
python -m pip install --no-build-isolation -e '.[r3,test]' -r requirements-preparation.lock -r requirements-followup-tests.txt
python -m pytest -q
python scripts/contract_lint.py
PYTHONPATH=src:scripts OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python - <<'PY'
from pathlib import Path
import search_runtime_modes as m
m.DATA=Path('../cost-data').resolve()
m.OUT=m.R/'artifacts/runtime-modes-reproduction'
m.PLAN=m.OUT/'PLAN_V2.json'
m.prepare()
m.OUT=m.OUT/'attempt1'
m.OUT.mkdir()
m.run('profile')
m.run('timing')
PY
```

Source hashes in the newly frozen reproduction plan must match the checked-out
source. It selects the same 24 already exposed development tasks, their eight
whole families and all variants. The original plan binds original file hashes.
The historical initial-profile sample is not needed to repeat the corrected
comparison. Two warmups for each method/mode precede four alternating timed
repetitions. Every cell persists full events, signatures, actual proofs,
metrics, immutable delivery hash, independent replay, invariant and timing.

For the **delivered** layout, independently aggregate and verify without
running any searches:

```bash
PYTHONPATH=src:scripts python -c 'import search_runtime_modes_analyze as a; a.OUT=a.ROOT/"analysis-recompute"; a.main()'
PYTHONPATH=src:scripts python -c 'import search_runtime_modes_verify as v; v.main("FINAL_INTEGRITY_RECOMPUTED.json")'
```

Those commands intentionally create new files exclusively. On reproduction,
set the analyzer's ROOT and verifier's root to the new artifact directory;
retain its analysis rather than overwriting the delivered analysis. The
verification script also checks the retained initial profile in the delivery.
For fresh comparisons without that historical profile, use each cell's
`current_matrix.replay` plus signed `verify_delivery`, as the runner already
does before recording any successful row.

`execute_seconds` spans the development execute call, including evaluation,
signed checkpoints, metrics and event persistence. Per-cell DB connection,
truth conversion and input hashing precede the timer. Delivery commit and
independent replay are separately timed; `full_accepted_seconds` includes
those two costs. Dataset construction and once-only archive creation are
outside method latency. Exclusive instrumented search time is search core
plus legal retrieval and body spans; logging and evaluator spans are excluded.
Do not add the overlapping pstats cumulative anchors to those spans.
