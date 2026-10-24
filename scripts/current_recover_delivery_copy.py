"""Verified object-to-new-transport recovery; never reconstruct missing history."""
from pathlib import Path
import hashlib,json,sqlite3,shutil,sys
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.durable_delivery import verify_delivery,newfile,sha

def recover(original_report,new_root,expected_manifest_hash):
 original=Path(original_report);store=original.with_name(original.name+'.delivery');mb=(store/'manifest.json').read_bytes()
 if sha(mb)!=expected_manifest_hash:raise ValueError('UNTRUSTED_MANIFEST')
 m=json.loads(mb);db=sqlite3.connect('file:'+str((store/'ledger.sqlite').resolve())+'?mode=ro',uri=True)
 try:
  if db.execute('SELECT status,manifest_hash FROM state').fetchone()!=('VERIFIED_TERMINAL',sha(mb)):raise ValueError('UNVERIFIED_LEDGER_CANNOT_BE_RECREATED')
 finally:db.close()
 for n,a in m['artifacts'].items():
  if Path(n).name!=n or '..' in Path(a['object']).parts:raise ValueError('ARTIFACT_PATH')
  b=(store/a['object']).read_bytes()
  if len(b)!=a['bytes'] or sha(b)!=a['sha256']:raise ValueError('BACKUP_MISSING_OR_DAMAGED')
 root=Path(new_root);root.mkdir(parents=True,exist_ok=False);target=root/original.name;newstore=root/store.name;newstore.mkdir();(newstore/'objects').mkdir()
 for n,a in m['artifacts'].items():
  b=(store/a['object']).read_bytes();newfile(newstore/a['object'],b)
  destination=root/Path(m['live_log']).name if n=='events.jsonl' else target if n=='report.json' else newstore/n
  newfile(destination,b)
 newfile(newstore/'manifest.json',mb);shutil.copy2(store/'ledger.sqlite',newstore/'ledger.sqlite');assert verify_delivery(target)['status']=='VERIFIED_TERMINAL'
 newfile(root/'RECOVERY_RECORD.json',json.dumps({'original_report':str(original),'expected_manifest_sha256':expected_manifest_hash,'identity_unchanged':True,'not_new_experiment':True,'origin_not_modified':True}).encode());return target
if __name__=='__main__':print(recover(*sys.argv[1:]))
