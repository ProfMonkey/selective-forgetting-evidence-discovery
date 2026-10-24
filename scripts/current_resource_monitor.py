from pathlib import Path
import json,time,os,platform
R=Path(__file__).resolve().parents[1];A=R/'artifacts/recovery-current-20261024';E=R/'evidence/recovery-current-20261024';peaks={};samples=[];env={'platform':platform.platform(),'cpu_max':Path('/sys/fs/cgroup/cpu.max').read_text(),'memory_max':Path('/sys/fs/cgroup/memory.max').read_text(),'phase':'monitor initiated during matrix; per-process VmHWM includes earlier lifetime, cgroup samples do not recover earlier peak','cold_start':'not independently benchmarked; shared warm SQLite and rotated methods, no speed-superiority inference'};(A/'RESOURCE_ENVIRONMENT.json').write_text(json.dumps(env,indent=2))
while True:
 for p in Path('/proc').glob('[0-9]*/cmdline'):
  try:
   args=p.read_bytes().split(bytes([0]))
   if len(args)>2 and args[1].endswith(b'current_matrix.py'):
    status=(p.parent/'status').read_text();h=next((int(x.split()[1])*1024 for x in status.splitlines() if x.startswith('VmHWM:')),None);peaks[p.parent.name]={'argv':[a.decode(errors='replace') for a in args if a],'peak_rss_bytes':h}
  except (OSError,ValueError):pass
 v=os.statvfs(R);row={'unix_time':time.time(),'memory_current':int(Path('/sys/fs/cgroup/memory.current').read_text()),'memory_events':Path('/sys/fs/cgroup/memory.events').read_text(),'disk_available':v.f_bavail*v.f_frsize}
 with (E/'RESOURCE_SAMPLES.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
 (A/'WORKER_PROCESS_PEAKS.json').write_text(json.dumps(peaks,indent=2))
 if len(list(A.glob('heldout-worker-*/STATUS.json')))==8:break
 time.sleep(10)
