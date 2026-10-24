import json,sqlite3,hashlib
from pathlib import Path
import pytest
from evidence_platform.protocol_r3.durable_delivery import commit_delivery

def test_tail_loss_invalidates_prior_delivery(tmp_path):
 p=tmp_path/'events.jsonl';e={'hash':'h'};p.write_text(json.dumps(e)+'\n');r={'log_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':'h'}},'submitted_proofs':[],'receipts':[]};commit_delivery(p,tmp_path/'report.json',r);p.write_bytes(b'')
 from evidence_platform.protocol_r3.durable_delivery import verify_delivery
 assert verify_delivery(tmp_path/'report.json')['status']=='INCOMPLETE'

@pytest.mark.parametrize('damage',['proof','report','object','manifest','ledger','half'])
def test_corruption_incomplete(tmp_path,damage):
 from evidence_platform.protocol_r3.durable_delivery import verify_delivery
 p=tmp_path/'events.jsonl';p.write_text('{"hash":"h"}\n');r={'log_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':'h'}}};q=tmp_path/'report.json';commit_delivery(p,q,r);d=tmp_path/'report.json.delivery'
 if damage=='proof':(d/'proof.json').unlink()
 elif damage=='report':q.unlink()
 elif damage=='object':next((d/'objects').iterdir()).unlink()
 elif damage=='manifest':(d/'manifest.json').write_text('{}')
 elif damage=='ledger':
  db=sqlite3.connect(d/'ledger.sqlite');db.execute("UPDATE state SET status='PENDING'");db.commit();db.close()
 elif damage=='half':p.write_bytes(b'{')
 assert verify_delivery(q)['status']=='INCOMPLETE'

@pytest.mark.parametrize('operation',['write','fsync','link','permission'])
def test_write_failures_never_verified(tmp_path,monkeypatch,operation):
 import os
 from evidence_platform.protocol_r3.durable_delivery import verify_delivery
 p=tmp_path/'events.jsonl';p.write_text('{"hash":"h"}\n');r={'log_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':'h'}}};q=tmp_path/'report.json'
 def fail(*a,**k):raise OSError('INJECTED_IO_FAILURE')
 if operation=='fsync':monkeypatch.setattr(os,'fsync',fail)
 elif operation=='link':monkeypatch.setattr(os,'link',fail)
 else:monkeypatch.setattr(Path,'open',fail)
 with pytest.raises(OSError):commit_delivery(p,q,r)
 assert not q.exists()

def test_duplicate_no_overwrite(tmp_path):
 p=tmp_path/'events.jsonl';p.write_text('{"hash":"h"}\n');r={'log_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':'h'}}};q=tmp_path/'report.json';commit_delivery(p,q,r)
 with pytest.raises(FileExistsError):commit_delivery(p,q,r)

def test_transport_relocation_checks_new_copy_not_original(tmp_path):
 import shutil
 from evidence_platform.protocol_r3.durable_delivery import verify_delivery
 a=tmp_path/'original';a.mkdir();p=a/'events.jsonl';p.write_text('{"hash":"h"}\n');r={'log_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':'h'}}};commit_delivery(p,a/'report.json',r);b=tmp_path/'copy';shutil.copytree(a,b);(b/'events.jsonl').write_bytes(b'')
 assert verify_delivery(b/'report.json')['status']=='INCOMPLETE'
 assert verify_delivery(a/'report.json')['status']=='VERIFIED_TERMINAL'
