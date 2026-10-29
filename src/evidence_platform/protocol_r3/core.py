from __future__ import annotations
from dataclasses import dataclass, field, asdict
from itertools import product
import hashlib
import json
import time


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def lower(value):return float('-inf') if value is None else value
def upper(value):return float('inf') if value is None else value

@dataclass(frozen=True, order=True)
class Fact:
    subject: str
    relation: str
    object: str
    polarity: int = 1
    start: int | None = 0
    end: int | None = 100
    context: str = 'development'
    time_kind: str = 'interval'

    def __post_init__(self):
        if self.polarity not in (-1,1) or not all((self.subject,self.relation,self.object)):
            raise ValueError('FACT_SCHEMA')
        if self.time_kind not in ('interval','unknown','timeless'):
            raise ValueError('TIME_KIND')
        if self.time_kind=='timeless':
            object.__setattr__(self,'start',0);object.__setattr__(self,'end',1)
        if any(v is not None and type(v) is not int for v in (self.start,self.end)) or lower(self.start)>=upper(self.end):
            raise ValueError('HALF_OPEN_INTERVAL')

    @property
    def key(self):
        return digest(asdict(self))

    def covers(self, goal):
        return (self.subject,self.relation,self.object,self.polarity,self.context)==(goal.subject,goal.relation,goal.object,goal.polarity,goal.context) and 'unknown' not in (self.time_kind,goal.time_kind) and (self.time_kind=='timeless' or goal.time_kind!='timeless' and lower(self.start)<=lower(goal.start) and upper(self.end)>=upper(goal.end))


@dataclass(frozen=True)
class Rules:
    transitive: frozenset[str] = frozenset()
    inverse: tuple[tuple[str,str], ...] = ()
    conversions: tuple[tuple[str,str], ...] = ()
    alias: bool = True
    interval_coverage: frozenset[str] = frozenset()
    version: str = 'development-typed-rules-3-explicit-time-authorization'
    # R09 fail-closed allowlists. Empty by default: timeless or unbounded time
    # is not licensed merely because a fact encodes it that way.
    timeless_relations: frozenset[str] = frozenset()
    unbounded_relations: frozenset[str] = frozenset()

    @property
    def fingerprint(self):
        return digest({'transitive':sorted(self.transitive),'inverse':self.inverse,'conversions':self.conversions,'alias':self.alias,'coverage':sorted(self.interval_coverage),'timeless_relations':sorted(self.timeless_relations),'unbounded_relations':sorted(self.unbounded_relations),'version':self.version})


@dataclass(frozen=True)
class Step:
    conclusion: Fact
    rule: str
    children: tuple[Step,...] = ()

    def leaves(self):
        if not self.children:
            return {self.conclusion.key}
        return set().union(*(x.leaves() for x in self.children))

    def wire(self):
        return {'conclusion':asdict(self.conclusion),'rule':self.rule,'children':[x.wire() for x in self.children]}


@dataclass
class Proof:
    goals: tuple[Fact,...]
    premises: tuple[Fact,...]
    source_for_fact: dict[str,str]
    roots: tuple[Step,...]
    rule_fingerprint: str

    def wire(self):
        return {'goals':[asdict(x) for x in self.goals],'premises':[asdict(x) for x in self.premises],'source_for_fact':self.source_for_fact,'roots':[x.wire() for x in self.roots],'rule_fingerprint':self.rule_fingerprint}


class LimitReached(RuntimeError):
    pass


def time_authorized(f,rules):
    if f.time_kind=='unknown':return False
    if f.time_kind=='timeless':return f.relation in rules.timeless_relations
    if (f.start is None or f.end is None) and f.relation not in rules.unbounded_relations:return False
    return True


def combine(a,b,relation,subject,object_,polarity=None):
    if a.context!=b.context or 'unknown' in (a.time_kind,b.time_kind):
        return None
    if a.time_kind==b.time_kind=='timeless':
        return Fact(subject,relation,object_,a.polarity if polarity is None else polarity,0,1,a.context,'timeless')
    intervals=[f for f in (a,b) if f.time_kind!='timeless']
    lo=max(lower(f.start) for f in intervals);hi=min(upper(f.end) for f in intervals)
    if lo>=hi:return None
    return Fact(subject,relation,object_,a.polarity if polarity is None else polarity,
                None if lo==float('-inf') else lo,None if hi==float('inf') else hi,a.context,'interval')


def consequences(a,b,rules):
    if a.relation==b.relation and a.relation in rules.transitive and a.object==b.subject and a.polarity==b.polarity==1:
        f=combine(a,b,a.relation,a.subject,b.object)
        if f:yield f,'R03'
    if rules.alias and a.relation=='alias' and a.polarity==1 and b.relation!='alias':
        for old,new in ((a.subject,a.object),(a.object,a.subject)):
            if b.subject==old:
                f=combine(a,b,b.relation,new,b.object,b.polarity)
                if f:yield f,'R05'
            if b.object==old:
                f=combine(a,b,b.relation,b.subject,new,b.polarity)
                if f:yield f,'R05'


def unary(a,rules):
    for r,inv in rules.inverse:
        if a.relation==r:
            yield Fact(a.object,inv,a.subject,a.polarity,a.start,a.end,a.context,a.time_kind),'R04'
    for r,to in rules.conversions:
        if a.relation==r:
            yield Fact(a.subject,to,a.object,a.polarity,a.start,a.end,a.context,a.time_kind),'R06'


def closure(facts,rules,*,max_operations=100000,deadline=None):
    """Finite endpoint/entity domain; retain minimal premise antichains per conclusion."""
    facts=list(dict.fromkeys(facts)); nodes={}
    operations=0
    def add(f,leaves,step):
        nonlocal operations
        if not time_authorized(f,rules):return False
        operations+=1
        if operations>max_operations or deadline is not None and time.monotonic()>deadline:
            raise LimitReached('ASSEMBLY_COMPUTE_LIMIT')
        entries=nodes.setdefault(f,{})
        if any(old<=leaves for old in entries):return False
        for old in list(entries):
            if leaves<old:del entries[old]
        entries[leaves]=step
        return True
    for f in facts:
        if time_authorized(f,rules):add(f,frozenset([f.key]),Step(f,'SOURCE'))
    changed=True
    while changed:
        changed=False
        snapshot=[(f,L,p) for f,es in nodes.items() for L,p in es.items()]
        for a,la,pa in snapshot:
            for f,r in unary(a,rules):changed=add(f,la,Step(f,r,(pa,))) or changed
        for a,la,pa in snapshot:
            for b,lb,pb in snapshot:
                for f,r in consequences(a,b,rules):changed=add(f,la|lb,Step(f,r,(pa,pb))) or changed
    return nodes,operations


def goal_options(goal,nodes,rules):
    options=[]
    if not time_authorized(goal,rules):return options
    for f,entries in nodes.items():
        if f.covers(goal):options.extend((leaves,step) for leaves,step in entries.items())
    if goal.time_kind=='interval' and goal.relation in rules.interval_coverage:
        matching=[(f,es) for f,es in nodes.items() if (f.subject,f.relation,f.object,f.polarity,f.context)==(goal.subject,goal.relation,goal.object,goal.polarity,goal.context)]
        endpoints=sorted({lower(goal.start),upper(goal.end)}|{v for f,_ in matching for v in (f.start,f.end) if v is not None and lower(goal.start)<v<upper(goal.end)})
        pieces=[]
        for lo,hi in zip(endpoints,endpoints[1:]):
            part=Fact(goal.subject,goal.relation,goal.object,goal.polarity,None if lo==float('-inf') else lo,None if hi==float('inf') else hi,goal.context)
            available=[(L,p) for f,es in matching if f.covers(part) for L,p in es.items()]
            if not available:break
            pieces.append(available)
        else:
            for selected in product(*pieces):
                options.append((frozenset().union(*(x[0] for x in selected)),Step(goal,'R08',tuple(x[1] for x in selected))))
    return options


def assemble(goals,visible,source_for_fact,rules,*,max_operations=100000,deadline=None,proof_limit=1000):
    goals=tuple(goals)
    if not goals:raise ValueError('EMPTY_GOALS')
    visible={f.key:f for f in visible}
    nodes,operations=closure(visible.values(),rules,max_operations=max_operations,deadline=deadline)
    all_options=[goal_options(g,nodes,rules) for g in goals]
    routes={}
    for selected in product(*all_options):
        leaves=frozenset().union(*(x[0] for x in selected))
        if not leaves or any(old<=leaves for old in routes):continue
        for old in list(routes):
            if leaves<old:del routes[old]
        if len(routes)>=proof_limit:raise LimitReached('OUTPUT_LIMIT')
        routes[leaves]=tuple(x[1] for x in selected)
    proofs=[]
    for leaves,roots in sorted(routes.items(),key=lambda x:sorted(x[0])):
        proofs.append(Proof(goals,tuple(visible[k] for k in sorted(leaves)),{k:source_for_fact[k] for k in sorted(leaves)},roots,rules.fingerprint))
    return proofs,operations
