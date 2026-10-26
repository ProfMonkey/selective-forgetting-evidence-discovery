"""Restore a saved confirmation delivery for independent replay, fail closed."""
from pathlib import Path
import sys,json,shutil
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
from confirmation_provenance import sha,verify_inventory,write

def copy_bound(src,dest,expected):
    src,dest=Path(src),Path(dest)
    if not src.is_file() or sha(src)!=expected:raise ValueError('RESTORE_SOURCE_HASH:'+str(src))
    if dest.exists():
        if sha(dest)!=expected:raise ValueError('NO_OVERWRITE_CHANGED_HISTORY:'+str(dest))
        return
    dest.parent.mkdir(parents=True,exist_ok=True)
    with src.open('rb') as a,dest.open('xb') as b:shutil.copyfileobj(a,b)
    if sha(dest)!=expected:raise ValueError('RESTORE_DEST_HASH:'+str(dest))

def main():
    delivery=Path(sys.argv[1]).resolve();catalog=json.loads((delivery/'DELIVERY_CONTENTS.json').read_text());verify_inventory(delivery,catalog)
    for rel,h in catalog.items():
        if rel.startswith('configs/') or rel.startswith('experiment/dataset/') or rel.startswith('experiment/history/'):
            target=R/rel if rel.startswith('configs/') else R/'artifacts/confirmation-20261026'/rel.removeprefix('experiment/')
            copy_bound(delivery/rel,target,h)
    manifest=json.loads((R/'configs/confirmation-20261026/RUN_MANIFEST_RESUME2.json').read_text());verify_inventory(R,manifest['input_files']);verify_inventory(R,manifest['source_hashes']);verify_inventory(R,manifest['script_hashes'])
    A=R/'artifacts/confirmation-20261026';O=A/'run-attempt-2';raw=json.loads((delivery/'RAW_ARCHIVES_FINAL.json').read_text())
    for e in raw:
        copy_bound(delivery/'raw'/e['name'],O/'raw'/e['name'],e['sha256'])
        rel='experiment/run-attempt-2/rows/'+e['name'].removesuffix('.zip')+'.json';copy_bound(delivery/rel,O/'rows'/Path(rel).name,catalog[rel])
    rel='experiment/run-attempt-2/ACCOUNTING.json';copy_bound(delivery/rel,O/'ACCOUNTING.json',catalog[rel])
    for fid,item in manifest['reuse_sources'].items():
        copy_bound(O/'raw'/(fid+'.zip'),R/item['archive'],item['archive_sha256']);copy_bound(O/'rows'/(fid+'.json'),R/item['rows'],item['rows_sha256'])
    receipt=dict(full_manifest_sha256=sha(R/'configs/confirmation-20261026/RUN_MANIFEST_RESUME2.json'),family_archives=len(raw),inputs_verified=True,method_sources_verified=True,original_analysis_left_in_delivery=True,scope='RESTORED_ORIGINAL_BYTES_NOT_NEW_CONFIRMATION')
    if not (A/'RESTORE_RECEIPT.json').exists():write(A/'RESTORE_RECEIPT.json',receipt)
    print(json.dumps(receipt))

if __name__=='__main__':main()
