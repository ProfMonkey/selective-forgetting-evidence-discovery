"""Prospective durable local delivery. Mitigation, not proof of remote FS repair."""
import os,json,hashlib
from pathlib import Path

def commit_delivery(log_path,report_path,report):
 log=Path(log_path);dest=Path(report_path)
 if dest.exists():raise FileExistsError('NO_HISTORY_OVERWRITE')
 with log.open('rb') as f:os.fsync(f.fileno());raw=f.read()
 if hashlib.sha256(raw).hexdigest()!=report['log_sha256']:raise ValueError('DELIVERY_LOG_HASH')
 events=[json.loads(x) for x in raw.splitlines()]
 terminal=report['checkpoints']['terminal']
 if len(events)!=terminal['count'] or events[-1]['hash']!=terminal['hash']:raise ValueError('DELIVERY_TERMINAL_INCOMPLETE')
 tmp=dest.with_name(dest.name+'.pending')
 with tmp.open('x') as f:json.dump(report,f);f.flush();os.fsync(f.fileno())
 os.replace(tmp,dest)
 fd=os.open(str(dest.parent),os.O_RDONLY)
 try:os.fsync(fd)
 finally:os.close(fd)
 return {'log_sha256':report['log_sha256'],'report_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'status':'LOCAL_DURABLE_DELIVERY_CHECKED','root_cause_of_prior_truncation':'NOT_ESTABLISHED'}
