"""Independent small-core scalar saturation + exhaustive subsets, no assembler calls."""
from itertools import combinations
from .core import Fact, time_authorized


def entails(facts,goals,rules):
    # Scalar tuples deliberately independent of provenance propagation/antichains.
    if not goals or any(not time_authorized(g,rules) for g in goals):return False
    known={(f.subject,f.relation,f.object,f.polarity,float('-inf') if f.start is None else f.start,float('inf') if f.end is None else f.end,f.context,f.time_kind) for f in facts if time_authorized(f,rules)}
    while True:
        added=set()
        for a in list(known):
            s,r,o,p,l,u,c,t=a
            def permitted(rel,lo,hi,kind):
                if kind=='timeless':return rel in rules.timeless_relations
                if (lo==float('-inf') or hi==float('inf')) and rel not in rules.unbounded_relations:return False
                return True
            for x,y in rules.inverse:
                if r==x and permitted(y,l,u,t):added.add((o,y,s,p,l,u,c,t))
            for x,y in rules.conversions:
                if r==x and permitted(y,l,u,t):added.add((s,y,o,p,l,u,c,t))
            for b in list(known):
                bs,br,bo,bp,bl,bu,bc,bt=b
                if c!=bc:continue
                left=l if t!='timeless' else bl;right=u if t!='timeless' else bu
                other_l=bl if bt!='timeless' else l;other_u=bu if bt!='timeless' else u
                lo=max(left,other_l);hi=min(right,other_u)
                if t==bt=='timeless':lo,hi=0,1
                if lo>=hi:continue
                kind='timeless' if t==bt=='timeless' else 'interval'
                if r==br and r in rules.transitive and o==bs and p==bp==1 and permitted(r,lo,hi,kind):
                    added.add((s,r,bo,1,lo,hi,c,kind))
                if rules.alias and r=='alias' and p==1 and br!='alias':
                    for old,new in ((s,o),(o,s)):
                        if bs==old and permitted(br,lo,hi,kind):added.add((new,br,bo,bp,lo,hi,c,kind))
                        if bo==old and permitted(br,lo,hi,kind):added.add((bs,br,new,bp,lo,hi,c,kind))
        if added<=known:break
        known|=added
    for g in goals:
        windows=[]
        gl=float('-inf') if g.start is None else g.start;gu=float('inf') if g.end is None else g.end
        for s,r,o,p,l,u,c,t in known:
            if (s,r,o,p,c)==(g.subject,g.relation,g.object,g.polarity,g.context):
                if t=='timeless':windows.append((gl,gu))
                elif g.time_kind=='timeless':continue
                else:windows.append((l,u))
        if any(l<=gl and u>=gu for l,u in windows):continue
        if g.relation not in rules.interval_coverage:return False
        end=gl
        for l,u in sorted(windows):
            if l<=end:end=max(end,u)
        if end<gu:return False
    return bool(goals)


def minimal_routes(facts,goals,rules,max_facts=12):
    unique=list({f.key:f for f in facts}.values())
    if len(unique)>max_facts:
        if max_facts!=12:raise ValueError('INCOMPLETE_TRUTH_CORE_LIMIT')
        from .path_truth import routes
        try:return routes(unique,goals,rules)
        except (ValueError,TypeError):raise ValueError('INCOMPLETE_TRUTH_CORE_LIMIT')
    routes=[]
    for size in range(1,len(unique)+1):
        for subset in combinations(unique,size):
            key=frozenset(f.key for f in subset)
            if any(old<=key for old in routes):continue
            if entails(subset,goals,rules):routes.append(key)
    return frozenset(routes)


def minimal_record_supports(records,goals,rules,max_records=12):
    if len(records)>max_records:
        if max_records!=12:raise ValueError('INCOMPLETE_TRUTH_RECORD_LIMIT')
        from .path_truth import routes,record_supports
        try:return record_supports(records,routes([f for fs in records.values() for f in fs],goals,rules))
        except (ValueError,TypeError):raise ValueError('INCOMPLETE_TRUTH_RECORD_LIMIT')
    supports=[]
    ids=list(records)
    for n in range(1,len(ids)+1):
        for subset in combinations(ids,n):
            key=frozenset(subset)
            if any(old<=key for old in supports):continue
            if entails([f for mid in subset for f in records[mid]],goals,rules):supports.append(key)
    return frozenset(supports)
