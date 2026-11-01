import json
from evidence_platform.protocol_r3.core import digest

def valid_event_bytes():
    event={"seq":1,"phase":"acquisition","kind":"event","previous":"GENESIS"}
    event["hash"]=digest(event)
    return (json.dumps(event,sort_keys=True)+"\n").encode(),event["hash"]

import json,zipfile,hashlib
import pytest
from scripts.confirmation_provenance import canonical,verify_inventory,restore_zip,validate_family_binding

def test_derived_generator_keeps_real_root_from_nested_location(tmp_path):
    from scripts.confirmation_provenance import bind_generator_root
    source="from pathlib import Path\nR=Path(__file__).resolve().parents[1]\n(R/'generated').mkdir()\n"
    deep=tmp_path/'configs'/'confirmation';deep.mkdir(parents=True)
    ns={'__file__':str(deep/'derived.py')}
    exec(bind_generator_root(source,tmp_path),ns)
    assert (tmp_path/'generated').is_dir() and not (tmp_path/'configs/generated').exists()

def test_git_recovery_preserves_exact_newlines_and_rejects_transport_mutation(tmp_path):
    import base64
    from scripts.confirmation_provenance import install_git_blob
    data=b'source\n';h=hashlib.sha1(b'blob 7\0'+data).hexdigest()
    install_git_blob(tmp_path/'good',base64.b64encode(data),h)
    assert (tmp_path/'good').read_bytes()==data
    with pytest.raises(ValueError,match='BYTE_MISMATCH'):install_git_blob(tmp_path/'bad',base64.b64encode(data+b'\n'),h)
    assert not (tmp_path/'bad').exists()

def test_packaging_never_includes_inflight_files_or_silently_omits_inputs(tmp_path):
    from scripts.confirmation_provenance import closed_package_entries
    (tmp_path/'TASKS.json').write_text('[]');(tmp_path/'raw.zip.pending').write_bytes(b'partial')
    assert list(closed_package_entries(tmp_path,['TASKS.json']))==['TASKS.json']
    with pytest.raises(ValueError,match='INFLIGHT'):closed_package_entries(tmp_path,['raw.zip.pending'])
    with pytest.raises(ValueError,match='MISSING'):closed_package_entries(tmp_path,['TRUTH.json'])

def test_archival_success_does_not_depend_on_directory_deletion(tmp_path,monkeypatch):
    import shutil
    from scripts.confirmation_provenance import retain_archived_stage
    def fail(*args,**kw):raise OSError(39,'Directory not empty')
    monkeypatch.setattr(shutil,'rmtree',fail)
    stage=tmp_path/'stage';stage.mkdir();(stage/'original.jsonl').write_text('preserved')
    retain_archived_stage(stage,{'sha256':'pinned'})
    assert (stage/'original.jsonl').read_text()=='preserved'
    assert json.loads((stage/'ARCHIVED_RECEIPT.json').read_text())['sha256']=='pinned'

def test_resume_requires_complete_byte_bound_family(tmp_path):
    from scripts.confirmation_provenance import verify_reusable_family
    rows=[dict(run_id=str(i),family_id='f',status='EXECUTED_REPLAYED') for i in range(90)]
    p=tmp_path/'raw.zip';rp=tmp_path/'rows.json';rp.write_text(json.dumps(rows))
    with zipfile.ZipFile(p,'w') as z:z.writestr('ROWS.json',json.dumps(rows))
    h=hashlib.sha256(p.read_bytes()).hexdigest()
    assert len(verify_reusable_family(p,rp,'f',map(str,range(90)),h))==90
    with pytest.raises(ValueError,match='INCOMPLETE'):verify_reusable_family(p,rp,'f',['0'],h)
    rp.write_text('[]')
    with pytest.raises(ValueError,match='ROWS_MISMATCH'):verify_reusable_family(p,rp,'f',map(str,range(90)),h)

def test_sealed_packaging_restores_exact_committed_bytes_and_keeps_truncation(tmp_path):
    from scripts.confirmation_provenance import sealed_delivery_entries
    from evidence_platform.protocol_r3.durable_delivery import commit_delivery,package_verified,verify_delivery
    stage=tmp_path/'stage';stage.mkdir();raw,terminal_hash=valid_event_bytes();log=stage/'report.jsonl';log.write_bytes(raw);rp=stage/'report.json'
    report={'log_sha256':hashlib.sha256(raw).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':terminal_hash}}}
    commit_delivery(log,rp,report);log.write_bytes(raw[:7])
    entries=sealed_delivery_entries(stage)
    assert log.read_bytes()==raw[:7] and entries['report.jsonl'].read_bytes()==raw
    assert entries['transport_originals/report.jsonl.original-evidence'].read_bytes()==raw[:7]
    archive=tmp_path/'raw.zip';package_verified(archive,entries)
    with zipfile.ZipFile(archive) as z:z.extractall(tmp_path/'restored')
    assert verify_delivery(tmp_path/'restored/report.json')['status']=='VERIFIED_TERMINAL'

def test_sealed_object_corruption_is_never_repaired_by_inventing_data(tmp_path):
    from scripts.confirmation_provenance import sealed_delivery_entries
    from evidence_platform.protocol_r3.durable_delivery import commit_delivery
    stage=tmp_path/'stage';stage.mkdir();raw,terminal_hash=valid_event_bytes();log=stage/'report.jsonl';log.write_bytes(raw);rp=stage/'report.json';commit_delivery(log,rp,{'log_sha256':hashlib.sha256(raw).hexdigest(),'checkpoints':{'terminal':{'count':1,'hash':terminal_hash}}})
    mf=rp.with_name(rp.name+'.delivery')/'manifest.json';m=json.loads(mf.read_text());obj=mf.parent/m['artifacts']['events.jsonl']['object'];obj.chmod(0o600);obj.write_bytes(b'corrupt')
    with pytest.raises(ValueError,match='SEALED_OBJECT_CHANGED'):sealed_delivery_entries(stage)

def test_fingerprint_ignores_ids_order_duplicates_but_not_endpoints_or_direction():
    e=[('A','X'),('X','Y'),('Y','Z'),('X','Z')]
    assert canonical(e,'A','Z')==canonical([('b','c'),('s','b'),('b','t'),('c','t'),('c','t')],'s','t')
    assert canonical(e,'A','Z')!=canonical(e,'Z','A')

def test_inventory_missing_hash_and_escape_fail_closed(tmp_path):
    p=tmp_path/'a';p.write_text('original');h=hashlib.sha256(p.read_bytes()).hexdigest()
    assert verify_inventory(tmp_path,{'a':h})
    with pytest.raises(ValueError,match='MISSING'):verify_inventory(tmp_path,{'missing':h})
    with pytest.raises(ValueError,match='HASH'):verify_inventory(tmp_path,{'a':'0'*64})
    with pytest.raises(ValueError,match='PATH'):verify_inventory(tmp_path,{'../a':h})
    with pytest.raises(ValueError,match='EMPTY'):verify_inventory(tmp_path,{})

def test_restore_is_atomic_and_preserves_failed_stage(tmp_path):
    p=tmp_path/'a.zip'
    with zipfile.ZipFile(p,'w') as z:z.writestr('FAMILIES.json','[]')
    h=hashlib.sha256(p.read_bytes()).hexdigest()
    with pytest.raises(ValueError,match='MISSING'):restore_zip(p,tmp_path/'bad',h,{'TRUTH.json':'0'*64})
    assert not (tmp_path/'bad').exists() and (tmp_path/'bad.pending/FAMILIES.json').exists()
    dest=restore_zip(p,tmp_path/'good',h,{'FAMILIES.json':hashlib.sha256(b'[]').hexdigest()})
    with pytest.raises(ValueError,match='NO_OVERWRITE'):restore_zip(p,dest,h,{})

def test_bindings_reject_family_leak_and_missing_truth():
    fs=[{'family_id':'f'}];ts=[{'family_id':'f','task_id':'a','split':'dev'}]
    assert validate_family_binding(ts,fs,{'a':{}})
    with pytest.raises(ValueError,match='MISSING_TRUTH'):validate_family_binding(ts,fs,{})
    with pytest.raises(ValueError,match='FAMILY_SPLIT'):validate_family_binding(ts+[{'family_id':'f','task_id':'b','split':'heldout'}],fs,{'a':{},'b':{}})
