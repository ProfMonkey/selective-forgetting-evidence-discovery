# Task 020 Recovery Recheck — 2026-10-29

## Result

The previous “missing source / missing logs” blockers were avoidable. The production source package and all four raw confirmation ZIPs plus the evidence ZIP were present in the user's Library. Recovered files were audited without modifying the originals.

## Production source and truth audit

Reference commit: `060b1aa59813a06befdee814406c329cf683cf7e`. The recovered production package's Git blob hashes match the reference for `generator.py`, `dataset_audit.py`, `contracts/schemas.py`, `util.py`, and `controlled_generator.py`. The generator blob is also identical at the confirmation source commit `91330f64a16ae0ef3675198112277de3a2b1df99`.

Actual execution: production generator created a 1,000-memory `throughput/interface_acceptance` dataset with 36 tasks; production `validate()` passed. An independent finite oracle enumerated 4,416 subsets across 36 generated tasks (3 instances of each of 12 template types) and found 0 support-set mismatches.

Scope is limited to this configuration and the independently implemented fragment: directed `link` reachability, `alias` equivalence and `inverse_link` reversal. This does not certify every D01 rule, arbitrary production data, or real-world data completeness.

## Historical confirmation files recovered

All five recovered outer archive SHA-256 values matched the historical manifest:

- raw part 01 (186,958,833 bytes): `a2da94f4009cc226c8d735361cac30e3c655d4264f3aeaca8cc7eeba9b5dc95e`
- raw part 02 (186,754,937 bytes): `f3914a5fb4442ad776ff8e4779313e2b8401adb3ab057a70212b31369a767676`
- raw part 03 (187,184,912 bytes): `87a017c624c152ee19564d19db8be7f0f29cff53dc7fc59ec4bf2f7f5426b2b8`
- raw part 04 (122,377,355 bytes): `8be76b0574e4714bd61c4f0afee5e6081d33793b0f0aa7fa87ed9860aa4a1650`
- evidence ZIP (143,017,852 bytes): `a55036c8922676b6ee33ff15ac76f53379da51c1a39394a47c538d2ae031df1d`

The four raw parts contain 240 inner family ZIPs. All 240 sizes and SHA-256 values match `RAW_ARCHIVES_FINAL.json`; zero missing or mismatched archives. All inner ZIPs passed integrity checks.

## Content-level event audit

The raw event stream is named `report.jsonl` inside each family ZIP, not `events.jsonl`; this filename mismatch contributed to the earlier false impression that the logs were absent.

- 240 family archives; 216,051 inner files.
- 21,600 planned row slots: 21,540 executed/replayed and 60 explicit `NOT_APPLICABLE_UNKNOWN_TIME` cells.
- 21,540 `report.jsonl` streams and 2,188,460 event records.
- Zero sequence, previous-hash, or event-content hash-chain errors.
- Zero report `log_sha256` mismatches; zero terminal checkpoint mismatches.
- Zero registration/row/report identity mismatches.
- Zero reported-metric mismatches between `ROWS.json` and `report.json`.
- The 60 NA cells are explicit: 30 in each of two family archives. They are not missing runs.

Recomputed K=16 descriptive means from archived reports (503 complete positive tasks per method):

| Method | SR route open | ER fact open | SR route proof | ER fact proof |
|---|---:|---:|---:|---:|
| spindle | 88.224% | 95.409% | 88.224% | 89.574% |
| rank-aware v1 | 93.506% | 97.300% | 93.506% | 93.985% |
| boundary-priority v3 | 94.334% | 97.533% | 94.334% | 94.869% |
| budget-focus v3 | 92.097% | 96.703% | 92.097% | 92.240% |
| candidate-window v3 | 91.617% | 96.851% | 91.617% | 92.309% |
| Rank-best | 92.879% | 97.544% | 92.879% | 93.421% |

These match the published structured confirmation summary to rounding precision. This is archive-level verification and descriptive recomputation, not a fresh algorithm rerun; it does not change the previously reported family-level uncertainty intervals or establish significant superiority.

## Remaining limitations

- No claim that all D01 rules or rule combinations have been exhaustively validated.
- No claim that the generated benchmark is complete relative to real-world facts.
- No fresh rerun of the original methods.
- No change to production methods, protocol, metrics, historical results, or `main`.

Detailed local evidence bundle includes the independent oracle script, archive audit scripts, JSON summaries, and this report.