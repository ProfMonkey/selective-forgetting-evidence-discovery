"""Run against reference v0.2.0 before revision; records observations, not hypotheses."""
import json,time
from pathlib import Path
from evidence_platform.storage import ShardedMemoryStore
from evidence_platform.index import DiskRetrievalIndex
from evidence_platform.execution import execute_task
class SlowSearch:
    def __init__(self,index):self.index=index;self.protocol=index.protocol
    def search(self,*a,**kw):time.sleep(.8);return self.index.search(*a,**kw)
class SlowRead:
    def __init__(self,store):self.store=store;self.manifest=store.manifest
    def get(self,*a,**kw):time.sleep(.8);return self.store.get(*a,**kw)
def main():
    root=Path('artifacts/acceptance/datasets/1000');store=ShardedMemoryStore(root);index=DiskRetrievalIndex(root)
    task=next(store.tasks('heldout_test'));truth=store.truth(task.task_id);records=[]
    for label,s,i in [('slow_search',store,SlowSearch(index)),('slow_read',SlowRead(store),index)]:
        log=execute_task(task,truth,s,i,2,1,250,lambda _:None)
        records.append({'probe':label,'timeout_ms':250,'elapsed_ms':log.elapsed_ms,'status':log.status})
    Path('docs/revision-021/blocking-reproduction.json').write_text(json.dumps(records,indent=2)+'\n')
    print(json.dumps(records));index.close();store.close()
if __name__=='__main__':main()
