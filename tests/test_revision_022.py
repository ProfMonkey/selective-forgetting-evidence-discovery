"""Independent semantic expectations and persistence fault injections."""
import json
import sqlite3
from pathlib import Path
import pytest
from evidence_platform.config import ExperimentConfig,freeze
from evidence_platform.generator import generate
from evidence_platform.index import build_index
from evidence_platform.execution import run_experiment
from evidence_platform.reporting import report
from evidence_platform.contracts.constants import ProtocolError
from evidence_platform.contracts.schemas import MemoryRecord,EvidenceEdge,HiddenTaskTruth
from evidence_platform.contracts.metric_definitions import scored_verification
from evidence_platform.verifier import StructuralVerifier
from evidence_platform.util import read_json
from evidence_platform.generator import validate

@pytest.mark.parametrize('ids,goals,expected',[
    (['a','b'],[('A','B')],(True,True,False,False)),
    (['n'],[('A','B')],(False,False,True,False)),
    (['a','b','n'],[('A','B')],(False,True,True,True)),
    (['a'],[('A','B')],(False,False,False,False)),
    (['c','d'],[('A','B')],(True,True,False,False)),
    (['a','b','e'],[('A','B'),('A','D')],(True,True,False,False)),
    (['a','b'],[('A','B'),('A','D')],(False,False,False,False)),
    (['p','q','lp','lq'],[('A','B')],(False,False,False,False)),
    # Deliberately outside current detector scope: denial of intermediate edge.
    (['a','b','intermediate_denial'],[('A','B')],(True,True,False,False)),
])
def test_manual_cases(ids,goals,expected):
    facts={'a':['A','link','X'],'b':['X','link','B'],'n':['A','not_link','B'],
           'c':['A','link','Y'],'d':['Y','link','B'],'e':['X','link','D'],
           'p':['A','link','P'],'q':['Q','link','B'],'lp':['P','label','Same'],'lq':['Q','label','Same'],
           'intermediate_denial':['A','not_link','X']}
    supports=[['a','b','e']] if len(goals)>1 else [['a','b'],['c','d']]
    truth=HiddenTaskTruth('manual',supports,sorted({mid for support in supports for mid in support}),['n'],[EvidenceEdge('',a,'link',b) for a,b in goals],True,{})
    # Truth lists absent supporting IDs, but verifier receives only these C records.
    records=[MemoryRecord(mid,'manual | '+json.dumps(facts[mid])) for mid in ids]
    result=StructuralVerifier().verify(records,truth)
    assert (result.verification_success,result.positive_support_exists,result.goal_denial_present,result.candidate_conflicted)==expected
    expected_coverage=(ids in (['a','b'],['a','b','n'],['c','d'],['a','b','e'],['a','b','intermediate_denial'])) and not (len(goals)>1 and ids==['a','b'])
    assert result.complete_evidence_coverage==expected_coverage
    for status in ('crash','timeout','illegal_access'):
        assert not scored_verification(result,status).positive_support_exists
    assert scored_verification(result,'resource_limit').positive_support_exists==expected[1]

@pytest.fixture
def ready(tmp_path):
    root=tmp_path/'datasets'/'1000';generate(root,1000);build_index(root)
    frozen=tmp_path/'frozen.json';freeze(ExperimentConfig('persistence',[1000],[1],[1]),frozen)
    return root,frozen,tmp_path/'runs'

@pytest.mark.parametrize('fault',['replacement','interruption','write_error'])
def test_run_persistence_failure(ready,monkeypatch,fault):
    import evidence_platform.execution as execution
    root,frozen,runs=ready
    if fault=='replacement':
        original=execution.os.fsync;damaged=False
        if execution.os.name=='nt':
            # Windows does not permit renaming an open file.  Model the same
            # observable condition (the path no longer identifies the opened
            # file) without relying on POSIX rename semantics.
            original_stat=Path.stat
            def stat_with_replacement(path,*args,**kwargs):
                value=original_stat(path,*args,**kwargs)
                if damaged and path.name=='tasks.jsonl':
                    return type('ChangedStat',(),{'st_ino':value.st_ino+1,'__getattr__':lambda self,name:getattr(value,name)})()
                return value
            def replace_after_flush(fd):
                nonlocal damaged
                original(fd);damaged=True
            monkeypatch.setattr(Path,'stat',stat_with_replacement)
        else:
            def replace_after_flush(fd):
                nonlocal damaged
                original(fd)
                if damaged:return
                for path in runs.glob('*/tasks.jsonl'):
                    if path.stat().st_size:
                        displaced=path.with_suffix('.displaced');path.rename(displaced)
                        path.write_bytes(displaced.read_bytes());damaged=True;return
        monkeypatch.setattr(execution.os,'fsync',replace_after_flush)
        error=ProtocolError
    elif fault=='interruption':
        def fail(*args,**kwargs):raise KeyboardInterrupt('injected interruption')
        monkeypatch.setattr(execution,'execute_task',fail);error=KeyboardInterrupt
    else:
        original_open=Path.open
        class WriteFailure:
            def __init__(self,file):self.file=file
            def __enter__(self):return self
            def __exit__(self,*args):self.file.close()
            def write(self,value):raise OSError('injected tasks.jsonl write failure')
            def __getattr__(self,name):return getattr(self.file,name)
        def open_with_failure(path,*args,**kwargs):
            file=original_open(path,*args,**kwargs)
            return WriteFailure(file) if path.name=='tasks.jsonl' and args==('xb',) else file
        monkeypatch.setattr(Path,'open',open_with_failure);error=OSError
    with pytest.raises(error):run_experiment(frozen,root.parent,runs)
    out=next(runs.iterdir());manifest=read_json(out/'run_manifest.json');diagnostic=read_json(out/'failure.json')
    assert manifest['status']=='incomplete' and diagnostic['retry_performed'] is False
    assert diagnostic['exception_type']==error.__name__
    if fault=='replacement':
        assert manifest['environment']['log_commit_error']=='LOG_FILE_REPLACED'
        if execution.os.name!='nt':assert (out/'tasks.displaced').exists()
    with pytest.raises(ProtocolError,match='INCOMPLETE_RUN'):report(out)
    assert not (out/'report.json').exists()

@pytest.mark.parametrize('component',['lookup','retrieval'])
def test_sqlite_readonly_keeps_partial_and_diagnostic(tmp_path,monkeypatch,component):
    import evidence_platform.storage as storage
    root=tmp_path/'data';generate(root,1000)
    connect=sqlite3.connect;connections=[]
    def readonly(filename,*args,**kwargs):
        db=connect(filename,*args,**kwargs);connections.append(db)
        if Path(filename).name==component+'.sqlite.tmp':db.execute('PRAGMA query_only=ON')
        return db
    monkeypatch.setattr(storage.sqlite3,'connect',readonly)
    with pytest.raises(sqlite3.OperationalError):build_index(root)
    diagnostics=[read_json(p) for p in root.glob('*-failure-*.json')]
    assert diagnostics and all(d['sqlite_errorname']=='SQLITE_READONLY' for d in diagnostics)
    partial=root/(component+'.sqlite.tmp');before=partial.read_bytes()
    assert not (root/'index_manifest.json').exists()
    for db in connections:
        with pytest.raises(sqlite3.ProgrammingError):db.execute('SELECT 1')
    # No retry that silently destroys failed temporary evidence.
    with pytest.raises(ProtocolError,match='PARTIAL_'):build_index(root)
    assert partial.read_bytes()==before


class CrashAfterSubmission:
    def run(self,task,access,seed,k):
        import os
        ids=[h['memory_id'] for h in access.search(task.query_text,k)]
        for mid in ids:access.open(mid)
        access.submit(ids);os._exit(3)

@pytest.mark.parametrize('crash',[False,True])
def test_report_has_raw_and_scored_positive_metrics(ready,monkeypatch,crash):
    import evidence_platform.execution as execution
    root,frozen,runs=ready
    if crash:
        frozen=frozen.with_name('crash-frozen.json')
        freeze(ExperimentConfig('raw-vs-scored',[1000],[10],[1]),frozen)
        original=execution.execute_task
        def execute(*args,**kwargs):return original(*args,method_factory=CrashAfterSubmission,**kwargs)
        monkeypatch.setattr(execution,'execute_task',execute)
    out=run_experiment(frozen,root.parent,runs)
    value=report(out);logs=[json.loads(s) for s in (out/'tasks.jsonl').read_text().splitlines()]
    group=next(g for g in value['groups'] if g['group']=={'scale':1000,'k':10 if crash else 1,'seed':1})
    for prefix,field in [('', 'verification'),('raw_','raw_verification')]:
        for name in ('positive_support_exists','goal_denial_present','candidate_conflicted'):
            assert group[prefix+name+'_rate']==sum(r[field][name] for r in logs)/len(logs)
    assert group['diagnostic_denominator_count']==len(logs)

    if crash:
        assert group['raw_positive_support_exists_rate']>0
        assert group['positive_support_exists_rate']==0
        assert all(r['status']=='crash' for r in logs)

@pytest.mark.parametrize('component',['lookup','retrieval'])
def test_sqlite_file_replacement_detected(tmp_path,monkeypatch,component):
    import evidence_platform.storage as storage
    root=tmp_path/'data';generate(root,1000);connect=sqlite3.connect
    class ReplacedOnClose:
        def __init__(self,db,path):self.db=db;self.path=path
        def __getattr__(self,name):return getattr(self.db,name)
        def close(self):
            self.db.close();displaced=self.path.with_suffix('.displaced')
            self.path.rename(displaced);self.path.write_bytes(displaced.read_bytes())
    def open_and_replace(filename,*args,**kwargs):
        db=connect(filename,*args,**kwargs)
        return ReplacedOnClose(db,Path(filename)) if Path(filename).name==component+'.sqlite.tmp' else db
    monkeypatch.setattr(storage.sqlite3,'connect',open_and_replace)
    with pytest.raises(ProtocolError,match='SQLITE_FILE_REPLACED'):build_index(root)
    assert (root/(component+'.sqlite.tmp')).exists()
    assert (root/(component+'.sqlite.displaced')).exists()
    assert not (root/'index_manifest.json').exists()

def test_readonly_report_preserves_diagnostic_and_partial(ready,monkeypatch):
    root,frozen,runs=ready;out=run_experiment(frozen,root.parent,runs)
    previous=(out/'report.json').read_bytes();connect=sqlite3.connect
    def readonly(*args,**kwargs):
        db=connect(*args,**kwargs);db.execute('PRAGMA query_only=ON');return db
    monkeypatch.setattr(sqlite3,'connect',readonly)
    with pytest.raises(sqlite3.OperationalError):report(out)
    assert (out/'report.sqlite.tmp').exists()
    assert read_json(next(out.glob('report-failure-*.json')))['sqlite_errorname']=='SQLITE_READONLY'
    assert (out/'report.json').read_bytes()==previous  # historical successful report preserved
    with pytest.raises(ProtocolError,match='PARTIAL_REPORT_EXISTS'):report(out)


def test_package_release_version_matches_installed_metadata():
    from importlib.metadata import version
    from evidence_platform import __version__
    assert __version__==version("selective-forgetting-evidence-platform")=="0.2.4"

def test_validation_rejects_empty_recovery_goals(tmp_path):
    root=tmp_path/'data';generate(root,1000)
    truth=root/'truth.jsonl'; rows=truth.read_text().splitlines(); first=json.loads(rows[0]);first['goal_edges']=[];rows[0]=json.dumps(first,separators=(',',':'))
    truth.write_text('\n'.join(rows)+'\n')
    manifest=read_json(root/'dataset_manifest.json')
    from evidence_platform.util import file_hash
    manifest['task_files']['truth.jsonl']=file_hash(truth)
    (root/'dataset_manifest.json').write_text(json.dumps(manifest,separators=(',',':')))
    with pytest.raises(ProtocolError,match='EMPTY_GOALS'):validate(root)

def test_report_rejects_manifest_version_and_ledger_budget_tampering(ready):
    root,frozen,runs=ready;out=run_experiment(frozen,root.parent,runs)
    manifest_path=out/'run_manifest.json';manifest=read_json(manifest_path);manifest['versions']['verifier']='verifier_v999.0.0';manifest_path.write_text(json.dumps(manifest,separators=(',',':')))
    with pytest.raises(ProtocolError,match='MANIFEST_VERSIONS'):report(out)
    # Re-run cleanly to isolate ledger invariants from the manifest rejection.
    clean=run_experiment(frozen,root.parent,runs)
    task_path=clean/'tasks.jsonl'; rows=task_path.read_text().splitlines();row=json.loads(rows[0]);row['ledger']['open_budget_count']=0;rows[0]=json.dumps(row,separators=(',',':'));task_path.write_text('\n'.join(rows)+'\n')
    clean_manifest=read_json(clean/'run_manifest.json');from evidence_platform.util import file_hash
    clean_manifest['environment']['tasks_sha256']=file_hash(task_path);(clean/'run_manifest.json').write_text(json.dumps(clean_manifest,separators=(',',':')))
    with pytest.raises(ProtocolError,match='LEDGER_BUDGET'):report(clean)



def test_report_checks_complete_checkpoint_including_last_task_id(ready):
    from evidence_platform.util import atomic_json
    root,frozen,runs=ready
    out=run_experiment(frozen,root.parent,runs)
    checkpoint_file=out/'log_checkpoint.json'
    original=read_json(checkpoint_file)
    assert report(out)['task_count'] == original['committed_task_count']
    modified={**original,'last_task_id':'fabricated_task_id'}
    atomic_json(checkpoint_file,modified)
    with pytest.raises(ProtocolError,match='LOG_CHECKPOINT_MISMATCH'):
        report(out)
    atomic_json(checkpoint_file,{**original,'unknown_field':True})
    with pytest.raises(ProtocolError,match='LOG_CHECKPOINT_FIELDS'):
        report(out)


def test_report_connect_failure_preserves_failure_diagnostic(ready,monkeypatch):
    """SQLite may fail before a connection exists; preserve the failure anyway."""
    root,frozen,runs=ready
    out=run_experiment(frozen,root.parent,runs)
    original=(out/'report.json').read_bytes()
    real_connect=sqlite3.connect
    def broken_connect(filename,*args,**kwargs):
        if Path(filename).name=='report.sqlite.tmp':
            raise sqlite3.OperationalError('injected connect failure')
        return real_connect(filename,*args,**kwargs)
    monkeypatch.setattr(sqlite3,'connect',broken_connect)
    with pytest.raises(sqlite3.OperationalError,match='injected connect failure'):
        report(out)
    assert (out/'report.sqlite.tmp').exists()
    diagnostics=list(out.glob('report-failure-*.json'))
    assert diagnostics and read_json(diagnostics[0])['exception_type']=='OperationalError'
    assert (out/'report.json').read_bytes()==original
