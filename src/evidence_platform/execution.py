"""Parent-owned access, independent subprocess per task, append-only run directory."""
import json
import multiprocessing as mp
import os
import platform
import subprocess
import sys
import time
import uuid
import sqlite3
from datetime import datetime,timezone
from pathlib import Path
from .contracts.schemas import MethodOutput,TaskRunLog,RunManifest,VerificationResult
from .contracts.constants import VERSIONS,Status,ProtocolError
from .contracts.access_protocol import AccessGate,BudgetExceeded,IllegalAccess
from .contracts.metric_definitions import evidence_recall,scored_verification
from .config import load_frozen
from .generator import validate
from .storage import ShardedMemoryStore
from .index import DiskRetrievalIndex
from .worker import worker_main
from .methods.dummy import DummySearchMethod
from .verifier import StructuralVerifier
from .util import canonical,file_hash,digest,atomic_json,read_json

def utc():return datetime.now(timezone.utc).isoformat()
def source_hash():
    base=Path(__file__).parent
    return digest({str(p.relative_to(base)):file_hash(p) for p in sorted(base.rglob('*.py'))})
def git_commit():
    try:return subprocess.check_output(['git','rev-parse','HEAD'],text=True,stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError):return 'unavailable'

def execute_task(task,truth,store,index,budget,seed,timeout_ms,event_sink,query_limit_count=100,method_factory=DummySearchMethod):
    gate=AccessGate(task.task_id,store,index,budget,event_sink,query_limit_count)
    context=mp.get_context('spawn'); parent,child=context.Pipe()
    process=context.Process(target=worker_main,args=(child,task.to_dict(),seed,budget,gate.token,method_factory))
    started=time.perf_counter();status=Status.COMPLETED; raw=[]; candidates=[];error='';peak=0
    process.start();child.close()
    try:
        while True:
            remaining=timeout_ms/1000-(time.perf_counter()-started)
            if remaining<=0:status=Status.TIMEOUT;error='WALL_TIMEOUT';break
            if not parent.poll(min(remaining,0.05)):
                if not process.is_alive():status=Status.CRASH;error='WORKER_EXIT';break
                continue
            try:message=parent.recv()
            except EOFError:status=Status.CRASH;error='WORKER_EOF';break
            if type(message) is not dict:gate.reject('IPC_MESSAGE')
            if 'output' in message:
                output=MethodOutput.from_dict(message['output']);raw=list(output.candidate_memory_ids)
                candidates=gate.audit(output);peak=message.get('peak_memory_bytes',0);break
            if 'worker_status' in message:
                status=Status.BUDGET if message['worker_status']=='budget_exhausted' and gate.denied else Status.CRASH
                error=message.get('error_code','');peak=message.get('peak_memory_bytes',0)
                if status==Status.BUDGET:candidates=list(gate.opened);raw=list(candidates)
                break
            if set(message)!={'token','operation','args'} or type(message['args']) is not dict:gate.reject('IPC_FIELDS')
            try:value=gate.request(message['token'],message['operation'],message['args']);parent.send({'value':value})
            except (BudgetExceeded,IllegalAccess,KeyError) as e:parent.send({'error':type(e).__name__})
    except IllegalAccess as e:status=Status.ILLEGAL;error=str(e)
    except ProtocolError as e:status=Status.ILLEGAL;error=str(e);gate.illegal=True;gate.event('illegal_access',error_code=error)
    except (OSError,EOFError) as e:status=Status.CRASH;error=type(e).__name__
    finally:
        if process.is_alive():process.terminate()
        process.join(timeout=2)
        if process.is_alive():process.kill();process.join()
        parent.close()
    if gate.illegal:status=Status.ILLEGAL
    elif gate.denied:status=Status.BUDGET if status==Status.COMPLETED else status
    verification=StructuralVerifier().verify([gate.opened[x] for x in candidates],truth)
    verification=scored_verification(verification,status)
    log=TaskRunLog(task.task_id,store.manifest.memory_count,seed,budget,str(status),list(gate.opened),candidates,raw,
        evidence_recall(gate.opened,truth,status),verification,gate.ledger,(time.perf_counter()-started)*1000,
        peak,truth.tags,truth.recoverable,error,truth)
    gate.event('task_end',status=str(status),verification=verification.to_dict(),elapsed_ms=log.elapsed_ms)
    return log

def run_experiment(frozen_file,datasets_root,output_root):
    config,cfg=load_frozen(frozen_file);root=Path(datasets_root);indexes={};stores={};hashes={};costs={}
    try:
        for scale in config.dataset_scales:
            folder=root/str(scale);validate(folder)
            indexes[scale]=DiskRetrievalIndex(folder,config.index_protocol);stores[scale]=ShardedMemoryStore(folder)
            hashes[str(scale)]=file_hash(folder/'dataset_manifest.json');costs[str(scale)]=json.dumps(read_json(folder/'index_manifest.json'),sort_keys=True)
        run_id=uuid.uuid4().hex;out=Path(output_root)/run_id;out.mkdir(parents=True,exist_ok=False)
        atomic_json(out/'frozen_config.json',read_json(frozen_file))
        schedule={str(s):stores[s].manifest.task_splits[config.task_split] for s in config.dataset_scales}
        atomic_json(out/'task_schedule.json',schedule)
        expected=sum(len(stores[s].manifest.task_splits[config.task_split])*len(config.open_budgets)*len(config.seeds) for s in config.dataset_scales)
        manifest=RunManifest(run_id,cfg,dict(VERSIONS),git_commit(),source_hash(),
            {'python':platform.python_version(),'os':platform.platform(),'machine':platform.machine(),'cpu_count':str(os.cpu_count()),'sqlite':sqlite3.sqlite_version,
             'dependency_versions':'stdlib runtime; pytest 8.3.5 test only','determinism':'per-record SHA256 and local seeded RNG; FTS stable ID tie break','physical_io_cache':'OS cache allowed uniformly; no method body/state reuse'},
            hashes,costs,utc(),'','running','cooperative_subprocess',False,expected,0)
        atomic_json(out/'run_manifest.json',manifest.to_dict())
        with (out/'tasks.jsonl').open('xb') as logs,(out/'events.jsonl').open('xb') as events:
            def sink(e):events.write(canonical(e));events.flush()
            for scale in config.dataset_scales:
                for budget in config.open_budgets:
                    for seed in config.seeds:
                        for task in stores[scale].tasks(config.task_split):
                            # Each task creates an entirely new gate and process.
                            truth=stores[scale].truth(task.task_id)
                            log=execute_task(task,truth,stores[scale],indexes[scale],budget,seed,config.timeout_ms,
                                lambda e:sink({**e,'dataset_scale_count':scale,'open_budget_count':budget,'seed':seed}),config.query_limit_count)
                            logs.write(canonical(log.to_dict()));logs.flush();manifest.actual_task_count+=1
        manifest.environment['task_schedule_sha256']=file_hash(out/'task_schedule.json')
        manifest.environment['tasks_sha256']=file_hash(out/'tasks.jsonl')
        manifest.environment['events_sha256']=file_hash(out/'events.jsonl')
        manifest.ended_utc=utc();manifest.status='completed' if manifest.actual_task_count==expected else 'incomplete'
        atomic_json(out/'run_manifest.json',manifest.to_dict())
        from .reporting import report
        report(out)
        return out
    finally:
        for x in indexes.values():x.close()
        for x in stores.values():x.close()
