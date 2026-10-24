"""New unseen structural families under unchanged rules and N definition."""
from pathlib import Path
import hashlib
R=Path(__file__).resolve().parents[1]
s=(R/'scripts/current_benchmark.py').read_text().replace("O=R/'artifacts/recovery-current-20261024/new-benchmark'", "O=R/'artifacts/closure-20261024/new-benchmark'").replace('2026102418','2026102438').replace('2026102419','2026102439').replace("'fresh-v1'", "'closure-unseen-v1'")
anchor=" for h in strata:\n"
insert=''' # Explicitly exclude every previous core, including its heldout graphs.\n prior=json.loads((R/'artifacts/recovery-current-20261024/new-benchmark/FAMILIES.json').read_text())\n for f in prior:\n  old=nx.DiGraph();old.add_nodes_from(range(7));old.add_edges_from(f['edges'])\n  for i in old:old.nodes[i]['role']='source' if i==0 else 'target' if i==6 else 'internal'\n  key=nx.weisfeiler_lehman_graph_hash(old,node_attr='role');buckets.setdefault(key,[]).append(old)\n'''
s=s.replace(anchor,insert+anchor,1)
s=s.replace('   draw+=1;', "   draw+=1;\n   if draw>500000:raise RuntimeError('NEW_FAMILY_SPACE_LIMIT')\n   ")
(R/'evidence/closure-20261024/NEW_GENERATOR_DERIVED.py').write_text(s)
exec(compile(s,str(R/'scripts/closure_benchmark.py'),'exec'),{'__name__':'__main__','__file__':str(R/'scripts/closure_benchmark.py')})
