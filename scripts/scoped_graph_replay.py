"""Independent scalar replay; memoize immutable evaluator references per task.
No changes to search/assembly/runtime truth. Cache only avoids 45 repeated
exhaustive enumerations of the same frozen task during post-run audit.
"""
import sys,json,hashlib,sqlite3
from types import SimpleNamespace
from pathlib import Path
import scoped_graph_execution as checked
original=checked.load_reference
cache={}
def reference(task,truth,groups):
 key=task['task_id']
 if key not in cache:cache[key]=original(task,truth,groups)
 return cache[key]
checked.load_reference=reference
def portable_connection(out):
 manifest=json.loads((out/'FROZEN_MANIFEST.json').read_text())
 pin=json.loads((out/'FROZEN_MANIFEST.sha256.json').read_text())
 if hashlib.sha256((out/'FROZEN_MANIFEST.json').read_bytes()).hexdigest()!=pin['sha256']:raise ValueError('MANIFEST_HASH')
 payload=out/'heldout.sqlite'
 if hashlib.sha256(payload.read_bytes()).hexdigest()!=manifest['corpora']['heldout']['sha256']:raise ValueError('RELOCATED_DATA_HASH')
 old_uri='file:'+manifest['corpora']['heldout']['path']+'?mode=ro'
 def connect(database,**kwargs):
  if database!=old_uri or kwargs!={'uri':True}:raise ValueError('READ_ONLY_PINNED_CORPUS_REQUIRED')
  return sqlite3.connect('file:'+str(payload.resolve())+'?mode=ro',uri=True)
 return connect
if __name__=='__main__':
 out=Path(sys.argv[1]).resolve()
 checked.sqlite3=SimpleNamespace(connect=portable_connection(out))
 checked.replay(out)
