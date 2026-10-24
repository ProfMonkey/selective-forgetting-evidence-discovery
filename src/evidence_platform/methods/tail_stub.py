"""Second deterministic interface stub. Not a research search algorithm."""
from ..contracts.schemas import MethodOutput
class TailAcceptanceStub:
    def __init__(self,offset_count=1):self.offset_count=offset_count
    def run(self,task,access,seed,open_budget_count):
        candidates=[]
        for hit in access.search(task.query_text,min(100,max(1,open_budget_count)),self.offset_count):
            access.open(hit['memory_id']);candidates.append(hit['memory_id'])
            access.submit(candidates)
        return MethodOutput(task.task_id,candidates)
