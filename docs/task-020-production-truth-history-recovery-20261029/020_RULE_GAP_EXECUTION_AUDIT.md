# Task 020 — Rule-gap continuation and executable verification

Date: 2026-10-29
Audited source baseline: `91330f64a16ae0ef3675198112277de3a2b1df99`
Branch: `work/task-020-production-truth-history-recovery-20261029`

## Work actually executed

The recovered source package was extracted and its relevant source/test files were checked against the audited Git commit by Git blob SHA. Exact matches were confirmed for:
- `src/evidence_platform/protocol_r3/core.py`
- `src/evidence_platform/protocol_r3/time_codec.py`
- `src/evidence_platform/protocol_r3/claims.py`
- `src/evidence_platform/protocol_r3/oracle.py`
- `tests/r3/test_preparation.py`
- `tests/r3/test_followup_rules.py`
- `tests/r3/test_p0_conformance.py`
- `tests/r3/test_gminus_interval.py`
- `tests/r3/test_final_operations.py`
- `tests/r3/test_final_summary_reviews.py`

Executed on Python 3.13.5:
- `PYTHONPATH=src python -m unittest discover -s tests/r3 -v`: **220 passed, 0 failed**.
- Targeted pytest for R07/R09/R12/R13/R16-related test modules: **90 passed, 29 subtests passed**.
- Root-level platform suite: **8 passed**.
- A whole-repository `pytest -q` attempt reached about 61% before the 300-second execution limit; it was terminated by timeout. This is an incomplete run, not a full-suite pass and not evidence of a test failure.

Some tests emit `ResourceWarning` for unclosed SQLite connections. This does not fail the executed tests, but remains a cleanup issue.

## R07 — instant/time-point targets

Existing behavior confirmed by tests:
- second-precision instants normalize to UTC and map to half-open `[t,t+1)`;
- a fact ending exactly at `t` does not support a target instant at `t`;
- ambiguous/nonexistent local DST times fail closed unless an explicit fold resolves ambiguity;
- calendar dates use local-midnight boundaries and correctly account for 23-hour/25-hour DST days.

Remaining blocker: the general natural-language time interpretation/metadata contract is not implemented as a complete end-to-end parser. The codec is a strict structured input codec. It must not be represented as support for arbitrary natural-language time expressions.

## R09 — unknown, timeless, and unbounded time

Existing behavior confirmed:
- `unknown` is distinct from `timeless` and cannot support a timed goal;
- explicit unbounded endpoints are representable as `None` in interval facts;
- an unbounded target used by interval-refutation evaluation is explicitly blocked;
- the fast path oracle rejects unsupported timeless domains.

Remaining semantic gap: `Fact(time_kind="timeless")` is currently accepted by the generic scalar oracle without a per-relation authorization catalog; similarly, interval facts with an unbounded endpoint can be used without an explicit relation-level authorization list. This is a real mismatch with the R09 requirement that timelessness/unboundedness be explicitly licensed and evidence-backed. Existing tests encode some of this permissive behavior, so changing it requires updating the Rules fingerprint/configuration, all affected tests and development fixtures, and then rerunning the complete suite. This report does not silently bless that behavior as formally correct.

## R12 — positive and explicit refutation

Targeted tests pass for:
- absence of positive support not automatically becoming refutation;
- explicit negative claims and conflict handling;
- interval counterexample certificates bound to target semantics, rule fingerprint, target hash, source receipt and submitted proof;
- rejecting non-universal target quantifiers, unbounded targets and unexposed premises.

Remaining blocker: these checks do not make the entire formal D01 rule package approved; the complete cross-rule interaction domain remains bounded.

## R13 — ambiguity and interpretation sets

Targeted tests pass for:
- pinned interpretation manifests and parser provenance;
- preserving multiple interpretations as AMBIGUOUS rather than choosing the best-scoring one;
- AI-review registry binding and rejecting missing/invalid review evidence.

Remaining blocker: there is no general, independently validated natural-language parser that guarantees all reasonable interpretations are generated. The current interface requires a supplied structured interpretation manifest.

## R16 — source and semantic-summary provenance

Targeted tests pass for:
- exact structured quotation source spans and receipt binding;
- reviewed natural-language support spans tied to source hash, summary hash, certificate and review registry;
- rejecting a hash alone as proof of semantic entailment.

Remaining blocker: coverage is limited to the configured review/summary pathways. It is not a universal natural-language entailment verifier, and cryptographic integrity cannot establish the truth of a semantic judgment by itself.

## Decision

The code is testable and the scoped development tests pass, but the requested “all rules complete” condition is not met. In particular, R09's missing relation-level authorization is a concrete code-level gap; R07/R13 natural-language interpretation is still outside the structured codec/manifest contract; and the full repository test run did not finish within the execution window.

No production algorithm, formal approval state, frozen benchmark, metric, or historical result was changed. No GitHub Actions run was triggered. No formal confirmation experiment was run.

## Next repair

Treat R09 as the first code repair:
1. Add explicit `timeless_relations` and `unbounded_relations` to the versioned Rules configuration, defaulting to empty (deny by default).
2. Include these fields in the rule fingerprint and serialized protocol config.
3. Reject or mark unjudged any unauthorized timeless/unbounded premise or goal before search, proof generation, oracle evaluation and proof verification; do not silently coerce it to a bounded interval.
4. Update affected development fixtures and add adversarial tests for licensed/unlicensed relation, unary conversion/inverse, transitivity, target-side unboundedness and rule-fingerprint mismatch.
5. Run all tests in the exact checkout and only then proceed to R07/R12/R13/R16.
