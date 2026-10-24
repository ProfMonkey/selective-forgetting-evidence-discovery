"""Frozen expected cells and append-only attempts; VERIFIED means audited evidence.

This coordinator does not assign research scores. Source truth and metric rules
remain in the independent protocol evaluator. A valid zero is never retried to
improve its score. Incomplete attempts remain in the journal forever.
"""
from pathlib import Path
import hashlib
import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from .durable_delivery import newfile, verify_delivery


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def process_start(pid):
    try:
        return Path(f'/proc/{pid}/stat').read_text().rsplit(') ', 1)[1].split()[19]
    except (OSError, IndexError):
        return None


def checkout_guard(root, expected_commit):
    import subprocess
    actual = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
    if actual != expected_commit:
        raise ValueError(f'WRONG_CHECKOUT:{actual}:expected:{expected_commit}')
    return actual


class RunBook:
    @classmethod
    def create(cls, root, plan):
        root = Path(root)
        cells = plan['cells']
        ids = [x['cell_id'] for x in cells]
        if len(ids) != len(set(ids)):
            raise ValueError('DUPLICATE_EXPECTED_CELL')
        root.mkdir(parents=True, exist_ok=False)
        (root / 'attempts').mkdir()
        newfile(root / 'plan.json', canonical(plan))
        db = sqlite3.connect(root / 'runs.sqlite')
        try:
            db.executescript('''
                PRAGMA synchronous=FULL;
                PRAGMA journal_mode=DELETE;
                CREATE TABLE meta(plan_hash TEXT NOT NULL);
                CREATE TABLE cells(cell_id TEXT PRIMARY KEY, spec TEXT NOT NULL);
                CREATE TABLE attempts(run_id TEXT PRIMARY KEY, cell_id TEXT NOT NULL,
                    state TEXT NOT NULL, pid INTEGER, process_start TEXT,
                    report_hash TEXT, failure TEXT);
                CREATE INDEX attempt_cell_state ON attempts(cell_id,state);
                CREATE TABLE events(seq INTEGER PRIMARY KEY, payload TEXT NOT NULL,
                    previous_hash TEXT NOT NULL, hash TEXT NOT NULL);
                CREATE TRIGGER preserve_attempts BEFORE DELETE ON attempts
                    BEGIN SELECT RAISE(ABORT,'NO_ATTEMPT_DELETION'); END;
                CREATE TRIGGER preserve_events BEFORE DELETE ON events
                    BEGIN SELECT RAISE(ABORT,'NO_EVENT_DELETION'); END;
            ''')
            db.execute('INSERT INTO meta VALUES(?)', (digest(plan),))
            db.executemany('INSERT INTO cells VALUES(?,?)',
                           [(x['cell_id'], canonical(x).decode()) for x in cells])
            db.commit()
        finally:
            db.close()
        return cls(root, digest(plan))

    def __init__(self, root, expected_plan_hash, readonly=False):
        self.root = Path(root)
        plan = json.loads((self.root / 'plan.json').read_text())
        if digest(plan) != expected_plan_hash:
            raise ValueError('PLAN_HASH_MISMATCH')
        uri = 'file:' + str((self.root / 'runs.sqlite').resolve())
        self.db = sqlite3.connect(uri + ('?mode=ro' if readonly else '?mode=rw'), uri=True)
        self.db.row_factory = sqlite3.Row
        self.db.execute('PRAGMA synchronous=FULL')
        self.db.execute('PRAGMA busy_timeout=5000')
        if self.db.execute('SELECT plan_hash FROM meta').fetchone()[0] != expected_plan_hash:
            raise ValueError('LEDGER_PLAN_MISMATCH')
        self.plan_hash = expected_plan_hash
        self.plan = plan
        self.check_journal()

    def close(self):
        self.db.close()

    def event(self, action, run_id, detail=None):
        last = self.db.execute('SELECT hash FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        previous = last[0] if last else '0' * 64
        value = {'action': action, 'run_id': run_id, 'detail': detail,
                 'at': datetime.now(timezone.utc).isoformat(), 'plan_hash': self.plan_hash}
        self.db.execute('INSERT INTO events(payload,previous_hash,hash) VALUES(?,?,?)',
                        (canonical(value).decode(), previous, digest([previous, value])))

    def check_journal(self):
        previous = '0' * 64
        for row in self.db.execute('SELECT * FROM events ORDER BY seq'):
            if row['previous_hash'] != previous or row['hash'] != digest([previous, json.loads(row['payload'])]):
                raise ValueError('ATTEMPT_JOURNAL_CORRUPT')
            previous = row['hash']

    def begin(self, cell_id):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            specrow = self.db.execute('SELECT spec FROM cells WHERE cell_id=?', (cell_id,)).fetchone()
            if specrow is None:
                raise ValueError('UNPLANNED_CELL')
            if self.db.execute("SELECT 1 FROM attempts WHERE cell_id=? AND state IN ('RUNNING','EXECUTED','INDEPENDENTLY_REPLAYED','VERIFIED','NOT_APPLICABLE')", (cell_id,)).fetchone():
                raise ValueError('CELL_ALREADY_ACTIVE_OR_VERIFIED')
            run_id = cell_id + '-attempt-' + uuid.uuid4().hex
            directory = self.root / 'attempts' / run_id
            directory.mkdir(exist_ok=False)
            newfile(directory / 'registration.json', canonical({
                'run_id': run_id, 'cell': json.loads(specrow[0]), 'plan_hash': self.plan_hash,
                'pid': os.getpid(), 'process_start': process_start(os.getpid())}))
            self.db.execute('INSERT INTO attempts VALUES(?,?,?,?,?,?,?)',
                            (run_id, cell_id, 'RUNNING', os.getpid(), process_start(os.getpid()), None, None))
            self.event('RUNNING', run_id)
            self.db.commit()
            return run_id, directory
        except BaseException:
            self.db.rollback()
            raise

    def execution(self, run_id):
        row = self.db.execute('SELECT * FROM attempts WHERE run_id=?', (run_id,)).fetchone()
        if row is None or row['state'] != 'RUNNING':
            raise ValueError('EXECUTION_STATE')
        path = self.root / 'attempts' / run_id / 'report.json'
        if verify_delivery(path)['status'] != 'VERIFIED_TERMINAL':
            raise ValueError('EXECUTION_ARTIFACT_INCOMPLETE')
        report = json.loads(path.read_text())
        spec = json.loads(self.db.execute('SELECT spec FROM cells WHERE cell_id=?', (row['cell_id'],)).fetchone()[0])
        identity = report['identity']
        for field in ['task_id', 'method', 'config_hash', 'data_hash', 'protocol_hash']:
            if identity.get(field) != spec[field]:
                raise ValueError('RUN_IDENTITY_MISMATCH:' + field)
        if identity.get('run_id') != run_id or report['K'] != spec['K']:
            raise ValueError('RUN_BUDGET_OR_ID_MISMATCH')
        with self.db:
            self.db.execute("UPDATE attempts SET state='EXECUTED',report_hash=? WHERE run_id=?",
                            (hashlib.sha256(path.read_bytes()).hexdigest(), run_id))
            self.event('EXECUTED', run_id)
        return path

    def verify(self, run_id, independent_replay):
        row = self.db.execute('SELECT * FROM attempts WHERE run_id=?', (run_id,)).fetchone()
        if row is None or row['state'] != 'EXECUTED':
            raise ValueError('REPLAY_STATE')
        path = self.root / 'attempts' / run_id / 'report.json'
        if hashlib.sha256(path.read_bytes()).hexdigest() != row['report_hash']:
            raise ValueError('REPORT_CHANGED_BEFORE_REPLAY')
        result = independent_replay(path)
        if not isinstance(result, dict) or not all(result.get(k) for k in ['terminal', 'budget', 'metrics_recomputed']):
            raise ValueError('INDEPENDENT_REPLAY_FAILED')
        with self.db:
            self.db.execute("UPDATE attempts SET state='INDEPENDENTLY_REPLAYED' WHERE run_id=?", (run_id,))
            self.event('INDEPENDENTLY_REPLAYED', run_id, result)
        if verify_delivery(path)['status'] != 'VERIFIED_TERMINAL':
            raise ValueError('ARTIFACT_CHANGED_AFTER_REPLAY')
        with self.db:
            self.db.execute("UPDATE attempts SET state='VERIFIED' WHERE run_id=?", (run_id,))
            self.event('VERIFIED', run_id, {'research_success_not_inferred': True})
        return result

    def fail(self, run_id, reason):
        with self.db:
            row = self.db.execute('SELECT state FROM attempts WHERE run_id=?', (run_id,)).fetchone()
            if row is None or row[0] in ('VERIFIED', 'FAILED'):
                raise ValueError('FAIL_STATE')
            self.db.execute("UPDATE attempts SET state='FAILED',failure=? WHERE run_id=?", (reason, run_id))
            self.event('FAILED', run_id, reason)

    def recover_dead(self):
        recovered = []
        for row in list(self.db.execute("SELECT * FROM attempts WHERE state IN ('RUNNING','EXECUTED','INDEPENDENTLY_REPLAYED')")):
            try:
                os.kill(row['pid'], 0)
                alive = not row['process_start'] or process_start(row['pid']) == row['process_start']
            except ProcessLookupError:
                alive = False
            except PermissionError:
                alive = True
            if not alive:
                self.fail(row['run_id'], 'INTERRUPTED_OWNER_PROCESS_EXITED')
                recovered.append(row['run_id'])
        return recovered

    def accounting(self):
        self.check_journal()
        rows = [dict(x) for x in self.db.execute('SELECT * FROM attempts ORDER BY rowid')]
        for row in rows:
            if row['state'] == 'VERIFIED':
                p = self.root / 'attempts' / row['run_id'] / 'report.json'
                if verify_delivery(p)['status'] != 'VERIFIED_TERMINAL' or hashlib.sha256(p.read_bytes()).hexdigest() != row['report_hash']:
                    raise ValueError('PREVIOUSLY_VERIFIED_ARTIFACT_CHANGED:' + row['run_id'])
        expected = {x['cell_id'] for x in self.plan['cells']}
        verified = {x['cell_id'] for x in rows if x['state'] == 'VERIFIED'}
        excluded = {x['cell_id'] for x in rows if x['state'] == 'NOT_APPLICABLE'}
        for row in rows:
            if row['state'] == 'NOT_APPLICABLE':
                p = self.root / 'attempts' / row['run_id'] / 'eligibility.json'
                if hashlib.sha256(p.read_bytes()).hexdigest() != row['report_hash']:
                    raise ValueError('ELIGIBILITY_ARTIFACT_CHANGED')
        return {'expected': len(expected), 'verified_cells': len(verified), 'attempts': rows,
                'not_applicable_cells': len(excluded),
                'missing_cells': sorted(expected - verified - excluded), 'evidence_complete': expected == verified | excluded,
                'research_success_not_inferred': True}

    def not_applicable(self, cell_id):
        spec = next(x for x in self.plan['cells'] if x['cell_id'] == cell_id)
        reason = spec.get('eligibility_exclusion')
        if not reason:
            raise ValueError('ELIGIBLE_CELL_CANNOT_BE_SKIPPED')
        run_id, directory = self.begin(cell_id)
        data = canonical({'cell_id': cell_id, 'run_id': run_id, 'reason': reason,
                          'frozen_plan_hash': self.plan_hash, 'research_score': None})
        newfile(directory / 'eligibility.json', data)
        with self.db:
            self.db.execute("UPDATE attempts SET state='NOT_APPLICABLE',report_hash=?,failure=? WHERE run_id=?",
                            (hashlib.sha256(data).hexdigest(), reason, run_id))
            self.event('NOT_APPLICABLE', run_id, reason)
        return run_id

    def resume_dead(self, independent_replay):
        """Adopt finished immutable artifacts; rerun only unfinished dead attempts."""
        recovered = []
        for row in list(self.db.execute("SELECT * FROM attempts WHERE state IN ('RUNNING','EXECUTED','INDEPENDENTLY_REPLAYED')")):
            try:
                os.kill(row['pid'], 0)
                dead = bool(row['process_start']) and process_start(row['pid']) != row['process_start']
            except ProcessLookupError:
                dead = True
            except PermissionError:
                dead = False
            if not dead:
                continue
            run_id = row['run_id']
            path = self.root / 'attempts' / run_id / 'report.json'
            if verify_delivery(path)['status'] != 'VERIFIED_TERMINAL':
                self.fail(run_id, 'INTERRUPTED_INCOMPLETE_ARTIFACT')
                recovered.append({'run_id': run_id, 'action': 'FAILED_RETRY_NEW_ID'})
                continue
            if row['state'] == 'RUNNING':
                self.execution(run_id)
            elif row['state'] == 'INDEPENDENTLY_REPLAYED':
                with self.db:
                    self.db.execute("UPDATE attempts SET state='EXECUTED' WHERE run_id=?", (run_id,))
                    self.event('RESUME_REPLAY_REQUIRED', run_id)
            self.verify(run_id, independent_replay)
            recovered.append({'run_id': run_id, 'action': 'REPLAYED_EXISTING_ARTIFACT'})
        return recovered

    def checkpoint(self, destination, require_complete=False):
        """Exact member inventory, SQLite backup, and verified transport snapshot."""
        import tempfile
        from .durable_delivery import package_verified
        destination = Path(destination)
        if destination.resolve().is_relative_to(self.root.resolve()):
            raise ValueError('CHECKPOINT_MUST_BE_OUTSIDE_RUN_ROOT')
        account = self.accounting()
        if self.db.execute("SELECT 1 FROM attempts WHERE state IN ('RUNNING','EXECUTED','INDEPENDENTLY_REPLAYED')").fetchone():
            raise ValueError('CHECKPOINT_ACTIVE_ATTEMPTS')
        if require_complete and not account['evidence_complete']:
            raise ValueError('EXPECTED_MATRIX_INCOMPLETE')
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
            backup_path = Path(temporary) / 'runs.sqlite'
            backup = sqlite3.connect(backup_path)
            try:
                self.db.backup(backup)
            finally:
                backup.close()
            entries = {}
            for p in self.root.rglob('*'):
                if p.is_symlink():
                    raise ValueError('CHECKPOINT_SYMLINK_FORBIDDEN')
                if p.is_file():
                    entries[str(p.relative_to(self.root))] = backup_path if p.name == 'runs.sqlite' and p.parent == self.root else p
            manifest = {'version': 'runbook-checkpoint-1', 'plan_hash': self.plan_hash,
                        'accounting': account,
                        'files': {n: {'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
                                      'bytes': p.stat().st_size} for n, p in entries.items()}}
            metadata = Path(temporary) / '_CHECKPOINT.json'
            newfile(metadata, canonical(manifest))
            if '_CHECKPOINT.json' in entries:
                raise ValueError('RESERVED_CHECKPOINT_PATH')
            entries['_CHECKPOINT.json'] = metadata
            result = package_verified(destination, entries)
            validate_checkpoint(destination, self.plan_hash)
            return result


    def invalidate_corrupt(self, run_id):
        row = self.db.execute('SELECT * FROM attempts WHERE run_id=?', (run_id,)).fetchone()
        if row is None or row['state'] != 'VERIFIED':
            raise ValueError('INVALIDATION_STATE')
        path = self.root / 'attempts' / run_id / 'report.json'
        valid = verify_delivery(path)['status'] == 'VERIFIED_TERMINAL'
        if valid and hashlib.sha256(path.read_bytes()).hexdigest() == row['report_hash']:
            raise ValueError('VALID_RESULT_CANNOT_BE_INVALIDATED_FOR_RESAMPLING')
        with self.db:
            self.db.execute("UPDATE attempts SET state='FAILED',failure='ARTIFACT_CORRUPTION' WHERE run_id=?", (run_id,))
            self.event('INVALIDATED', run_id, 'ARTIFACT_CORRUPTION; original events and bytes retained')


def validate_checkpoint(path, expected_plan_hash):
    import zipfile
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None or len(z.namelist()) != len(set(z.namelist())):
            raise ValueError('CHECKPOINT_ARCHIVE_CORRUPT')
        m = json.loads(z.read('_CHECKPOINT.json'))
        if m['plan_hash'] != expected_plan_hash:
            raise ValueError('CHECKPOINT_WRONG_PLAN')
        if set(z.namelist()) != set(m['files']) | {'_CHECKPOINT.json'}:
            raise ValueError('CHECKPOINT_MISSING_OR_EXTRA_FILE')
        for name, spec in m['files'].items():
            if Path(name).is_absolute() or '..' in Path(name).parts:
                raise ValueError('CHECKPOINT_UNSAFE_PATH')
            b = z.read(name)
            if len(b) != spec['bytes'] or hashlib.sha256(b).hexdigest() != spec['sha256']:
                raise ValueError('CHECKPOINT_HASH_MISMATCH:' + name)
        if digest(json.loads(z.read('plan.json'))) != expected_plan_hash:
            raise ValueError('CHECKPOINT_PLAN_PAYLOAD_MISMATCH')
    return m

