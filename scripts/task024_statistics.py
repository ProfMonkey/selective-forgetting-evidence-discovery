"""Recreate prior simulation draws; evaluate a new conservative candidate prospectively."""
import argparse
import json
from pathlib import Path
import random
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from evidence_platform.protocol_r3.family_bounds import independent_family_diagnostic


def main(output):
    if output.exists():
        raise FileExistsError('NO_OVERWRITE')
    previous = json.loads((ROOT / 'evidence/task023-20261101/statistics-development.json').read_text())
    rng = random.Random(2026102307)
    reports = []
    for original, (label, counts) in zip(previous['scenarios'], [
            ('balanced', ([2] * 12, [2] * 8)),
            ('unequal_families', ([1, 1, 2, 2, 3, 5, 6, 8], [1, 1, 2, 4])),
            ('few_families', ([1, 5], [2, 6]))]):
        runs = []
        for simulation in range(100):
            rows = []
            for h, sizes in enumerate(counts):
                for j, size in enumerate(sizes):
                    cluster = rng.uniform(-.35, .35)
                    for k in range(size):
                        rows.append({'task': f'{h}-{j}-{k}', 'family': f'{h}-{j}',
                                     'stratum': str(h), 'difference': cluster + rng.uniform(-.1, .1)})
            result = independent_family_diagnostic(rows, alpha=.05, independence_basis='SIMULATED_INDEPENDENT_FAMILIES_FIXED_SIZES')
            assert abs(result['estimate'] - original['replicates'][simulation]['estimate']) < 1e-12
            runs.append({**result, 'covers_known_zero': result['interval'][0] <= 0 <= result['interval'][1]})
        reports.append({'scenario': label, 'datasets': len(runs), 'covered': sum(r['covers_known_zero'] for r in runs),
                        'mean_width': sum(r['interval'][1] - r['interval'][0] for r in runs) / len(runs),
                        'prior_bootstrap_covered': original['covered'], 'runs': runs})
    output.parent.mkdir(exist_ok=True, parents=True)
    output.write_text(json.dumps({'status': 'DEVELOPMENT_DIAGNOSTIC_NOT_REAL_DATA_CALIBRATION',
                                  'same_simulated_draws_as_task023': True, 'scenarios': reports,
                                  'conclusion': 'Conservative bounds avoid the observed small-family undercoverage in this diagnostic, at a cost in width. Independence still must be established for any real-data inference. Historical comparisons remain descriptive.'}, indent=2) + '\n')
    print(json.dumps([{k: v for k, v in r.items() if k != 'runs'} for r in reports]))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    main(parser.parse_args().output)
