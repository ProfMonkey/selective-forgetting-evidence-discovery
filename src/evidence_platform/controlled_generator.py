"""Mechanism-controlled v1: fixed opaque core and fixed competitors, nested noise.

Separate mode; never silently substitutes the historical generator. Certificates
are constructed from declared chains. Independent subset enumeration checks them.
"""
import itertools
import json
import random
import time
from pathlib import Path
from .generator import task_block,memory_id,opaque,private_opaque,identifier_key_commitment
from .contracts.schemas import MemoryRecord,HiddenTaskTruth,DatasetManifest,Shard,Task,PublicTaskView
from .contracts.constants import VERSIONS,ProtocolError
from .util import canonical,atomic_json,file_hash,read_json,digest

MODE='mechanism_controlled_v1'
DEFAULT={'length':4,'paths':2,'branches':2,'competitors':16,'duplicate':0,'extra_cycle':0}

def settings(values=None):
    result={**DEFAULT,**(values or {})}
    if set(result)!=set(DEFAULT) or any(type(v) is not int or v<0 for v in result.values()):raise ProtocolError('CONTROL_SETTINGS')
    if not 2<=result['length']<=6 or not 1<=result['paths']<=3 or result['branches']>3 or result['competitors']>64 or result['duplicate']>1 or result['extra_cycle']>1:raise ProtocolError('CONTROL_RANGE')
    return result

def core(seed,key,control):
    control=settings(control);tasks=[];all_rows={};certificate=[]
    positions=list(range(2048));random.Random(seed).shuffle(positions)
    task_number=0
    # Three independent instances of each of the 12 kinds in each split.
    for replica in range(3):
        rows,base_tasks=task_block(0,seed+replica,key+str(replica))
        byid={r.memory_id:r for r in rows.values()}
        for old in base_tasks:
            number=task_number;task_number+=1;truth=old.hidden
            facts=[json.loads(byid[mid].text.rsplit(' | ',1)[1]) for mid in truth.related_memory_ids]
            support_indices=[[truth.related_memory_ids.index(mid) for mid in support] for support in truth.supports]
            kind=truth.tags['interference'];a=truth.goal_edges[0].subject;b=truth.goal_edges[0].object
            if kind in ('multi_hop','cycle','alternative','redundant'):
                paths=control['paths'] if kind in ('alternative','redundant') else 1
                length=control['length'] if kind in ('multi_hop','cycle') else 2
                facts=[];support_indices=[]
                for path in range(paths):
                    chain=[a]+['e_'+private_opaque(key,'bridge',number*100+path*10+j) for j in range(length-1)]+[b]
                    support=[]
                    for u,v in zip(chain,chain[1:]):support.append(len(facts));facts.append([u,'link',v])
                    support_indices.append(support)
                if kind=='cycle':facts.append([facts[0][2],'link',a])
                facts.extend([[a,'mentions',b],[a,'lives_in','hub_'+old.split],[b,'lives_in','hub_'+old.split]])
            if control['duplicate'] and support_indices:
                original=support_indices[0][0];duplicate=len(facts);facts.append(list(facts[original]))
                support_indices += [[duplicate if i==original else i for i in support] for support in list(support_indices) if original in support]
            if control['extra_cycle']:
                dead='e_'+private_opaque(key,'deadcycle',number)
                facts.extend([[a,'link',dead],[dead,'link',a]])
            for branch in range(control['branches']):
                facts.append([a,'link','e_'+private_opaque(key,'deadend',number*10+branch)])
            if len(facts)>18:raise ProtocolError('CORE_SLOT_CAP')
            ids=[]
            for j,fact in enumerate(facts):
                ix=positions[number*18+j];mid=memory_id(seed,ix);ids.append(mid)
                all_rows[ix]=MemoryRecord(mid,'record '+' '.join(fact)+' | '+json.dumps(fact,separators=(',',':')))
            supports=[[ids[j] for j in path] for path in support_indices]
            tid=truth.task_id
            hidden=HiddenTaskTruth(tid,supports,sorted({mid for s in supports for mid in s}),
                [ids[1]] if kind=='contradiction' else [],truth.goal_edges,bool(supports),
                {**truth.tags,**{k:str(v) for k,v in control.items()},'replica':str(replica),'controlled_version':'1'},
                ids,sorted({e for u,r,v in facts for e in (u,v)}),truth.instance_family_id,
                truth.related_facts_conflicted,truth.full_context_recoverable)
            tasks.append(Task(PublicTaskView(tid,old.public.query_text),hidden,old.split))
            certificate.append({'task_id':tid,'kind':kind,'supports':supports,'construction':'declared disjoint chains plus attached dead ends/cycles and noninferential distractors'})
    # Competitor placement and IDs do not shift any core record when count changes.
    for n,task in enumerate(tasks):
        for j in range(control['competitors']):
            ix=2048+n*64+j
            tokens=' '.join(e for g in task.hidden.goal_edges for e in (g.subject,g.object))
            all_rows[ix]=MemoryRecord(memory_id(seed,ix),'competition '+tokens+' nonproof_'+opaque(seed,'competitor',ix))
    return all_rows,tasks,certificate

def generate_controlled(root,size,seed,key,control=None,shard_size=10000):
    root=Path(root);root.mkdir(parents=True,exist_ok=False);start=time.perf_counter();control=settings(control)
    if size<10000 or size%1000:raise ProtocolError('CONTROL_SCALE')
    from .generator import config_for
    cfg={**config_for(size,seed,shard_size,MODE,'interface_acceptance'),'control':control}
    atomic_json(root/'control.json',control)
    atomic_json(root/'checkpoint.json',{'private_identifier_key':key,'config_sha256':digest(cfg),
                                        'resume_supported':False,'status':'building'})
    rows,tasks,certificate=core(seed,key,control);shards=[]
    for begin in range(0,size,shard_size):
        name=f'mem-{begin//shard_size:06d}.jsonl';end=min(size,begin+shard_size)
        with (root/name).open('xb') as stream:
            for ix in range(begin,end):
                row=rows.get(ix) or MemoryRecord(memory_id(seed,ix),'background longtail_'+opaque(seed,'background',ix)+' mentions background_hub')
                stream.write(canonical(row.to_dict()))
        shards.append(Shard(name,file_hash(root/name),end-begin,int(opaque(seed,'shard',begin//shard_size)[:12],16)))
    splits={s:[] for s in ('development','validation','heldout_test')}
    with (root/'tasks.jsonl').open('xb') as public,(root/'truth.jsonl').open('xb') as hidden:
        for task in tasks:
            splits[task.split].append(task.public.task_id)
            public.write(canonical({'schema_version':VERSIONS['schema'],'public':task.public.to_dict(),'split':task.split}))
            hidden.write(canonical(task.hidden.to_dict()))
    atomic_json(root/'support_certificate.json',certificate)
    manifest=DatasetManifest(dict(VERSIONS),size,len(tasks),seed,shard_size,shards,
        {n:file_hash(root/n) for n in ('tasks.jsonl','truth.jsonl','control.json','support_certificate.json')},splits,
        {'controlled_generator_version':'1','control_json':json.dumps(control,sort_keys=True),
         'private_identifier_key_commitment':identifier_key_commitment(key),
         'core_sha256':digest({str(i):r.to_dict() for i,r in sorted(rows.items())}),
         'nesting':'first 10000 records identical across scale at fixed seed,key,control; backgrounds grow only',
         'purpose_note':'mechanism study, 3 instances per type per split; not natural-language robustness'},
        'positive structural minimal supports; contradiction is separate',digest(cfg),MODE,'interface_acceptance')
    atomic_json(root/'dataset_manifest.json',manifest.to_dict())
    from .dataset_audit import audit_splits
    audit=audit_splits(root);atomic_json(root/'split_audit.json',audit)
    if audit['overlap_count'] or not audit['evaluation_eligible']:raise ProtocolError('CONTROL_SPLIT_GATE')
    manifest.split_audit_sha256=file_hash(root/'split_audit.json');atomic_json(root/'dataset_manifest.json',manifest.to_dict())
    atomic_json(root/'generation_cost.json',{'elapsed_ms':(time.perf_counter()-start)*1000,
        'memory_count':size,'task_count':len(tasks),'raw_disk_bytes':sum((root/s.filename).stat().st_size for s in shards)})
    atomic_json(root/'checkpoint.json',{'private_identifier_key':key,'config_sha256':digest(cfg),
                                      'resume_supported':False,'status':'completed'})
    return manifest.to_dict()
