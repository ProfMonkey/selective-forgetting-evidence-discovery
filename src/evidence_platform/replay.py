"""Independent replay from the bound dataset/truth, opening exactly C and no other memory."""
import json
from pathlib import Path
from .contracts.constants import VERSIONS,ProtocolError
from .contracts.schemas import RunManifest,TaskRunLog
from .contracts.metric_definitions import (scored_verification, evidence_recall,
    submitted_candidate_recall, submitted_candidate_precision, complete_support_set_recall)
from .generator import validate
from .storage import ShardedMemoryStore
from .verifier import StructuralVerifier
from .util import read_json,file_hash,atomic_json

def replay_verification(folder,datasets_root):
    folder=Path(folder);datasets_root=Path(datasets_root)
    manifest=RunManifest.from_dict(read_json(folder/'run_manifest.json'))
    if manifest.versions!=VERSIONS:raise ProtocolError('REPLAY_VERSION')
    if manifest.status!='completed':raise ProtocolError('INCOMPLETE_RUN')
    if file_hash(folder/'tasks.jsonl')!=manifest.environment['tasks_sha256']:raise ProtocolError('LOG_HASH')
    stores={};count=0;opened_count=0
    try:
        for scale,h in manifest.dataset_sha256.items():
            root=datasets_root/scale
            if file_hash(root/'dataset_manifest.json')!=h:raise ProtocolError('REPLAY_DATASET_BINDING')
            validate(root)
            meta=read_json(root/'index_manifest.json')
            if file_hash(root/'lookup.sqlite')!=json.loads(manifest.index_costs[scale])['lookup_sha256']:raise ProtocolError('REPLAY_LOOKUP_HASH')
            stores[int(scale)]=ShardedMemoryStore(root)
        with (folder/'tasks.jsonl').open(encoding='utf-8') as f:
            for line in f:
                log=TaskRunLog.from_dict(json.loads(line));store=stores[log.dataset_scale_count]
                truth=store.truth(log.task_id)
                if truth!=log.hidden_truth:raise ProtocolError('REPLAY_TRUTH_BINDING')
                # This is the only body access in replay. Never supplement C with O or gold.
                candidates=store.bind_candidate_evidence(log.candidate_memory_ids);opened_count+=len(candidates)
                # C is a set by contract.  Bind evidence by memory_id rather
                # than by incidental list order, while requiring every source
                # text to match exactly.
                logged={record.memory_id:record.text for record in log.candidate_evidence}
                source={record.memory_id:record.text for record in candidates}
                expected=set(log.candidate_memory_ids)
                if (len(logged)!=len(log.candidate_evidence)
                        or len(source)!=len(candidates)
                        or set(logged)!=expected
                        or set(source)!=expected
                        or logged!=source):
                    raise ProtocolError('REPLAY_EVIDENCE_BINDING')
                actual=StructuralVerifier().verify(candidates,truth)
                if actual!=log.raw_verification or scored_verification(actual,log.status)!=log.verification:raise ProtocolError('REPLAY_VERIFICATION_MISMATCH')
                metrics = {
                    'evidence_recall_at_k': evidence_recall(log.opened_memory_ids,truth,log.status),
                    'submitted_candidate_recall': submitted_candidate_recall(log.candidate_memory_ids,truth,log.status),
                    'submitted_candidate_precision': submitted_candidate_precision(log.candidate_memory_ids,truth,log.status),
                    'complete_support_set_recall': complete_support_set_recall(log.candidate_memory_ids,truth,log.status),
                }
                for name,value in metrics.items():
                    if getattr(log,name)!=value:raise ProtocolError('REPLAY_METRIC_MISMATCH:'+name)
                count+=1
        if count!=manifest.expected_task_count:raise ProtocolError('REPLAY_TASK_COUNT')
        from .audit import audit_run
        if audit_run(folder)!=count:raise ProtocolError('REPLAY_EVENT_TASK_COUNT')
        result={'verification_replay':'original_bound_dataset_and_truth','task_count':count,'candidate_record_read_count':opened_count,
                'all_matched':True,'verifier_version':VERSIONS['verifier'],'supplemental_memory_read_count':0}
        atomic_json(folder/'verification_replay.json',result);return result
    finally:
        for store in stores.values():store.close()
