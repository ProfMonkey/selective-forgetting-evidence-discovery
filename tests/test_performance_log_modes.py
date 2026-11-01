import json
import os
import subprocess
import sys
import sqlite3
import stat
from types import SimpleNamespace

import pytest

from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.performance_log import PerformanceExposureGate, inspect_prefix
from evidence_platform.protocol_r3.witness import RunnerWitness


def gate(tmp_path, mode):
    path = tmp_path / (mode + '.jsonl')
    if mode == 'audit':
        return ExposureGate(None, 4, path)
    return PerformanceExposureGate(None, 4, path, performance_mode=mode)


@pytest.mark.parametrize('mode', ['batch', 'memory'])
def test_exact_event_bytes_and_checkpoints(tmp_path, mode):
    a, b = gate(tmp_path, 'audit'), gate(tmp_path, mode)
    for i in range(70):
        assert a.event('retrieval', query=str(i), ids=[str(i)]) == b.event('retrieval', query=str(i), ids=[str(i)])
        assert b.verify_log()  # Includes the explicit uncheckpointed RAM tail.
    b.flush_checkpoint()
    assert a.events == b.events
    assert a.log_path.read_bytes() == b.log_path.read_bytes()
    assert b.verify_log()


@pytest.mark.parametrize('mode', ['audit', 'batch', 'memory'])
def test_process_kill_durable_checkpoint_and_truncated_tail(tmp_path, mode):
    path = tmp_path / 'child.jsonl'
    code = '''
import os,sys
from evidence_platform.protocol_r3.access import ExposureGate
from evidence_platform.protocol_r3.performance_log import PerformanceExposureGate
p,mode=sys.argv[1:]
g=ExposureGate(None,4,p) if mode=='audit' else PerformanceExposureGate(None,4,p,performance_mode=mode)
g.event('phase1_sealed',opened=[],candidates=[])
if mode!='audit':g.flush_checkpoint()
print('checkpoint',flush=True)
sys.stdin.readline()
g.event('tail',x='uncheckpointed')
print('tail',flush=True)
sys.stdin.readline()
'''
    child = subprocess.Popen([sys.executable, '-c', code, str(path), mode], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert child.stdout.readline().strip() == 'checkpoint'
        stable = path.read_bytes()
        child.stdin.write('continue\n'); child.stdin.flush()
        assert child.stdout.readline().strip() == 'tail'
        child.kill(); child.wait(timeout=10)
        observed = path.read_bytes()
        assert observed.startswith(stable)
        if mode == 'memory':
            assert observed == stable
        assert inspect_prefix(path)['complete_bytes']
        # Power-loss semantic model: only fsynced bytes guaranteed. This is
        # not a claim that SIGKILL emulates actual storage power failure.
        power_model = tmp_path / 'power-model.jsonl'
        power_model.write_bytes(stable)
        assert len(inspect_prefix(power_model)['events']) == 1
        power_model.write_bytes(stable + b'{"partial":')
        result = inspect_prefix(power_model)
        assert len(result['events']) == 1 and result['tail_bytes'] > 0
        assert not result['run_success']
    finally:
        if child.poll() is None:
            child.kill(); child.wait()


@pytest.mark.parametrize('mode', ['batch', 'memory'])
def test_failure_poison_and_external_mutation(tmp_path, monkeypatch, mode):
    g = gate(tmp_path, mode)
    g.event('test')
    def fail(fd):
        raise OSError('injected sync failure')
    monkeypatch.setattr(os, 'fsync', fail)
    with pytest.raises(OSError, match='injected'):
        g.flush_checkpoint()
    with pytest.raises(OSError, match='WRITER_FAILED'):
        g.event('must_not_continue')


@pytest.mark.parametrize('mode', ['batch', 'memory'])
def test_signed_capture_syncs_before_signature(tmp_path, monkeypatch, mode):
    g = gate(tmp_path, mode)
    g.event('phase1_sealed', opened=[], candidates=[])
    identity = {k: k for k in ('run_id','task_id','method','config_hash','protocol_hash','data_hash')}
    w = RunnerWitness(identity)
    cp = w.capture(g, 'acquisition')
    assert len(json.loads(g.log_path.read_text())) > 0
    assert w.audit(g.events, cp, None)['acquisition_log_trusted']
    original = os.fsync
    monkeypatch.setattr(os, 'fsync', lambda fd: (_ for _ in ()).throw(OSError('sync')))
    with pytest.raises(OSError, match='sync'):
        w.capture(g, 'terminal')
    monkeypatch.setattr(os, 'fsync', original)


def test_prefix_never_skips_corruption(tmp_path):
    g = gate(tmp_path, 'audit')
    g.event('one'); g.event('two'); g.event('three')
    lines = g.log_path.read_bytes().splitlines(keepends=True)
    lines[1] = lines[1].replace(b'two', b'bad')
    p = tmp_path / 'damaged.jsonl'; p.write_bytes(b''.join(lines))
    result = inspect_prefix(p)
    assert len(result['events']) == 1 and result['tail_bytes'] > 0


@pytest.mark.parametrize('mode', ['audit','batch','memory'])
@pytest.mark.parametrize('budget', [0,1,4,8,16,32,64])
def test_unique_body_budget_and_permissions(tmp_path, mode, budget):
    from evidence_platform.protocol_r3.access import BodyLimit, AccessViolation
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE bodies(mid TEXT, text TEXT)')
    db.execute('INSERT INTO bodies VALUES (?,?)',('m',''))
    g=gate(tmp_path,mode);g.db=db;g.budget=budget;g.authorized.add('m')
    if budget==0:
        with pytest.raises(BodyLimit):g.open('m')
        assert not g.opened
    else:
        g.open('m');g.open('m')
        assert len(g.opened)==1
        g.seal(['m'])
        with pytest.raises(AccessViolation,match='BODY_AFTER_SEAL'):g.open('m')
    if mode!='audit':g.flush_checkpoint()
    assert g.verify_log()
    db.close()


@pytest.mark.parametrize('mode', ['batch','memory'])
def test_formal_rejects_relaxed_durability(mode):
    from evidence_platform.protocol_r3.pipeline import _execute
    with pytest.raises(PermissionError,match='FORMAL_REQUIRES_AUDIT_DURABILITY'):
        _execute(None,SimpleNamespace(task_id='x'),[],None,None,4,0,
                 {'task_id':'x'},{'split':'heldout'},'unused',
                 _formal_context={},performance_mode=mode)


@pytest.mark.parametrize('mode', ['audit','batch','memory'])
def test_sync_schedule(tmp_path, monkeypatch, mode):
    syncs=[]
    monkeypatch.setattr(os,'fsync',lambda fd:syncs.append('directory' if stat.S_ISDIR(os.fstat(fd).st_mode) else 'file'))
    g=gate(tmp_path,mode)
    for i in range(65):g.event('tick',index=i)
    assert syncs.count('directory') == 1
    assert syncs.count('file')=={'audit':65,'batch':2,'memory':0}[mode]
    if mode!='audit':
        g.flush_checkpoint()
        assert syncs.count('directory') == 1
        assert syncs.count('file')=={'batch':3,'memory':1}[mode]
        assert len(inspect_prefix(g.log_path)['events'])==65


def test_writer_poisoned_when_initial_directory_sync_fails(tmp_path, monkeypatch):
    g = gate(tmp_path, 'memory')
    def fail(fd):
        raise OSError('injected directory sync failure')
    monkeypatch.setattr(os, 'fsync', fail)
    with pytest.raises(OSError, match='injected directory sync failure'):
        g.event('first')
    with pytest.raises(OSError, match='LOG_WRITER_FAILED'):
        g.event('must_not_continue')


@pytest.mark.parametrize('mode', ['audit','batch','memory'])
def test_event_envelope_fields_cannot_be_overridden(tmp_path, mode):
    g=gate(tmp_path,mode)
    for field,value in [('seq',99),('phase','forged'),('kind','forged'),('previous','FORGED'),('hash','FORGED')]:
        with pytest.raises(ValueError,match='RESERVED_EVENT_FIELD'):
            g.event('retrieval',**{field:value})
    assert g.events == []
    event=g.event('retrieval',query='safe')
    assert event['seq']==1 and event['previous']=='GENESIS'
    if mode!='audit':
        g.flush_checkpoint()
    assert g.verify_log()
