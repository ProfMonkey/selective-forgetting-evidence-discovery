"""Opt-in development logging policies. Audit ExposureGate remains unchanged.

batch: events reach OS writes each call; fsync every 32 events and checkpoints.
memory: complete events stay in RAM until signed checkpoints.
Neither policy guarantees durability of an uncheckpointed tail.
"""
import json
import os
from pathlib import Path

from .access import ExposureGate
from .core import digest


class PerformanceExposureGate(ExposureGate):
    def __init__(self, db, budget, log_path, *, performance_mode):
        if performance_mode not in ('batch', 'memory'):
            raise ValueError('PERFORMANCE_LOG_MODE')
        if not log_path:
            raise ValueError('PERFORMANCE_LOG_PATH_REQUIRED')
        super().__init__(db, budget, log_path)
        self.performance_mode = performance_mode
        self._pending = bytearray()
        self._unsynced_events = 0
        self._failed = False

    def _check_file(self):
        try:
            path = str(self.log_path)
            if self._bound_path is None:
                if self.events:
                    raise OSError('CANNOT_BIND_LOG_AFTER_UNPERSISTED_EVENTS')
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                os.close(fd)
                parent = os.open(os.path.dirname(os.path.abspath(path)) or '.', os.O_RDONLY)
                try:
                    os.fsync(parent)
                finally:
                    os.close(parent)
                self._bound_path = path
            if path != self._bound_path or os.stat(path).st_size != self._byte_count:
                raise OSError('LOG_EXTERNAL_MUTATION')
        except OSError:
            self._failed = True
            raise

    def _write(self, raw, *, sync):
        self._check_file()
        try:
            with open(self._bound_path, 'ab') as stream:
                if stream.write(raw) != len(raw):
                    raise OSError('LOG_SHORT_WRITE')
                stream.flush()
                if sync:
                    os.fsync(stream.fileno())
            self._byte_count += len(raw)
        except BaseException:
            self._failed = True
            raise

    def event(self, kind, /, **data):
        if os.getpid() != self._writer_pid:
            raise OSError('SINGLE_WRITER_PROCESS_REQUIRED')
        with self._writer_lock:
            reserved = {'seq', 'phase', 'kind', 'previous', 'hash'}
            if reserved.intersection(data):
                raise ValueError('RESERVED_EVENT_FIELD')
            if self._failed:
                raise OSError('LOG_WRITER_FAILED')
            self._check_file()
            body = {'seq': len(self.events) + 1, 'phase': self.phase,
                    'kind': kind,
                    'previous': self.events[-1]['hash'] if self.events else 'GENESIS',
                    **data}
            body['hash'] = digest(body)
            raw = (json.dumps(body, sort_keys=True) + '\n').encode('utf-8')
            if self.performance_mode == 'batch':
                sync = self._unsynced_events + 1 >= 32
                self._write(raw, sync=sync)
                self._unsynced_events = 0 if sync else self._unsynced_events + 1
            else:
                self._pending.extend(raw)
                self._unsynced_events += 1
            self.events.append(body)
            return body

    def flush_checkpoint(self):
        """Called by trusted runner BEFORE signing a checkpoint, never by Port."""
        if os.getpid() != self._writer_pid:
            raise OSError('SINGLE_WRITER_PROCESS_REQUIRED')
        with self._writer_lock:
            if self._failed:
                raise OSError('LOG_WRITER_FAILED')
            self._write(bytes(self._pending), sync=True)
            self._pending.clear()
            self._unsynced_events = 0

    def verify_log(self, events=None):
        """Validate persisted bytes plus the explicitly uncheckpointed RAM tail."""
        if self._failed:
            return False
        supplied = self.events if events is None else events
        previous = 'GENESIS'
        try:
            for index, event in enumerate(supplied, 1):
                body = {k: v for k, v in event.items() if k != 'hash'}
                if event.get('seq') != index or event.get('previous') != previous or digest(body) != event.get('hash'):
                    return False
                previous = event['hash']
            if supplied != self.events:
                return False
            if self.log_path is None:
                return True  # Already validated immutable acquisition snapshot.
            raw = Path(self.log_path).read_bytes()
            canonical = b''.join((json.dumps(e, sort_keys=True) + '\n').encode('utf-8') for e in self.events)
            return len(raw) == self._byte_count and raw + bytes(self._pending) == canonical
        except (OSError, ValueError, TypeError, AttributeError):
            return False


def inspect_prefix(path):
    """Read-only prefix analysis; an unsigned prefix is never a successful run.

    No repair in place: callers retain original bytes and separately decide
    whether a runner-pinned signature authenticates an intact prefix.
    """
    raw = Path(path).read_bytes()
    events = []
    offset = 0
    previous = 'GENESIS'
    for line in raw.splitlines(keepends=True):
        try:
            if not line.endswith(b'\n'):
                raise ValueError('TRUNCATED_LINE')
            event = json.loads(line)
            body = {k: v for k, v in event.items() if k != 'hash'}
            if event.get('seq') != len(events) + 1 or event.get('previous') != previous or digest(body) != event.get('hash'):
                raise ValueError('INVALID_CHAIN')
        except (ValueError, TypeError, AttributeError, UnicodeError):
            break
        events.append(event)
        previous = event['hash']
        offset += len(line)
    return {'events': events, 'verified_prefix_bytes': offset,
            'tail_bytes': len(raw) - offset, 'complete_bytes': offset == len(raw),
            'run_success': False, 'checkpoint_required': True}
