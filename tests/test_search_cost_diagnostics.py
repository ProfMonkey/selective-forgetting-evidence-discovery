def test_exclusive_meter_does_not_add_overlapping_times():
    from scripts.search_cost_components import SpanMeter
    clock=iter([0,1,3,7,8,10]).__next__;m=SpanMeter(clock)
    m.start();m.enter('search');m.enter('log');m.leave();m.leave();m.stop()
    assert dict(m.totals)=={'public_evaluation_runner':3,'search':3,'log':4}
    assert sum(m.totals.values())==m.elapsed==10

def test_completion_requires_all_registered_routes_and_legal_entailment():
    from scripts.search_cost_diagnose import completion
    from evidence_platform.protocol_r3.core import Fact
    goal=Fact('A','link','Z');a=Fact('A','link','X');b=Fact('X','link','Z')
    reference={'complete':True,'routes':[[goal.key],[a.key,b.key]]}
    assert not completion({goal.key:goal},reference,goal)
    assert completion({f.key:f for f in [goal,a,b]},reference,goal)
    assert not completion({f.key:f for f in [goal,a,b]},{**reference,'complete':False},goal)
    assert not completion({goal.key:goal},{'complete':True,'routes':[]},goal)
    late=Fact('A','link','Z',start=200,end=201)
    assert not completion({late.key:late},{'complete':True,'routes':[[late.key]]},goal)

def test_restore_uses_manifest_members_including_spec_not_a_filename_allowlist(tmp_path):
    import zipfile,hashlib,pytest
    from scripts.search_cost_diagnose import restore_bound_files
    archive=tmp_path/'original.zip';raw=b'{"seed":123}'
    with zipfile.ZipFile(archive,'x') as z:z.writestr('historical/path/SPEC.json',raw)
    expected={'SPEC.json':hashlib.sha256(raw).hexdigest()};out=tmp_path/'restored'
    restore_bound_files(archive,out,expected);assert (out/'SPEC.json').read_bytes()==raw
    restore_bound_files(archive,out,expected)
    (out/'SPEC.json').write_bytes(b'changed')
    with pytest.raises(ValueError,match='NO_OVERWRITE_INPUT'):restore_bound_files(archive,out,expected)

def test_rank_best_reconstruction_does_not_double_count_real_logged_queries(tmp_path):
    import sqlite3,json
    from dataclasses import asdict,replace
    from scripts.search_cost_diagnose import cost_one,RULES
    from evidence_platform.protocol_r3.core import Fact,digest
    from evidence_platform.protocol_r3.baselines import PublicInput,METHODS
    from evidence_platform.protocol_r3.pipeline import execute
    from evidence_platform.protocol_r3.durable_delivery import commit_delivery
    f=Fact('A','link','Z',end=1);task=dict(task_id='unit-cost',family_id='unit-family',stratum='chain',variant=0,goal=asdict(f),query='A reaches Z')
    db=sqlite3.connect(':memory:');db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)');db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)');text=json.dumps(asdict(f))+'\n'
    db.execute('INSERT INTO docs VALUES(?,?)',('m',text));db.execute('INSERT INTO bodies VALUES(?,?)',('m',text));db.commit()
    ref={'split':'development','records':{'m':[f]},'groups':{'m':'g'},'positive':{'complete':True,'routes':[frozenset([f.key])],'ids':{'m'}},'negative':{'complete':True,'routes':[],'ids':set()}}
    truth={'positive':{'complete':True,'routes':[[f.key]]},'negative':{'complete':True,'routes':[]}}
    reg={'version':'public-refutations-1','target_hash':digest([asdict(f)]),'rule_fingerprint':RULES.fingerprint,'claims':[{'id':'negative-point','scope':'point','goals':[asdict(replace(f,polarity=-1))]}]}
    identity=dict(run_id='unit-run',task_id='unit-cost',method='rank_best',config_hash='unit',data_hash='unit',protocol_hash='unit')
    rp=tmp_path/'report.json';result=execute(db,PublicInput('unit-cost','A reaches Z',('A','Z')),[f],RULES,METHODS['rank_best'](),1,0,identity,ref,str(rp.with_suffix('.jsonl')),registry_path=tmp_path/'registry.json',public_refutations=reg,trusted_refutation_hash=digest(reg))
    commit_delivery(rp.with_suffix('.jsonl'),rp,result);cost=cost_one(rp,truth,task)
    assert cost['counts']['queries']==result['retrieval_calls']==1
    assert cost['counts']['heap_pops']==1
    db.close()

def test_delivery_enumerates_actual_jsonl_progress_and_fails_closed_if_missing(tmp_path):
    import pytest
    from scripts.search_cost_package import collect_development_entries
    run=tmp_path/'experiment/run';run.mkdir(parents=True)
    for name in ['ROWS.json','COMPLETE.json','EXECUTION.json','PROGRESS.jsonl']:(run/name).write_text('unit fixture')
    for name in ['raw','rows']:(run/name).mkdir()
    entries=collect_development_entries(run,tmp_path)
    assert 'experiment/run/PROGRESS.jsonl' in entries
    assert 'experiment/run/PROGRESS.json' not in entries
    (run/'PROGRESS.jsonl').unlink()
    with pytest.raises(ValueError,match='MISSING_DEVELOPMENT_METADATA'):collect_development_entries(run,tmp_path)
