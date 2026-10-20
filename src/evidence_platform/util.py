import hashlib
import json
import os
from pathlib import Path
from .contracts.constants import ProtocolError

def canonical(value): return (json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',',':'), allow_nan=False)+'\n').encode()
def digest(value): return hashlib.sha256(canonical(value)).hexdigest()
def file_hash(filename):
    h=hashlib.sha256()
    with open(filename,'rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()
def atomic_json(filename,value):
    filename=Path(filename); temp=filename.with_suffix(filename.suffix+'.tmp')
    with temp.open('wb') as f: f.write(canonical(value)); f.flush(); os.fsync(f.fileno())
    os.replace(temp,filename)
def read_json(filename):
    with open(filename,encoding='utf8') as f: return json.load(f)
def safe_file(root,name):
    if Path(name).name!=name: raise ProtocolError('UNSAFE_FILENAME')
    p=Path(root)/name
    if p.is_symlink(): raise ProtocolError('SYMLINK_FILE')
    return p
