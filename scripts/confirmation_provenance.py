"""Byte-checked recovery and ID-independent conservative graph exclusion."""
from pathlib import Path
import hashlib, itertools, json, zipfile, shutil
import networkx as nx

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def bind_generator_root(source, root):
    token='R=Path(__file__).resolve().parents[1]'
    if source.count(token)!=1:raise ValueError('GENERATOR_ROOT_BINDING_AMBIGUOUS')
    return source.replace(token,'R=Path('+repr(str(Path(root).resolve()))+')',1)

def install_git_blob(destination, encoded, expected_blob):
    import base64
    data=base64.b64decode(encoded)
    if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=expected_blob:
        raise ValueError('GIT_BLOB_BYTE_MISMATCH')
    destination=Path(destination)
    if destination.exists():raise ValueError('NO_OVERWRITE')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open('xb') as f:f.write(data)

def closed_package_entries(root, required):
    """Only explicit finalized dependencies; do not recursively glob live outputs."""
    root=Path(root).resolve();entries={}
    for name in required:
        p=(root/name).resolve()
        if not p.is_relative_to(root):raise ValueError('PATH_ESCAPE')
        if p.name.endswith(('.pending','.tmp')):raise ValueError('INFLIGHT_FILE_NOT_DELIVERABLE')
        if not p.is_file():raise ValueError('MISSING_DEPENDENCY:'+name)
        entries[name]=p
    return entries

def write(p, value):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x') as f:json.dump(value,f,ensure_ascii=False,indent=2)

def verify_inventory(root, inventory):
    root=Path(root).resolve()
    if not inventory:raise ValueError('EMPTY_DEPENDENCY_INVENTORY')
    for name, item in inventory.items():
        p=(root/name).resolve()
        if not p.is_relative_to(root):raise ValueError('PATH_ESCAPE')
        if not p.is_file():raise ValueError('MISSING_DEPENDENCY:'+name)
        expected=item['sha256'] if isinstance(item,dict) else item
        if sha(p)!=expected:raise ValueError('HASH_MISMATCH:'+name)
    return True

def restore_zip(archive, destination, expected_archive_hash, inventory):
    """Never overwrite: validate a complete staging tree before promotion."""
    archive,destination=Path(archive),Path(destination)
    if destination.exists():raise ValueError('NO_OVERWRITE')
    if sha(archive)!=expected_archive_hash:raise ValueError('ARCHIVE_HASH_MISMATCH')
    stage=destination.with_name(destination.name+'.pending')
    stage.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        names=z.namelist()
        if len(names)!=len(set(names)):raise ValueError('DUPLICATE_ARCHIVE_PATH')
        for n in names:
            if not (stage/n).resolve().is_relative_to(stage.resolve()):raise ValueError('PATH_ESCAPE')
        if z.testzip() is not None:raise ValueError('ZIP_CRC')
        z.extractall(stage)
    verify_inventory(stage,inventory)
    stage.rename(destination)
    return destination

def canonical(edges, source, target):
    """Erase IDs, ordering, duplicate facts, time, polarity; preserve direction/endpoints.
    Large historic graphs retain a WL bucket, compared using VF2 when needed.
    """
    edges=set(map(tuple,edges));nodes=set(itertools.chain.from_iterable(edges))|{source,target}
    if source==target:raise ValueError('COINCIDENT_ENDPOINTS')
    internals=sorted(nodes-{source,target},key=str)
    if len(internals)>6:
        g=nx.DiGraph();g.add_nodes_from(nodes);g.add_edges_from(edges)
        for v in g:g.nodes[v]['role']='S' if v==source else 'T' if v==target else 'I'
        return 'large:'+nx.weisfeiler_lehman_graph_hash(g,node_attr='role')+':'+str(len(nodes))
    best=None
    for perm in itertools.permutations(range(1,len(internals)+1)):
        m={source:0,target:len(internals)+1,**dict(zip(internals,perm))}
        wire=tuple(sorted((m[a],m[b]) for a,b in edges))
        if best is None or wire<best:best=wire
    return hashlib.sha256(json.dumps([len(nodes),best],separators=(',',':')).encode()).hexdigest()

def facts_signature(records, goal, all_relations=False):
    facts=[f for fs in records.values() for f in fs];parent={}
    def find(x):
        parent.setdefault(x,x)
        if parent[x]!=x:parent[x]=find(parent[x])
        return parent[x]
    for f in facts:
        if f.relation=='alias':parent[find(f.subject)]=find(f.object)
    edges=set()
    for f in facts:
        if f.relation=='alias':continue
        a,b=find(f.subject),find(f.object)
        if f.relation=='inverse_link':a,b=b,a
        elif not all_relations and f.relation!='link' and f.relation!=goal.relation:continue
        edges.add((a,b))
    return canonical(edges,find(goal.subject),find(goal.object))

def validate_family_binding(tasks,families,truth):
    ids=[t['task_id'] for t in tasks]
    if len(ids)!=len(set(ids)):raise ValueError('DUPLICATE_TASK')
    known={f['family_id'] for f in families}
    if len(known)!=len(families):raise ValueError('DUPLICATE_FAMILY')
    splits={}
    for t in tasks:
        if t['family_id'] not in known:raise ValueError('UNKNOWN_FAMILY')
        if t['task_id'] not in truth:raise ValueError('MISSING_TRUTH')
        splits.setdefault(t['family_id'],set()).add(t['split'])
    if any(len(s)!=1 for s in splits.values()):raise ValueError('FAMILY_SPLIT_LEAK')
    if set(ids)!=set(truth):raise ValueError('UNBOUND_TRUTH')
    return True
