# Runtime study, exposed development only

Base: `5017d4a2743a5d9ad6aa6784bb5e742db4c28c69`.
Branch: `work/search-runtime-modes-20261027`.

The audit writer remains the original `ExposureGate.event`: full events,
per-event flush and fsync, signed acquisition and terminal checkpoints.
No formal entry point admits relaxed durability. Existing guarantees do not
include newly claiming directory-entry power-loss durability: the historical
writer does not fsync the parent directory. The study preserves that contract.

`performance_mode=batch` writes every complete event to the OS and fsyncs every
32 events and before each signed checkpoint. `performance_mode=memory` retains
complete events in RAM until those checkpoints. Uncheckpointed tails may be
lost. Both are development performance modes, not formal audit equivalents.
Events, hash chains, source spans, body accounting, phase isolation, all proofs,
receipt verification and independent replay remain required. A sync error
poisons the performance writer; no subsequent checkpoint can claim success.

SIGKILL checks process-crash behavior. Explicitly discarding the unsynced tail
models the guaranteed power-loss prefix; it is not an actual hardware power
failure experiment. Prefix inspection never edits damaged bytes, skips a bad
line, or reports an unsigned/truncated run as successful.

Plan is frozen before the new timings in
`artifacts/search-runtime-modes-20261027/PLAN.json`. It reuses eight already
exposed development families, all three variants and K=4,8,16,32,64. No new
confirmation claim is possible. Timing is paired and descriptive. Formal SR,
ER, reference routes, permissions and budget definitions are unchanged. No
loss-tolerant gate has been authorized; no B-class policy will be selected.

Baseline methods are accepted boundary v3, Rank-aware v1 and Rank-best. The
failed shared-credit policy is not a default or a candidate in this study.

Reproduction uses `PYTHONPATH=src:scripts python scripts/search_runtime_modes.py
prepare`, then `profile` and `timing`, in a fresh artifact directory with the
manifest-bound existing development files at `../cost-data`. Commands never
overwrite an existing attempt. Required tests: `python -m pytest -q`, then
`python scripts/contract_lint.py`. Final delivery will add all raw evidence,
full hashes, timing summaries, equivalence checks and any retained failures.
