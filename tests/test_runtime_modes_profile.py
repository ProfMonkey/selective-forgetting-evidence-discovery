"""Real pipeline regression for subclass span coverage and full replay."""
import json
import os
import stat
import sqlite3
from dataclasses import asdict

import pytest


@pytest.mark.parametrize('mode', ['audit','batch','memory'])
def test_real_pipeline_profiles_writer_override_and_checkpoint_flush(tmp_path,monkeypatch,mode):
    syncs=[]
    real_fsync=os.fsync
    def observed_fsync(fd):
        syncs.append('directory' if stat.S_ISDIR(os.fstat(fd).st_mode) else 'file')
        return real_fsync(fd)
    monkeypatch.setattr(os,'fsync',observed_fsync)
    from scripts import search_runtime_modes as m
    from evidence_platform.protocol_r3.core import Fact
    data=tmp_path/'data';data.mkdir();out=tmp_path/'out';out.mkdir()
    f=Fact('A','link','Z',end=1);text=json.dumps(asdict(f))+'\n'
    db=sqlite3.connect(data/'unit.sqlite')
    db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)')
    db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)')
    db.execute('INSERT INTO docs VALUES (?,?)',('m',text))
    db.execute('INSERT INTO bodies VALUES (?,?)',('m',text));db.commit();db.close()
    t=dict(task_id='unit-runtime',family_id='unit-family',stratum='chain',variant=0,
           goal=asdict(f),query='A reaches Z',endpoints=['A','Z'],corpus='unit',split='development')
    ref=dict(records={'m':[asdict(f)]},groups={'m':'g'},positive=dict(complete=True,routes=[[f.key]],ids=['m']),negative=dict(complete=True,routes=[],ids=[]))
    plan=out/'PLAN.json';plan.write_text('{}')
    monkeypatch.setattr(m,'DATA',data);monkeypatch.setattr(m,'OUT',out);monkeypatch.setattr(m,'PLAN',plan)
    row=m.run_cell(out/'profile',t,{t['task_id']:ref},'rank_best',mode,4,0,profile=True)
    events=[json.loads(x) for x in (out/row['report']).with_suffix('.jsonl').read_text().splitlines()]
    extra=0 if mode=='audit' else 2
    assert row['span_calls']['audit_recording_and_IO_exclusive']==len(events)+extra
    assert row['exclusive_seconds']['log_serialization_hash_exclusive']>0
    assert abs(sum(row['exclusive_seconds'].values())-row['span_elapsed'])<1e-7
    if mode!='audit':
        # Inside the profile: registry file+directory, log directory, two checkpoints.
        assert row['span_calls']['fsync_persistence_exclusive']==5
        assert syncs.count('directory')>=2 and syncs.count('file')>=3
    assert row['independent_replay']['metrics_recomputed']
    assert row['SR']==row['ER']==1 and row['opened']==1
