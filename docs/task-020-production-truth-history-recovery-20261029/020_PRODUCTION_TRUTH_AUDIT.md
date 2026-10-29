# 020_PRODUCTION_TRUTH_AUDIT

## Verdict: BLOCKED — no production run was claimed

### Environment/source diagnosis

- Requested task 019 commit: `56df087f036a24a7fea19dc1d3df53b1a7ba0290`.
- Task 020 working branch restores the 17 base-tree entries accidentally omitted by the Task 019 commit; restoration commit: `009b47e342657c7c1dba438f58f1e0de0b97026b`.
- Local execution input: `/mnt/data/task018-full-research-package.zip`, SHA-256 `e2a8c7e9b03116eea72ff31c9e3de7afed86673777b0fe82629f0e1cccb3ed5c`, 23 ZIP entries. It contains the independent Task 018 oracle and tests but no `src/evidence_platform/` production package and no Task 019 runner.
- Exact reproduction command: `python -c 'from src.evidence_platform import generator'`. Exit code 1. Stderr: `ModuleNotFoundError: No module named 'src.evidence_platform'`.
- Exact clone attempt: `git clone --no-checkout https://github.com/ProfMonkey/selective-forgetting-evidence-discovery.git /tmp/task020-clone`. Exit code 128; `Could not resolve host: github.com`.
- This is a missing local production source tree, not a demonstrated missing Python dependency. The repository file itself exists remotely at the requested base: `src/evidence_platform/generator.py`, Git blob SHA `66b1c2af1cb770523053425b935f0bfc2d135af3`. The production package cannot be transferred to this runtime because outbound network/DNS is blocked. Remote file visibility is not equivalent to local execution.

### Actual executable result

The independent Task 018 oracle test suite was run against the exact packaged oracle file:

```bash
cd /tmp/task020-env
python -m unittest discover -s research/task-018 -v
```

Result: **17 tests passed** in 4.179 seconds. Local `git hash-object research/task-018/finite_oracle.py` equals remote Git blob SHA `d5427a61e31b2f56714edfb34f531afaafca914b`, confirming the packaged oracle source matches that repository blob. This tests the oracle's own unit suite and template fixtures; it is NOT an end-to-end production generator audit.

### Not performed

- Production generator was not invoked successfully.
- No production dataset was generated.
- No production truth was compared against the independent oracle.
- No production discrepancies or clean bill of health can be claimed.

### Next action needed

Provide a full checkout/archive of commit `060b1aa59813a06befdee814406c329cf683cf7e` (including `src/evidence_platform/` and its package dependencies) in the execution environment, or restore outbound access so the exact verified repository commit can be cloned. Then run the production generator and the independent oracle against the same real generated dataset. Do not substitute a handwritten generator.
