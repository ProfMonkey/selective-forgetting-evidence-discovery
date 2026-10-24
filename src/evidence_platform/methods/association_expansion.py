"""Fixed body-cue association-expansion research baseline.

The method reserves ceil(K/2) opens for public-goal retrieval. From those
legally opened bodies it reads only the explicitly serialized triple after
" | " and uses non-endpoint entities as one-token expansion cues, in
first-observed order. It has no truth, verifier, or adaptive-feedback access.
"""
import json
import re
from .direct_retrieval import _ranked_ids
from .body_facts import triples
from ..contracts.schemas import MethodOutput


def _public_endpoints(query_text):
    return {entity for pair in re.findall(r"(\S+) reaches (\S+)", query_text) for entity in pair}


def _triple_entities(record_text):
    try:
        _, encoded = record_text.rsplit(" | ", 1)
        triple = json.loads(encoded)
    except (TypeError, ValueError, json.JSONDecodeError):
        return []
    if (type(triple) is not list or len(triple) != 3 or
            any(type(value) is not str for value in triple)):
        return []
    return [triple[0], triple[2]]


class AssociationExpansionBaseline:
    """One deterministic public-query pass followed by body-cue expansion."""

    def __init__(self, fact_decoder=None):
        self.fact_decoder=fact_decoder

    def run(self, task, access, seed, open_budget_count):
        del seed
        if open_budget_count == 0:
            access.submit([])
            return MethodOutput(task.task_id, [])
        seed_count = (open_budget_count + 1) // 2
        candidates = []
        cues = []
        seen_cues = set()
        public_endpoints = _public_endpoints(task.query_text)
        for memory_id in _ranked_ids(access, task.query_text, seed_count):
            record = access.open(memory_id)
            candidates.append(memory_id)
            entities=([e for triple in triples(record.text,self.fact_decoder) for e in (triple[0],triple[2])]
                      if self.fact_decoder else _triple_entities(record.text))
            for entity in entities:
                if entity not in public_endpoints and entity not in seen_cues:
                    seen_cues.add(entity)
                    cues.append(entity)
        seen_ids = set(candidates)
        for cue in cues:
            remaining = open_budget_count - len(candidates)
            if remaining == 0:
                break
            for memory_id in _ranked_ids(access, cue, remaining):
                if memory_id in seen_ids:
                    continue
                access.open(memory_id)
                candidates.append(memory_id)
                seen_ids.add(memory_id)
                # Expansion depth is exactly one: newly opened records create no cues.
                if len(candidates) == open_budget_count:
                    break
        access.submit(candidates)
        return MethodOutput(task.task_id, candidates)
