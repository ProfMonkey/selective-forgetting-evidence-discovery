"""Prospective immutable six-method confirmation set, no method outcomes read."""
from pathlib import Path
import sys,json,hashlib,hmac,secrets,datetime,platform,os
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from confirmation_provenance import write,sha,canonical,validate_family_binding,bind_generator_root
from confirmation_history import sample

A=R/'artifacts/confirmation-20261026';D=A/'dataset';C=R/'configs/confirmation-20261026'
METHODS=['spindle','spindle_rank_aware_v1','spindle_boundary_priority_v3','spindle_budget_focus_v3','spindle_candidate_window_v3','rank_best']

def main():
    assert (A/'history/RECOVERY_VALIDATION.json').is_file()
    C.mkdir(parents=True,exist_ok=False)
    plan=dict(version='boundary-confirmation-1',scope='Prospective unseen structural cores within authored structured generator; conditional on this generator, not natural language or population IID',authorization='USER_TASK_20261026',generation_seed=2026102604,permutation_seed=2026102605,bootstrap_seed=2026102606,bootstrap_replicates=10000,families=240,variants=3,tasks=720,N_per_corpus=10000,K=[4,8,16,32,64],primary_K=16,methods=METHODS,method_seed=0,deterministic_repetitions=1,primary_comparisons=[['spindle_boundary_priority_v3','spindle_rank_aware_v1'],['spindle_boundary_priority_v3','rank_best']],primary_endpoint='positive reliability-adjusted SR_route_open macro over complete positive tasks; per-stratum task weights fixed',primary_intervals='family-cluster stratified paired percentile bootstrap, 97.5% marginal intervals for two co-primary contrasts (Bonferroni familywise 95% target); conditional resampling uncertainty, no population guarantee',secondary_intervals='95% pointwise paired family bootstrap for all methods/pairs/K; exploratory multiplicity explicitly unadjusted',secondary=['ER_fact_open','SR_route_proof','ER_fact_proof','positive proof success','negative false submissions','unique bodies','queries','pipeline_seconds','acquisition_seconds'],subgroups=['stratum','variant','stratum_x_variant','alias','inverse','multifact','copy','time_shift','positive_route_count'],strata=['chain','multiroute','hub','negative'],family_per_stratum=60,unknown_time='retain NA, never score zero',failures='retain first attempt, halt matrix for diagnosis; no replacement tasks or score-selected retry',resource=dict(workers=4,worker_memory_limit_bytes=1536*1024**2,per_cell_wall_seconds=180,total_wall_seconds=7200,output_disk_limit_bytes=6*1024**3,external_API_calls=0,CI=False),timing='shared local processes/caches; descriptive wall times, no isolated speed superiority',freeze_time=datetime.datetime.now(datetime.timezone.utc).isoformat(),historical_exclusion_sha256=sha(A/'history/EXCLUDED_SIGNATURES.json'),source_remote_base='1d4bde9cd5e6340896fe882ffb48fe14e2491881')
    write(C/'PROSPECTIVE_PLAN.json',plan)
    excluded=set(json.loads((A/'history/EXCLUDED_SIGNATURES.json').read_text()))
    families=sample(plan['generation_seed'],plan['permutation_seed'],count=60,excluded=excluded)
    assert len(families)==240
    for f in families:f.update(split='confirmation',structure_fingerprint=canonical(f['edges'],0,6))
    assert len({f['structure_fingerprint'] for f in families})==240
    assert not {f['structure_fingerprint'] for f in families}&excluded
    write(C/'FAMILIES.json',families)
    private=A/'private';private.mkdir(exist_ok=False);key=secrets.token_bytes(32);(private/'identifier-key.bin').write_bytes(key);(private/'identifier-key.bin').chmod(0o600)
    def mac(x):return hmac.new(key,json.dumps(x,sort_keys=True,separators=(',',':')).encode(),hashlib.sha256).hexdigest()
    source=(R/'scripts/current_benchmark.py').read_text()
    source=bind_generator_root(source,R)
    source=source.replace("O=R/'artifacts/recovery-current-20261024/new-benchmark'", "O=R/'artifacts/confirmation-20261026/dataset'")
    start=source.index(' for h in strata:');end=source.index(' tasks=[];truth=',start)
    source=source[:start]+" families=json.loads((R/'configs/confirmation-20261026/FAMILIES.json').read_text())\n"+source[end:]
    source=source.replace("['development','calibration','heldout']","['confirmation']")
    source=source.replace('2026102418','2026102604').replace('2026102419','2026102605')
    source=source.replace("'family_target':400,'task_target':1200", "'family_target':240,'task_target':720")
    source=source.replace("digest([fam['family_id'],v,'fresh-v1'])", "mac([fam['family_id'],v,'confirmation-private-v1'])").replace('digest([tid,i])','mac([tid,i])').replace("ctx='C'+digest(tid)[:18]", "ctx='controlled-world'").replace("digest([tid,i,'mid'])","mac([tid,i,'mid'])").replace("digest([tid,'copy'])","mac([tid,'copy'])").replace('digest([tid,j])','mac([tid,j])').replace("digest([tid,j,'noise'])","mac([tid,j,'noise'])")
    source=source.replace("'split_per_stratum':[60,20,20]", "'split_per_stratum':[0,0,60],'private_identifier_key_sha256':'"+hashlib.sha256(key).hexdigest()+"'")
    derived=C/'GENERATOR_DERIVED.py';derived.write_text(source)
    write(C/'PRE_GENERATION_BINDING.json',dict(plan_sha256=sha(C/'PROSPECTIVE_PLAN.json'),families_sha256=sha(C/'FAMILIES.json'),generator_sha256=sha(derived),generator_base_sha256=sha(R/'scripts/current_benchmark.py'),private_key_commitment=sha(private/'identifier-key.bin'),no_method_scores_read=True))
    exec(compile(source,str(derived),'exec'),dict(__name__='__main__',__file__=str(derived),mac=mac))
    tasks=json.loads((D/'TASKS.json').read_text());truth=json.loads((D/'TRUTH.json').read_text());validate_family_binding(tasks,families,truth)
    data=json.loads((D/'MANIFEST.json').read_text());assert len(tasks)==720 and len(truth)==720 and all(t['split']=='confirmation' for t in tasks)
    write(C/'RUN_MANIFEST.json',dict(plan=plan,plan_sha256=sha(C/'PROSPECTIVE_PLAN.json'),dataset_manifest_sha256=sha(D/'MANIFEST.json'),input_files={str(p.relative_to(R)):sha(p) for p in sorted(D.glob('*'))},source_hashes={str(p.relative_to(R)):sha(p) for p in sorted((R/'src').rglob('*.py'))},script_hashes={str(p.relative_to(R)):sha(p) for p in [Path(__file__),R/'scripts/confirmation_run.py',R/'scripts/confirmation_analyze.py',R/'scripts/confirmation_provenance.py']},task_ids=[t['task_id'] for t in tasks],family_ids=[f['family_id'] for f in families],cell_ids=['confirm-'+__import__('evidence_platform.protocol_r3.core',fromlist=['digest']).digest([t['task_id'],m,k,0])[:28] for t in tasks for k in plan['K'] for m in METHODS],planned_cells=21600,structural_overlap=0,truth_validation='independent scalar truth generated; antichain crosscheck required before run',environment=dict(python=sys.version,platform=platform.platform()),freeze_time=datetime.datetime.now(datetime.timezone.utc).isoformat()))
    print('FROZEN',sha(C/'RUN_MANIFEST.json'),flush=True)

if __name__=='__main__':main()
