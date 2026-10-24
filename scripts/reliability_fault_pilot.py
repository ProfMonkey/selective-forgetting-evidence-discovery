"""Two bounded real MemoryError development cases, never kernel/global OOM.

64 MiB child address-space fault stimulus is below the authorized 2 GiB ceiling;
it is NOT a proposed benchmark memory threshold. No models/network/GPU.
"""
from pathlib import Path
import sys,os,json,time,subprocess,resource,argparse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from evidence_platform.protocol_r3.core import Fact,digest
from evidence_platform.protocol_r3.access import ExposureGate,encode
from evidence_platform.protocol_r3.reliability import score_run,Phase,audit_stage_logs

def child(phase,out):
    import sqlite3
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:2])
    resource.setrlimit(resource.RLIMIT_AS,(64*1024**2,64*1024**2))
    resource.setrlimit(resource.RLIMIT_CPU,(10,10))
    def audit(event,args):
        if event in ('socket.connect','subprocess.Popen'):raise RuntimeError('EXTERNAL_EXECUTION_DISABLED')
    sys.addaudithook(audit)
    db=sqlite3.connect(':memory:');db.execute('CREATE TABLE bodies(mid TEXT PRIMARY KEY,text TEXT)');db.execute('CREATE VIRTUAL TABLE docs USING fts5(mid UNINDEXED,text)')
    f=Fact('devA','r','devB');text=encode([f]);db.execute('INSERT INTO bodies VALUES(?,?)',('dev-record',text));db.execute('INSERT INTO docs VALUES(?,?)',('dev-record',text))
    gate=ExposureGate(db,4,out/'events.jsonl');gate.search('devA');gate.open('dev-record');seal=None
    if phase=='assembly':
        gate.seal(['dev-record']);seal={'count':len(gate.events),'hash':gate.sealed}
        print(json.dumps({'trusted_runner_seal':seal}),flush=True)
    try:
        allocation=bytearray(128*1024**2)
        raise RuntimeError('FAULT_NOT_TRIGGERED')
    except MemoryError:
        gate.event('technical_failure',exception_type='MemoryError',classification='TECH_ERROR_OOM')
        terminal={'count':len(gate.events),'hash':gate.events[-1]['hash']}
        print(json.dumps({'phase':phase,'exception':'MemoryError','seal':seal,'terminal':terminal,
                          'unique_opened':len(gate.opened),'rss_high_water_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}),flush=True)
        return 42

def main():
    p=argparse.ArgumentParser();p.add_argument('--child',choices=['acquisition','assembly']);p.add_argument('--output',required=True);a=p.parse_args();out=Path(a.output)
    if a.child:return child(a.child,out)
    out.mkdir(parents=True,exist_ok=False);rows=[]
    for phase in ('acquisition','assembly'):
        dest=out/phase;dest.mkdir();start=time.monotonic()
        r=subprocess.run([sys.executable,__file__,'--child',phase,'--output',str(dest)],capture_output=True,text=True,timeout=15,
                         env={**os.environ,'OPENBLAS_NUM_THREADS':'2','OMP_NUM_THREADS':'2'})
        (dest/'stdout.txt').write_text(r.stdout);(dest/'stderr.txt').write_text(r.stderr)
        assert r.returncode==42,(phase,r.returncode,r.stderr)
        data=json.loads(r.stdout.splitlines()[-1]);assert data['exception']=='MemoryError'
        events=[json.loads(line) for line in (dest/'events.jsonl').read_text().splitlines()]
        audit=audit_stage_logs(events,data['seal'],data['terminal']);assert audit['terminal_checkpoint_verified']
        result=score_run(1.,0.,phase1=Phase('TECH_ERROR_OOM') if phase=='acquisition' else Phase(),
                         phase2=Phase('TECH_ERROR_OOM') if phase=='assembly' else Phase(),
                         phase1_seal_independently_trusted=bool(data['seal'] and audit['acquisition_log_trusted']))
        assert result['adjusted']==({'search':0.,'proof':0.} if phase=='acquisition' else {'search':1.,'proof':0.})
        rows.append({'phase':phase,'child_exit_code':r.returncode,'fault':'confirmed Python MemoryError under per-child RLIMIT_AS',
                     'fault_stimulus_address_space_bytes':64*1024**2,'allocation_attempt_bytes':128*1024**2,
                     'kernel_oom':False,'elapsed_seconds':time.monotonic()-start,'observations':data,
                     'stage_log_audit':audit,'score':result})
    result={'scope':'DEVELOPMENT_FAULT_INJECTION_ONLY','cases':rows,'model_calls':0,'formal_test':False,
            'limitations':['not CUDA OOM','not kernel OOM-kill','not physical RAM exhaustion','not disk-service failure','not hostile-worker checkpoint security']}
    (out/'report.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));return 0

if __name__=='__main__':sys.exit(main())
