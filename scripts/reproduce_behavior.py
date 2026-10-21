"""Restore exact synthetic identifiers and compare fresh legal reruns.
Example: python -m scripts.reproduce_behavior --study artifacts/behavior-cycle-001 --output artifacts/reproduced-001 --scale 10000 --limit 1
"""
import argparse
from pathlib import Path
from evidence_platform.util import read_json,atomic_json,file_hash
from evidence_platform.controlled_generator import generate_controlled
from evidence_platform.index import build_index
from evidence_platform.generator import validate
from evidence_platform.execution import source_hash
from evidence_platform.prefix_evaluation import evaluate_run
from scripts.chunked_execution import run_experiment
from scripts.behavior_cycle import signature
from scripts.spindle_cycle import PROTOCOL

def reproduce(study,output,scale,limit=0):
    study=Path(study).resolve();output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    expected=read_json(study/'protocol.json')['source_sha256']
    if source_hash()!=expected:raise RuntimeError('PACKAGE_SOURCE_MISMATCH')
    records=[r for r in read_json(study/'run_index.json') if r['scale']==scale]
    if limit:records=records[:limit]
    if not records:raise RuntimeError('NO_RECORDS_FOR_SCALE')
    restored={};results=[]
    for rec in records:
        dataset=rec['dataset_root'];target=output/dataset
        if dataset not in restored:
            old=study/dataset/str(scale);checkpoint=read_json(old/'checkpoint.json');manifest=read_json(old/'dataset_manifest.json')
            folder=target/str(scale);generate_controlled(folder,scale,manifest['seed'],checkpoint['private_identifier_key'],read_json(old/'control.json'))
            validate(folder)
            if file_hash(folder/'dataset_manifest.json')!=file_hash(old/'dataset_manifest.json'):raise RuntimeError('EXACT_DATASET_MANIFEST_MISMATCH')
            build_index(folder,PROTOCOL);restored[dataset]=True
        fresh=run_experiment(study/rec['config'],target,output/'runs');evaluate_run(fresh)
        matched=signature(study/rec['run'])==signature(fresh)
        results.append({'original_run':rec['run'],'fresh_run':str(fresh),'matched_orders_candidates_calls_recalls':matched})
        atomic_json(output/'reproduction.json',{'source_sha256':expected,'results':results,'all_matched':all(x['matched_orders_candidates_calls_recalls'] for x in results)})
        if not matched:raise RuntimeError('REPRODUCTION_MISMATCH')
        print(rec['run']+' reproduced',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--study',required=True);p.add_argument('--output',required=True);p.add_argument('--scale',type=int,default=10000);p.add_argument('--limit',type=int,default=0);a=p.parse_args();reproduce(a.study,a.output,a.scale,a.limit)
