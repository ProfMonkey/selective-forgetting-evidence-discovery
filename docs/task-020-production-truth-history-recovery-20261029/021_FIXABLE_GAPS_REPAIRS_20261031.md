# Task 021 — fixable integrity and durability gaps

Date: 2026-10-31  
Branch: `work/task-020-production-truth-history-recovery-20261029`  
Starting commit: `eab6d1ae881b82be1c1a3fbc83a4af97075adb06`  
Latest implementation commit at this update: `8e1ed520e949203363153f25af3fc9bf9254ccef`

## Scope

This pass changes implementation and regression coverage only. It does not change D01, D02, D13, the definition of K, SR/ER metrics, frozen benchmark data, historical results, or any formal approval state. It does not run a formal experiment, access heldout data, modify `main`, or trigger GitHub Actions.

## Repairs committed

### 1. Delivery now verifies the full event chain before accepting a report

Previously, `commit_delivery` checked the outer log SHA, terminal event count and terminal hash, but did not independently walk every event's sequence number, previous-hash link and content hash.

It now:
- rejects empty event logs;
- rejects malformed event objects missing required envelope fields;
- validates sequence numbers from 1 and the GENESIS previous-hash anchor;
- recomputes every event content hash and previous-hash link;
- requires the canonical JSONL byte representation emitted by the writer;
- then checks the terminal checkpoint count and hash.

This closes the case where a malformed or internally inconsistent stream could be admitted merely because its last event matched the supplied terminal checkpoint.

### 2. Durable log verification now checks exact canonical bytes

Previously, the verifier parsed persisted JSONL and compared the resulting Python objects with the in-memory events. A same-length JSON key reorder could preserve the parsed objects and evade that comparison.

It now reconstructs the exact canonical JSONL bytes from the in-memory events and requires byte-for-byte equality with the persisted file. A regression fixture reorders JSON keys without changing the parsed event or file length and expects rejection.

### 3. Performance log writer fails closed after initialization or file-check errors

The performance writer now marks itself failed if file creation, parent-directory fsync, path binding, or external-mutation checks raise an OS error. Subsequent writes are rejected with `LOG_WRITER_FAILED`; the writer cannot continue from an ambiguous partially initialized state.

### 4. Runner registry publication is atomic and durable
A further static review found that a failure in the final containing-directory fsync could occur after the complete registry name had been published. The failure handler now attempts to unlink that published name and sync the directory again. A dedicated regression test injects failure at this post-publication sync point and checks that rollback leaves neither the registry name nor a pending file. This is best-effort rollback: if the filesystem continues failing directory syncs, durable state cannot be guaranteed by software alone.


The runner public-key registry now:
- durably records newly created parent-directory entries;
- writes a private temporary file with mode 0600;
- flushes and fsyncs the completed file;
- publishes it with an exclusive hard link, refusing overwrite;
- removes the temporary name and fsyncs the containing directory.

The redundant `os` import was removed from `pipeline.py`.

### 6. Event envelope fields can no longer be overridden by event payloads

A further source audit found that both audit and development performance writers built event envelopes using a dictionary merge in which caller-supplied `**data` could overwrite reserved fields such as `seq`, `phase`, `kind` or `previous`. Although downstream chain verification would reject many such streams, the writer itself should never emit a caller-forged envelope.

Both writers now reject any payload containing a reserved envelope key with `RESERVED_EVENT_FIELD`, before appending an event. Tests cover all five reserved keys for the audit writer and all three logging modes, and verify the next valid event still starts at sequence 1 with GENESIS as its predecessor.

### 5. CI dependency lock restored

The checked-in workflow referenced `requirements-test.lock`, but that file was absent from the branch tree. This would make both CI jobs fail during dependency installation before tests could start.

Added the missing pinned lock using the repository's already-recorded versions for setuptools, pytest, cryptography, cffi, pycparser, NumPy, SciPy, scikit-learn and NetworkX. The setuptools pin matches `pyproject.toml`'s build-system requirement. The workflow itself was not run. The lock file was checked against the workflow path and the exact build-system setuptools pin.

## Regression coverage added or strengthened

- malformed event chain rejected even if the supplied terminal hash matches;
- empty event log rejected;
- semantically equivalent but noncanonical JSONL rejected;
- valid fixture used for terminal-count mismatch test;
- same-length JSON key reorder rejected by durable-log verification;
- performance writer remains poisoned after injected initial directory-sync failure;
- runner registry success test checks key binding, 0600 permissions and absence of temporary files;
- injected registry directory-sync failure before publication must not leave a registry or pending file;
- injected final directory-sync failure after publication exercises rollback of the published registry name;
- caller attempts to override any reserved event-envelope field are rejected by audit, batch and memory writers.

## Verification status — important

**The new and modified tests have been committed but have NOT been executed on this exact commit.** The connected GitHub interface in this execution can inspect and write repository Git objects, but does not provide a checked-out Python runtime. No claim of runtime pass is made.

The next valid verification must run, on the exact branch head:
1. `python -m pytest -q tests/r3/test_durable_delivery.py tests/r3/test_contracts.py tests/r3/test_p0_public_pipeline.py tests/test_performance_log_modes.py`
2. `python -m pytest -q tests/r3`
3. `python -m pytest -q`
4. `python scripts/contract_lint.py`

Capture Python version, OS, exact commit SHA, exit codes, full stdout/stderr and hashes. If the full suite times out, preserve that as a timeout; do not report a pass. Resolve any new failures before claiming acceptance.

## Still not safely solvable without a formal decision or new evidence

- R07 natural-language time parsing and full interpretation metadata.
- R09 versioned relation authorization catalog and production data migration.
- R12 complete cross-rule formal certification.
- R13 parser completeness and exhaustive reasonable-interpretation guarantee.
- R16 general natural-language entailment verification.
- Full D01 package approval.
- Strong external baseline admission and final heldout confirmatory experiment.
- CCF-C submission readiness and any claim of statistically established algorithm superiority.

These are not documentation chores. They require a frozen research domain, trusted annotation/authorization evidence, or a new preregistered experiment. They were deliberately not fabricated or silently decided in this pass.

## Final state

Implementation integrity fixes and corresponding regression tests: **committed**.  
Runtime verification of this exact commit: **pending**.  
Full repository suite: **not certified**.  
Formal protocol/benchmark/metrics/history: **unchanged**.  
`main`: **unchanged**.  
GitHub Actions: **not triggered**.
