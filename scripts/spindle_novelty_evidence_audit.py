"""Read-only reanalysis of existing runs. Never calls a search method or execute.

Requires the original five confirmation ZIPs and the preserved development
delivery. Writes a NEW audit directory; no input/log/metric changes.
"""
from pathlib import Path
import sys,json,csv,io,zipfile,hashlib,collections,statistics,itertools,os
from functools import lru_cache

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT.parent
SOURCE=Path(os.environ.get('SPINDLE_AUDIT_SOURCE',WORK/'search-cost-20261027'))
sys.path.insert(0,str(SOURCE/'src'))
from evidence_platform.protocol_r3.core import Fact,digest
from evidence_platform.protocol_r3.witness import audit_external
from evidence_platform.protocol_r3.oracle import entails
sys.path.insert(0,str(SOURCE/'scripts'))
from current_benchmark import RULES

OUT=Path(os.environ.get('SPINDLE_AUDIT_OUTPUT',ROOT/'evidence/spindle-novelty-audit-20261027'))
META=Path(os.environ.get('SPINDLE_AUDIT_META',ROOT/'input_metadata'))
DEV=Path(os.environ.get('SPINDLE_AUDIT_DEV',SOURCE/'artifacts/search-cost-20261027/development-attempt0'))
DATA=Path(os.environ.get('SPINDLE_AUDIT_DATA',WORK/'cost-data'))
RAW=Path(os.environ.get('SPINDLE_AUDIT_RAW',WORK/'novelty-audit-inputs'))
METHODS=['spindle_boundary_priority_v3','spindle_rank_aware_v1','rank_best']

def sha(b):return hashlib.sha256(b).hexdigest()
def put(n,v):
    with (OUT/n).open('x') as f:json.dump(v,f,indent=2,ensure_ascii=False)
def readcsv(p):return list(csv.DictReader(p.open()))
def mean(v):
    v=[x for x in v if x is not None]
    return statistics.mean(v) if v else None
def features(tasks,truth):
    out={}
    for tid,t in tasks.items():
        rec=truth[tid]['records'];fs=[f for rs in rec.values() for f in rs]
        routes=[set(x) for x in truth[tid]['positive']['routes']]
        n=len(routes)
        out[tid]=dict(stratum=t['stratum'],variant=t['variant'],route_count=n,
          route_bin='1' if n==1 else '2' if n==2 else '3-4' if n<=4 else '5+',
          alias=any(f['relation']=='alias' for f in fs),inverse=any(f['relation']=='inverse_link' for f in fs),
          multifact=any(len(x)>1 for x in rec.values()),
          copy=len({tuple(sorted(Fact(**f).key for f in rs)) for rs in rec.values()})<len(rec),
          shared_route_fact=any(a&b for a,b in itertools.combinations(routes,2)))
    return out

def normalize_confirmation():
    rows=readcsv(META/'PER_TASK_RESULTS.csv')
    for r in rows:
        r['K']=int(r['K']);r['variant']=int(r['variant'])
        for k in ['SR','ER','opened','queries']:
            r[k]=float(r[k]) if r.get(k) not in ('',None) else None
    return rows

def summarize(label,rows,tasks,truth):
    rs=[r for r in rows if r['method'] in METHODS]
    idx={(r['task_id'],r['method'],r['K']):r for r in rs}
    assert len(idx)==len(rs),'DUPLICATE_RESULT_CELL'
    feat=features(tasks,truth);pairs=[];groups=[]
    for K in [4,8,16,32,64]:
        for control in METHODS[1:]:
            current=[]
            for tid,t in tasks.items():
                a=idx.get((tid,METHODS[0],K));b=idx.get((tid,control,K))
                if a is None or b is None or a['SR'] is None or b['SR'] is None:continue
                x=dict(cohort=label,task_id=tid,family_id=t['family_id'],K=K,control=control,
                       delta_SR=a['SR']-b['SR'],boundary_SR=a['SR'],control_SR=b['SR'],
                       delta_ER=a['ER']-b['ER'],boundary_queries=a['queries'],control_queries=b['queries'],**feat[tid])
                pairs.append(x);current.append(x)
            subsets=[('all','all',current)]
            for f in ['stratum','variant','route_bin','alias','inverse','multifact','copy','shared_route_fact']:
                for v in sorted({str(x[f]) for x in current}):subsets.append((f,v,[x for x in current if str(x[f])==v]))
            for f,v,sub in subsets:
                groups.append(dict(cohort=label,K=K,control=control,feature=f,value=v,n=len(sub),families=len({x['family_id'] for x in sub}),
                  boundary_SR=mean(x['boundary_SR'] for x in sub),control_SR=mean(x['control_SR'] for x in sub),
                  delta_SR=mean(x['delta_SR'] for x in sub),wins=sum(x['delta_SR']>1e-12 for x in sub),
                  losses=sum(x['delta_SR']<-1e-12 for x in sub),ties=sum(abs(x['delta_SR'])<=1e-12 for x in sub),
                  delta_ER=mean(x['delta_ER'] for x in sub)))
    # Post hoc descriptive transition counts, never a new significance test.
    trans=[]
    for control in METHODS[1:]:
        i={(x['task_id'],x['K']):x for x in pairs if x['control']==control};counts=collections.Counter()
        sign=lambda x:'win' if x>1e-12 else 'loss' if x<-1e-12 else 'tie'
        for tid in tasks:
            if (tid,8) in i and (tid,16) in i:counts[sign(i[tid,8]['delta_SR'])+'->'+sign(i[tid,16]['delta_SR'])]+=1
        trans.append(dict(cohort=label,control=control,K8_to_K16=dict(counts)))
    return pairs,groups,trans,idx

class ConfirmationReader:
    def __init__(self):
        self.outer={};self.index={};self.expected={x['name']:x for x in json.loads((META/'RAW_ARCHIVES_FINAL.json').read_text())}
        receipts=[]
        for p in sorted(RAW.rglob('*raw_part_*.zip')):
            z=zipfile.ZipFile(p);self.outer[str(p)]=z;count=0
            for n in z.namelist():
                if not n.startswith('raw/') or not n.endswith('.zip'):continue
                name=Path(n).name;b=z.read(n);expected=self.expected[name]
                assert len(b)==expected['bytes'] and sha(b)==expected['sha256'],name
                assert name not in self.index;self.index[name]=(str(p),n);count+=1
            receipts.append(dict(path=p.name,sha256=sha(p.read_bytes()),verified_family_archives=count))
        assert len(self.index)==len(self.expected)==240
        put('CONFIRMATION_ARCHIVE_VERIFICATION.json',dict(outer_archives=receipts,verified_family_archives=240,scope='ARCHIVE_HASH_CHECK_NOT_NEW_EXPERIMENT'))
    @lru_cache(maxsize=3)
    def family(self,fid):
        p,n=self.index[fid+'.zip'];return zipfile.ZipFile(io.BytesIO(self.outer[p].read(n)))
    def cell(self,row):
        z=self.family(row['family_id']);rid=row['run_id']
        return [z.read(rid+'/'+name) for name in ['report.json','report.jsonl','registry.json']]

def dev_cell(row):
    rp=DEV/row['report'];return [p.read_bytes() for p in [rp,rp.with_suffix('.jsonl'),rp.with_name('registry.json')]]

def audit_trace(cohort,row,task,tr,reader):
    rb,lb,pb=reader(row);r=json.loads(rb);ev=[json.loads(x) for x in lb.decode().splitlines()];pin=json.loads(pb)
    assert sha(lb)==row['log_sha256']==r['log_sha256'];assert pin['identity']==r['identity']
    a=audit_external(ev,**r['checkpoints'],trusted_public_key=pin['public_key'],expected_identity=pin['identity'])
    assert a['acquisition_log_trusted'] and a['assembly_log_trusted'] and a['terminal_checkpoint_verified']
    routes=[set(x) for x in tr['positive']['routes']];E=set().union(*routes) if routes else set();goal=Fact(**task['goal'])
    known={};opened=set();allowed=set();last_choice=None;last_state=None;steps=[];queries=[];choices=[]
    for e in ev:
        if e['kind']=='retrieval':allowed.update(e['ids']);queries.append(dict(seq=e['seq'],query=e['query'],ids=e['ids']))
        n=e.get('native',{})
        if n.get('kind')=='v3_selection_state':last_state=e
        if n.get('kind')=='candidate_selected':last_choice=e;choices.append(e)
        if e['kind']=='exposure':
            assert e['mid'] in allowed and e['mid'] not in opened;opened.add(e['mid']);assert len(opened)<=row['K']
            before=set(known);facts=[Fact(**json.loads(line)) for line in e['content'].splitlines() if line.strip()]
            known.update({f.key:f for f in facts})
            complete=[i for i,F in enumerate(routes) if F<=known.keys() and entails([known[k] for k in F],[goal],RULES)]
            steps.append(dict(step=len(steps)+1,event_seq=e['seq'],memory_id=e['mid'],
               new_reference_facts=sorted((known.keys()-before)&E),new_nonreference_facts=len((known.keys()-before)-E),
               complete_routes=complete,route_count=len(routes),selection_event=last_choice if last_choice and last_choice['native']['memory_id']==e['mid'] else None,
               boundary_state_event_seq=last_state['seq'] if last_state else None))
    recomputed=len(steps[-1]['complete_routes'])/len(routes) if routes else None
    assert recomputed==r['metrics']['positive']['SR_route_open']==row['SR']
    assert len(known.keys()&E)/len(E)==r['metrics']['positive']['ER_fact_open']==row['ER']
    return dict(cohort=cohort,task_id=row['task_id'],family_id=row['family_id'],method=row['method'],K=row['K'],
        log_sha256=sha(lb),report_sha256=sha(rb),registry_sha256=sha(pb),run_id=row['run_id'],
        pinned_signature_audit=a,SR_recomputed=recomputed,ER_recomputed=row['ER'],steps=steps,queries=queries,
        boundary_states=[e for e in ev if e.get('native',{}).get('kind')=='v3_selection_state'],
        actual_proofs=r['submitted_proofs'],stop=r['stop'])

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    allpairs=[];allgroups=[];transitions=[];cohorts={}
    dr=json.loads((DEV/'ROWS.json').read_text());dt={t['task_id']:t for t in json.loads((DATA/'TASKS.json').read_text()) if t['split']=='development'};dtruth=json.loads((DATA/'TRUTH.json').read_text())
    cr=normalize_confirmation();ct={t['task_id']:t for t in json.loads((META/'TASKS.json').read_text())};ctruth=json.loads((META/'TRUTH.json').read_text())
    for label,rows,tasks,truth in [('development',dr,dt,dtruth),('confirmation_exposed',cr,ct,ctruth)]:
        ps,gs,ts,idx=summarize(label,rows,tasks,truth);allpairs+=ps;allgroups+=gs;transitions+=ts;cohorts[label]=(tasks,truth,idx,ps)
    put('PAIRED_FEATURE_GROUPS.json',allgroups);put('K8_K16_TRANSITIONS.json',transitions)
    with (OUT/'PAIRED_TASKS.csv').open('x',newline='') as f:
        w=csv.DictWriter(f,list(allpairs[0]));w.writeheader();w.writerows(allpairs)
    reader=ConfirmationReader();traces=[];selection=[]
    for label,(tasks,truth,idx,ps) in cohorts.items():
        criteria=[('boundary_K8_win_v1',lambda x:x['K']==8 and x['control']==METHODS[1] and x['delta_SR']>0),
                  ('boundary_K16_loss_rankbest',lambda x:x['K']==16 and x['control']=='rank_best' and x['delta_SR']<0),
                  ('boundary_K8_loss_hub',lambda x:x['K']==8 and x['control']==METHODS[1] and x['stratum']=='hub' and x['delta_SR']<0),
                  ('boundary_alias_K8_win',lambda x:x['K']==8 and x['control']==METHODS[1] and x['alias'] and x['delta_SR']>0)]
        selected={}
        for criterion,test in criteria:
            candidates=sorted([x for x in ps if test(x)],key=lambda x:x['task_id'])
            for x in candidates[:2]:selected.setdefault(x['task_id'],[]).append(criterion)
        for tid,reasons in selected.items():
            selection.append(dict(cohort=label,task_id=tid,reasons=reasons,rule='first two lexicographic IDs per post hoc criterion; diagnostic cases, not random or prevalence estimates'))
            for K in [8,16]:
                for method in METHODS:
                    row=idx[tid,method,K]
                    traces.append(audit_trace(label,row,tasks[tid],truth[tid],reader.cell if label=='confirmation_exposed' else dev_cell))
    put('CASE_SELECTION.json',selection);put('TRACE_WITNESSES.json',traces)
    put('AUDIT_REANALYSIS_COMPLETION.json',dict(cohorts={k:len(v[0]) for k,v in cohorts.items()},paired_rows=len(allpairs),feature_groups=len(allgroups),selected_cases=len(selection),signed_logs_checked=len(traces),all_selected_metrics_recomputed=True,search_executions=0,formal_performance_experiments=0,confirmation_retuning=False))
    print(json.dumps(dict(pairs=len(allpairs),groups=len(allgroups),cases=len(selection),signed_logs=len(traces))),flush=True)

if __name__=='__main__':main()
