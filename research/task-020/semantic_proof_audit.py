import argparse, collections, glob, json, os, zipfile

def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def fact_key(x):
    return canon(x)

parser = argparse.ArgumentParser(description="Audit archived confirmation proof trees against frozen task truth.")
parser.add_argument("--evidence", required=True, help="Evidence ZIP containing experiment/dataset/TASKS.json and TRUTH.json")
parser.add_argument("--raw-dir", required=True, help="Directory containing the 240 raw family ZIPs")
parser.add_argument("--output", required=True, help="Output JSON path")
args = parser.parse_args()

with zipfile.ZipFile(args.evidence) as z:
    tasks = {x["task_id"]: x for x in json.loads(z.read("experiment/dataset/TASKS.json"))}
    truths = json.loads(z.read("experiment/dataset/TRUTH.json"))

truth_sets = {}
for tid, truth in truths.items():
    facts = []
    for _, entries in truth.get("records", {}).items():
        facts.extend(entries if isinstance(entries, list) else [entries])
    truth_sets[tid] = {fact_key(f) for f in facts}

def validate_node(node, truth, counts, errors):
    rule, conclusion, children = node.get("rule"), node.get("conclusion"), node.get("children", [])
    counts["nodes"] += 1
    counts["rule_" + str(rule)] += 1
    if not isinstance(conclusion, dict):
        errors["missing_conclusion"] += 1
        return False
    if rule == "SOURCE":
        if children:
            errors["source_has_children"] += 1
            return False
        if fact_key(conclusion) not in truth:
            errors["source_not_in_task_truth"] += 1
            return False
        return True
    ok = all(validate_node(child, truth, counts, errors) for child in children)
    if rule == "R03":
        if len(children) != 2:
            errors["R03_arity"] += 1
            return False
        a, b = (x["conclusion"] for x in children)
        valid = (a.get("relation") == b.get("relation") == "link" and
                 a.get("object") == b.get("subject") and
                 all(a.get(k) == b.get(k) == conclusion.get(k) for k in ("context", "polarity", "start", "end", "time_kind")) and
                 conclusion.get("relation") == "link" and conclusion.get("subject") == a.get("subject") and
                 conclusion.get("object") == b.get("object"))
        if not valid:
            errors["R03_semantics"] += 1
            ok = False
    elif rule == "R04":
        if len(children) != 1:
            errors["R04_arity"] += 1
            return False
        a = children[0]["conclusion"]
        valid = (a.get("relation") == "inverse_link" and conclusion.get("relation") == "link" and
                 conclusion.get("subject") == a.get("object") and conclusion.get("object") == a.get("subject") and
                 all(a.get(k) == conclusion.get(k) for k in ("context", "polarity", "start", "end", "time_kind")))
        if not valid:
            errors["R04_semantics"] += 1
            ok = False
    elif rule == "R05":
        if len(children) != 2:
            errors["R05_arity"] += 1
            return False
        a, b = (x["conclusion"] for x in children)
        valid = (a.get("relation") == "alias" and b.get("relation") == "link" and
                 a.get("subject") == conclusion.get("subject") and a.get("object") == b.get("subject") and
                 conclusion.get("relation") == "link" and conclusion.get("object") == b.get("object") and
                 all(a.get(k) == b.get(k) == conclusion.get(k) for k in ("context", "polarity", "start", "end", "time_kind")))
        if not valid:
            errors["R05_semantics"] += 1
            ok = False
    else:
        errors["unknown_rule_" + str(rule)] += 1
        ok = False
    return ok

stats, errors, rule_counts = collections.Counter(), collections.Counter(), collections.Counter()
proof_tasks = collections.Counter()
goal_mismatch = root_mismatch = proof_structure_errors = missing_task = run_count = proof_count = root_count = 0
for archive in glob.glob(os.path.join(args.raw_dir, "*.zip")):
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if not name.endswith("/report.json.delivery/proof.json"):
                continue
            run_count += 1
            base = name.rsplit("/", 1)[0]
            proof = json.loads(z.read(name))
            manifest = json.loads(z.read(base + "/manifest.json"))
            tid = manifest.get("identity", {}).get("task_id")
            if tid not in tasks or tid not in truth_sets:
                missing_task += 1
                errors["task_truth_missing"] += 1
                continue
            truth = truth_sets[tid]
            proof_tasks[tid] += 1
            for submitted in proof.get("submitted_proofs", []):
                proof_count += 1
                goals, roots = submitted.get("goals", []), submitted.get("roots", [])
                expected = goals[0] if len(goals) == 1 else None
                if expected is None:
                    goal_mismatch += 1
                    errors["submitted_goal_cardinality"] += 1
                if not roots:
                    errors["no_roots"] += 1
                    continue
                for root in roots:
                    root_count += 1
                    if not validate_node(root, truth, rule_counts, errors):
                        proof_structure_errors += 1
                    if expected is not None and fact_key(root.get("conclusion", {})) != fact_key(expected):
                        root_mismatch += 1
                        errors["root_goal_mismatch"] += 1
                leaves = []
                def collect(node):
                    if node.get("rule") == "SOURCE":
                        leaves.append(fact_key(node.get("conclusion", {})))
                    else:
                        for child in node.get("children", []):
                            collect(child)
                for root in roots:
                    collect(root)
                declared = [fact_key(x) for x in submitted.get("premises", [])]
                if collections.Counter(leaves) != collections.Counter(declared):
                    errors["premise_leaf_mismatch"] += 1

out = {
    "scope": "All archived submitted proof trees in 240 confirmation family archives; semantic checks against frozen experiment/dataset/TRUTH.json and TASKS.json.",
    "stats": {"run_count": run_count, "distinct_tasks_with_proofs": len(proof_tasks), "proof_count": proof_count, "root_count": root_count, "proofs_with_invalid_goal_cardinality": goal_mismatch, "root_declared_goal_mismatches": root_mismatch, "proof_structures_with_rule_errors": proof_structure_errors, "missing_task_truth": missing_task},
    "rule_node_counts": dict(rule_counts), "errors": dict(errors),
    "interpretation": "A passing check establishes consistency of archived proof trees with the frozen synthetic task truth under the explicitly checked SOURCE/R03/R04/R05 rules only. It does not validate omitted inference rules or real-world truth."
}
with open(args.output, "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, sort_keys=True)
print(json.dumps(out, indent=2, sort_keys=True))
