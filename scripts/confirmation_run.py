"""Fixed six-method run with immutable per-family delivery and independent replay."""
from pathlib import Path
import sys,json,os,hashlib,sqlite3,time,signal,resource,traceback,shutil,concurrent.futures
from dataclasses import asdict,replace
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from confirmation_provenance import sha,write,verify_inventory,facts_signature,retain_archived_stage,sealed_delivery_entries,verify_reusable_family
from evidence_platform.protocol_r3.core import Fact,digest,assemble
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.confirmation import execute_confirmation
from evidence_platform.protocol_r3.durable_delivery import commit_delivery,package_verified
from spindle_three_v3_development import make
from current_matrix import reference,replay
from current_benchmark import RULES
A=R/'artifacts/confirmation-20261026';D=A/'dataset';C=R/'configs/confirmation-20261026';O=A/'run-attempt-2'
MANIFEST=C/'RUN_MANIFEST_RESUME2.json'

def preflight():
    m=json.loads(MANIFEST.read_text());verify_inventory(R,m['input_files']);verify_inventory(R,m['source_hashes']);verify_inventory(R,m['script_hashes'])
    assert sha(C/'PROSPECTIVE_PLAN.json')==m['plan_sha256']
    assert sha(A/'history/EXCLUDED_SIGNATURES.json')==m['final_exclusion_sha256']
    tasks=json.loads((D/'TASKS.json').read_text());truth=json.loads((D/'TRUTH.json').read_text());excluded=set(json.loads((A/'history/EXCLUDED_SIGNATURES.json').read_text()))
    checked=0;signatures=set()
    for t in tasks:
        rec={mid:[Fact(**f) for f in fs] for mid,fs in truth[t['task_id']]['records'].items()};g=Fact(**t['goal'])
        for pos in [False,True]:
            sig=facts_signature({mid:[f for f in fs if not pos or f.polarity==1] for mid,fs in rec.items()},g)
            assert sig not in excluded,'HISTORICAL_VARIANT_COLLISION';signatures.add(sig)
        if not t['complete']:continue
        facts={f.key:f for fs in rec.values() for f in fs};sources={f.key:mid for mid,fs in rec.items() for f in fs}
        for pol,target in [('positive',g),('negative',replace(g,polarity=-1))]:
            proofs,_=assemble([target],facts.values(),sources,RULES)
            assert {frozenset(f.key for f in p.premises) for p in proofs}=={frozenset(x) for x in truth[t['task_id']][pol]['routes']},'TRUTH_ENGINE_DISAGREEMENT'
            checked+=1
    receipt=dict(manifest_sha256=sha(MANIFEST),complete_target_truth_crosschecks=checked,task_variants=len(tasks),structural_overlap=0,unique_variant_signatures=len(signatures),method_scores_read=False,source_verified=True,ready=True)
    if (C/'PREFLIGHT_RESUME2.json').exists():assert json.loads((C/'PREFLIGHT_RESUME2.json').read_text())==receipt
    else:write(C/'PREFLIGHT_RESUME2.json',receipt)
    return m,tasks

def family_worker(fid):
    m=json.loads(MANIFEST.read_text());plan=m['plan'];mh=sha(MANIFEST);ph=digest(m);resource.setrlimit(resource.RLIMIT_AS,(plan['resource']['worker_memory_limit_bytes'],)*2)
    tasks=[t for t in json.loads((D/'TASKS.json').read_text()) if t['family_id']==fid];truth=json.loads((D/'TRUTH.json').read_text());data=json.loads((D/'MANIFEST.json').read_text());stage=O/'staging'/fid;stage.mkdir(parents=True,exist_ok=False);rows=[];start=time.monotonic()
    for t in tasks:
        g=Fact(**t['goal']);ref=reference(t,truth[t['task_id']]);corpus=D/(t['corpus']+'.sqlite');dh=sha(corpus);assert dh==data['corpora'][t['corpus']]['sha256'];db=sqlite3.connect('file:'+str(corpus.resolve())+'?mode=ro',uri=True)
        for K in plan['K']:
            offset=int(digest([fid,K])[:8],16)%6;methods=plan['methods'][offset:]+plan['methods'][:offset]
            for name in methods:
                rid='confirm-a2-'+digest([t['task_id'],name,K,0])[:28];base=dict(run_id=rid,task_id=t['task_id'],family_id=fid,stratum=t['stratum'],variant=t['variant'],method=name,K=K,complete=t['complete'],positive_routes=t['positive_routes'],split='confirmation',data_hash=dh,manifest_sha256=mh)
                if not t['complete']:
                    rows.append(dict(**base,status='NOT_APPLICABLE_UNKNOWN_TIME',SR=None,ER=None,proof_SR=None));continue
                directory=stage/rid;directory.mkdir();rp=directory/'report.json';pin=directory/'registry.json';write(directory/'registration.json',base)
                ident=dict(run_id=rid,task_id=t['task_id'],method=name,config_hash=digest([name,K,m['source_hashes']]),data_hash=dh,protocol_hash=ph)
                reg=dict(version='public-refutations-1',target_hash=digest([asdict(g)]),rule_fingerprint=RULES.fingerprint,claims=[dict(id='negative-point',scope='point',goals=[asdict(replace(g,polarity=-1))])])
                def alarm(*args):raise TimeoutError('CELL_WALL_LIMIT_180')
                signal.signal(signal.SIGALRM,alarm);signal.alarm(plan['resource']['per_cell_wall_seconds']);begin=time.monotonic()
                try:
                    result=execute_confirmation(db,PublicInput(t['task_id'],t['query'],tuple(t['endpoints'])),[g],RULES,make(name),K,0,ident,ref,str(rp.with_suffix('.jsonl')),manifest=m,root=R,data_path=corpus,registry_path=pin,public_refutations=reg,trusted_refutation_hash=digest(reg))
                    commit_delivery(rp.with_suffix('.jsonl'),rp,result);audit=replay(rp,db,ref,pin)
                    assert len(result['submitted_proofs'])==len(result['receipts'])
                    assert result['opened']<=K and result['retrieval_calls']<=200
                    assert result['phase1_stop']==result['phase2_stop']=='COMPLETED'
                    rows.append(dict(**base,status='EXECUTED_REPLAYED',SR=result['reliability']['positive']['adjusted']['search'],ER=result['metrics']['positive'].get('ER_fact_open'),proof_SR=result['reliability']['positive']['adjusted']['proof'],proof_success=result['positive_claim_observed'],negative_claim=result.get('negative_claim_observed'),opened=result['opened'],queries=result['retrieval_calls'],pipeline_seconds=result['total_seconds'],acquisition_seconds=result['acquisition_seconds'],proof_metrics=result['metrics'],source_metrics=result.get('source_metrics'),phase1_stop=result['phase1_stop'],phase2_stop=result['phase2_stop'],log_sha256=result['log_sha256'],replay=audit,validation_seconds=time.monotonic()-begin))
                except Exception as error:
                    (directory/'FAILURE_TRACEBACK.txt').write_text(traceback.format_exc());rows.append(dict(**base,status='HARNESS_FAILED',error=repr(error),SR=None,ER=None,proof_SR=None));write(stage/'ROWS_FAILURE.json',rows);raise
                finally:signal.alarm(0)
        db.close()
    write(stage/'ROWS.json',rows);write(stage/'RESOURCE.json',dict(family_id=fid,seconds=time.monotonic()-start,worker_cumulative_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024))
    receipt=package_verified(O/'raw'/(fid+'.zip'),sealed_delivery_entries(stage));write(O/'rows'/(fid+'.json'),rows)
    retain_archived_stage(stage,receipt)
    return dict(family_id=fid,rows=len(rows),receipt=receipt,seconds=time.monotonic()-start)

def main():
    if O.exists():raise ValueError('NO_OVERWRITE_ATTEMPT_2')
    m,tasks=preflight();O.mkdir(parents=True)
    for x in ['raw','rows','staging']:(O/x).mkdir()
    write(O/'RUN_START.json',dict(manifest_sha256=sha(MANIFEST),start=time.time(),argv=sys.argv,attempt=2,workers=4,reuse_policy='all complete byte-verified independently replayed families, regardless of scores'))
    for fid,item in m['reuse_sources'].items():
        expected=[rid for rid in m['cell_ids'] if rid in item['cell_ids']]
        verify_reusable_family(R/item['archive'],R/item['rows'],fid,expected,item['archive_sha256'])
        shutil.copy2(R/item['archive'],O/'raw'/(fid+'.zip'));shutil.copy2(R/item['rows'],O/'rows'/(fid+'.json'))
    write(O/'REUSED_ARCHIVES.json',m['reuse_sources'])
    families=sorted({t['family_id'] for t in tasks}-set(m['reuse_sources']));start=time.monotonic();errors=[]
    with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:
        pending={pool.submit(family_worker,f):f for f in families}
        for i,future in enumerate(concurrent.futures.as_completed(pending),1):
            try:receipt=future.result()
            except Exception:
                errors.append(dict(family_id=pending[future],traceback=traceback.format_exc()))
                for f in pending:f.cancel()
                break
            with (O/'COMPLETION.jsonl').open('a') as f:f.write(json.dumps(receipt)+'\n');f.flush();os.fsync(f.fileno())
            if time.monotonic()-start>m['plan']['resource']['total_wall_seconds']:raise TimeoutError('MATRIX_WALL_LIMIT')
            if i%10==0 and sum(p.stat().st_size for p in O.rglob('*') if p.is_file())>m['plan']['resource']['output_disk_limit_bytes']:raise RuntimeError('OUTPUT_DISK_LIMIT')
            print('FAMILY',i,'/',len(families),'seconds',round(time.monotonic()-start,1),flush=True)
    if errors:write(O/'FAILURES.json',errors);raise RuntimeError('MATRIX_HALTED_FAILURE_SAVED')
    rows=[r for p in sorted((O/'rows').glob('*.json')) for r in json.loads(p.read_text())];assert len(rows)==21600 and len({r['run_id'] for r in rows})==21600
    assert {r['run_id'] for r in rows}==set(m['cell_ids'])
    write(O/'ACCOUNTING.json',dict(planned=21600,recorded=len(rows),actual=sum(r['status']=='EXECUTED_REPLAYED' for r in rows),NA=sum(r['status']=='NOT_APPLICABLE_UNKNOWN_TIME' for r in rows),missing=0,duplicates=0,families=len(families)+len(m['reuse_sources']),new_families=len(families),reused_families=len(m['reuse_sources']),seconds=time.monotonic()-start))
    print('MATRIX_COMPLETE',flush=True)

if __name__=='__main__':main()
