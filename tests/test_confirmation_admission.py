from pathlib import Path
from dataclasses import asdict,replace
import pytest
from evidence_platform.protocol_r3.core import Fact,Rules,digest
from evidence_platform.protocol_r3.baselines import PublicInput
from evidence_platform.protocol_r3.scoped_formal import sha
from evidence_platform.protocol_r3.confirmation import validate_confirmation

@pytest.fixture
def binding(tmp_path):
    (tmp_path/'src').mkdir();p=tmp_path/'db';p.write_bytes(b'fixed corpus');g=Fact('A','link','Z');rules=Rules(frozenset({'link'}));pub=PublicInput('fresh','A reaches Z',('A','Z'));ref=dict(split='confirmation',records={'m':[g]},positive={'complete':True},negative={'complete':True});wire=dict(goals=[asdict(g)],query=pub.query,endpoints=list(pub.endpoints));body=dict(public=wire,records={'m':[asdict(g)]},rule_fingerprint=rules.fingerprint)
    m=dict(admission_version='unseen-structured-confirmation-1',admission_source_kind='AUTHORED_EXPLICIT_STRUCTURED_FACTS',plan=dict(authorization='USER_TASK_20261026',methods=['spindle'],K=[16],method_seed=0),source_hashes={},input_files={'db':sha(p)},admission_tasks={'fresh':dict(split='confirmation',complete=True,public_hash=digest(wire),task_hash=digest(body),data_path='db')},admission_rule_fingerprint=rules.fingerprint)
    ident=dict(protocol_hash=digest(m),data_hash=sha(p),task_id='fresh',method='spindle')
    return m,dict(root=tmp_path,public=pub,goals=[g],rules=rules,method='spindle',K=16,seed=0,data_path=p,reference=ref,identity=ident)

def test_accepts_new_bound_confirmation_and_preserves_original_split(binding):
    m,kw=binding;out=validate_confirmation(m,**kw);assert out['original_split']=='confirmation' and kw['reference']['split']=='confirmation'

@pytest.mark.parametrize('split',['development','heldout','calibration'])
def test_old_splits_cannot_be_relabelled_at_entry(binding,split):
    m,kw=binding;kw['reference']['split']=split
    with pytest.raises(PermissionError,match='SPLIT_BINDING'):validate_confirmation(m,**kw)

def test_data_source_and_contents_are_pinned(binding):
    m,kw=binding;kw['data_path'].write_bytes(b'changed')
    with pytest.raises(PermissionError,match='DATA_HASH'):validate_confirmation(m,**kw)

def test_public_input_change_is_rejected(binding):
    m,kw=binding;kw['public']=replace(kw['public'],query='Z reaches A')
    with pytest.raises(PermissionError,match='CONTENT_BINDING'):validate_confirmation(m,**kw)

def test_reference_mutation_is_rejected(binding):
    m,kw=binding;kw['reference']['records']['m']=[Fact('A','link','X')]
    with pytest.raises(PermissionError,match='CONTENT_BINDING'):validate_confirmation(m,**kw)

def test_source_or_unplanned_method_is_rejected(binding):
    m,kw=binding;(kw['root']/'src/changed.py').write_text('# changed')
    with pytest.raises(PermissionError,match='SOURCE_CHANGED'):validate_confirmation(m,**kw)
