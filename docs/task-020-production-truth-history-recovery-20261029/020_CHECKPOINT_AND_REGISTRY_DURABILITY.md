# Task 020 — checkpoint and runner-key persistence hardening

Base: `1c19a9ace7c3436121ca28d9b967770e1c273af6`

## Additional persistence gap found

The audit-mode event writer now fsyncs its log file and parent directory on first creation. Two adjacent paths did not yet provide the same directory-entry durability:

1. `PerformanceExposureGate._check_file()` created its JSONL file without fsyncing the parent directory.
2. The pipeline's runner-witness registry file wrote and flushed JSON, but did not fsync the file descriptor or parent directory before proceeding.

A crash or power loss could therefore lose the directory entry for a performance-mode log or the pinned public-key registry even after later code treated the file as established.

## Changes committed

- Performance-mode log creation now fsyncs the parent directory.
- Runner registry creation now uses exclusive low-level creation, flushes and fsyncs the registry file, then fsyncs its parent directory.
- Added a regression test covering both batch and memory performance logging: memory mode remains buffered before checkpoint, both modes become parseable after checkpoint, and a damaged tail is reported as incomplete by the read-only prefix inspector.

## Scope and limits

This improves local filesystem durability ordering. It does not guarantee durability on every network filesystem, storage controller, virtualized disk, or hardware that lies about flush completion. It does not reconstruct already-lost historical logs.

## Verification status

Changes and tests are committed. The repository connector in this session does not provide a checked-out Python runtime; the new test has **not** been executed. No Actions/CI, heldout access, or formal experiment was used. Do not report the test as passing until it is run in a real environment against this commit.
