# Preserved implementation and measurement history

1. Remote lookup initially used an encoded slash in the GitHub branches URL;
   API rejected that path. The supported Git ref endpoint returned and
   authenticated the exact expected head `5017d4a...`. No mutation occurred.
2. The existing local checkout HEAD was the older accepted runtime commit.
   Its untracked delivery files and missing historical bundles were retained
   untouched. A separate copy was reconciled against the complete 1,046-entry
   remote tree; 15 differing/missing blobs were fetched as base64 and checked
   against Git blob SHA before this task's deliberate edits.
3. Initial profile (1,080 cells) instrumented the old writer but not the new
   subclass override: relaxed-mode log work was included in outer spans.
   Output equivalence, independent replay, raw logs and pstats are valid and
   retained, but its relaxed-mode component attribution is superseded.
   The profiler was corrected to cover the override, digest and checkpoint
   flush. The second frozen plan includes all four methods and produced
   1,440 complete instrumented cells with mutually exclusive spans. The
   initial plan and all initial logs remain, under their original paths.
   Only the second profile is used for final component comparisons.
4. The new random differential test initially called an invalid fixture
   mode `budget` (actual name `focus`). The baseline constructor rejected it
   before strategy execution. Failure output was retained; the test was
   corrected and rerun, covering all three actual modes and 600 cases.

No failed strategy result was dropped or replaced, no legacy experiment was
overwritten, and no historical data was regenerated. Corrections were made
before the uninstrumented paired timings. The new lossless policy uses only
same-decision score reuse, without tuning against any new quality result.
The first full suite (543 tests) was followed by the completed expanded suite
(571 tests), then the sealed suite with the real-pipeline profiler regression
(574 tests). Original logs of both runs and the fixture failure are retained.

Power-loss tests are semantic simulations of loss outside a synchronized
prefix, not physical power cuts or guarantees about a storage controller.
Neither performance mode is admitted by formal experiment entry points.

5. Archive preparation used `Path(".").parent`, which points to the current
   directory, so the source test logs were not copied. Packaging failed closed
   on the missing sealed test log, before creating an archive. The failed
   package log is retained. A reusable helper now resolves the repository to
   an absolute path before taking its parent and refuses changed log overwrites.
   Its regression verifies relative paths, idempotence and no overwrite.

6. The next archive enumeration assumed `requirements-test.lock`, a legacy
   workflow filename that does not exist in the accepted repository tree. It
   failed during source inventory before archive creation. The failed log is
   retained. Dependency metadata is now enumerated from actual requirements
   declarations, with a regression fixture using the real repository naming.
   The final active source inventory is FINAL_SOURCE_INVENTORY_V2.json; the
   pre-packaging-fix source inventory is retained as historical evidence.
