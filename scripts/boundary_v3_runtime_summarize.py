"""Recompute acceptance tables and independently reconstruct native policy traces."""
from pathlib import Path
import json,collections,statistics,random,pstats,hashlib,csv
from spindle_three_v3_trace_audit import audit

R=Path(__file__).resolve().parents[1]
A=R/'artifacts/runtime-acceptance-20261026'
def put(name,value):
    path=A/name
    with path.open('x') as f:json.dump(value,f,indent=2)
class Reader:
    def __init__(self,root):self.root=root
    def read(self,name):return (self.root/name).read_bytes()
def events(root,row):
    return [json.loads(line) for line in (root/row['report']).with_suffix('.jsonl').read_text().splitlines()]
def native(e):
    return [x['native'] for x in e if x['kind']=='method_action' and x.get('action')=='native_policy_trace']

def main():
    plan=json.loads((A/'PLAN.json').read_text())
    rows=json.loads((A/'timing/ROWS.json').read_text())
    totals=collections.Counter();failures=[]
    for phase in ['profile-before','timing']:
        root=A/phase;rs=json.loads((root/'ROWS.json').read_text());reader=Reader(root)
        pairs={}
        for row in rs:
            e=events(root,row)
            assert not any(x['kind'] in ['ACCESS_VIOLATION','BODY_LIMIT'] for x in e)
            exposed=[x['mid'] for x in e if x['kind']=='exposure']
            assert len(exposed)==len(set(exposed))==row['opened']<=row['K']
            report=json.loads((root/row['report']).read_text())
            assert hashlib.sha256((root/row['report']).with_suffix('.jsonl').read_bytes()).hexdigest()==row['log_sha256']
            assert len(report['verdicts'])==len(report['submitted_proofs'])
            assert all(v['supported'] and v['minimal_fact'] for v in report['verdicts'])
            totals['audited_runs']+=1;totals['valid_proofs']+=len(report['verdicts'])
            if row['method'].endswith('boundary'):
                check=audit(reader,dict(run_id=Path(row['report']).parent.name,K=row['K'],opened=row['opened']))
                totals['networkx_reconstructed_runs']+=1;totals['reconstructed_selections']+=check['selections']
                key=(row['task_id'],row['K'],row['repetition'])
                pairs.setdefault(key,{})[row['method']]=(native(e),row['invariant_hash'])
        for pair in pairs.values():
            assert pair['frozen_boundary']==pair['optimized_boundary'],'FULL_NATIVE_TRACE_DIFFERENCE'
            totals['exact_full_native_trace_pairs']+=1
    put('INDEPENDENT_AUDIT.json',dict(totals=totals,failures=failures,proofs='all supported and fact-minimal, signed terminal + metrics independently replayed in harness',policy='networkx SCC/descendants, RRF/fairness independently reconstructed from raw legal observations',scope='all measured/profiled runs; warmups separately retained'))
    profiles=[]
    for method in plan['methods']:
        sums=collections.Counter();functions=collections.Counter();calls=collections.Counter()
        for path in (A/'profile-before').glob('*'+method+'*/PROFILE.pstats'):
            st=pstats.Stats(str(path));sums['total_profiled_execute']+=st.total_tt
            for (filename,line,name),(cc,nc,tt,ct,callers) in st.stats.items():
                functions[(filename,name)]+=tt
                scheduling=('spindle_scheduling_v3' in filename or 'frozen_boundary_v3' in filename)
                if scheduling and name in ['observed_boundary_states','refresh_graph']:sums['boundary_graph_inclusive']+=ct
                if (scheduling or 'spindle_rank_aware.py' in filename) and name=='score':sums['rrf_score_inclusive']+=ct
                if filename=='~' and 'sqlite3' in name:sums['sqlite_native_self']+=tt
                if filename.endswith('/protocol_r3/access.py') and name=='search':sums['retrieval_including_logging']+=ct
                if filename.endswith('/protocol_r3/access.py') and name=='expose_many':sums['body_access_including_logging']+=ct
                if filename.endswith('/protocol_r3/access.py') and name=='event':sums['audit_event_inclusive']+=ct
                if filename.endswith('/protocol_r3/evaluation.py') and name=='verify_proof':sums['proof_validation_inclusive']+=ct
                if '/json/' in filename:sums['json_self']+=tt
                if name=='<built-in method posix.fsync>':sums['fsync_self']+=tt;calls['fsync']+=nc
        profiles.append(dict(method=method,seconds=sums,calls=calls,top_self=[dict(file=f,function=n,seconds=v) for (f,n),v in functions.most_common(15)]))
    put('PROFILE_SUMMARY.json',dict(methods=profiles,interpretation='Cumulative anchor times include callees and overlap: search/body include audit_event, audit_event includes JSON/fsync. Do not sum these columns. SQLite/JSON/fsync are exclusive self times. Profiling separate from unprofiled wall timing. Full raw per-function and callers retained in pstats.'))
    table=[];rng=random.Random(2026102612)
    for K in plan['K']:
        selected=[x for x in rows if x['K']==K];by={}
        for x in selected:by.setdefault((x['task_id'],x['method']),[]).append(x)
        med={(tid,m):statistics.median(x['execute_wall'] for x in rs) for (tid,m),rs in by.items()}
        info={x['task_id']:x for x in selected};tids=sorted(info)
        ratios={tid:med[tid,'frozen_boundary']/med[tid,'optimized_boundary'] for tid in tids}
        strata=collections.defaultdict(set)
        for x in selected:strata[x['stratum']].add(x['family_id'])
        boot=[]
        for _ in range(10000):
            sampled=[]
            for fs in strata.values():
                fs=sorted(fs)
                for fam in rng.choices(fs,k=len(fs)):sampled.extend(ratios[t] for t in tids if info[t]['family_id']==fam)
            boot.append(statistics.median(sampled))
        boot.sort()
        entry=dict(K=K,paired_median_speedup=statistics.median(ratios.values()),family_stratified_bootstrap95=[boot[249],boot[9749]],methods={})
        for m in plan['methods']:
            rs=[x for x in selected if x['method']==m]
            entry['methods'][m]=dict(mean_execute_ms=1000*statistics.mean(x['execute_wall'] for x in rs),median_task_execute_ms=1000*statistics.median(med[t,m] for t in tids),mean_full_accepted_ms=1000*statistics.mean(x['full_accepted_wall'] for x in rs),mean_acquisition_ms=1000*statistics.mean(x['acquisition_seconds'] for x in rs),SR=statistics.mean(x['SR'] for x in rs if x['SR'] is not None),ER=statistics.mean(x['ER'] for x in rs if x['ER'] is not None),mean_unique_opens=statistics.mean(x['opened'] for x in rs),mean_queries=statistics.mean(x['queries'] for x in rs))
        table.append(entry)
    put('TIMING_SUMMARY.json',dict(budgets=table,units='ms',interval='2.5/97.5 percentiles of 10000 family-stratified bootstrap medians of paired per-task median speedup; eight exposed families, descriptive timing only',seed=2026102612))
    with (A/'TASK_RESULTS.csv').open('x') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    print(json.dumps(dict(audit=totals,timing=table,profile=profiles),indent=2))
if __name__=='__main__':main()
