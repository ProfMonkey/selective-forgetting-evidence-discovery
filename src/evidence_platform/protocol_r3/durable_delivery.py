"""Exclusive durable transport with immutable copies and mandatory revalidation.
Transport integrity is distinct from research success, including signed failures.
"""
import os,json,hashlib,sqlite3,zipfile
from pathlib import Path
from .core import digest

def sha(b):return hashlib.sha256(b).hexdigest()
def syncdir(p):
 fd=os.open(str(p),os.O_RDONLY)
 try:os.fsync(fd)
 finally:os.close(fd)
def newfile(p,b):
 with Path(p).open('xb') as f:
  if f.write(b)!=len(b):raise OSError('SHORT_WRITE')
  f.flush();os.fsync(f.fileno())
 syncdir(Path(p).parent)
def verify_event_chain(events):
 previous='GENESIS'
 if not isinstance(events,list) or not events:raise ValueError('DELIVERY_EMPTY_LOG')
 for index,event in enumerate(events,1):
  if not isinstance(event,dict) or not {'seq','phase','kind','previous','hash'}<=set(event):raise ValueError('DELIVERY_EVENT_SCHEMA')
  body={k:v for k,v in event.items() if k!='hash'}
  if event.get('seq')!=index or event.get('previous')!=previous or digest(body)!=event.get('hash'):
   raise ValueError('DELIVERY_EVENT_CHAIN')
  previous=event['hash']
 return previous

def commit_delivery(log_path,report_path,report):
 log=Path(log_path);dest=Path(report_path)
 if dest.exists():raise FileExistsError('NO_HISTORY_OVERWRITE')
 raw=log.read_bytes()
 if sha(raw)!=report['log_sha256']:raise ValueError('DELIVERY_LOG_HASH')
 if not raw:raise ValueError('DELIVERY_EMPTY_LOG')
 if not raw.endswith(b'\n'):raise ValueError('DELIVERY_TERMINAL_INCOMPLETE')
 try:events=[json.loads(x) for x in raw.splitlines()]
 except (UnicodeError,ValueError,TypeError) as exc:raise ValueError('DELIVERY_EVENT_JSON') from exc
 terminal=report['checkpoints']['terminal']
 terminal_hash=verify_event_chain(events)
 canonical=b''.join((json.dumps(event,sort_keys=True)+'\n').encode('utf-8') for event in events)
 if raw!=canonical:raise ValueError('DELIVERY_NONCANONICAL_LOG')
 if len(events)!=terminal['count'] or terminal_hash!=terminal['hash']:raise ValueError('DELIVERY_TERMINAL_INCOMPLETE')
 # Legacy callers remain readable; new integrated runs have explicit run_terminal.
 if report.get('version','').startswith('integrated') and events[-1]['kind']!='run_terminal':raise ValueError('EXPLICIT_TERMINAL_REQUIRED')
 if report.get('version','').startswith('integrated'):
  from .core import digest
  if [p for e in events if e['kind']=='proof_submission' for p in e['proofs']]!=report['submitted_proofs']:raise ValueError('PROOF_BINDING')
  if events[-1]['proof_hash']!=digest(report['submitted_proofs']) or events[-1]['receipts_hash']!=digest(report['receipts']):raise ValueError('PROOF_TERMINAL_HASH')
 proofs={'submitted_proofs':report.get('submitted_proofs',[]),'receipts':report.get('receipts',[])}
 store=dest.with_name(dest.name+'.delivery');store.mkdir(exist_ok=False);objects=store/'objects';objects.mkdir();artifacts={}
 for name,data in [('events.jsonl',raw),('report.json',json.dumps(report,sort_keys=True).encode()),('proof.json',json.dumps(proofs,sort_keys=True).encode())]:
  h=sha(data);newfile(objects/h,data);(objects/h).chmod(0o400);artifacts[name]={'sha256':h,'bytes':len(data),'object':'objects/'+h}
  if name=='proof.json':newfile(store/name,data)
 manifest={'version':'delivery-2','live_log':str(log.resolve()),'live_report':str(dest.resolve()),'artifacts':artifacts,'identity':report.get('identity'),'research_success':report.get('output_complete_trusted',False)};mb=json.dumps(manifest,sort_keys=True).encode();newfile(store/'manifest.json',mb)
 db=sqlite3.connect(store/'ledger.sqlite')
 try:
  db.execute('PRAGMA synchronous=FULL');db.execute('CREATE TABLE state(status,manifest_hash)');db.execute('INSERT INTO state VALUES(?,?)',('PENDING',sha(mb)));db.commit()
  temp=dest.with_name(dest.name+'.pending');newfile(temp,json.dumps(report,sort_keys=True).encode());os.link(temp,dest);temp.unlink();syncdir(dest.parent)
  db.execute('UPDATE state SET status=?',('VERIFIED_TERMINAL',));db.commit()
 finally:db.close()
 result=verify_delivery(dest)
 if result['status']!='VERIFIED_TERMINAL':raise ValueError('DELIVERY_READBACK_FAILURE')
 return result

def verify_delivery(report_path):
 dest=Path(report_path);store=dest.with_name(dest.name+'.delivery');issues=[]
 try:
  mb=(store/'manifest.json').read_bytes();m=json.loads(mb);db=sqlite3.connect('file:'+str((store/'ledger.sqlite').resolve())+'?mode=ro',uri=True)
  try:state=db.execute('SELECT status,manifest_hash FROM state').fetchone()
  finally:db.close()
  if state!=('VERIFIED_TERMINAL',sha(mb)):issues.append('LEDGER_MANIFEST_CONFLICT')
  for n,a in m['artifacts'].items():
   paths=[store/a['object']]+([dest.parent/Path(m['live_log']).name] if n=='events.jsonl' else [dest] if n=='report.json' else [store/n])
   for p in paths:
    if not p.is_file() or p.stat().st_size!=a['bytes'] or sha(p.read_bytes())!=a['sha256']:issues.append('MISSING_OR_CHANGED:'+str(p))
 except Exception as e:issues.append(repr(e))
 return {'status':'INCOMPLETE' if issues else 'VERIFIED_TERMINAL','issues':issues,'report_path':str(dest),'transport_only':True}

def package_verified(destination,entries):
 dest=Path(destination);pending=dest.with_name(dest.name+'.pending');expected={}
 if dest.exists():raise FileExistsError('NO_ARCHIVE_OVERWRITE')
 with zipfile.ZipFile(pending,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
  for n,p in entries.items():data=Path(p).read_bytes();expected[n]=sha(data);z.writestr(n,data)
 with pending.open('rb') as f:os.fsync(f.fileno())
 with zipfile.ZipFile(pending) as z:
  if z.testzip() is not None:raise ValueError('ARCHIVE_CRC')
  if set(z.namelist())!=set(expected):raise ValueError('ARCHIVE_MEMBER_SET')
  for n,h in expected.items():
   if sha(z.read(n))!=h:raise ValueError('ARCHIVE_BYTES:'+n)
 os.link(pending,dest);pending.unlink();syncdir(dest.parent)
 return {'status':'VERIFIED_ARCHIVE','sha256':sha(dest.read_bytes()),'files':len(expected),'bytes':dest.stat().st_size}
