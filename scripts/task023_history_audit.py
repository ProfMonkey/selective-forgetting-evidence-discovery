"""Read-only audit of recovered historical bytes, independent of platform imports."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import zipfile
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def audit(delivery):
    counts = collections.Counter()
    means = collections.defaultdict(list)
    run_ids = set()
    cells = set()
    entries = json.loads((delivery / 'RAW_ARCHIVES_FINAL.json').read_text())
    with zipfile.ZipFile(delivery.parent / '科研 r1' / 'boundary_v3_confirmation_20261026_evidence.zip') as evidence:
        inventory = json.loads(evidence.read('DELIVERY_CONTENTS.json'))
        for name, expected in inventory.items():
            assert hashlib.sha256(evidence.read(name)).hexdigest() == expected, name
        counts['evidence_inventory_files'] = len(inventory)
    for entry in entries:
        path = delivery / 'raw' / entry['name']
        assert path.stat().st_size == entry['bytes']
        with path.open('rb') as stream:
            assert hashlib.file_digest(stream, 'sha256').hexdigest() == entry['sha256']
        with zipfile.ZipFile(path) as z:
            assert len(z.namelist()) == len(set(z.namelist()))
            assert z.testzip() is None
            counts['family_archives'] += 1
            rows = json.loads(z.read('ROWS.json'))
            logs = {n for n in z.namelist() if n.endswith('/report.jsonl')}
            expected_logs = set()
            for row in rows:
                counts['planned_rows'] += 1
                cell = (row['task_id'], row['method'], row['K'])
                assert cell not in cells
                cells.add(cell)
                rid = row['run_id']
                assert rid not in run_ids
                run_ids.add(rid)
                if row['status'] != 'EXECUTED_REPLAYED':
                    assert row['status'] == 'NOT_APPLICABLE_UNKNOWN_TIME'
                    counts['explicit_NA'] += 1
                    continue
                counts['streams'] += 1
                base = rid + '/'
                name = base + 'report.jsonl'
                expected_logs.add(name)
                raw = z.read(name)
                report = json.loads(z.read(base + 'report.json'))
                registry = json.loads(z.read(base + 'registry.json'))
                registration = json.loads(z.read(base + 'registration.json'))
                assert hashlib.sha256(raw).hexdigest() == report['log_sha256'] == row['log_sha256']
                assert raw.endswith(b'\n')
                events = [json.loads(line) for line in raw.splitlines()]
                previous = 'GENESIS'
                for i, event in enumerate(events, 1):
                    assert {'seq', 'phase', 'kind', 'previous', 'hash'} <= set(event)
                    assert event['seq'] == i and event['previous'] == previous
                    assert digest({k: v for k, v in event.items() if k != 'hash'}) == event['hash']
                    previous = event['hash']
                counts['events'] += len(events)
                identity = report['identity']
                assert identity == registry['identity']
                for key in ('run_id', 'task_id', 'method', 'data_hash'):
                    assert identity[key] == row[key] == registration[key]
                for label, checkpoint in report['checkpoints'].items():
                    assert checkpoint['identity'] == identity
                    count = checkpoint['count']
                    assert type(count) is int and 1 <= count <= len(events)
                    assert checkpoint['version'] == 'runner-witness-1'
                    assert checkpoint['stage'] == {'seal': 'acquisition', 'terminal': 'terminal'}[label]
                    assert events[count - 1]['hash'] == checkpoint['hash']
                    assert checkpoint['source_receipts_hash'] == digest([e for e in events[:count] if e['kind'] in ('exposure', 'offline_summary_exposure')])
                    payload = {k: v for k, v in checkpoint.items() if k != 'signature'}
                    Ed25519PublicKey.from_public_bytes(bytes.fromhex(registry['public_key'])).verify(bytes.fromhex(checkpoint['signature']), digest(payload).encode())
                    counts['verified_checkpoint_signatures'] += 1
                assert report['checkpoints']['terminal']['count'] == len(events)
                opened = {e['mid'] for e in events if e['kind'] == 'exposure'}
                assert len(opened) == row['opened'] == report['opened'] <= row['K'] == report['K']
                assert set(report['candidate_ids']) <= opened
                assert [p for e in events if e['kind'] == 'proof_submission' for p in e['proofs']] == report['submitted_proofs']
                assert events[-1]['proof_hash'] == digest(report['submitted_proofs'])
                assert events[-1]['receipts_hash'] == digest(report['receipts'])
                assert row['proof_metrics'] == report['metrics']
                for key, expected in [('SR', report['reliability']['positive']['adjusted']['search']), ('proof_SR', report['reliability']['positive']['adjusted']['proof']), ('ER', report['metrics']['positive']['ER_fact_open'])]:
                    assert row[key] == expected
                    if row['K'] == 16 and row['complete'] and row['positive_routes'] > 0:
                        means[row['method'] + ':' + key].append(expected)
            assert logs == expected_logs
        if counts['family_archives'] % 40 == 0:
            print(dict(counts), flush=True)
    return {'status': 'PASS', 'counts': dict(counts), 'K16_descriptive_means': {k: {'n': len(v), 'mean': sum(v) / len(v)} for k, v in means.items()}, 'scope': 'Original archived bytes, chain/signatures/identity/budget/row-report consistency; no new search runs or independent metric truth claim.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('delivery', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    assert not args.output.exists(), 'NO_OVERWRITE'
    result = audit(args.delivery)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps(result, sort_keys=True))
