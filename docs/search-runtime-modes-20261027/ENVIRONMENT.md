# Exact test dependencies and reproduction addendum

The final dependency review found that the legacy preparation/followup lists
omit `networkx`, imported by an existing independent-audit test, and do not
describe every installed test dependency. `requirements-runtime-modes-20261027.lock`
records the actual observed package versions, not guessed versions. This is
a reproduction correction, without changes to experiment source or results.

Before following REPRODUCE.md, install this final checkout's complete lock:

```bash
python -m pip install -r requirements-runtime-modes-20261027.lock
python -m pip install --no-build-isolation --no-deps -e .
python -m pytest -q
```

The archived source snapshots predate this dependency-only addendum. Their
source/data hashes and measurements remain unchanged. Use the complete lock
from the final GitHub commit with those snapshots. Final full suite was 574
passing tests before the two packaging regressions were added; both packaging
regressions then passed separately. No new search run was needed or performed
for packaging or dependency corrections.

No paid service, model weights or private external data is required. The
`networkx` package is used locally in tests; its name does not imply network
service access. The original Actions workflow and historical requirements
files were preserved, and no workflow was triggered.
