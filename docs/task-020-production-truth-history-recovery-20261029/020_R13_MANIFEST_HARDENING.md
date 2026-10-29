# Task 020 — R13 interpretation-manifest hardening

Date: 2026-10-29
Base commit: `9be9c076c4d454ce29f16a1491c61987dd721720`
Scope: development branch only.

## Change

`check_interpretation` now validates the structured manifest schema before returning either a resolved interpretation or UNKNOWN:
- Rejects unrecognized top-level fields (including score/label-like fields such as `SR_route_proof`).
- Allows only the documented manifest fields and documented interpretation-row fields.
- Requires a list of alternatives, nonempty unique string IDs, nonempty goal lists, and dictionary-shaped structured facts.
- Requires explicit negative goals to be paired with a nonempty `negative_definition_id`; a definition ID without its goals is also rejected.
- Rejects unknown status strings instead of treating them as valid states.
- Validates the structure of alternatives even when the manifest declares status UNKNOWN; UNKNOWN remains a valid fail-closed state for a structurally valid unresolved manifest.

Added regression cases for unknown fields, duplicate interpretation IDs, malformed negative-claim definitions, invalid status, malformed alternatives hidden behind UNKNOWN, and contradictions between `status`, `public_selected_id`, and the number of alternatives.

## Verification status

The code and tests have been committed, but this environment does not provide an executable checkout of the current repository. A follow-up source audit also found and fixed a state-consistency gap: `UNKNOWN` may not claim a public selection, and `AMBIGUOUS` requires at least two alternatives and no selected ID. I could inspect the exact source and test blobs through the connected GitHub repository interface, but could not run Python against this newly edited commit in the current turn. Therefore this patch is **not yet runtime-verified**. Do not treat the new R13 tests as passed until they are run on this exact commit.

The added state-consistency regression tests are committed but have not been executed in this environment. Previous verified result remains the R09 repair commit's reported R3 suite (240 tests and 42 subtests passed). That earlier result does not certify this new R13 change.

## Scope and limitations

This is schema hardening, not a natural-language parser. A manifest's `parser_version` and `adjudication_reason` are provenance fields, not proof that all reasonable interpretations have been enumerated. A trusted pre-search interpretation registry and independently validated parser are still needed before claiming natural-language interpretation completeness or formal readiness.

No formal protocol approval, heldout access, benchmark definition, search algorithm, historical result, or `main` branch was changed. No CI or formal experiment was triggered.
