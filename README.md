# Task 018 — Reproducible research package

This branch contains seven research reports, an independent finite support-set oracle, tests, machine results, historical-log availability audit and counterexamples. Production search code and the pending protocol are unchanged.

Run with Python 3.10+ and no third-party packages:

    cd research/task-018
    python -m unittest -v
    python run_audit.py > ../RESULTS.json

The recorded run passes 17 tests. It exhausts 512 directed graphs on three nodes (including loops), 3,072 non-reflexive ordered targets and 118,098 subset-target checks. All 12 independently reconstructed synthetic task-template shapes pass.

Scope warning: the finite oracle implements an explicit rule fragment. The production generator was statically inspected but not directly executed in this local runtime; GitHub Actions were prohibited. The current Git tree does not contain the historical confirmation events.jsonl or four raw confirmation ZIPs; only summaries, recovery notes and hash manifests are available. See 018_HISTORY_LOG_AUDIT.md.
