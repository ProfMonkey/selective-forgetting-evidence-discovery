# Evaluation consistency acceptance — 2026-10-20

## Previously verified baseline (not verification of later changes)

- Repository: ProfMonkey/selective-forgetting-evidence-discovery
- Branch: work/evaluation-contract-v0-2-5; draft PR #3
- Tested commit: c7759f17bb6a722a12411af94ec2e8537b98bbc7
- User-run Windows PowerShell, Python 3.13.14, pytest 9.1.1 (environment shown in preceding screenshot).
- Command: PYTHONUTF8=0 followed by python -m pytest -q
- Screenshot result: 110 passed in 99.32s.
- Evidence: user-provided image(20261020-112839).png. Raw console output was not independently collected.
- GitHub CI has NOT been verified; local success is not CI success.

## Implementation mapping inspected

| Concept | Runtime/log | Independent check |
|---|---|---|
| P | retrieved_memory_ids; first-occurrence ordered union of successful search hits | audit_run reconstructs from retrieval events, including duplicate-return accounting |
| O | opened_memory_ids | legal_open events; must follow retrieval and respect open budget |
| C | candidate_memory_ids; latest legal submission snapshot | candidate_submission events; subset of O |
| G | hidden_truth.gold_memory_ids | replay rebinds truth to dataset |
| E+ | theoretical complete evidence, NOT interchangeable with G | no claim of exhaustive real-world coverage |
| O recall | evidence_recall_at_k | shared evidence_recall function |
| C recall | submitted_candidate_recall | shared function in runtime, report and replay |
| C precision | submitted_candidate_precision | shared function in runtime, report and replay |
| support-set recall | complete_support_set_recall | distinct known support sets; not the same as covering at least one set |

Gold-empty recall, C-empty precision and support-list-empty recall are None.
Crash/timeout/illegal scores are zero when the respective denominator exists.
Candidate evidence texts must exactly match dataset texts by ID; ordering is not evidence.
Stage-one access remains search/open/submit; no verifier feedback was added.

## Gaps corrected in this follow-up

1. Audit previously counted retrieval hits but did not reconstruct P. It now reconstructs and compares P and rejects opens before retrieval.
2. Replay previously recomputed verification but not all stage-one metrics. It now recomputes all four metrics using dataset-bound truth.
3. Replay additionally reconciles event-derived P/O/C and budget ledgers after semantic checks.
4. Added tests for metric tampering, forged P, Unicode roundtrip/body tampering, empty denominators and duplicate support sets.

## Actual follow-up verification

- Python compilation of changed modules: passed.
- Direct execution of empty-denominator and duplicate-support assertions: passed.
- Direct synthetic event reconciliation (duplicate retrieval, returned-hit count, P/O/C, last submission, forged P rejection): passed.
- UTF-8 AST regression assertions: passed.
- New end-to-end pytest cases and complete repository suite: NOT RUN in the assistant environment (private git clone unavailable and pytest absent).
- The earlier 110-pass result must NOT be attributed to this follow-up commit.
- Expected next full collection: 117 cases (110 existing + 7 new); actual output is authoritative.

## Next acceptance command

In Windows PowerShell on the working branch:

    git pull --ff-only origin work/evaluation-contract-v0-2-5
    $env:PYTHONUTF8 = "0"
    python -m pytest -q

Record the full SHA from git rev-parse HEAD with the resulting summary.
Do not merge, claim full acceptance, or start formal method comparisons until this changed suite passes.

## Remaining boundaries

Million/ten-million-scale performance, other Python/OS matrices, malicious-plugin OS sandboxing and formal six-method comparisons are not certified by these tests.
This is an implementation consistency check, not a new exhaustive research-contract or security audit.
