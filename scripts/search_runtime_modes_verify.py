"""Final read-only signed delivery/permission/row verification, no search runs."""
from pathlib import Path
import sys,json,hashlib,collections
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src')]
from evidence_platform.protocol_r3.core import digest
from evidence_platform.protocol_r3.durable_delivery import verify_delivery
from evidence_platform.protocol_r3.witness import audit_external

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main(output_name='FINAL_INTEGRITY.json'):
    root=R/'artifacts/search-runtime-modes-20261027';counts=collections.Counter();proofs=0;rows=[]
    phases=[(root,'profile'),(root/'attempt1','profile'),(root/'attempt1','timing')]
    for base,phase in phases:
        loaded=json.loads((base/phase/'ROWS.json').read_text())
        rows.extend((base,r) for r in loaded)
        for p in (base/phase/'warmup').glob('*/ROW.json'):
            rows.append((base,json.loads(p.read_text())))
    exact={}
    for base,row in rows:
        rp=base/row['report'];result=json.loads(rp.read_text());log=rp.with_suffix('.jsonl')
        assert verify_delivery(rp)['status']=='VERIFIED_TERMINAL'
        assert sha(log)==row['log_sha256']==result['log_sha256']
        pin=json.loads(rp.with_name('registry.json').read_text());assert pin['identity']==result['identity']
        events=[json.loads(x) for x in log.read_text().splitlines()]
        audit=audit_external(events,**result['checkpoints'],trusted_public_key=pin['public_key'],expected_identity=pin['identity'])
        assert audit['acquisition_log_trusted'] and audit['assembly_log_trusted'] and audit['terminal_checkpoint_verified']
        allowed=set();opened=set();phase='acquisition';calls=0
        for e in events:
            assert e['kind'] not in ('ACCESS_VIOLATION','BODY_LIMIT','acquisition_failure','assembly_failure')
            if e['kind']=='retrieval':
                assert phase=='acquisition';allowed.update(e['ids']);calls+=1
            if e['kind']=='exposure':
                assert phase=='acquisition' and e['mid'] in allowed and e['mid'] not in opened
                assert e['content_hash']==digest(e['content']);opened.add(e['mid']);assert len(opened)<=row['K']
            if e['kind']=='phase1_sealed':
                assert phase=='acquisition';phase='assembly'
                assert set(e['opened'])==opened and set(e['candidates'])<=opened
        assert len(opened)==result['opened']==row['opened'] and calls==result['retrieval_calls']==row['queries']
        assert result['reliability']['positive']['adjusted']['search']==row['SR']
        assert result['metrics']['positive'].get('ER_fact_open')==row['ER']
        assert row['independent_replay']['metrics_recomputed'] and row['independent_replay']['proofs']==len(result['submitted_proofs'])
        assert len(result['receipts'])==len(result['submitted_proofs'])==len(result['verdicts'])
        assert all(v['supported'] and v['minimal_fact'] for v in result['verdicts'])
        inv=json.loads(rp.with_name('INVARIANT.json').read_text());assert digest(inv)==row['invariant_hash']
        assert inv['events']==events and inv['proofs']==result['submitted_proofs']
        key=(row['task_id'],'optimized_boundary' if row['method']=='lossless_boundary' else row['method'],row['K'])
        assert exact.setdefault(key,row['invariant_hash'])==row['invariant_hash']
        proofs+=len(result['submitted_proofs']);counts[str(base.relative_to(root))+'/'+rp.parts[-3]]+=1
    for n,h in json.loads((root/'EXECUTION_SOURCE_BINDING.json').read_text()).items():assert sha(R/n)==h,n
    for n,h in json.loads((root/'PLAN_V2.json').read_text())['data_hashes'].items():assert sha(R.parent/'cost-data'/n)==h,n
    rrf={}
    for row in json.loads((root/'attempt1/profile/ROWS.json').read_text()):
        if row['method'] not in ('optimized_boundary','lossless_boundary'):continue
        functions=json.loads((root/'attempt1'/row['report']).with_name('PROFILE_FUNCTIONS.json').read_text())
        calls=sum(f['calls'] for f in functions if f['function']=='score' and f['file'].endswith(('spindle_scheduling_v3.py','spindle_lossless_rrf.py')))
        rrf.setdefault((row['task_id'],row['mode'],row['K']),{})[row['method']]=(calls,row['opened'])
    for pair in rrf.values():
        old,opened=pair['optimized_boundary'];new,n=pair['lossless_boundary']
        assert opened==n and old-new==opened
    result=dict(verified_deliveries=len(rows),actual_proofs=proofs,invariant_pairs=len(exact),phase_counts=dict(counts),
                rrf_mechanism_verified_pairs=len(rrf),rrf_calls_saved_per_successful_open=1,
                exact_full_event_mode_repetition_lossless_equivalence=True,no_duplicate_body_open=True,
                permissions_phase_isolation_budgets=True,pinned_signatures_hash_chains=True,
                data_source_binding_unchanged=True,independent_metrics_replay=True)
    with (root/output_name).open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result),flush=True)

if __name__=='__main__':main()
