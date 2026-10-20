"""Interface acceptance stub. Never interpret its metrics as a baseline."""
from ..contracts.schemas import MethodOutput
class DummySearchMethod:
    def run(self,task,access,seed,open_budget_count):
        candidates=[]
        for hit in access.search(task.query_text,min(100,max(1,open_budget_count))):
            access.open(hit['memory_id']);candidates.append(hit['memory_id'])
            access.submit(candidates)
        return MethodOutput(task.task_id,candidates)
