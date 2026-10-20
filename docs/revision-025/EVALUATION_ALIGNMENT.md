# Revision 0.2.5 — stage-one evaluation alignment

This branch is based on frozen platform commit `9d1875832c8c9d80cd9d4bc3b383a4f4632f84e4`. It does not rewrite that baseline.

## Implemented contract

- `P` is recorded as `retrieved_memory_ids`: the ordered, de-duplicated union of IDs returned by legal search calls.
- `O` remains `opened_memory_ids`; every opened ID must belong to `P`.
- `C` remains `candidate_memory_ids`, the most recent legal submission snapshot; it remains a subset of `O`.
- `evidence_recall_at_k` keeps its historical O-based meaning and is now explicitly paired with:
  - `submitted_candidate_recall`
  - `submitted_candidate_precision`
  - `complete_support_set_recall`

All metrics use the current labelled `gold_memory_ids` / `supports` truth. They report known labelled evidence, not a claim of exhaustive real-world evidence recall. Failed crash/timeout/illegal runs score zero when the metric denominator exists; precision on an empty candidate set is undefined (`null`).

## Compatibility

The new `TaskRunLog` fields are optional when parsing archived v0.2.4 logs. New runs always record `P` and all three C-based metrics. Existing v0.2.4 acceptance artefacts are not reinterpreted as a formal six-method comparison.
