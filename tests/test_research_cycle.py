import csv
import json
import pytest
from evidence_platform.contracts.schemas import PublicTaskView,MemoryRecord,EvidenceEdge
from evidence_platform.methods.recursive_association import RecursiveAssociationSearch
from evidence_platform.diagnostics import minimal_supports,diagnose_dataset
from evidence_platform.generator import task_block,generate
from evidence_platform.index import build_index
from evidence_platform.config import ExperimentConfig,freeze
from evidence_platform.execution import run_experiment
from evidence_platform.replay import replay_verification
from evidence_platform.research_reporting import export_run


class VisibleOnly:
    def __init__(self,pages,records):
        self.pages=pages;self.records=records;self.opened=[];self.calls=[];self.authorized=set()
    def search(self,query,limit,offset=0):
        self.calls.append((query,limit,offset));ids=self.pages.get(query,[])[offset:offset+limit]
        self.authorized.update(ids);return [{'memory_id':mid} for mid in ids]
    def open(self,mid):
        assert mid in self.authorized and mid not in self.opened
        self.opened.append(mid);return self.records[mid]
    def submit(self,ids):assert ids==self.opened


def record(mid,a,r,b):return MemoryRecord(mid,'record | '+json.dumps([a,r,b]))
TASK=PublicTaskView('public_task','Check directed recovery: a reaches b')


def chain_access():
    rows={'m1':record('m1','a','link','x'),'m2':record('m2','x','link','y'),
          'm3':record('m3','y','link','b')}
    return VisibleOnly({TASK.query_text:['m1'],'a':['m1'],'b':[],
                        'x':['m1','m2'],'y':['m2','m3']},rows)


def test_recursive_follows_observed_navigation_and_refills_duplicates():
    access=chain_access()
    output=RecursiveAssociationSearch(page_size=1).run(TASK,access,0,8)
    assert output.candidate_memory_ids==['m1','m2','m3']
    assert output.search_diagnostics['stop_reason']=='frontier_exhausted'
    actions=json.loads(output.search_diagnostics['actions_json'])
    assert actions[-1]['parent_memory_id']=='m2'
    assert ('x',1,1) in access.calls


def test_no_recursion_ablation_cannot_use_second_generation_cue():
    access=chain_access()
    out=RecursiveAssociationSearch(recursive=0,page_size=1).run(TASK,access,0,8)
    assert out.candidate_memory_ids==['m1','m2']


@pytest.mark.parametrize('budget',[0,1,2,3])
def test_exact_budget_and_fresh_state(budget):
    method=RecursiveAssociationSearch(page_size=1)
    one=chain_access();two=chain_access()
    first=method.run(TASK,one,0,budget);second=method.run(TASK,two,0,budget)
    assert first==second and len(one.opened)<=budget
    if budget==0:assert one.calls==[]


def test_guards_are_not_reported_as_exhaustion():
    access=chain_access()
    out=RecursiveAssociationSearch(page_size=1,max_queries=1).run(TASK,access,0,8)
    assert out.search_diagnostics['stop_reason']=='query_guard'
    out=RecursiveAssociationSearch(page_size=1,max_depth=0).run(TASK,chain_access(),0,8)
    assert out.search_diagnostics['stop_reason']=='depth_guard'


def test_relation_filter_removes_hub_queries_but_never_reads_gold():
    pages={TASK.query_text:['noise'],'a':[],'b':[],'hub':[]}
    records={'noise':record('noise','a','lives_in','hub')}
    a=VisibleOnly(pages,records);b=VisibleOnly(pages,records)
    RecursiveAssociationSearch().run(TASK,a,0,8)
    RecursiveAssociationSearch(relation_filter=0).run(TASK,b,0,8)
    assert 'hub' not in {q for q,_,_ in a.calls}
    assert 'hub' in {q for q,_,_ in b.calls}


def test_independent_enumeration_all_twelve_templates_and_explicit_cap():
    rows,tasks=task_block(0,42,'a'*64);by_id={r.memory_id:r for r in rows.values()}
    for task in tasks:
        truth=task.hidden
        relevant=[by_id[mid] for mid in truth.related_memory_ids]
        result=minimal_supports(relevant,truth.goal_edges)
        assert result['status']=='exact'
        assert result['minimal_supports']==sorted(sorted(s) for s in truth.supports)
    result=minimal_supports(list(by_id.values()),tasks[0].hidden.goal_edges,cap=2)
    assert result['status']=='component_cap' and result['minimal_supports'] is None


def test_full_scan_and_end_to_end_export_replay(tmp_path):
    datasets=tmp_path/'datasets';folder=datasets/'1000'
    generate(folder,1000,42,identifier_key='b'*64);build_index(folder)
    reference=diagnose_dataset(folder,tmp_path/'diagnostic')
    assert reference['corpus_body_read_count']==1000
    assert reference['task_count']==12 and reference['all_labels_match']
    config=ExperimentConfig('research-e2e',[1000],[4],[42],task_split='development',
               method_name='RecursiveAssociationSearch',method_version='0.1.0',
               query_limit_count=1000,timeout_ms=15000)
    frozen=tmp_path/'frozen.json';freeze(config,frozen)
    run=run_experiment(frozen,datasets,tmp_path/'runs')
    assert replay_verification(run,datasets)['all_matched']
    assert export_run(run)['task_count']==12
    with (run/'metrics.csv').open(encoding='utf-8-sig') as stream:metrics=list(csv.DictReader(stream))
    assert sum(r['group_kind']=='scale,k' for r in metrics)==1
    with (run/'cases.csv').open(encoding='utf-8-sig') as stream:cases=list(csv.DictReader(stream))
    assert all(r['status']=='completed' for r in cases)
    negative=[r for r in cases if r['kind'] in ('missing','same_name','false_meeting')]
    assert all(r['recall']=='' for r in negative)
    from scripts.research_cycle import verify_archives
    records=[{'run':str(run.relative_to(tmp_path)),
              'dataset_root':str(datasets.relative_to(tmp_path))}]
    assert verify_archives(tmp_path,records)['all_matched']
    with (run/'events.jsonl').open('ab') as stream:stream.write(b'{}\n')
    with pytest.raises(RuntimeError,match='RESULT_ARCHIVE_HASH'):
        verify_archives(tmp_path,records)
