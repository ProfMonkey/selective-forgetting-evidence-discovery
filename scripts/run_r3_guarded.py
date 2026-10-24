"""Approved development envelope only. stdlib, Linux, no network/model calls."""
from pathlib import Path
import subprocess,os,resource,time,json,signal,sys
LIMIT=2*1024**3

def child_limits():
 resource.setrlimit(resource.RLIMIT_AS,(LIMIT,LIMIT))
 resource.setrlimit(resource.RLIMIT_CPU,(600,600))
 allowed=sorted(os.sched_getaffinity(0))[:2];os.sched_setaffinity(0,allowed)

if __name__=='__main__':
 out=Path(os.environ.get('R3_OUTPUT_DIR','artifacts/r3-development'));out.mkdir(parents=True,exist_ok=True)
 env={**os.environ,'PYTHONPATH':'src','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2','MKL_NUM_THREADS':'2'}
 start=time.monotonic();peak=0;reason='COMPLETED'
 with (out/'worker.stdout.txt').open('w') as stdout,(out/'worker.stderr.txt').open('w') as stderr:
  p=subprocess.Popen([sys.executable,'scripts/r3_development.py'],env=env,stdout=stdout,stderr=stderr,preexec_fn=child_limits,start_new_session=True)
  while p.poll() is None:
   if time.monotonic()-start>600:reason='BATCH_TIME_LIMIT';os.killpg(p.pid,signal.SIGKILL);break
   try:
    status=Path(f'/proc/{p.pid}/status').read_text()
    rss=next(int(l.split()[1])*1024 for l in status.splitlines() if l.startswith('VmRSS:'));peak=max(peak,rss)
    children=Path(f'/proc/{p.pid}/task/{p.pid}/children').read_text().strip()
    if children:reason='UNEXPECTED_CHILD_PROCESS';os.killpg(p.pid,signal.SIGKILL);break
   except (FileNotFoundError,StopIteration,ProcessLookupError):pass
   if peak>LIMIT:reason='PROCESS_TREE_MEMORY_LIMIT';os.killpg(p.pid,signal.SIGKILL);break
   if sum(f.stat().st_size for f in out.rglob('*') if f.is_file())>LIMIT:reason='DISK_LIMIT';os.killpg(p.pid,signal.SIGKILL);break
   time.sleep(.05)
  code=p.wait()
 if code and reason=='COMPLETED':reason='WORKER_FAILED'
 child_peak=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss*1024
 info={'process_tree_peak_rss_bytes':max(peak,child_peak),'child_process_high_water_rss_bytes':child_peak,'exit_code':code,'stop_reason':reason,'supervised_seconds':time.monotonic()-start,'sampled_process_tree_peak_rss_bytes':peak,'memory_address_space_limit_bytes':LIMIT,'working_disk_limit_bytes':LIMIT,'cpu_threads':2,'concurrent_workers':1,'unexpected_child_policy':'kill','batch_wall_limit_seconds':600}
 (out/'supervisor.json').write_text(json.dumps(info,indent=2));print(json.dumps(info,indent=2))
 sys.exit(code if code>0 else (1 if code or reason!='COMPLETED' else 0))
