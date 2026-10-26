"""Recover original bytes, separately reconstruct historical topology exclusions."""
from pathlib import Path
import sys,json,random,collections,hashlib,ast,zipfile
from dataclasses import replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
import networkx as nx
from confirmation_provenance import canonical,facts_signature,verify_inventory,validate_family_binding,write,sha
from evidence_platform.protocol_r3.core import Fact,Rules,digest

def sample(seed,split_seed,prior=(),count=100,excluded=frozenset()):
    rng=random.Random(seed);splitrng=random.Random(split_seed);buckets={};families=[];draw=0
    for f in prior:
        g=nx.DiGraph();g.add_nodes_from(range(7));g.add_edges_from(f['edges'])
        for n in g:g.nodes[n]['role']='source' if n==0 else 'target' if n==6 else 'internal'
        buckets.setdefault(nx.weisfeiler_lehman_graph_hash(g,node_attr='role'),[]).append(g)
    for h in ['chain','multiroute','hub','negative']:
        group=[]
        while len(group)<count:
            draw+=1
            if draw>500000:raise RuntimeError('FAMILY_SPACE_EXHAUSTED')
            pairs=[(a,b) for a in range(7) for b in range(7) if a!=b and (a,b)!=(0,6)]
            es=set(zip(range(6),range(1,7))) if h=='chain' else {(0,1),(1,6),(0,2),(2,6)} if h=='multiroute' else {(0,3),(3,1),(3,2),(3,4),(3,5),(1,6)} if h=='hub' else set()
            if h=='negative':pairs=[(a,b) for a,b in pairs if not(a in {0,1,2} and b in {3,4,5,6})]
            es.update(rng.sample([e for e in pairs if e not in es],rng.randint(max(7,len(es)),10)-len(es)))
            if excluded and canonical(es,0,6) in excluded:continue
            if excluded and draw%3==0 and canonical(es|{(0,6)},0,6) in excluded:continue
            g=nx.DiGraph();g.add_nodes_from(range(7));g.add_edges_from(es)
            for n in g:g.nodes[n]['role']='source' if n==0 else 'target' if n==6 else 'internal'
            bucket=buckets.setdefault(nx.weisfeiler_lehman_graph_hash(g,node_attr='role'),[])
            if any(nx.is_isomorphic(g,z,node_match=lambda a,b:a['role']==b['role']) for z in bucket):continue
            bucket.append(g);group.append({'family_id':'family-'+digest([h,sorted(es)])[:24],'stratum':h,'edges':sorted(es),'draw':draw})
        splitrng.shuffle(group)
        for i,f in enumerate(group):f['split']='development' if i<60 else 'calibration' if i<80 else 'heldout'
        families+=group
    return families

def main():
    base=R.parent/'recovered';out=R/'artifacts/confirmation-20261026/history';out.mkdir(parents=True,exist_ok=False)
    data=base/'controlled_data_and_truth_20261025';inv=json.loads((data/'DATA_INVENTORY.json').read_text());verify_inventory(data,inv)
    checkpoint=base/'checkpoint/contents';verify_inventory(checkpoint,json.loads((checkpoint/'CHECKPOINT.json').read_text())['files'])
    D=data/'artifacts/closure-20261024/new-benchmark-v2';tasks=json.loads((D/'TASKS.json').read_text());fam=json.loads((D/'FAMILIES.json').read_text());truth=json.loads((D/'TRUTH.json').read_text());validate_family_binding(tasks,fam,truth)
    manifest=json.loads((D/'MANIFEST.json').read_text())
    # Independent original checkpoint copies must be byte-identical.
    for name in ['FAMILIES.json','TASKS.json','TRUTH.json','MANIFEST.json']:
        assert sha(D/name)==sha(checkpoint/'artifacts/closure-20261024/new-benchmark-v2'/name)
    old=sample(2026102418,2026102419)
    rebuilt=sample(2026102438,2026102439,old)
    assert json.loads(json.dumps(rebuilt))==fam,'RECONSTRUCTED_FAMILY_FRAME_MISMATCH'
    write(out/'RECONSTRUCTED_PRE_CLOSURE_FAMILIES.json',old)
    rows=[];sigs=set()
    def add(fid,sig,origin,state,**extra):
        sigs.add(sig);rows.append(dict(family_id=fid,structure_fingerprint=sig,origin=origin,recovery_state=state,confirmation_eligible=False,exposure='CONSERVATIVELY_EXCLUDED_ALL_SPLITS',**extra))
    for f in old:add(f['family_id'],canonical(f['edges'],0,6),'current_benchmark.py seeds2026102418/19','REGENERATED_TOPOLOGY_NOT_ORIGINAL_BYTES',split=f['split'],seed=2026102418)
    csvpath=base/'spindle_three_v3_reports_metrics_and_audits_20261026/evidence/PER_TASK_RESULTS.csv'
    import csv
    counts=collections.Counter(r['family_id'] for r in csv.DictReader(csvpath.open()))
    for f in fam:
        add(f['family_id'],canonical(f['edges'],0,6),'original controlled_data_and_truth + original checkpoint','ORIGINAL_RECOVERED_HASH_VERIFIED',split=f['split'],seed=manifest['generation_seed'],development_matrix_cells=counts[f['family_id']],truth_complete_tasks=sum(t['complete'] for t in tasks if t['family_id']==f['family_id']),generator_sha256=manifest['generator_sha256'],dataset_manifest_sha256=sha(D/'MANIFEST.json'))
    for t in tasks:
        rec={m:[Fact(**f) for f in fs] for m,fs in truth[t['task_id']]['records'].items()};g=Fact(**t['goal'])
        for positive_only in [False,True]:
            rs={m:[f for f in fs if not positive_only or f.polarity==1] for m,fs in rec.items()}
            add(t['family_id'],facts_signature(rs,g),'original task variant '+t['task_id'],'ORIGINAL_VARIANT_NORMALIZED',split=t['split'],variant=t['variant'],positive_only=positive_only)
    from scoped_graph_execution import graph_cases
    oldruns=json.loads((base/'SCOPED_RUN_MANIFEST_ORIGINAL.json').read_text())['rows'];ids={r['task_id']:r['family_id'] for r in oldruns}
    matches=0
    for i,signature,goal,records,mode in graph_cases():
        tid=f'graph{i:04}'
        if tid in ids:assert ids[tid]=='core-'+signature;matches+=1
        for positive_only in [False,True]:
            rs={m:[f for f in fs if not positive_only or f.polarity==1] for m,fs in records.items()}
            add('core-'+signature,facts_signature(rs,goal),'scoped_graph_execution.py seed2026102301','REGENERATED_TOPOLOGY_MANIFEST_ID_CROSSCHECK',recorded_heldout_cells=sum(r['task_id']==tid for r in oldruns),positive_only=positive_only)
    assert matches==148
    from scoped_formal_execution import generated_case
    for f in range(10):
        for v in range(10):
            g,recs=generated_case(f,v)
            for all_relations in [False,True]:add('scoped-family-'+str(f),facts_signature(recs,g,all_relations),'scoped_formal_execution.py','REGENERATED_TEMPLATE',variant=v)
    from difficulty_development import case,MECHANISMS
    for m in MECHANISMS:
        for level in range(4):
            g,recs,extras,meta=case(m,level)
            for rs in [recs,{**recs,**extras}]:add(meta['family_id'],facts_signature(rs,g),'difficulty_development.py','REGENERATED_TEMPLATE',level=level)
    # Execute only the pure cases function; do not import the old runner side effects.
    fn=next(x for x in ast.parse((R/'scripts/r3_development.py').read_text()).body if isinstance(x,ast.FunctionDef) and x.name=='cases');ns=dict(Fact=Fact,Rules=Rules,replace=replace);exec(compile(ast.Module([fn],[]),'historical-cases','exec'),ns)
    for c in ns['cases']():
        rec={str(i):fs for i,fs in enumerate(c['records'])}
        for g in c['goals']:add(c['task_id'],facts_signature(rec,g,True),'r3_development.py','REGENERATED_TEMPLATE')
    # Cover every permitted old controlled topology, not just located run recipes.
    # This deliberately over-excludes unrun parameter settings when old logs are absent.
    from evidence_platform.controlled_generator import core
    envelope=0
    for length in range(2,7):
      for paths in range(1,4):
       for branches in range(4):
        for cycle in range(2):
         control=dict(length=length,paths=paths,branches=branches,extra_cycle=cycle,competitors=0,duplicate=0)
         try:record_rows,oldtasks,_=core(20261020,'structural-exclusion-only-not-original-key',control)
         except ValueError:continue
         byid={r.memory_id:r for r in record_rows.values()}
         for task in oldtasks[:12]:
          triples=[json.loads(byid[mid].text.rsplit(' | ',1)[1]) for mid in task.hidden.related_memory_ids]
          rec={str(i):[Fact(a,r,b)] for i,(a,r,b) in enumerate(triples)}
          for goal in task.hidden.goal_edges:
           g=Fact(goal.subject,'link',goal.object)
           for allrel in [False,True]:
            add('legacy-controlled-'+task.hidden.tags['interference'],facts_signature(rec,g,allrel),'controlled_generator.py exhaustive legal topology envelope','REGENERATED_CONSERVATIVE_ENVELOPE_NOT_EXECUTION',parameters=control)
           envelope+=1
    # Legacy search-only cycle/chain fixture used before the R3 link encoding.
    add('legacy-edge-chain','', 'legacy historical fixture','EXCLUDED_BY_EXPLICIT_SEARCH_CORE') if False else None
    add('legacy-edge-chain',canonical([('A','X'),('A','U'),('X','Z'),('Z','Y'),('Y','B'),('V','B'),('U','A')],'A','B'),'legacy/fixtures.py','REGENERATED_TEMPLATE')
    # All unknown historical execution statuses remain exposed, never newly eligible.
    write(out/'EXPOSURE_LEDGER.json',rows);write(out/'EXCLUDED_SIGNATURES.json',sorted(sigs))
    write(out/'DATA_DEPENDENCIES.json',dict(library_file_id='libfile_b3cd67846ae48191861fabad20f9c7f4',archive_sha256=sha(base/'controlled_data_and_truth_20261025.zip'),inventory=inv,source_commit=manifest['source_commit'],historical_source_commit_remote_404=True,restore='original bytes recovered; topology reconstructions separately labelled'))
    # Verify all 245 historical archives, excluding stale pending files from authority.
    rawmanifest=json.loads((base/'spindle_three_v3_reports_metrics_and_audits_20261026/evidence/ALL_RAW_ARCHIVES_MANIFEST.json').read_text());checked=0
    for e in rawmanifest:
        paths=list((base/'raw').glob('spindle_three_v3_raw_part_*/'+e['path']));assert len(paths)==1
        assert sha(paths[0])==e['sha256'] and paths[0].stat().st_size==e['bytes']
        with zipfile.ZipFile(paths[0]) as z:assert z.testzip() is None
        checked+=1
    summary=dict(original_data_inventory_files=len(inv),checkpoint_files=24,original_families=400,original_tasks=1200,original_raw_archives=checked,historical_preclosure_reconstructed_families=400,scoped_graph_reconstructed_families=740,original_run_manifest_matched_heldout_families=matches,original_run_manifest_cells=len(oldruns),legacy_controlled_template_envelope_cases=envelope,unique_excluded_fingerprints=len(sigs),all_old_splits_excluded=True,unknown_history_not_promoted=True,scope='conditional structured benchmark; not all possible human knowledge or real-world independence')
    write(out/'RECOVERY_VALIDATION.json',summary);print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
