import json
import os
import sqlite3
import subprocess
import sys
import zipfile
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
from evidence_platform.protocol_r3.runbook import RunBook, digest, validate_checkpoint, checkout_guard


def plan():
    return {'version':'test-fixture-only','cells':[{'cell_id':'cell-a','task_id':'task-a',
        'method':'fixture','K':4,'seed':0,'config_hash':'c','data_hash':'d','protocol_hash':'p'}]}


def test_duplicate_unplanned_and_failed_retry_preserves_attempts(tmp_path):
    b=RunBook.create(tmp_path/'runs',plan())
    with pytest.raises(ValueError,match='UNPLANNED'):b.begin('not-planned')
    rid,p=b.begin('cell-a')
    with pytest.raises(ValueError,match='ALREADY_ACTIVE'):b.begin('cell-a')
    b.fail(rid,'FIXTURE_FAILURE');new,_=b.begin('cell-a')
    assert new!=rid and (p/'registration.json').exists()
    assert len(b.accounting()['attempts'])==2
    with pytest.raises(sqlite3.IntegrityError):b.db.execute('DELETE FROM attempts')
    b.close()


def test_readonly_db_does_not_register_false_success(tmp_path):
    p=plan();b=RunBook.create(tmp_path/'runs',p);b.close()
    b=RunBook(tmp_path/'runs',digest(p),readonly=True)
    with pytest.raises(sqlite3.OperationalError):b.begin('cell-a')
    assert b.accounting()['verified_cells']==0;b.close()


def test_manifest_wrong_version_and_modified_payload_rejected(tmp_path):
    b=RunBook.create(tmp_path/'runs',plan());b.close()
    with pytest.raises(ValueError,match='PLAN_HASH'):RunBook(tmp_path/'runs','wrong')
    (tmp_path/'runs/plan.json').write_text('{}')
    with pytest.raises(ValueError,match='PLAN_HASH'):RunBook(tmp_path/'runs',digest(plan()))


@pytest.mark.parametrize('exitcode',[7,-9])
def test_actual_child_interruption_preserves_half_output_and_recovers(tmp_path,exitcode):
    p=plan();b=RunBook.create(tmp_path/'runs',p);b.close()
    script='''import os,sys,json,time\nfrom pathlib import Path\nfrom evidence_platform.protocol_r3.runbook import RunBook\nb=RunBook(sys.argv[1],sys.argv[2]);rid,p=b.begin('cell-a');(p/'partial.jsonl').write_bytes(b'{"unfinished":');print(rid,flush=True)\nif int(sys.argv[3])==7:os._exit(7)\nos.kill(os.getpid(),9)'''
    result=subprocess.run([sys.executable,'-c',script,str(tmp_path/'runs'),digest(p),str(exitcode)],capture_output=True,text=True,env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[2]/'src')+os.pathsep+os.environ.get('PYTHONPATH','')})
    assert result.returncode==exitcode
    rid=result.stdout.strip();b=RunBook(tmp_path/'runs',digest(p));action=b.resume_dead(lambda p:None)
    assert action==[{'run_id':rid,'action':'FAILED_RETRY_NEW_ID'}]
    assert (tmp_path/'runs/attempts'/rid/'partial.jsonl').read_bytes()==b'{"unfinished":'
    new,_=b.begin('cell-a');assert new!=rid
    assert b.accounting()['verified_cells']==0;b.close()


def test_archive_omission_and_half_file_are_rejected(tmp_path):
    p=plan();b=RunBook.create(tmp_path/'runs',p);rid,out=b.begin('cell-a');(out/'partial').write_bytes(b'{');b.fail(rid,'TEST')
    with pytest.raises(ValueError,match='MATRIX_INCOMPLETE'):b.checkpoint(tmp_path/'final.zip',True)
    b.checkpoint(tmp_path/'checkpoint.zip');m=validate_checkpoint(tmp_path/'checkpoint.zip',digest(p))
    with zipfile.ZipFile(tmp_path/'checkpoint.zip') as z,zipfile.ZipFile(tmp_path/'omitted.zip','w') as w:
        for name in z.namelist():
            if name!='runs.sqlite':w.writestr(name,z.read(name))
    with pytest.raises(ValueError,match='MISSING_OR_EXTRA'):validate_checkpoint(tmp_path/'omitted.zip',digest(p))
    with zipfile.ZipFile(tmp_path/'checkpoint.zip') as z,zipfile.ZipFile(tmp_path/'changed.zip','w') as w:
        for name in z.namelist():w.writestr(name,b'{' if name.endswith('/partial') else z.read(name))
    # The already-partial file is valid raw evidence; corrupt the plan itself.
    with zipfile.ZipFile(tmp_path/'checkpoint.zip') as z,zipfile.ZipFile(tmp_path/'bad-plan.zip','w') as w:
        for name in z.namelist():w.writestr(name,b'{' if name=='plan.json' else z.read(name))
    with pytest.raises(ValueError,match='HASH_MISMATCH'):validate_checkpoint(tmp_path/'bad-plan.zip',digest(p))
    b.close()


def test_restart_restores_registration_and_frozen_plan(tmp_path):
    p=plan();b=RunBook.create(tmp_path/'runs',p);b.checkpoint(tmp_path/'snapshot.zip');b.close()
    validate_checkpoint(tmp_path/'snapshot.zip',digest(p))
    with zipfile.ZipFile(tmp_path/'snapshot.zip') as z:z.extractall(tmp_path/'restored')
    restored=RunBook(tmp_path/'restored',digest(p));assert restored.accounting()['expected']==1
    assert restored.accounting()['missing_cells']==['cell-a'];restored.close()


def test_checkout_guard_rejects_wrong_expected_commit():
    with pytest.raises(ValueError,match='WRONG_CHECKOUT'):checkout_guard(Path(__file__).resolve().parents[2],'not-a-commit')


def real_execution(book):
    """Real deterministic development fixture, not a formal experiment."""
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
    from current_benchmark import RULES
    from evidence_platform.protocol_r3.core import Fact,digest as fdigest
    from evidence_platform.protocol_r3.baselines import PublicInput
    from evidence_platform.protocol_r3.pipeline import execute
    from evidence_platform.protocol_r3.durable_delivery import commit_delivery
    from dataclasses import asdict,replace
    from test_followup_rules import gate_for
    a=Fact('A','link','B',start=0,end=1);b=Fact('B','link','C',start=0,end=1);goal=Fact('A','link','C',start=0,end=1)
    records={'m':[a,b]};gate=gate_for(records)
    from evidence_platform.protocol_r3.oracle import minimal_routes
    ref={'split':'development','records':records,'groups':{'m':'source-m'},'positive':{'routes':minimal_routes([a,b],[goal],RULES),'ids':{'m'},'complete':True},'negative':{'routes':[],'ids':set(),'complete':True}}
    rid,out=book.begin('cell-a');spec=book.plan['cells'][0];identity={k:spec[k] for k in ['task_id','method','config_hash','data_hash','protocol_hash']};identity['run_id']=rid
    class Method:
        def run(self,task,port,K,seed):
            port.search('A');port.open('m');return {'candidates':['m'],'stop':'done'}
    reg={'version':'public-refutations-1','target_hash':fdigest([asdict(goal)]),'rule_fingerprint':RULES.fingerprint,'claims':[{'id':'neg','scope':'point','goals':[asdict(replace(goal,polarity=-1))]}]}
    rp=out/'report.json';pin=out/'registry.json';report=execute(gate.db,PublicInput('task-a','A reaches C',('A','C')),[goal],RULES,Method(),1,0,identity,ref,str(out/'report.jsonl'),registry_path=pin,public_refutations=reg,trusted_refutation_hash=fdigest(reg));commit_delivery(out/'report.jsonl',rp,report);book.execution(rid)
    return rid,out,gate.db,ref


def test_real_proof_replay_duplicate_and_corruption_retry(tmp_path):
    from current_matrix import replay
    p=plan();p['cells'][0]['K']=1;b=RunBook.create(tmp_path/'runs',p);rid,out,db,ref=real_execution(b)
    audit=b.verify(rid,lambda path:replay(path,db,ref,out/'registry.json'))
    assert audit['proofs']==1 and b.accounting()['evidence_complete']
    with pytest.raises(ValueError,match='VALID_RESULT'):b.invalidate_corrupt(rid)
    b.checkpoint(tmp_path/'complete.zip',True)
    (out/'report.jsonl').write_bytes(b'{')
    with pytest.raises(ValueError,match='PREVIOUSLY_VERIFIED'):b.accounting()
    b.invalidate_corrupt(rid);new,_=b.begin('cell-a');assert new!=rid
    assert len(b.accounting()['attempts'])==2;b.close();db.close()


def test_restart_replays_completed_real_proof_without_rerunning_method(tmp_path):
    from current_matrix import replay
    from evidence_platform.protocol_r3.core import Fact
    from current_benchmark import RULES
    from evidence_platform.protocol_r3.oracle import minimal_routes
    from test_followup_rules import gate_for
    p=plan();p['cells'][0]['K']=1;b=RunBook.create(tmp_path/'runs',p);b.close()
    script="import sys,os;sys.path.insert(0,'tests/r3');from test_runbook_closure import real_execution;from evidence_platform.protocol_r3.runbook import RunBook;b=RunBook(sys.argv[1],sys.argv[2]);rid,*_=real_execution(b);print(rid,flush=True);os._exit(7)"
    done=subprocess.run([sys.executable,'-c',script,str(tmp_path/'runs'),digest(p)],capture_output=True,text=True,env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[2]/'src')+os.pathsep+os.environ.get('PYTHONPATH','')});assert done.returncode==7,done.stderr
    rid=done.stdout.strip();b=RunBook(tmp_path/'runs',digest(p));a=Fact('A','link','B',start=0,end=1);c=Fact('B','link','C',start=0,end=1);g=Fact('A','link','C',start=0,end=1);gate=gate_for({'m':[a,c]});ref={'records':{'m':[a,c]},'positive':{'routes':minimal_routes([a,c],[g],RULES),'complete':True},'negative':{'routes':[],'complete':True}}
    resumed=b.resume_dead(lambda path:replay(path,gate.db,ref,path.parent/'registry.json'))
    assert resumed==[{'run_id':rid,'action':'REPLAYED_EXISTING_ARTIFACT'}]
    assert b.accounting()['verified_cells']==1 and len(b.accounting()['attempts'])==1;b.close()


def test_exclusion_requires_frozen_reason_and_remains_auditable(tmp_path):
    p=plan();b=RunBook.create(tmp_path/'eligible',p)
    with pytest.raises(ValueError,match='CANNOT_BE_SKIPPED'):b.not_applicable('cell-a')
    b.close();p['cells'][0]['eligibility_exclusion']='INCOMPLETE_REFERENCE_UNKNOWN_TIME';b=RunBook.create(tmp_path/'excluded',p);rid=b.not_applicable('cell-a');a=b.accounting()
    assert a['expected']==1 and a['not_applicable_cells']==1 and a['verified_cells']==0 and a['evidence_complete']
    with pytest.raises(ValueError,match='ALREADY_ACTIVE'):b.begin('cell-a')
    b.close()


def test_checkpoint_refuses_mutating_attempt(tmp_path):
    b=RunBook.create(tmp_path/'runs',plan());rid,_=b.begin('cell-a')
    with pytest.raises(ValueError,match='CHECKPOINT_ACTIVE'):b.checkpoint(tmp_path/'unsafe.zip')
    b.fail(rid,'FIXTURE_STOP');b.checkpoint(tmp_path/'quiescent.zip');b.close()


def test_owner_token_uses_visible_proc_namespace(tmp_path):
    from evidence_platform.protocol_r3.runbook import visible_process_id,process_start
    p=visible_process_id();assert p==int(Path('/proc/self/stat').read_text().split(' ',1)[0])
    assert process_start(p) is not None
    b=RunBook.create(tmp_path/'runs',plan());rid,_=b.begin('cell-a')
    row=b.db.execute('SELECT pid,process_start FROM attempts WHERE run_id=?',(rid,)).fetchone()
    assert row['pid']==p and row['process_start']==process_start(p)
    assert b.resume_dead(lambda p:None)==[];b.fail(rid,'FIXTURE');b.close()
