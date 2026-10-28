# Task 018 — Reproducible research package

This branch contains the independent finite support-set oracle, its tests, machine results, counterexamples, and six reports. It does not modify production search code or the pending protocol.

Run with Python 3.10+ and no third-party packages:

    cd research/task-018
    python -m unittest -v
    python run_audit.py > ../RESULTS.json

The recorded run passes 17 tests. It exhausts all 512 directed graphs on three nodes (including loops), 3,072 non-reflexive ordered targets and 118,098 subset-target checks. All 12 independently reconstructed synthetic task-template shapes pass.

Important limit: this finite oracle implements an explicit rule fragment. The private production generator was statically audited but not directly executed in this local runtime; GitHub Actions were prohibited. The reports do not claim full generated-corpus validation or new formal confirmation results.
