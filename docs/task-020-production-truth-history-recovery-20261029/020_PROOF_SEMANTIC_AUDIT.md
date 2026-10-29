# Task 020 — Historical Proof Semantics and Provenance Audit

Date: 2026-10-29

## Decision

The archived submitted proof trees passed the independent checks implemented in this audit. This is a bounded, retrospective integrity/semantics audit of existing confirmation artifacts, not a new method run, not a new confirmation experiment, and not evidence of superiority.

## Inputs

- Frozen task definitions and truth: `experiment/dataset/TASKS.json` and `experiment/dataset/TRUTH.json` from `boundary_v3_confirmation_20261026_evidence.zip`.
- The 240 original family archives restored from the four raw ZIP volumes.
- No method source, protocol, metric, frozen truth, or archived result was modified.

## Proof-tree semantic checks

- 21,540 archived run proof files inspected.
- 29,756 submitted proof trees and 29,756 receipts.
- 152,634 proof nodes: 86,803 `SOURCE`, 50,124 `R03`, 8,784 `R04`, 6,923 `R05`.
- All 86,803 `SOURCE` leaves matched a fact in the frozen truth records for that task.
- Every proof root matched its proof's declared goal.
- All checked R03 directed-link transitivity, R04 inverse-link reversal, and R05 alias-substitution applications satisfied the implemented rule semantics.
- Zero unknown rules, source/truth mismatches, root/goal mismatches, rule-semantic errors, or premise/leaf mismatches.

The checker deliberately only claims coverage for the rules present in the archived proof trees and explicitly implemented in the checker. It does not claim all formal rules or all rule combinations were exhaustively checked.

## Receipt-to-log provenance checks

- 86,803 proof receipt premises checked against original exposure events.
- Every receipt had a matching submitted proof (29,756 each).
- All event hashes, source memory IDs, phase/component values, source-fact byte boundaries, JSON fact slices, and canonical premise hashes matched.
- Zero receipt-to-event linkage errors.

## Reproducibility

Run from a Python 3 environment with only the standard library:

```bash
python semantic_proof_audit.py --evidence /path/to/boundary_v3_confirmation_20261026_evidence.zip --raw-dir /path/to/raw --output semantic_proof_audit.json
python proof_receipt_audit.py --raw-dir /path/to/raw --output proof_receipt_audit.json
```

`raw/` must contain the 240 restored family ZIP files. The evidence ZIP must be the original archived file. The audit scripts only read the inputs and write their output JSON.

## Limits

- This verifies internal consistency against the frozen synthetic benchmark truth, not whether the benchmark itself captures real-world facts completely.
- The checker covers SOURCE, R03, R04, and R05 because those are the rules observed in these submitted proof trees; other protocol rules not appearing here are not certified by this result.
- The audit does not rerun search methods, change K, tune parameters, recompute family-level inferential intervals, or revise historical conclusions.
- The previously reported uncertainty remains: the boundary-priority v3 K=16 point estimate is highest, but its preregistered family-level comparisons did not establish stable superiority.
