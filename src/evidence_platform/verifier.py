"""Synthetic directed-reachability protocol, not natural-language reasoning."""
import json
from .contracts.schemas import EvidenceEdge, HiddenTaskTruth, VerificationResult
from .contracts.constants import ProtocolError

def parse_facts(records):
    facts=[]
    for record in records:
        try:
            value=json.loads(record.text.split(' | ',1)[1])
            if type(value) is list and len(value)==3 and all(type(x) is str for x in value): facts.append(tuple(value))
        except (ValueError,IndexError): pass
    return facts

def entails(records, goals, *, ignore_contradiction=False):
    facts=parse_facts(records)
    # Explicit identity evidence only; equal display labels do not imply identity.
    parent={}
    def find(x):
        parent.setdefault(x,x)
        while parent[x]!=x: x=parent[x]
        return x
    for a,r,b in facts:
        if r=='alias': parent[find(a)]=find(b)
    edges=set()
    for a,r,b in facts:
        if r=='link': edges.add((find(a),find(b)))
        if r=='inverse_link': edges.add((find(b),find(a)))
    def reachable(a,b):
        # A zero-edge self match is not evidence.
        a,b=find(a),find(b); seen=set(); stack=[y for x,y in edges if x==a]
        while stack:
            x=stack.pop()
            if x==b: return True
            if x not in seen:
                seen.add(x); stack.extend(y for z,y in edges if z==x and y not in seen)
        return False
    contradiction=any(r=='not_link' and any(find(a)==find(g.subject) and find(b)==find(g.object) for g in goals) for a,r,b in facts)
    return all(reachable(g.subject,g.object) for g in goals) and (ignore_contradiction or not contradiction)

class StructuralVerifier:
    def verify(self,candidates,truth:HiddenTaskTruth):
        if not truth.goal_edges:
            raise ProtocolError('EMPTY_GOALS')
        ids={x.memory_id for x in candidates}
        covered=any(set(s)<=ids for s in truth.supports)
        success=entails(candidates,truth.goal_edges)
        positive=entails(candidates,truth.goal_edges,ignore_contradiction=True)
        # Probe goal links only to isolate explicit denials, including alias equivalence.
        # Probe records are internal logic inputs, never external evidence or additional reads.
        probe=list(candidates)
        import json
        from .contracts.schemas import MemoryRecord
        probe += [MemoryRecord('__probe_'+str(i),'probe | '+json.dumps([g.subject,'link',g.object])) for i,g in enumerate(truth.goal_edges)]
        conflicted=not entails(probe,truth.goal_edges)
        return VerificationResult(success,covered,'directed_conjunction_satisfied' if success else 'missing_or_contradictory_evidence',positive,positive and conflicted,conflicted)

