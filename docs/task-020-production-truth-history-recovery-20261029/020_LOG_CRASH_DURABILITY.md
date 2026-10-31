# Task 020 — event-log crash-durability edge hardening

Base: `e5fa47f4a746caf83f387c256e7f159efc446337`

## Additional edge found

The durable-log verifier used `splitlines()` and JSON parsing. A file whose final newline was lost could still parse as a complete final JSON record. Also, first creation fsynced the file's later contents but did not fsync the parent directory entry, leaving a power-loss durability gap on filesystems that require directory fsync for creation metadata.

## Changes

- After exclusive log-file creation, fsync the containing directory to persist the directory entry.
- When events exist, require the persisted JSONL file to end in a newline; a truncated final record delimiter is rejected.
- Added regression coverage for truncating the final newline separately from truncating the last byte.

## Verification boundary

Changes and regression tests are committed. They have not been executed in a Python runtime in this session. This repository connector can read and write Git objects but does not provide a checked-out runtime for executing the suite. No Actions, CI, heldout access, or formal experiment was used.
