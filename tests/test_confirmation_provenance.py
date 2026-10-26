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
