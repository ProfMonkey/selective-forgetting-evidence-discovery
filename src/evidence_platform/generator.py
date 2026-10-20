"""Deterministic JSONL shards; bounded block memory, atomic checkpoint commit."""
import hashlib
import math
import random
import json
import secrets
from pathlib import Path
from .contracts.constants import VERSIONS, ProtocolError
from .contracts.schemas import MemoryRecord, EvidenceEdge, PublicTaskView, HiddenTaskTruth, Task, Shard, DatasetManifest
from .util import canonical,digest,file_hash,atomic_json,read_json,safe_file

KINDS=('direct','multi_hop','multi_end','alternative','redundant','false_meeting','same_name','alias','reverse','cycle','contradiction','missing')
BLOCK=1000

def opaque(seed,kind,index): return hashlib.sha256(f"{VERSIONS['generator']}:{seed}:{kind}:{index}".encode()).hexdigest()[:24]
def memory_id(seed,index): return 'm_'+opaque(seed,'memory',index)
def private_opaque(identifier_key,kind,index): return hashlib.sha256(f"{identifier_key}:{VERSIONS['generator']}:{kind}:{index}".encode()).hexdigest()[:24]
def entity_id(identifier_key,task_index,role_index): return 'e_'+private_opaque(identifier_key,'entity',task_index*5+role_index)
def identifier_key_commitment(identifier_key): return hashlib.sha256(identifier_key.encode()).hexdigest()
def checked_identifier_key(identifier_key):
    if type(identifier_key) is not str or len(identifier_key)<32: raise ProtocolError('IDENTIFIER_KEY')
    return identifier_key
def config_for(size,seed,shard_size,generation_mode="throughput",purpose="interface_acceptance"):
    if type(size) is not int or size<1000 or size%1000 or type(seed) is not int or type(shard_size) is not int or shard_size<1: raise ProtocolError('GENERATOR_CONFIG')
    if generation_mode not in ('throughput','controlled_noise','mechanism_controlled_v1') or purpose not in ('interface_acceptance','method_evaluation'):raise ProtocolError('GENERATION_MODE_PURPOSE')
    if purpose=='method_evaluation' and (size<10000 or generation_mode!='throughput'):raise ProtocolError('EVALUATION_COVERAGE_LIMIT')
    return dict(memory_count=size,seed=seed,shard_size_count=shard_size,versions=VERSIONS,generation_mode=generation_mode,purpose=purpose)
def plan(size,seed=20261020,shard_size=257,generation_mode="throughput",purpose="interface_acceptance"):
    return {**config_for(size,seed,shard_size,generation_mode,purpose),'shard_count':math.ceil(size/shard_size),'task_count':len(KINDS)*(size//BLOCK+2) if generation_mode=='throughput' else 36,'format':'canonical_jsonl','full_generation_required':size<=100000}

def task_block(block,seed,identifier_key):
    rows={}; tasks=[]
    replicas=3 if block==0 else 1
    rng=random.Random(opaque(seed,'placement',block)); slots=rng.sample(range(BLOCK),len(KINDS)*12*replicas)
    for ordinal,(k,variant) in enumerate((k,v) for v in range(replicas) for k in range(len(KINDS))):
        kind=KINDS[k]
        split=('development','validation','heldout_test')[variant if block==0 else (k+block+seed)%3]
        task_index=block*36+ordinal
        # Each public/hidden entity is independently opaque.  In particular there
        # is no shared task-family stem or role suffix that can be stripped from a
        # public endpoint to retrieve hidden bridge entities.
        a,b,x,y,z=[entity_id(identifier_key,task_index,role) for role in range(5)]
        facts=[(a,'link',b)]
        supports=[[0]]; goals=[(a,b)]
        if kind in ('multi_hop','cycle'): facts=[(a,'link',x),(x,'link',b)]; supports=[[0,1]]
        if kind=='multi_end': facts=[(a,'link',x),(x,'link',b),(z,'link',b)]; supports=[[0,1,2]]; goals=[(a,b),(z,b)]
        if kind in ('alternative','redundant'): facts=[(a,'link',x),(x,'link',b),(a,'link',y),(y,'link',b)]; supports=[[0,1],[2,3]]
        if kind=='false_meeting': facts=[(a,'link',x),(b,'link',x)]; supports=[]
        if kind=='same_name': facts=[(a,'link',x),(y,'link',b),(x,'label',z),(y,'label',z)]; supports=[]
        if kind=='alias': facts=[(a,'link',x),(y,'link',b),(x,'alias',y)]; supports=[[0,1,2]]
        if kind=='reverse': facts=[(x,'inverse_link',a),(x,'link',b)]; supports=[[0,1]]
        if kind=='cycle': facts += [(x,'link',a)]
        if kind=='contradiction': facts=[(a,'link',b),(a,'not_link',b)]; supports=[[0]]
        if kind=='missing': facts=[(a,'link',x)]; supports=[]
        # Every task gets semantic look-alikes, a common hub and lexical variation.
        facts += [(a,'mentions',b),(a,'lives_in','hub_'+split),(b,'lives_in','hub_'+split),(x,'link',x)]
        ids=[]
        for j,fact in enumerate(facts):
            ix=block*BLOCK+slots[ordinal*12+j]; mid=memory_id(seed,ix); ids.append(mid)
            prose=('record' if j%2 else '关联记录')+' '+' '.join(fact)
            rows[ix]=MemoryRecord(mid,prose+' | '+json.dumps(fact,separators=(',',':')))
        support_ids=[[ids[j] for j in s] for s in supports]
        gold=sorted(set(v for s in support_ids for v in s))
        tid='t_'+opaque(seed,'task',task_index)
        truth=HiddenTaskTruth(tid,support_ids,gold,[ids[1]] if kind=='contradiction' else [],
            [EvidenceEdge('',u,'link',v) for u,v in goals],bool(supports),
            {'difficulty':str(max(map(len,supports),default=0)),'interference':kind,
             'endpoint_mode':'multi' if len(goals)>1 else ('single' if kind=='direct' else 'dual'),
             'target_component_count':str(len(set(v for g in goals for v in g))),'shortest_hop_count':str(2 if kind in ('alias','multi_end') else min(map(len,supports))) if supports else 'N/A',
             'alias_evidence_count':str(1 if kind=='alias' else 0),
             'minimal_support_count':str(min(map(len,supports),default=0)),
             'alternative_support_count':str(len(supports)),'cross_shard':'computed_on_write',
             'public_hub_density':'2 per task','has_semantic_lookalike':'true'})
        public=PublicTaskView(tid,'Check directed recovery: '+' AND '.join(u+' reaches '+v for u,v in goals))
        truth.related_memory_ids=ids
        truth.entity_ids=sorted({e for a,r,b in facts for e in (a,b)})
        truth.instance_family_id=private_opaque(identifier_key,'instance_family',task_index)
        truth.related_facts_conflicted=kind=='contradiction'
        truth.full_context_recoverable=bool(supports) and kind!='contradiction'
        tasks.append(Task(public,truth,split))
    return rows,tasks

def generate(root,size,seed=20261020,shard_size=257,stop_after_shards=None,generation_mode="throughput",purpose="interface_acceptance",identifier_key=None):
    if generation_mode=='mechanism_controlled_v1':raise ProtocolError('USE_CONTROLLED_GENERATOR')
    root=Path(root); root.mkdir(parents=True,exist_ok=True)
    config=config_for(size,seed,shard_size,generation_mode,purpose); cfg=digest(config); checkpoint=root/'checkpoint.json'
    if checkpoint.exists():
        state=read_json(checkpoint)
        if state.get('config_sha256')!=cfg or state.get('versions')!=VERSIONS: raise ProtocolError('CHECKPOINT_CONFIG')
        stored_key=checked_identifier_key(state.get('private_identifier_key'))
        if identifier_key is not None and identifier_key!=stored_key: raise ProtocolError('IDENTIFIER_KEY_MISMATCH')
        identifier_key=stored_key
        for s in state['shards']:
            if file_hash(safe_file(root,s['filename']))!=s['sha256']: raise ProtocolError('CHECKPOINT_SHARD_HASH')
        expected=[]
        for i,s in enumerate(state['shards']):
            if s['filename']!=f'mem-{i:06d}.jsonl' or s['memory_count']!=min(shard_size,size-i*shard_size): raise ProtocolError('CHECKPOINT_SEQUENCE')
            expected.append(s)
        if sum(s['memory_count'] for s in expected)>size: raise ProtocolError('CHECKPOINT_COUNT')
    else:
        if any(root.iterdir()): raise ProtocolError('NONEMPTY_DATASET')
        identifier_key=checked_identifier_key(identifier_key) if identifier_key is not None else secrets.token_hex(32)
        state={'config_sha256':cfg,'versions':VERSIONS,'private_identifier_key':identifier_key,'private_identifier_key_commitment':identifier_key_commitment(identifier_key),'shards':[]}
        atomic_json(checkpoint,state)
    _,fixed_tasks=task_block(0,seed,identifier_key) if generation_mode=='controlled_noise' else ({},[])
    start=len(state['shards']); total=math.ceil(size/shard_size); cached_block=-1; cached_rows={}
    for shard_ix in range(start,total):
        begin=shard_ix*shard_size; end=min(size,begin+shard_size); name=f'mem-{shard_ix:06d}.jsonl'
        temp=root/(name+'.tmp')
        # If a crash occurred after shard replacement but before the checkpoint,
        # preserving that uncommitted shard is safer than silently rewriting it.
        if (root/name).exists():raise ProtocolError('UNCOMMITTED_SHARD_EXISTS')
        try:
            out=temp.open('xb')
        except FileExistsError as exc:
            raise ProtocolError('PARTIAL_SHARD_EXISTS') from exc
        with out:
            for index in range(begin,end):
                b=index//BLOCK
                if b!=cached_block:
                    cached_rows,_=task_block(b,seed,identifier_key) if generation_mode=='throughput' or b==0 else ({},[])
                    cached_block=b
                row=cached_rows.get(index)
                if row is None:
                    token=opaque(seed,'noise',index)
                    row=MemoryRecord(memory_id(seed,index),f'background longtail_{token} mentions background_hub')
                    if generation_mode=='controlled_noise':
                        target=fixed_tasks[index%len(fixed_tasks)]
                        goals=target.hidden.goal_edges
                        row=MemoryRecord(memory_id(seed,index),'competition '+' '.join(e for g in goals for e in (g.subject,g.object))+' nonproof_'+token)
                out.write(canonical(row.to_dict()))
        temp.replace(root/name)
        state['shards'].append(Shard(name,file_hash(root/name),end-begin,int(opaque(seed,'shard',shard_ix)[:12],16)).to_dict())
        atomic_json(checkpoint,state)
        if stop_after_shards is not None and shard_ix-start+1>=stop_after_shards: return {'partial':True,'completed_shard_count':len(state['shards'])}
    splits={s:[] for s in ('development','validation','heldout_test')}
    with (root/'tasks.jsonl.tmp').open('wb') as public, (root/'truth.jsonl.tmp').open('wb') as hidden:
        for b in range(size//BLOCK if generation_mode=='throughput' else 1):
            _,tasks=task_block(b,seed,identifier_key)
            for t in tasks:
                splits[t.split].append(t.public.task_id)
                # Explicit hidden-only cross-shard tag.
                id_shards={memory_id(seed,i):i//shard_size for i in range(b*BLOCK,(b+1)*BLOCK)}
                gold=t.hidden.gold_memory_ids
                t.hidden.tags['cross_shard']=str(len({id_shards[m] for m in gold})>1).lower()
                public.write(canonical({'schema_version':VERSIONS['schema'],'public':t.public.to_dict(),'split':t.split}))
                hidden.write(canonical(t.hidden.to_dict()))
    for name in ('tasks.jsonl','truth.jsonl'): (root/(name+'.tmp')).replace(root/name)
    task_count=sum(len(v) for v in splits.values())
    manifest=DatasetManifest(dict(VERSIONS),size,task_count,seed,shard_size,
        [Shard.from_dict(s) for s in state['shards']],{n:file_hash(root/n) for n in ('tasks.jsonl','truth.jsonl')},splits,
        {'noise_policy':'fixed local blocks; throughput only' if generation_mode=='throughput' else 'fixed 36 core tasks; growing endpoint-matching nonproof competitors','public_hub_density':'2 noninferential per task, split-specific','nesting':'record prefix with identical seed, mode and private identifier key; task set grows only in throughput','entity_identifier_scheme':'private_keyed_sha256','private_identifier_key_commitment':identifier_key_commitment(identifier_key)},
        'recoverable=exists positive support subset; related_facts_conflicted and full_context_recoverable separate; candidate verification remains nonmonotonic.',cfg,generation_mode,purpose)
    atomic_json(root/'dataset_manifest.json',manifest.to_dict())
    from .dataset_audit import audit_splits
    audit=audit_splits(root)
    atomic_json(root/'split_audit.json',audit)
    manifest.split_audit_sha256=file_hash(root/'split_audit.json')
    atomic_json(root/'dataset_manifest.json',manifest.to_dict())
    return manifest.to_dict()

def validate(root):
    root=Path(root); m=DatasetManifest.from_dict(read_json(root/'dataset_manifest.json'))
    expected_config=config_for(m.memory_count,m.seed,m.shard_size_count,m.generation_mode,m.purpose)
    if m.generation_mode=='mechanism_controlled_v1':
        from .controlled_generator import settings
        expected_config['control']=settings(read_json(root/'control.json'))
    if m.versions!=VERSIONS or m.config_sha256!=digest(expected_config): raise ProtocolError('MANIFEST_CONFIG')
    if len(m.shards)!=math.ceil(m.memory_count/m.shard_size_count): raise ProtocolError('MANIFEST_SHARD_COUNT')
    count=0
    for ix,s in enumerate(m.shards):
        if s.filename!=f'mem-{ix:06d}.jsonl' or file_hash(safe_file(root,s.filename))!=s.sha256: raise ProtocolError('SHARD_HASH')
        n=0
        with (root/s.filename).open(encoding='utf-8') as f:
            for line in f:
                row=MemoryRecord.from_dict(json.loads(line))
                if row.memory_id!=memory_id(m.seed,count): raise ProtocolError('MEMORY_SEQUENCE')
                count+=1; n+=1
        if n!=s.memory_count: raise ProtocolError('SHARD_COUNT')
    if count!=m.memory_count: raise ProtocolError('MEMORY_COUNT')
    for name,h in m.task_files.items():
        if file_hash(safe_file(root,name))!=h: raise ProtocolError('TASK_FILE_HASH')
    tids=[]
    with (root/'tasks.jsonl').open(encoding='utf-8') as p,(root/'truth.jsonl').open(encoding='utf-8') as h:
        from itertools import zip_longest
        for pub,hid in zip_longest(p,h):
            if pub is None or hid is None: raise ProtocolError('TASK_ALIGNMENT')
            public=json.loads(pub); truth=HiddenTaskTruth.from_dict(json.loads(hid)); view=PublicTaskView.from_dict(public['public'])
            if truth.task_id!=view.task_id or view.task_id not in m.task_splits[public['split']]: raise ProtocolError('TASK_SPLIT')
            if set(truth.gold_memory_ids)!=set(x for s in truth.supports for x in s): raise ProtocolError('GOLD_DEFINITION')
            tids.append(view.task_id)
    if len(tids)!=m.task_count or len(set(tids))!=len(tids) or sorted(tids)!=sorted(x for v in m.task_splits.values() for x in v): raise ProtocolError('TASK_COUNT')
    from .dataset_audit import audit_splits
    audit=audit_splits(root)
    if file_hash(root/'split_audit.json')!=m.split_audit_sha256 or audit!=read_json(root/'split_audit.json'):raise ProtocolError('SPLIT_AUDIT')
    if audit['overlap_count']:raise ProtocolError('SPLIT_LEAKAGE')
    if m.purpose=='method_evaluation' and not audit['evaluation_eligible']:raise ProtocolError('EVALUATION_COVERAGE')
    return {'memory_count':count,'task_count':len(tids),'validation':'full_streaming_hash_schema_sequence'}

