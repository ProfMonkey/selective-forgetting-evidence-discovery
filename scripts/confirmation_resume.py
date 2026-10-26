"""Freeze completeness-based recovery; never choose retries by method scores."""
from pathlib import Path
import sys,json,datetime
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from confirmation_provenance import sha,write,verify_inventory,verify_reusable_family
from evidence_platform.protocol_r3.core import digest

def main():
    A=R/'artifacts/confirmation-20261026';C=R/'configs/confirmation-20261026';S=A/'failures/archive-mirror-recovery-attempt1'
    assert not (A/'run-attempt-2').exists()
    validation=json.loads((S/'REPLAY_VALIDATION.json').read_text());assert validation['all_recomputed'] and validation['archives']==73
    m=json.loads((C/'RUN_MANIFEST_REPAIR1.json').read_text());verify_inventory(R,m['input_files']);verify_inventory(R,m['source_hashes']);tasks=json.loads((A/'dataset/TASKS.json').read_text());reuse={}
    for original in sorted((A/'run-attempt-1/raw').glob('*.zip')):
        archive=S/original.name if (S/original.name).is_file() else original;fid=original.stem;rp=A/'run-attempt-1/rows'/(fid+'.json');ts=[t for t in tasks if t['family_id']==fid];ids=['confirm-a1-'+digest([t['task_id'],name,K,0])[:28] for t in ts for K in m['plan']['K'] for name in m['plan']['methods']]
        verify_reusable_family(archive,rp,fid,ids,sha(archive));reuse[fid]=dict(archive=str(archive.relative_to(R)),archive_sha256=sha(archive),rows=str(rp.relative_to(R)),rows_sha256=sha(rp),cell_ids=ids,original_archive_sha256=sha(original),replay_receipt_sha256=sha(S/'INDEPENDENT_REPLAY_BEFORE_RESUME.json'),not_a_new_method_execution=True)
    assert len(reuse)==73
    m['reuse_sources']=reuse;m['cell_ids']=[('confirm-a1-' if t['family_id'] in reuse else 'confirm-a2-')+digest([t['task_id'],name,K,0])[:28] for t in tasks for K in m['plan']['K'] for name in m['plan']['methods']]
    m['script_hashes']={str(p.relative_to(R)):sha(p) for p in sorted((R/'scripts').glob('confirmation_*.py'))}
    m['resume_reason']='Post-commit live log packaging divergence and cleanup ENOTEMPTY. Restore exact sealed bytes with original evidence retained, package sealed objects, retain staging. Reuse every complete independently replayed family; execute all unstarted families. No method/parameter/data/endpoint/statistical changes.'
    m['prior_executed_manifest_sha256']=sha(C/'RUN_MANIFEST_REPAIR1.json');m['prior_executed_manifest_path']='configs/confirmation-20261026/RUN_MANIFEST_REPAIR1.json';m['prior_completed_families']=73;m['resume_new_families']=167;m['original_archive_supplement_sha256']=sha(A/'history/ORIGINAL_ARCHIVE_VALIDATION.json');m['final_freeze_time']=datetime.datetime.now(datetime.timezone.utc).isoformat();m['outcome_values_used_for_selection']=False
    write(C/'RUN_MANIFEST_RESUME2.json',m);write(C/'ACTIVE_MANIFEST_RESUME2.json',dict(path='RUN_MANIFEST_RESUME2.json',sha256=sha(C/'RUN_MANIFEST_RESUME2.json'),predecessor=sha(C/'RUN_MANIFEST_REPAIR1.json'),old_outputs_preserved=True,reuse_rule='all complete verified families, no outcome selection'))
    keep={k:m[k] for k in ['plan','input_files','source_hashes','script_hashes','final_exclusion_sha256','historical_exposure_ledger_sha256','method_parameters','planned_cells','admission_version','prior_completed_families','resume_new_families','resume_reason','final_freeze_time','original_archive_supplement_sha256']};keep['full_manifest_sha256']=sha(C/'RUN_MANIFEST_RESUME2.json');keep['reuse_archives']={f:v['archive_sha256'] for f,v in reuse.items()};write(C/'EXECUTION_RESUME_BINDING.json',keep)
    print('RESUME_FROZEN',sha(C/'RUN_MANIFEST_RESUME2.json'),'reuse',len(reuse),flush=True)

if __name__=='__main__':main()
