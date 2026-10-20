"""Offline full-corpus diagnosis. Never imported by a search method.

Enumeration is exact only when the relevant component fits the explicit cap.
The corpus scan, component construction, positive supports and denial checks
are independent of generator gold lists; labels are compared afterwards.
"""
import itertools
import json
import time
from collections import defaultdict
from pathlib import Path
from .contracts.schemas import MemoryRecord
from .storage import ShardedMemoryStore
from .generator import validate
from .verifier import parse_facts,entails,StructuralVerifier
from .util import read_json,atomic_json,file_hash


def minimal_supports(records, goals, cap=18):
    if len(records)>cap:
        return {'status':'component_cap','minimal_supports':None,
                'component_record_count':len(records),'subset_check_count':0}
    supports=[];checks=0
    for size in range(1,len(records)+1):
        for subset in itertools.combinations(records,size):
            ids=frozenset(row.memory_id for row in subset)
            if any(s<=ids for s in supports):continue
            checks+=1
            if entails(subset,goals,ignore_contradiction=True):supports.append(ids)
    return {'status':'exact','minimal_supports':sorted(sorted(s) for s in supports),
            'component_record_count':len(records),'subset_check_count':checks}


def diagnose_dataset(folder, output, split='development', cap=18):
    folder=Path(folder);output=Path(output);output.mkdir(parents=True,exist_ok=False)
    validate(folder);start=time.perf_counter();store=ShardedMemoryStore(folder)
    graph=defaultdict(set);by_entity=defaultdict(set);positive={};all_facts=[];reads=0
    try:
        for shard in store.manifest.shards:
            with (folder/shard.filename).open(encoding='utf-8') as stream:
                for line in stream:
                    row=MemoryRecord.from_dict(json.loads(line));reads+=1
                    for a,relation,b in parse_facts([row]):
                        all_facts.append(row)
                        if relation not in ('link','inverse_link','alias'):continue
                        positive[row.memory_id]=row
                        graph[a].add(b);graph[b].add(a)
                        by_entity[a].add(row.memory_id);by_entity[b].add(row.memory_id)
        cases=[]
        for task in store.tasks(split):
            truth=store.truth(task.task_id)
            reached={e for goal in truth.goal_edges for e in (goal.subject,goal.object)}
            todo=list(reached)
            while todo:
                for neighbor in graph[todo.pop()]:
                    if neighbor not in reached:reached.add(neighbor);todo.append(neighbor)
            ids=set().union(*(by_entity[e] for e in reached))
            result=minimal_supports([positive[mid] for mid in sorted(ids)],truth.goal_edges,cap)
            expected=sorted(sorted(s) for s in truth.supports)
            result.update(task_id=task.task_id,kind=truth.tags['interference'],
                          label_supports=expected,
                          labels_match=(result['minimal_supports']==expected if result['status']=='exact' else None),
                          full_context_verification=StructuralVerifier().verify(all_facts,truth).to_dict())
            cases.append(result)
        value={'scope':'offline full corpus; positive inclusion-minimal support enumeration under structural rules',
               'split':split,'dataset_manifest_sha256':file_hash(folder/'dataset_manifest.json'),
               'corpus_body_read_count':reads,'elapsed_ms':(time.perf_counter()-start)*1000,
               'component_cap':cap,'task_count':len(cases),
               'all_exact':all(c['status']=='exact' for c in cases),
               'all_labels_match':all(c['labels_match'] is True for c in cases),'cases':cases}
        atomic_json(output/'reference.json',value)
        lines=['# 全量诊断参考','',
               f"正文扫描：{reads} 条；任务：{len(cases)}；耗时：{value['elapsed_ms']:.1f} ms。",
               '参考集表示正向最小支持集合；完整正文中的否定证据另行报告。',
               '超过分量上限会明确返回未完成；这不是自然语言证据完备性证明。','',
               '| 类型 | 分量大小 | 最小支持集数 | 标注一致 | 完整正文可恢复 |',
               '|---|---:|---:|---|---|']
        for c in cases:
            count=len(c['minimal_supports']) if c['minimal_supports'] is not None else '未完成'
            lines.append(f"| {c['kind']} | {c['component_record_count']} | {count} | {c['labels_match']} | {c['full_context_verification']['verification_success']} |")
        (output/'reference.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        return value
    finally:store.close()
