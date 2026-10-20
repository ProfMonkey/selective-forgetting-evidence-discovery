"""Restore exact synthetic datasets from result-package recipes; then build indexes."""
import argparse
from pathlib import Path
from evidence_platform.controlled_generator import generate_controlled
from evidence_platform.generator import validate
from evidence_platform.index import build_index
from evidence_platform.contracts.schemas import IndexProtocol
from evidence_platform.util import read_json,file_hash

def main():
    p=argparse.ArgumentParser();p.add_argument('--recipes',type=Path,default=Path('dataset_recipes'))
    p.add_argument('--output',type=Path,default=Path('datasets'));p.add_argument('--scale',type=int)
    a=p.parse_args()
    for recipe in sorted(a.recipes.glob('*/*/dataset_manifest.json')):
        old=read_json(recipe);size=old['memory_count']
        if a.scale and a.scale!=size:continue
        target=a.output/recipe.parent.relative_to(a.recipes)
        checkpoint=read_json(recipe.parent/'checkpoint.json');control=read_json(recipe.parent/'control.json')
        generate_controlled(target,size,old['seed'],checkpoint['private_identifier_key'],control,old['shard_size_count'])
        validate(target)
        if file_hash(target/'dataset_manifest.json')!=file_hash(recipe):raise RuntimeError('DATASET_REPRODUCTION_HASH')
        meta=read_json(recipe.parent/'index_manifest.json');built=build_index(target,IndexProtocol.from_dict(meta['protocol']))
        print(target,'exact corpus manifest restored; index hashes match:',
              all(meta[k]==built[k] for k in ('retrieval_sha256','lookup_sha256')),flush=True)

if __name__=='__main__':main()
