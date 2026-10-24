"""Persist post-fix fault injection evidence; requires the test tooling environment."""
import sys,json
import multiprocessing as mp
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tests'))
from test_revision_021 import slow_search_factory,slow_read_factory,slow_start_factory,PartialFrameStub,OversizeFrameStub,ExactStub,UncaughtBudgetStub,NoSubmissionStub,CaughtBudgetStub,QueryLimitStub
from evidence_platform.storage import ShardedMemoryStore
from evidence_platform.index import DiskRetrievalIndex
from evidence_platform.execution import execute_task
from evidence_platform.util import atomic_json

def main():
    root=Path('artifacts/revision-021-complete/datasets/1000');store=ShardedMemoryStore(root);index=DiskRetrievalIndex(root)
    task=next(store.tasks('heldout_test'));truth=store.truth(task.task_id);records=[]
    probes=[('slow_search',None,slow_search_factory,350),('slow_read',None,slow_read_factory,350),('slow_start',None,slow_start_factory,350),('partial_frame',PartialFrameStub,None,500),('oversize_frame',OversizeFrameStub,None,1000),('exact_budget',ExactStub,None,3000),('budget_after_submission',UncaughtBudgetStub,None,3000),('budget_no_submission',NoSubmissionStub,None,3000),('caught_budget_empty_final',CaughtBudgetStub,None,3000),('query_limit',QueryLimitStub,None,3000)]
    for name,method,backend,timeout in probes:
        log=execute_task(task,truth,store,index,1,1,timeout,lambda _:None,query_limit_count=1 if name=='query_limit' else 100,method_factory=method,backend_factory=backend)
        records.append({'probe':name,'status':log.status,'timeout_ms':log.timeout_ms,'actual_elapsed_ms':log.elapsed_ms,'phase_one_elapsed_ms':log.phase_one_elapsed_ms,'cleanup_elapsed_ms':log.cleanup_elapsed_ms,'opened_unique_count':log.ledger.opened_unique_count,'candidate_memory_count':len(log.candidate_memory_ids),'remaining_child_count':len(mp.active_children())})
    atomic_json('docs/revision-021/post-fix-probes.json',records);print(json.dumps(records));index.close();store.close()
if __name__=='__main__':main()
