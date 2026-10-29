import json
from finite_oracle import exhaustive_graph_audit, generator_template_fixtures

print(json.dumps({
    "suite": "task-018-independent-finite-oracle",
    "python": "stdlib-only",
    "graph_exhaustion": exhaustive_graph_audit(),
    "generator_template_shapes": generator_template_fixtures(),
}, indent=2, sort_keys=True))
