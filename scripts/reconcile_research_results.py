"""Preserve damaged runs, rerun their frozen configurations and compare metrics.

Repairs never rewrite a run's expected hashes or overwrite its original logs.
Use only to reconcile archives, not to select methods using held-out scores.
"""
import argparse
import json
from pathlib import Path
from evidence_platform.execution import run_experiment
from evidence_platform.replay import replay_verification
from evidence_platform.util import read_json,file_hash,atomic_json
from scripts.research_cycle import aggregate,verify_archives


def stable_groups(report):
    return [{k:v for k,v in group.items() if not k.startswith(('elapsed_','worker_peak_'))}
            for group in report['groups']]


def reconcile(root):
    root=Path(root).resolve();records=read_json(root/'run_index.json');repairs=[]
    for record in records:
        run=root/record['run'];meta=read_json(run/'export_manifest.json');damage=[]
        for section in ('source','exports'):
            for name,expected in meta[section].items():
                actual=file_hash(run/name)
                if actual!=expected:damage.append({'file':name,'expected':expected,'actual':actual,
                                                  'actual_bytes':(run/name).stat().st_size})
        if not damage:continue
        old_report=read_json(run/'report.json')
        quarantine=root/'quarantined_runs'/run.name;quarantine.parent.mkdir(exist_ok=True)
        run.rename(quarantine)
        atomic_json(quarantine/'INTEGRITY_INVALID.json',{
            'use_for_evaluation':False,'reason':'late archive mismatch after initial successful replay',
            'damage':damage,'root_cause':'not established; original expected hashes preserved'})
        frozen=root/(record['stage']+'-'+record['variant']+'.json')
        replacement=run_experiment(frozen,root/record['dataset_root'],run.parent)
        replay_verification(replacement,root/record['dataset_root'])
        if stable_groups(read_json(replacement/'report.json'))!=stable_groups(old_report):
            raise RuntimeError('REPAIR_CHANGED_DETERMINISTIC_RESULTS')
        repairs.append({'old_run':record['run'],'quarantined_run':str(quarantine.relative_to(root)),
                        'new_run':str(replacement.relative_to(root)),'deterministic_metrics_matched':True,
                        'damage':damage})
        record['run']=str(replacement.relative_to(root))
        atomic_json(root/'run_index.json',records)
        atomic_json(root/'reconciliation.json',{'root_cause':'not established','repairs':repairs})
    verify_archives(root,records);aggregate(root,records)
    completion=read_json(root/'completion.json')
    completion['final_archive_rechecked']=True
    completion['archive_integrity_sha256']=file_hash(root/'archive_integrity.json')
    completion['repaired_run_count']=len(repairs)
    atomic_json(root/'completion.json',completion)
    return {'root':str(root),'repaired':len(repairs),'all_final_archives_matched':True}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('roots',type=Path,nargs='+')
    for root in parser.parse_args().roots:print(json.dumps(reconcile(root)),flush=True)

if __name__=='__main__':main()
