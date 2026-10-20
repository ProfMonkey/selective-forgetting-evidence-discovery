from evidence_platform.contracts.schemas import MemoryRecord, PublicTaskView
from evidence_platform.methods.association_expansion import AssociationExpansionBaseline
from evidence_platform.methods.direct_retrieval import DirectRetrievalBaseline
from evidence_platform.methods.registry import resolve


class FakeAccess:
    def __init__(self):
        self.calls = []
        self.opened = []
        self.submissions = []
        self.pages = {
            "Check directed recovery: endpoint reaches target": ["m_seed", "m_direct", "m_other"],
            "bridge": ["m_hop", "m_seed"],
        }
        self.records = {
            "m_seed": MemoryRecord("m_seed", 'record endpoint bridge | ["endpoint","link","bridge"]'),
            "m_direct": MemoryRecord("m_direct", 'record endpoint target | ["endpoint","link","target"]'),
            "m_other": MemoryRecord("m_other", 'record other target | ["other","link","target"]'),
            "m_hop": MemoryRecord("m_hop", 'record bridge target | ["bridge","link","target"]'),
        }

    def search(self, query, limit, offset=0):
        self.calls.append((query, limit, offset))
        return [{"memory_id": memory_id} for memory_id in self.pages.get(query, [])[offset:offset + limit]]

    def open(self, memory_id):
        self.opened.append(memory_id)
        return self.records[memory_id]

    def submit(self, ids):
        self.submissions.append(list(ids))


def task():
    return PublicTaskView("t_baseline", "Check directed recovery: endpoint reaches target")


def test_direct_baseline_uses_only_public_query_and_submits_opened_top_k():
    access = FakeAccess()
    output = DirectRetrievalBaseline().run(task(), access, seed=7, open_budget_count=2)
    assert access.calls == [("Check directed recovery: endpoint reaches target", 100, 0)]
    assert output.candidate_memory_ids == ["m_seed", "m_direct"]
    assert access.opened == output.candidate_memory_ids
    assert access.submissions == [output.candidate_memory_ids]


def test_association_baseline_has_one_body_cue_expansion_layer():
    access = FakeAccess()
    output = AssociationExpansionBaseline().run(task(), access, seed=999, open_budget_count=2)
    assert access.calls == [("Check directed recovery: endpoint reaches target", 100, 0), ("bridge", 100, 0)]
    assert output.candidate_memory_ids == ["m_seed", "m_hop"]
    assert access.opened == output.candidate_memory_ids
    assert access.submissions == [output.candidate_memory_ids]


def test_baselines_are_registered_with_no_tunable_parameters():
    for name in ("DirectRetrievalBaseline", "AssociationExpansionBaseline"):
        identity, _ = resolve(name, "1.0.0", {})
        assert identity.parameters == {}
