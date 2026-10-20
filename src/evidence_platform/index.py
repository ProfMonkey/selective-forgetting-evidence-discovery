"""Fixed disk FTS5 index over public text only. No truth-dependent ranking."""
import json
import re
import sqlite3
import time
from pathlib import Path
from .persistence import diagnose_build
from .contracts.schemas import IndexProtocol,DatasetManifest,MemoryRecord
from .contracts.constants import VERSIONS, ProtocolError
from .util import file_hash,read_json,atomic_json,digest
from .storage import build_lookup

@diagnose_build
def build_index(root,protocol=None):
    root=Path(root); protocol=protocol or IndexProtocol(); start=time.perf_counter()
    filename=root/'retrieval.sqlite.tmp'
    if filename.exists(): raise ProtocolError('PARTIAL_INDEX_EXISTS')
    build_lookup(root)
    # Exclusive creation closes the race between exists() and sqlite connect().
    # Keep a partially written database on failure for forensic inspection.
    try:
        with filename.open('xb'): pass
    except FileExistsError as exc:
        raise ProtocolError('PARTIAL_INDEX_EXISTS') from exc
    db=sqlite3.connect(filename)
    initial_identity=(filename.stat().st_dev,filename.stat().st_ino)
    try:
        db.execute('CREATE VIRTUAL TABLE docs USING fts5(memory_id UNINDEXED,text,tokenize="unicode61")')
        manifest=DatasetManifest.from_dict(read_json(root/'dataset_manifest.json'))
        for s in manifest.shards:
            with (root/s.filename).open() as f:
                for line in f:
                    row=MemoryRecord.from_dict(json.loads(line)); db.execute('INSERT INTO docs(memory_id,text) VALUES(?,?)',(row.memory_id,row.text))
            db.commit()
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ProtocolError('SQLITE_INTEGRITY')
    finally:db.close()
    if (filename.stat().st_dev,filename.stat().st_ino)!=initial_identity:raise ProtocolError('SQLITE_FILE_REPLACED')
    filename.replace(root/'retrieval.sqlite')
    meta={'index_version':VERSIONS['index'],'dataset_manifest_sha256':file_hash(root/'dataset_manifest.json'),
          'protocol':protocol.to_dict(),'build_elapsed_ms':(time.perf_counter()-start)*1000,
          'index_disk_bytes':(root/'retrieval.sqlite').stat().st_size,
          'lookup_disk_bytes':(root/'lookup.sqlite').stat().st_size,
          'retrieval_sha256':file_hash(root/'retrieval.sqlite'),'lookup_sha256':file_hash(root/'lookup.sqlite'),
          'build_peak_memory_bytes':peak_memory_bytes(),'model_call_count':0,'preprocessing_test_tasks_visible':False,
          'parameters':{'tokenizer':'unicode61','ranking':'fts5_bm25_ascending_then_memory_id','query':'OR tokens','sqlite_version':sqlite3.sqlite_version}}
    atomic_json(root/'index_manifest.json',meta); return meta

def peak_memory_bytes():
    try:
        import resource,sys
        return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*(1 if sys.platform=='darwin' else 1024)
    except ImportError: return 0

class DiskRetrievalIndex:
    def __init__(self,root,protocol=None,*,verify=True):
        self.root=Path(root); self.protocol=protocol or IndexProtocol()
        meta=read_json(self.root/'index_manifest.json')
        if meta['index_version']!=VERSIONS['index'] or meta['protocol']!=self.protocol.to_dict() or meta['dataset_manifest_sha256']!=file_hash(self.root/'dataset_manifest.json'): raise ProtocolError('INDEX_MANIFEST')
        for field,name in ([('retrieval_sha256','retrieval.sqlite'),('lookup_sha256','lookup.sqlite')] if verify else []):
            if file_hash(self.root/name)!=meta[field]: raise ProtocolError('INDEX_HASH')
        self.db=sqlite3.connect(self.root/'retrieval.sqlite');self.db.execute('PRAGMA query_only=ON')
    def search(self,query,limit,offset=0):
        if type(query) is not str or not 0<len(query)<=2048 or type(limit) is not int or not 1<=limit<=self.protocol.max_page_count or type(offset) is not int or not 0<=offset<=self.protocol.max_offset_count: raise ProtocolError('QUERY_LIMIT')
        tokens=re.findall(r'\w+',query)[:32]
        if not tokens:return []
        match=' OR '.join('"'+t+'"' for t in tokens)
        return [{'memory_id':mid,'retrieval_score':float(-rank)} for mid,rank in self.db.execute('SELECT memory_id,bm25(docs) AS r FROM docs WHERE docs MATCH ? ORDER BY r,memory_id LIMIT ? OFFSET ?',(match,limit,offset))]
    def close(self):self.db.close()
