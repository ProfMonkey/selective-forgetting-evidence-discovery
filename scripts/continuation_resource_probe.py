"""Sample only this experiment's active native workers; not per-cell peak claims."""
from pathlib import Path
import json,time,os
R=Path(__file__).resolve().parents[1];out=R/'artifacts/continuation-20261025/RESOURCE_SAMPLES.jsonl';rows=[]
for p in Path('/proc').glob('[0-9]*/cmdline'):
 try:
  argv=p.read_bytes().split(b'\0')
  if len(argv)<4 or not argv[1].endswith(b'scripts/continuation_native.py') or argv[2]!=b'formal':continue
  status={line.split(':',1)[0]:line.split(':',1)[1].strip() for line in (p.parent/'status').read_text().splitlines() if ':' in line};stats=(p.parent/'stat').read_text().rsplit(') ',1)[1].split();io={line.split(':')[0]:int(line.split(':')[1]) for line in (p.parent/'io').read_text().splitlines()};rows.append({'utc_epoch':time.time(),'pid':int(p.parent.name),'worker':argv[3].decode(),'VmHWM_kB':status.get('VmHWM'),'VmRSS_kB':status.get('VmRSS'),'user_cpu_seconds':int(stats[11])/os.sysconf('SC_CLK_TCK'),'system_cpu_seconds':int(stats[12])/os.sysconf('SC_CLK_TCK'),'io':io,'scope':'process lifetime high-water so far; shared cold-start+all tasks, not per-task RSS'})
 except (OSError,ValueError):continue
with out.open('a') as f:
 for row in rows:f.write(json.dumps(row)+'\n')
print(json.dumps(rows))
