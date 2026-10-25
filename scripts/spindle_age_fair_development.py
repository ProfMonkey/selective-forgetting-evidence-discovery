"""Bounded family workers, development-only, immutable logs and independent replay."""
from pathlib import Path
import concurrent.futures
import hashlib
import json
import os
import resource
import sqlite3
import subprocess
import sys
import tempfile
import time
import traceback
import zipfile
from dataclasses import asdict, replace

R = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(R / 'src'), str(R / 'scripts')]
from evidence_platform.methods.spindle_rank_aware import SpindleRankAwareSearch
from evidence_platform.protocol_r3.core import Fact, digest
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.legacy_bridge import MultiFactBridge
from evidence_platform.protocol_r3.pipeline import execute
from evidence_platform.protocol_r3.durable_delivery import commit_delivery, package_verified
from evidence_platform.protocol_r3.scoped_formal import source_fingerprint
from current_matrix import make as old_make, reference, replay
from current_benchmark import RULES

OUT = R / 'artifacts/spindle-k16-v2-20261025/age-fair-extension'
PLAN = R / 'configs/spindle-k16-v2-20261025/AGE_FAIR_EXTENSION_PLAN.json'
DATA = R.parent / 'rank-v1-recovery/controlled_data_and_truth_20261025/artifacts/closure-20261024/new-benchmark-v2'


def make(name):
    from spindle_rank_v1_development import make as control_make
    from evidence_platform.methods.spindle_candidate_v2 import SpindleCandidateScheduleV2
    modes = {'spindle_best_rank_v2': ('best_rank', True),
             'spindle_capped_rrf_v2': ('capped_rrf', True),
             'spindle_overlap_rrf_v2': ('overlap_rrf', True),
             'spindle_rrf_no_fair_diagnostic_v2': ('rrf', False),
             'spindle_best_no_fair_diagnostic_v2': ('best_rank', False)}
    if name == 'spindle_age_fair_v2':
        from evidence_platform.methods.spindle_age_fair import SpindleAgeFairSearch
        bridge = MultiFactBridge('spindle')
        bridge.native = SpindleAgeFairSearch(fact_decoder=bridge.decode)
        return bridge
    if name not in modes:
        return control_make(name)
    mode, fair = modes[name]
    bridge = MultiFactBridge('spindle')
    bridge.native = SpindleCandidateScheduleV2(fact_decoder=bridge.decode,
                                             score_mode=mode, fairness_enabled=fair)
    return bridge


def family_worker(family):
    plan = json.loads(PLAN.read_text())
    tasks = [t for t in json.loads((DATA / 'TASKS.json').read_text())
             if t['family_id'] == family and t['split'] == 'development']
    assert len(tasks) == 3
    truth = json.loads((DATA / 'TRUTH.json').read_text())
    manifest = json.loads((DATA / 'MANIFEST.json').read_text())
    code = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R, text=True).strip()
    sf = source_fingerprint(R)
    rows = []
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='spindle-dev-family-') as tmp:
        active = Path(tmp)
        (active / 'PLAN.json').write_text(json.dumps({'family': family, 'plan_sha256': hashlib.sha256(PLAN.read_bytes()).hexdigest(), 'code': code, 'scope': 'DEVELOPMENT_ONLY'}))
        for t in tasks:
            assert t['task_id'] in plan['task_ids']
            ref = reference(t, truth[t['task_id']])
            g = Fact(**t['goal'])
            corpus = DATA / (t['corpus'] + '.sqlite')
            dh = hashlib.sha256(corpus.read_bytes()).hexdigest()
            assert dh == manifest['corpora'][t['corpus']]['sha256']
            db = sqlite3.connect('file:' + str(corpus.resolve()) + '?mode=ro', uri=True)
            for K in plan['K']:
                # Deterministic balanced order, fixed before observing scores.
                index = int(digest([family, K])[:8], 16) % len(plan['methods'])
                names = plan['methods'][index:] + plan['methods'][:index]
                for name in names:
                    cell = 'devage-' + digest([t['task_id'], name, K, 0])[:28]
                    base = dict(run_id=cell, task_id=t['task_id'], family_id=family,
                                stratum=t['stratum'], variant=t['variant'], split='development',
                                positive_routes=t['positive_routes'], complete=t['complete'],
                                method=name, K=K, seed=0, code=code, data_hash=dh)
                    if not t['complete']:
                        rows.append({**base, 'status': 'NOT_APPLICABLE_UNKNOWN_TIME', 'SR': None, 'ER': None, 'proof_SR': None})
                        continue
                    directory = active / cell
                    directory.mkdir()
                    rp = directory / 'report.json'
                    pin = directory / 'registry.json'
                    identity = dict(run_id=cell, task_id=t['task_id'], method=name,
                                    config_hash=digest([name, K, sf, plan['parameters']]),
                                    data_hash=dh, protocol_hash=digest(plan))
                    reg = {'version': 'public-refutations-1', 'target_hash': digest([asdict(g)]),
                           'rule_fingerprint': RULES.fingerprint,
                           'claims': [{'id': 'negative-point', 'scope': 'point',
                                       'goals': [asdict(replace(g, polarity=-1))]}]}
                    (directory / 'registration.json').write_text(json.dumps(base))
                    start = time.monotonic()
                    try:
                        result = execute(db, PublicInput(t['task_id'], t['query'], tuple(t['endpoints'])),
                                         [g], RULES, make(name), K, 0, identity, ref,
                                         str(rp.with_suffix('.jsonl')), registry_path=pin,
                                         public_refutations=reg, trusted_refutation_hash=digest(reg))
                        commit_delivery(rp.with_suffix('.jsonl'), rp, result)
                        checked = replay(rp, db, ref, pin)
                        assert checked['metrics_recomputed'] and result['opened'] <= K
                        row = {**base, 'status': 'EXECUTED_REPLAYED',
                               'SR': result['reliability']['positive']['adjusted']['search'],
                               'ER': result['metrics']['positive'].get('ER_fact_open'),
                               'proof_SR': result['reliability']['positive']['adjusted']['proof'],
                               'opened': result['opened'], 'queries': result['retrieval_calls'],
                               'acquisition_seconds': result['acquisition_seconds'],
                               'pipeline_seconds': result['total_seconds'],
                               'validation_total_seconds': time.monotonic() - start,
                               'phase1_stop': result['phase1_stop'], 'phase2_stop': result['phase2_stop'],
                               'native_stop': result['stop'], 'proof_success': result['positive_claim_observed'],
                               'reference_state': result['reference_state'],
                               'log_sha256': result['log_sha256'], 'independent_replay': checked}
                    except Exception as error:
                        (directory / 'HARNESS_ERROR.txt').write_text(traceback.format_exc())
                        row = {**base, 'status': 'HARNESS_FAILED', 'SR': None, 'ER': None,
                               'proof_SR': None, 'error': repr(error)}
                    rows.append(row)
            db.close()
        (active / 'ROWS.json').write_text(json.dumps(rows))
        info = {'family': family, 'rows': len(rows), 'seconds': time.monotonic() - started,
                'worker_process_peak_rss_bytes': resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
                'peak_scope': 'cumulative worker-process high-water mark, not independent per-cell RSS'}
        (active / 'RESOURCE.json').write_text(json.dumps(info))
        archive = OUT / 'raw' / (family + '.zip')
        receipt = package_verified(archive, {str(p.relative_to(active)): p for p in active.rglob('*') if p.is_file()})
    (OUT / 'rows' / (family + '.json')).write_text(json.dumps(rows))
    return {**info, 'archive': receipt, 'failures': sum(r['status'] == 'HARNESS_FAILED' for r in rows)}


def main():
    plan = json.loads(PLAN.read_text())
    tasks = json.loads((DATA / 'TASKS.json').read_text())
    families = sorted({t['family_id'] for t in tasks if t['task_id'] in plan['task_ids']})
    assert len(families) == 240
    for name in ['raw', 'rows']:
        (OUT / name).mkdir(exist_ok=True)
    count = int(sys.argv[1]) if len(sys.argv) > 1 else len(families)
    selected = families[:count]
    assert not any((OUT / 'raw' / (f + '.zip')).exists() for f in selected), 'NO_OVERWRITE_OR_SCORE_SELECTED_RETRY'
    (OUT / 'EXECUTION_COMMAND.json').write_text(json.dumps({'argv': sys.argv, 'workers': 8, 'selected_families': selected, 'python': sys.version, 'start': time.time()}))
    started = time.monotonic()
    with concurrent.futures.ProcessPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(family_worker, f): f for f in selected}
        for i, future in enumerate(concurrent.futures.as_completed(futures), 1):
            result = future.result()
            with (OUT / 'FAMILY_COMPLETION.jsonl').open('a') as log:
                log.write(json.dumps(result) + '\n')
                log.flush()
                os.fsync(log.fileno())
            print('FAMILY', i, '/', count, result['family'], 'failures', result['failures'],
                  'elapsed', round(time.monotonic() - started, 1), flush=True)
    print('DONE', count, 'families', time.monotonic() - started, flush=True)


if __name__ == '__main__':
    main()
