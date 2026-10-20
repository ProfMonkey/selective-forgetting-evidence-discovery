"""Split/type coverage and cross-split instance/entity/evidence/lineage checks."""
import json
import sqlite3
from .contracts.schemas import HiddenTaskTruth,MemoryRecord
from .contracts.constants import ProtocolError
from .generator import KINDS
from .util import read_json

def audit_splits(root):
    manifest=read_json(root/'dataset_manifest.json')
    split_by_id={tid:split for split,ids in manifest['task_splits'].items() for tid in ids}
    db=sqlite3.connect('')  # temporary on-disk database
    try:
        db.execute('CREATE TABLE items(kind TEXT,value TEXT,split TEXT)')
        db.execute('CREATE TABLE owners(memory_id TEXT PRIMARY KEY,task_id TEXT,split TEXT)')
        db.execute('CREATE TABLE observed(task_id TEXT,entity TEXT,split TEXT)')
        db.execute('CREATE TABLE declared(task_id TEXT,entity TEXT)')
        coverage={s:{k:0 for k in KINDS} for s in manifest['task_splits']}
        with (root/'truth.jsonl').open(encoding='utf-8') as f:
            for line in f:
                t=HiddenTaskTruth.from_dict(json.loads(line));split=split_by_id[t.task_id]
                coverage[split][t.tags['interference']]+=1
                db.executemany('INSERT INTO owners VALUES(?,?,?)',((mid,t.task_id,split) for mid in t.related_memory_ids))
                db.executemany('INSERT INTO declared VALUES(?,?)',((t.task_id,e) for e in t.entity_ids))
                items=[('task',t.task_id),('family',t.instance_family_id)]
                items += [('entity',e) for e in t.entity_ids]
                items += [('evidence',e) for e in t.related_memory_ids]
                db.executemany('INSERT INTO items VALUES(?,?,?)',((kind,value,split) for kind,value in items))
        # Observe actual structured record entities, not just generator metadata.
        from .verifier import parse_facts
        seen_core_count=0
        for shard in manifest['shards']:
            with (root/shard['filename']).open(encoding='utf-8') as f:
                for line in f:
                    row=MemoryRecord.from_dict(json.loads(line));facts=parse_facts([row])
                    if not facts:continue
                    owner=db.execute('SELECT task_id,split FROM owners WHERE memory_id=?',(row.memory_id,)).fetchone()
                    if owner is None:raise ProtocolError('UNOWNED_STRUCTURED_RECORD')
                    seen_core_count+=1
                    db.executemany('INSERT INTO observed VALUES(?,?,?)',((owner[0],e,owner[1]) for a,r,b in facts for e in (a,b)))
        if seen_core_count!=db.execute('SELECT COUNT(*) FROM owners').fetchone()[0]:raise ProtocolError('MISSING_CORE_RECORD')
        if db.execute('SELECT task_id,entity FROM declared EXCEPT SELECT task_id,entity FROM observed').fetchone() or db.execute('SELECT task_id,entity FROM observed EXCEPT SELECT task_id,entity FROM declared').fetchone():raise ProtocolError('ENTITY_METADATA_BINDING')
        db.execute("DELETE FROM items WHERE kind='entity'")
        db.execute("INSERT INTO items SELECT DISTINCT 'entity',entity,split FROM observed")
        overlap={kind:count for kind,count in db.execute('SELECT kind,COUNT(*) FROM (SELECT kind,value FROM items GROUP BY kind,value HAVING COUNT(DISTINCT split)>1) GROUP BY kind')}
        missing={s:[k for k,n in counts.items() if not n] for s,counts in coverage.items()}
        minimum=min(n for counts in coverage.values() for n in counts.values())
        return {'split_by_task_type':coverage,'cross_split_overlap_by_kind':overlap,'overlap_count':sum(overlap.values()),
            'missing_types':missing,'minimum_instances_per_type_per_split_count':minimum,
            'evaluation_eligible':not overlap and minimum>=3,
            'purpose':manifest['purpose'],'generation_mode':manifest['generation_mode'],
            'warnings':([] if minimum>=3 else ['Too few independent instances for method evaluation; interface acceptance only.']),
            'observed_structured_record_count':seen_core_count,'lineage_policy':'Disjoint instance-family IDs and all core entities/evidence. Abstract task templates intentionally shared across splits; split-specific noninferential hubs.'}
    finally:db.close()

def measure_competition(root):
    """Platform-only audit. Uses public endpoint tokens, not truth-based ranking."""
    import re
    from .index import DiskRetrievalIndex
    from .storage import ShardedMemoryStore
    index=DiskRetrievalIndex(root);store=ShardedMemoryStore(root);measurements={}
    try:
        for split in ('development','validation','heldout_test'):
            for task in store.tasks(split):
                tokens=sorted(set(re.findall(r'e_[a-f0-9]{24}',task.query_text)))
                match=' OR '.join('"'+t+'"' for t in tokens)
                measurements[task.task_id]=index.db.execute('SELECT COUNT(*) FROM docs WHERE docs MATCH ?',(match,)).fetchone()[0]
        return {'mode':store.manifest.generation_mode,'public_endpoint_matching_record_counts':measurements,
                'task_count':len(measurements),'minimum_matching_record_count':min(measurements.values()),
                'maximum_matching_record_count':max(measurements.values()),'exposed_to_method':False,
                'interpretation':'System throughput only; local difficulty approximately fixed.' if store.manifest.generation_mode=='throughput' else 'Fixed core tasks with growing endpoint-matching nonproof competition; not natural-language robustness.'}
    finally:index.close();store.close()

