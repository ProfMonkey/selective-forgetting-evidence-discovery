# Task 020 — durable event-log verification and receipt gate

Base: `cc2fa6955eb037e22d66ace3e23546e9d787b2e5`

## Finding

The previous `ExposureGate.verify_log()` validated only the in-memory event list. When called without an explicit `events` argument (the normal coverage path), it did not read the configured `events.jsonl` file. Consequently, post-write truncation or mutation of the durable file could go undetected by that method while the in-memory chain remained valid.

## Repair

- `verify_log()` now validates the hash chain, sequence, previous-hash links, equality with the gate's in-memory event list, and—when `log_path` is configured—the actual persisted file bytes.
- It rejects missing, truncated, extended, malformed, or content-mutated persisted logs.
- `verify_submission()` now fails closed with `UNTRUSTED_ACCESS_LOG` before accepting any proof receipt if durable log verification fails.
- Regression coverage now truncates and mutates the actual file, confirms rejection, restores the original bytes, and confirms acceptance.

## Verification boundary

The source and regression test changes are committed. This environment exposes repository files through the GitHub connector but does not provide an executable repository checkout, so these newly added tests have **not** been run here. Do not describe them as passing until executed against this exact commit in a real Python environment. No CI was triggered, no heldout data was accessed, and no formal experiment was run.
