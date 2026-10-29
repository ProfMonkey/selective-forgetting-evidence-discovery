# Task 020 — R09 fail-closed repair and regression evidence

Date: 2026-10-29
Base: `ce56adf6775908ccaaa87223968d393df1a1d0e4`
Scope: development branch only; no formal experiment or CI.

## R09 repair implemented

The development rule configuration now includes two explicit allowlists:
- `Rules.timeless_relations`
- `Rules.unbounded_relations`

Both default to empty (deny by default). Both are included in the rule fingerprint, so a run/proof created under one temporal authorization policy cannot be verified under another fingerprint.

The core proof assembler:
- ignores unauthorized timeless/unbounded source facts;
- refuses to derive unauthorized timeless/unbounded conclusions;
- yields no proof for an unauthorized timeless/unbounded goal.

The independent scalar oracle applies the same explicit allowlists to input facts, goals, and derived facts from transitivity, inverse, conversion, and alias operations. It does not silently coerce an unlicensed relation into an all-time claim.

This is a scoped development repair for R09, not a claim that the D01 package has been formally approved. Relation allowlists must still be supplied by a versioned, evidence-backed catalog before any formal protocol use.

## Regression tests executed on the exact modified checkout

Python 3.13.5:
- `PYTHONPATH=src python -m pytest -q tests/r3`: **240 passed, 42 subtests passed**.
- Added adversarial checks for unlicensed vs licensed timeless/unbounded facts, derived relation authorization, and fingerprint distinction.
- Existing R07 instant, timezone, DST, and calendar-date tests remain passing.
- Existing R12 interval-refutation, R13 ambiguity/review pinning, and R16 source/summary receipt targeted tests remain passing.

The full repository test command previously reached approximately 61% before its 300-second timeout. A selected root-level test run also exceeded the 300-second limit. Therefore, the whole repository has not been certified as passing; the R3 suite is the complete passing suite for this repair.

## Remaining issues

1. R07: strict structured UTC-second and calendar-date behavior is tested; a general natural-language time parser and complete interpretation metadata are not implemented.
2. R09: repaired at the development Rules/oracle/assembler layer, but the versioned relation authorization catalog and production data migration are not yet supplied. Formal readiness remains blocked.
3. R12: explicit refutation and interval counterexample behavior passes its scoped tests; full D01 cross-rule coverage is not proven.
4. R13: structured interpretation manifests and pinned reviews work; parser completeness/all-reasonable-interpretations guarantee remains absent.
5. R16: source spans and reviewed summary receipts work in configured paths; no universal natural-language entailment verifier exists.
6. Full repository test execution did not complete under the available runtime limit.

## Files changed

- `src/evidence_platform/protocol_r3/core.py`
- `src/evidence_platform/protocol_r3/oracle.py`
- `tests/r3/test_p0_conformance.py`
- `tests/r3/test_p0_regressions.py`
- `tests/r3/test_ai_review.py`

No frozen benchmark, historical logs, historical metrics, search method, main branch, or formal approval state was changed. No GitHub Actions run was triggered.
