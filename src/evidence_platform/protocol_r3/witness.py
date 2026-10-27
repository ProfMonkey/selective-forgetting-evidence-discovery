"""Trusted cooperative runner Ed25519 checkpoint, separate from method Port.
Public key MUST be pinned by the runner registry, never accepted from a method.
Not an OS sandbox against hostile same-process code.
"""
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey,Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from cryptography.exceptions import InvalidSignature
from .core import digest
from .reliability import audit_stage_logs

def audit_external(events,seal,terminal,*,trusted_public_key,expected_identity):
 def valid(cp,stage):
  if not isinstance(cp,dict):return False
  payload={k:v for k,v in cp.items() if k!='signature'}
  if payload.get('identity')!=expected_identity or payload.get('stage')!=stage or payload.get('version')!='runner-witness-1':return False
  count=cp.get('count')
  if type(count) is not int or not 1<=count<=len(events):return False
  try:Ed25519PublicKey.from_public_bytes(bytes.fromhex(trusted_public_key)).verify(bytes.fromhex(cp['signature']),digest(payload).encode())
  except (ValueError,KeyError,InvalidSignature):return False
  return cp.get('source_receipts_hash')==digest([e for e in events[:count] if e['kind'] in ('exposure','offline_summary_exposure')])
 return audit_stage_logs(events,seal if valid(seal,'acquisition') else None,terminal if valid(terminal,'terminal') else None)

class RunnerWitness:
 def __init__(self,identity):
  required={'run_id','task_id','method','config_hash','protocol_hash','data_hash'}
  if set(identity)!=required or not all(identity.values()):raise ValueError('RUN_BINDING')
  self.identity=dict(identity);self._key=Ed25519PrivateKey.generate()
  self.public_key=self._key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw).hex()
 def capture(self,gate,stage):
  if stage not in ('acquisition','terminal'):raise ValueError('CHECKPOINT_STAGE')
  if not gate.events or stage=='acquisition' and gate.events[-1]['kind']!='phase1_sealed':raise ValueError('SEAL_EVENT_REQUIRED')
  if hasattr(gate,'flush_checkpoint'):gate.flush_checkpoint()
  payload={'version':'runner-witness-1','identity':self.identity,'stage':stage,'count':len(gate.events),'hash':gate.events[-1]['hash'],
   'source_receipts_hash':digest([e for e in gate.events if e['kind'] in ('exposure','offline_summary_exposure')])}
  return {**payload,'signature':self._key.sign(digest(payload).encode()).hex()}
 def audit(self,events,seal,terminal):
  return audit_external(events,seal,terminal,trusted_public_key=self.public_key,expected_identity=self.identity)
