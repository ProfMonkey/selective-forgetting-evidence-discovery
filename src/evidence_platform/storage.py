"""Disk-backed exact ID and on-demand truth lookup; bounded batch ingestion."""
import json
import sqlite3
import time
from pathlib import Path
from .persistence import diagnose_build
from .generator import validate
from .contracts.schemas import MemoryRecord, DatasetManifest, PublicTaskView, HiddenTaskTruth
from .contracts.constants import VERSIONS, ProtocolError
from .util import read_json,file_hash,atomic_json,canonical,digest

class ShardedMemoryStore:
    def __init__(self,root):
        self.root=Path(root); self.manifest=DatasetManifest.from_dict(read_json(self.root/'dataset_manifest.json'))
        self.db=sqlite3.connect(self.root/'lookup.sqlite'); self.db.execute('PRAGMA query_only=ON')
    def has(self,memory_id):
        """Existence-only check; never retrieve an unopened memory body."""
        return self.db.execute('SELECT 1 FROM locations WHERE memory_id=?',(memory_id,)).fetchone() is not None
    def get(self,memory_id):
        row=self.db.execute('SELECT shard,offset_bytes,length_bytes FROM locations WHERE memory_id=?',(memory_id,)).fetchone()
        if row is None: raise KeyError(memory_id)
        name,offset,length=row
        with (self.root/name).open('rb') as f: f.seek(offset); value=json.loads(f.read(length))
        return MemoryRecord.from_dict(value)
    def bind_candidate_evidence(self,memory_ids):
        """Return the canonical, serializable source records for submitted C IDs.

        Both execution and independent replay call this method.  It deliberately
        rebuilds records from their two public corpus fields, so dataclass or
        deserialization implementation details cannot make the same source
        evidence appear unequal across process boundaries.
        """
        return [MemoryRecord(record.memory_id, record.text) for record in
                (self.get(memory_id) for memory_id in memory_ids)]
    def tasks(self,split):
        for row in self.db.execute('SELECT public_json FROM tasks WHERE split=? ORDER BY task_id',(split,)):
            yield PublicTaskView.from_dict(json.loads(row[0]))
    def truth(self,task_id):
        row=self.db.execute('SELECT truth_json FROM tasks WHERE task_id=?',(task_id,)).fetchone()
        if row is None: raise KeyError(task_id)
        return HiddenTaskTruth.from_dict(json.loads(row[0]))
    def close(self): self.db.close()

@diagnose_build
def build_lookup(root):
    root=Path(root); validate(root); temp=root/'lookup.sqlite.tmp'
    if temp.exists(): raise ProtocolError('PARTIAL_LOOKUP_EXISTS')
    try:
        with temp.open('xb'): pass
    except FileExistsError as exc:
        raise ProtocolError('PARTIAL_LOOKUP_EXISTS') from exc
    db=sqlite3.connect(temp)
    initial_identity=(temp.stat().st_dev,temp.stat().st_ino)
    try:
        db.executescript('CREATE TABLE locations(memory_id TEXT PRIMARY KEY,shard TEXT,offset_bytes INTEGER,length_bytes INTEGER); CREATE TABLE tasks(task_id TEXT PRIMARY KEY,split TEXT,public_json TEXT,truth_json TEXT);')
        m=DatasetManifest.from_dict(read_json(root/'dataset_manifest.json'))
        for s in m.shards:
            with (root/s.filename).open('rb') as f:
                while True:
                    offset=f.tell(); line=f.readline()
                    if not line: break
                    row=MemoryRecord.from_dict(json.loads(line))
                    db.execute('INSERT INTO locations VALUES(?,?,?,?)',(row.memory_id,s.filename,offset,len(line)))
            db.commit()
        with (root/'tasks.jsonl').open(encoding='utf-8') as p,(root/'truth.jsonl').open(encoding='utf-8') as h:
            for pub,truth in zip(p,h):
                v=json.loads(pub); db.execute('INSERT INTO tasks VALUES(?,?,?,?)',(v['public']['task_id'],v['split'],json.dumps(v['public']),truth))
        db.commit()
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ProtocolError('SQLITE_INTEGRITY')
    finally:db.close()
    if (temp.stat().st_dev,temp.stat().st_ino)!=initial_identity:raise ProtocolError('SQLITE_FILE_REPLACED')
    temp.replace(root/'lookup.sqlite')
