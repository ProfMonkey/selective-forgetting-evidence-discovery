"""Bounded independent cross-rule execution; not an untouched-data experiment."""
from dataclasses import asdict
from itertools import combinations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'research/task-024')]
import cell_oracle
from evidence_platform.protocol_r3.core import Fact, assemble, digest
from evidence_platform.protocol_r3.oracle import entails, minimal_record_supports
from evidence_platform.protocol_r3.structured_scope import rules_for
from evidence_platform.protocol_r3.approved_operations import evaluate_refutations


def main(output):
    if output.exists():
        raise FileExistsError('NO_OVERWRITE')
    output.mkdir(parents=True)
    started = time.monotonic()
    catalog = json.loads((ROOT / 'configs/structured-finite-v1/CATALOG.json').read_text())
    rules = rules_for(catalog)
    atoms = [Fact('A', 'link', 'B', start=0, end=2),
             Fact('B', 'link', 'C', start=1, end=3),
             Fact('B', 'inverse_link', 'A', start=0, end=1),
             Fact('A', 'edge', 'B', start=2, end=3),
             Fact('X', 'alias', 'B', start=0, end=3),
             Fact('X', 'link', 'C', start=0, end=3),
             Fact('A', 'link', 'C', polarity=-1, start=1, end=2),
             Fact('A', 'link', 'B', start=0, end=3, context='other')]
    goal_sets = [[Fact('A', 'link', 'C', start=0, end=3)],
                 [Fact('A', 'link', 'C', start=1, end=2)],
                 [Fact('A', 'link', 'B', start=0, end=3), Fact('B', 'link', 'C', start=0, end=3)]]
    results = []
    for mask in range(1 << len(atoms)):
        facts = [f for i, f in enumerate(atoms) if mask & (1 << i)]
        wire = [asdict(f) for f in facts]
        for index, goals in enumerate(goal_sets):
            target = [asdict(g) for g in goals]
            independent = cell_oracle.entails(wire, target)
            scalar = entails(facts, goals, rules)
            proofs, _ = assemble(goals, facts, {f.key: 'r' + str(i) for i, f in enumerate(facts)}, rules)
            registry = {'version': 'public-refutations-2-universal', 'target_hash': digest(target),
                        'rule_fingerprint': rules.fingerprint,
                        'target_semantics': [{'quantifier': 'forall', 'time_domain': 'utc-second', 'bounds': '[)'} for g in goals],
                        'claims': [{'id': 'counter-' + str(i), 'scope': 'universal_interval_counterexample', 'target_index': i} for i, g in enumerate(goals)]}
            refutation = evaluate_refutations(registry, goals, facts, rules, trusted_hash=digest(registry))
            expected_negative = cell_oracle.refuted(wire, target)
            row = {'mask': mask, 'goal_set': index, 'positive': independent,
                   'negative': expected_negative, 'proofs': len(proofs)}
            assert independent == scalar == bool(proofs), row
            assert expected_negative == refutation['negative_supported'], row
            results.append(row)
    # Complete minimal support-family comparisons on representative multifact
    # corpora, with copies, context changes, aliases and interval stitching.
    supports = []
    for index, goals in enumerate(goal_sets):
        for multifact in (False, True):
            records = {'r' + str(i): [f] for i, f in enumerate(atoms)}
            records['copy-a'] = [atoms[0]]
            if multifact:
                records['bundle'] = [atoms[0], atoms[1], atoms[3]]
            wire = {rid: [asdict(f) for f in fs] for rid, fs in records.items()}
            expected = cell_oracle.minimal_supports(wire, [asdict(g) for g in goals])
            actual = minimal_record_supports(records, goals, rules)
            assert expected == actual, (index, multifact, expected, actual)
            supports.append({'goal_set': index, 'multifact': multifact,
                             'records': len(records), 'subsets': 2 ** len(records),
                             'minimal_supports': sorted([sorted(x) for x in actual])})
    (output / 'cross-rule-cases.json').write_text(json.dumps(results, indent=2) + '\n')
    (output / 'support-families.json').write_text(json.dumps(supports, indent=2) + '\n')
    report = {'status': 'PASS', 'catalog_hash': digest(catalog), 'rule_fingerprint': rules.fingerprint,
              'positive_and_negative_cross_rule_cases': len(results), 'support_family_cases': len(supports),
              'support_family_subset_candidates': sum(x['subsets'] for x in supports),
              'differences': 0, 'seconds': time.monotonic() - started,
              'independent_oracle_sha256': hashlib.sha256(Path(cell_oracle.__file__).read_bytes()).hexdigest(),
              'scope': 'Exhaustive subsets of one declared 8-atom grammar plus six bounded support-family cases. Not all bounded graphs or all D01 domains.',
              'formal_experiment_authorized': False}
    (output / 'SUMMARY.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    main(parser.parse_args().output)
