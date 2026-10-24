"""Candidate planning tools. Never generate formal records or authorize a run."""
from collections import defaultdict
import hashlib,json,math
from .core import digest

def split_families(rows,seed=20261023,ratios=(.25,.25,.5)):
    if len(ratios)!=3 or not math.isclose(sum(ratios),1) or min(ratios)<0:raise ValueError('SPLIT_RATIO')
    families={};strata=defaultdict(set);tasks=set()
    for row in rows:
        if row['task_id'] in tasks:raise ValueError('DUPLICATE_TASK')
        tasks.add(row['task_id']);f=row['family_id'];h=row['stratum']
        if f in families and families[f]!=h:raise ValueError('CROSS_STRATUM_FAMILY')
        families[f]=h;strata[h].add(f)
    assigned={}
    for h,fs in sorted(strata.items()):
        ordered=sorted(fs,key=lambda f:(digest([seed,h,f]),f))
        exact=[len(ordered)*r for r in ratios];counts=[int(x) for x in exact]
        for j in sorted(range(3),key=lambda i:(-(exact[i]-counts[i]),i))[:len(ordered)-sum(counts)]:counts[j]+=1
        if len(ordered)<3:raise ValueError('TOO_FEW_FAMILIES_FOR_THREE_SPLITS')
        offset=0
        for name,n in zip(('development','validation','heldout'),counts):
            for f in ordered[offset:offset+n]:assigned[f]=name
            offset+=n
    return [{**row,'split':assigned[row['family_id']]} for row in rows]

def validate_no_leak(rows):
    assignments={};corpora={}
    for r in rows:
        for field,table in [('family_id',assignments),('corpus_id',corpora)]:
            if field not in r:continue
            key=r[field]
            if key in table and table[key]!=r['split']:raise ValueError('CROSS_SPLIT_'+field.upper())
            table[key]=r['split']
    return True

def split_exact_task_quotas(rows,quotas,seed=20261023,max_states=100000):
    """Metadata-only whole-family allocation. Never split a family to meet quotas.

    Call independently for each predeclared allocation stratum; family/stratum
    identity and corpus separation must still be validated globally afterwards.
    """
    if len(quotas)!=3 or any(type(n) is not int or n<0 for n in quotas) or sum(quotas)!=len(rows):raise ValueError('TASK_QUOTAS')
    groups=defaultdict(list)
    for row in rows:groups[row['family_id']].append(row)
    if len({r['task_id'] for r in rows})!=len(rows):raise ValueError('DUPLICATE_TASK')
    ordered=sorted(groups,key=lambda f:(digest([seed,f]),f));states={(0,0):()};processed=0
    for f in ordered:
        n=len(groups[f]);new={}
        for (a,b),choices in states.items():
            for split in range(3):
                x=a+(n if split==0 else 0);y=b+(n if split==1 else 0);z=processed+n-x-y
                if x<=quotas[0] and y<=quotas[1] and z<=quotas[2]:new.setdefault((x,y),choices+(split,))
        states=new;processed+=n
        if len(states)>max_states:raise ValueError('ALLOCATION_COMPUTE_LIMIT_NOT_INFEASIBILITY_PROOF')
        if not states:raise ValueError('WHOLE_FAMILY_QUOTA_INFEASIBLE')
    choices=states.get(tuple(quotas[:2]))
    if choices is None:raise ValueError('WHOLE_FAMILY_QUOTA_INFEASIBLE')
    assign=dict(zip(ordered,choices));names=('development','validation','heldout')
    return [{**r,'split':names[assign[r['family_id']]]} for r in rows]

def paired_differences(rows,left,right,K,seeds,metric='SR_route_proof_adjusted',planned_tasks=None):
    cells={};metadata={}
    for r in rows:
        if r['K']!=K or r['method'] not in (left,right):continue
        wanted=seeds[r['method']] if isinstance(seeds,dict) else seeds
        if not wanted or r['algorithm_seed'] not in wanted:raise ValueError('UNPLANNED_SEED')
        key=(r['task_id'],r['method'],r['algorithm_seed'])
        if key in cells:raise ValueError('DUPLICATE_PLANNED_CELL')
        cells[key]=r
        meta=(r['family_id'],r['stratum'],r.get('truth_complete',False))
        if r['task_id'] in metadata and metadata[r['task_id']]!=meta:raise ValueError('TASK_METADATA_MISMATCH')
        metadata[r['task_id']]=meta
    if planned_tasks is not None:
        expected={r['task_id']:(r['family_id'],r['stratum'],r['truth_complete']) for r in planned_tasks}
        if set(metadata)!=set(expected) or any(metadata[t]!=expected[t] for t in expected):raise ValueError('PLANNED_TASK_SET_MISMATCH')
    result=[]
    for task,(family,stratum,complete) in sorted(metadata.items()):
        if not complete:raise ValueError('INCOMPLETE_REFERENCE_NOT_CONFIRMATORY')
        means={}
        for m in (left,right):
            values=[]
            planned_seeds=seeds[m] if isinstance(seeds,dict) else seeds
            if len(set(planned_seeds))!=len(planned_seeds):raise ValueError('DUPLICATE_SEED_PLAN')
            for s in planned_seeds:
                row=cells.get((task,m,s))
                if row is None or row.get(metric) is None:raise ValueError('UNRESOLVED_MISSING_CELL')
                # Confirmed method failures must already carry adjusted=0, not disappear.
                values.append(row[metric])
            means[m]=sum(values)/len(values)
        result.append({'task':task,'family':family,'stratum':stratum,'difference':means[left]-means[right]})
    if not result:raise ValueError('EMPTY_PAIRED_SET')
    return result

def require_formal_ready(status):
    required=('rules_accepted','parameters_approved','data_authorized','methods_admitted','protocol_frozen','experiment_authorized')
    missing=[k for k in required if status.get(k) is not True]
    if missing:raise PermissionError('FORMAL_RUN_BLOCKED:'+','.join(missing))

def make_run(task,method_config,K,seed):
    body={'task_id':task['task_id'],'family_id':task['family_id'],'split':task['split'],
          'K':K,'algorithm_seed':seed,'method':method_config['method_id'],
          'config_hash':digest(method_config),'data_hash':task.get('data_hash','PENDING_FORMAL_GENERATION')}
    rid=digest(body);return {**body,'experiment_id':'candidate-'+rid[:20],
       'status':'BLOCKED_PENDING_ADMISSION','events_path':f'runs/{rid}/events.jsonl',
       'proof_path':f'runs/{rid}/proofs.json','raw_path':f'runs/{rid}/raw.json',
       'verified_path':f'runs/{rid}/verified.json','first_attempt_immutable':True}


def dependency_components(catalog):
    """Design-metadata-only family closure; never scores or test outcomes.
    Existing family IDs, shared core/source events, and explicit dependencies
    must remain together. Unknown dependencies fail closed.
    """
    ids=[r['task_id'] for r in catalog]
    if len(ids)!=len(set(ids)):raise ValueError('DUPLICATE_TASK')
    parent={i:i for i in ids}
    def root(x):
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    def join(a,b):parent[root(a)]=root(b)
    shared={}
    for row in catalog:
        tid=row['task_id']
        for other in row.get('depends_on',[]):
            if other not in parent:raise ValueError('UNKNOWN_DEPENDENCY')
            join(tid,other)
        tags=[('family',row['family_id'])]
        if row.get('core_id'):tags.append(('core',row['core_id']))
        tags.extend(('source_event',x) for x in row.get('source_event_ids',[]))
        for tag in tags:
            if tag in shared:join(tid,shared[tag])
            else:shared[tag]=tid
    groups={}
    for tid in ids:groups.setdefault(root(tid),[]).append(tid)
    row_by_id={r['task_id']:r for r in catalog}
    for members in groups.values():
        for field in ('stratum','corpus_block_id'):
            labels={row_by_id[t][field] for t in members if field in row_by_id[t]}
            if len(labels)>1:raise ValueError('CROSS_'+field.upper()+'_DEPENDENCY_REQUIRES_REVIEW')
    mapped={tid:'component-'+digest(sorted(members)) for members in groups.values() for tid in members}
    return [{**row,'original_family_id':row['family_id'],'family_id':mapped[row['task_id']]} for row in catalog]


def audit_formal_catalog(catalog,*,expected_tasks=None):
    """Read design metadata only. No generation, score reading, or split approval.
    Absent metadata is BLOCKED, never inferred from empty dependency lists.
    """
    required={'task_id','family_id','core_id','source_event_ids','depends_on','stratum','layer','corpus_id','truth_complete','truth_version','data_hash','generator_version'}
    missing={r.get('task_id','<missing>'):sorted(required-set(r)) for r in catalog if required-set(r)}
    if not catalog:return {'status':'BLOCKED_EMPTY_FORMAL_CATALOG','actual_tasks':0,'expected_candidate_tasks':expected_tasks,'missing':{}}
    if missing:return {'status':'BLOCKED_MISSING_METADATA','actual_tasks':len(catalog),'missing':missing}
    for r in catalog:
        if not isinstance(r['source_event_ids'],list) or not isinstance(r['depends_on'],list):raise ValueError('DEPENDENCY_SCHEMA')
        if type(r['truth_complete']) is not bool:raise ValueError('TRUTH_FLAG')
        if not all(r[k] for k in ('task_id','family_id','core_id','stratum','layer','corpus_id','truth_version','data_hash','generator_version')):raise ValueError('EMPTY_CATALOG_IDENTITY')
    normalized=dependency_components(catalog)
    if any('split' in r for r in normalized):
        if not all('split' in r for r in normalized):raise ValueError('PARTIAL_SPLIT_ASSIGNMENT')
        validate_no_leak(normalized)
    return {'status':'METADATA_VALID_NOT_TRUTH_CERTIFICATION' if expected_tasks is None or len(catalog)==expected_tasks else 'BLOCKED_TASK_COUNT_MISMATCH',
            'actual_tasks':len(catalog),'families':len({r['family_id'] for r in normalized}),'multiple_layer_families':{f:sorted({r['layer'] for r in normalized if r['family_id']==f}) for f in {r['family_id'] for r in normalized} if len({r['layer'] for r in normalized if r['family_id']==f})>1},'complete_truth_claims':sum(r['truth_complete'] for r in catalog),'formal_authorized':False}
