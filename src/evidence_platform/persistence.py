"""Failure evidence, without retries or replacement of partial experiment outputs."""
import functools
import os
import uuid
from pathlib import Path
from datetime import datetime,timezone
from .util import atomic_json

def path_state(path):
    path=Path(path)
    try:
        s=path.stat()
        return {'path':str(path.absolute()),'exists':True,'device':s.st_dev,'inode':s.st_ino,'mode':oct(s.st_mode),'uid':s.st_uid,'size_bytes':s.st_size,'writable_probe':os.access(path,os.W_OK)}
    except OSError as exc:return {'path':str(path.absolute()),'exists':False,'stat_error':repr(exc)}

def save_failure(folder,operation,exc,paths,filename='failure.json'):
    """Best effort: a wholly unwritable filesystem cannot guarantee diagnostics."""
    value={'operation':operation,'utc':datetime.now(timezone.utc).isoformat(),'exception_type':type(exc).__name__,'message':str(exc),'sqlite_errorcode':getattr(exc,'sqlite_errorcode',None),'sqlite_errorname':getattr(exc,'sqlite_errorname',None),'paths':[path_state(p) for p in paths],'root_cause':'not inferred from exception alone','retry_performed':False}
    try:atomic_json(Path(folder)/filename,value)
    except OSError as diagnostic_error:
        exc.add_note('Failure diagnostic could not be persisted: '+repr(diagnostic_error))
    return value

def diagnose_build(function):
    @functools.wraps(function)
    def wrapped(root,*args,**kwargs):
        try:return function(root,*args,**kwargs)
        except BaseException as exc:
            root=Path(root)
            save_failure(root,function.__name__,exc,[root,root/'lookup.sqlite.tmp',root/'retrieval.sqlite.tmp'],f'{function.__name__}-failure-{uuid.uuid4().hex}.json')
            raise
    return wrapped
