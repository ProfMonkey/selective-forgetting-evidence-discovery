"""Parent-owned access, independent subprocess per task, append-only run directory."""
import json
import hashlib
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
from .contracts.metric_definitions import (opened_evidence_recall, submitted_candidate_recall,
    submitted_candidate_precision, complete_support_set_recall, scored_verification)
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

def execute_task(task,truth,store,index,budget,seed,timeout_ms,event_sink,query_limit_count=100,
                 method_factory=None,method_identity=None,backend_factory=None):
    from .contracts.schemas import MethodIdentity
    from .contracts.access_protocol import ResourceLimit
    from .contracts.constants import CLEANUP_GRACE_MS
    from .methods.registry import resolve
    from .transport import Channel,FrameLimit
    from .io_service import IOClient,service_main,open_backends
    import socket
    identity=method_identity or (MethodIdentity(method_factory.__name__,'test-only',{}) if method_factory else resolve('DummySearchMethod','1.0.0',{})[0])
    if method_factory is None:
        verified,_=resolve(identity.name,identity.version,identity.parameters)
        if verified!=identity:raise ProtocolError('METHOD_IDENTITY')
    context=mp.get_context('spawn');started=time.monotonic();deadline=started+timeout_ms/1000
    parent_socket,child_socket=socket.socketpair();io_parent,io_child=socket.socketpair()
    parent=Channel(parent_socket,deadline);io_channel=Channel(io_parent,deadline)
    io=IOClient(io_channel,index.protocol)
    gate=AccessGate(task.task_id,io,io,budget,event_sink,query_limit_count)
    process=context.Process(target=worker_main,args=(child_socket,task.to_dict(),seed,budget,gate.token,deadline,identity.to_dict(),method_factory))
    service=context.Process(target=service_main,args=(io_child,str(store.root),index.protocol.to_dict(),deadline,backend_factory or open_backends))
    status=Status.COMPLETED;raw=[];error='';peak=0;started_processes=[];search_diagnostics={}
    gate.event('task_start',method_identity=identity.to_dict(),timeout_ms=timeout_ms)
    try:
        service.start();started_processes.append(service);io_child.close()
        process.start();started_processes.append(process);child_socket.close()
        if io_channel.receive()!={'ready':True}:raise ProtocolError('IO_STARTUP')
        while True:
            message=parent.receive()
            if 'output' in message:
                if set(message)!={'output','method_identity','peak_memory_bytes'} or message['method_identity']!=identity.to_dict():gate.reject('EXECUTED_METHOD_IDENTITY')
                output=MethodOutput.from_dict(message['output']);raw=list(output.candidate_memory_ids)
                search_diagnostics=output.search_diagnostics
                gate.audit(output);peak=message['peak_memory_bytes'];break
            if 'worker_status' in message:
                declared=message['worker_status'];peak=message.get('peak_memory_bytes',0);error=message.get('error_code','')
                status=Status.BUDGET if declared=='budget_exhausted' and gate.denied else (Status.RESOURCE if declared=='resource_limit' else Status.CRASH)
                break
            if set(message) not in ({'token','operation','args'},{'token','operation','args','peak_memory_bytes'}) or type(message['args']) is not dict:gate.reject('IPC_FIELDS')
            if 'peak_memory_bytes' in message:
                sample=message['peak_memory_bytes']
                if type(sample) is not int or sample<0:gate.reject('IPC_MEMORY_SAMPLE')
                gate.event('worker_resource_sample',peak_memory_bytes=sample)
            try:
                value=gate.request(message['token'],message['operation'],message['args']);parent.send({'value':value})
            except (BudgetExceeded,ResourceLimit,IllegalAccess,KeyError) as e:parent.send({'error':type(e).__name__})
    except TimeoutError:status=Status.TIMEOUT;error='PHASE_ONE_DEADLINE'
    except FrameLimit:status=Status.RESOURCE;error='IPC_FRAME_LIMIT';gate.event('resource_limit',error_code=error)
    except ResourceLimit as e:status=Status.RESOURCE;error=str(e);gate.event('resource_limit',error_code=error)
    except IllegalAccess as e:status=Status.ILLEGAL;error=str(e)
    except ProtocolError as e:status=Status.ILLEGAL;error=str(e);gate.illegal=True;gate.event('illegal_access',error_code=error)
    except (OSError,EOFError) as e:status=Status.CRASH;error=type(e).__name__
    finally:
        phase_one_elapsed=(time.monotonic()-started)*1000;cleanup_start=time.monotonic()
        for p in started_processes:
            if p.is_alive():p.terminate()
        for p in started_processes:
            p.join(timeout=CLEANUP_GRACE_MS/1000)
            if p.is_alive():p.kill();p.join(timeout=CLEANUP_GRACE_MS/1000)
        parent.close();io_channel.close();child_socket.close();io_child.close()
        cleanup_elapsed=(time.monotonic()-cleanup_start)*1000
    if gate.illegal:status=Status.ILLEGAL
    elif status==Status.COMPLETED:
        if gate.resource_limited:status=Status.RESOURCE
        elif gate.denied:status=Status.BUDGET
    candidates=list(gate.candidates)
    if not raw:raw=list(gate.raw_candidates)
    # The trusted parent binds archived candidate evidence to the canonical store.
    # This leaves method access unchanged while ensuring replay compares identical
    # source records after the worker and I/O service have exited.
    verification_start=time.monotonic();records=store.bind_candidate_evidence(candidates)
    raw_verification=StructuralVerifier().verify(records,truth)
    verification=scored_verification(raw_verification,status)
    verification_elapsed=(time.monotonic()-verification_start)*1000
    log=TaskRunLog(task.task_id,store.manifest.memory_count,seed,budget,str(status),list(gate.opened),candidates,raw,
        opened_evidence_recall(gate.opened,truth,status),verification,gate.ledger,(time.monotonic()-started)*1000,
        peak,truth.tags,truth.recoverable,error,truth,identity,timeout_ms,cleanup_elapsed,phase_one_elapsed,verification_elapsed,records,raw_verification,
        retrieved_memory_ids=list(gate.retrieved_memory_ids),
        submitted_candidate_recall=submitted_candidate_recall(candidates,truth,status),
        submitted_candidate_precision=submitted_candidate_precision(candidates,truth,status),
        complete_support_set_recall=complete_support_set_recall(candidates,truth,status),
        search_diagnostics=search_diagnostics)
    gate.event('task_end',status=str(status),verification=verification.to_dict(),elapsed_ms=log.elapsed_ms)
    return log

def run_experiment(frozen_file,datasets_root,output_root):
    config,cfg=load_frozen(frozen_file);root=Path(datasets_root);indexes={};stores={};hashes={};costs={}
    from .methods.registry import resolve
    identity,_=resolve(config.method_name,config.method_version,config.method_parameters)
    run_id=uuid.uuid4().hex;out=Path(output_root)/run_id;out.mkdir(parents=True,exist_ok=False)
    manifest=None
    try:
        for scale in config.dataset_scales:
            folder=root/str(scale);validate(folder)
            dataset_info=read_json(folder/'dataset_manifest.json')
            if dataset_info['purpose']!=config.dataset_purpose:raise ProtocolError('DATASET_PURPOSE_MISMATCH')
            if dataset_info['generation_mode']!=config.dataset_mode:raise ProtocolError('DATASET_MODE_MISMATCH')
            indexes[scale]=DiskRetrievalIndex(folder,config.index_protocol);stores[scale]=ShardedMemoryStore(folder)
            hashes[str(scale)]=file_hash(folder/'dataset_manifest.json');costs[str(scale)]=json.dumps(read_json(folder/'index_manifest.json'),sort_keys=True)
        atomic_json(out/'frozen_config.json',read_json(frozen_file))
        schedule={str(s):stores[s].manifest.task_splits[config.task_split] for s in config.dataset_scales}
        atomic_json(out/'task_schedule.json',schedule)
        expected=sum(len(stores[s].manifest.task_splits[config.task_split])*len(config.open_budgets)*len(config.seeds) for s in config.dataset_scales)
        manifest=RunManifest(run_id,cfg,dict(VERSIONS),git_commit(),source_hash(),
            {'python':platform.python_version(),'os':platform.platform(),'machine':platform.machine(),'cpu_count':str(os.cpu_count()),'sqlite':sqlite3.sqlite_version,
             'dependency_versions':'stdlib runtime; pytest 8.3.5 test only','determinism':'per-record SHA256 and local seeded RNG; FTS stable ID tie break','physical_io_cache':'OS cache allowed uniformly; no method body/state reuse','seed_use':'Both acceptance stubs deterministic; seeds do not establish stochastic robustness','timeout_scope':'Phase 1 includes startup, platform I/O and bounded IPC; cleanup grace and independent verification are measured separately'},
            hashes,costs,utc(),'','running','cooperative_subprocess',False,expected,0,identity)
        atomic_json(out/'run_manifest.json',manifest.to_dict())
        with (out/'tasks.jsonl').open('xb') as logs,(out/'events.jsonl').open('xb') as events:
            # Commit all events and the corresponding task row as one durable
            # bundle.  A method event is never left in the durable stream without
            # its task row; each bundle is size/inode checked before continuing.
            task_bytes=event_bytes=0;task_chain=event_chain=''
            def commit_bundle(log,task_events):
                nonlocal task_bytes,event_bytes,task_chain,event_chain
                encoded_events=[canonical(e) for e in task_events];encoded_log=canonical(log.to_dict())
                for value in encoded_events: events.write(value)
                logs.write(encoded_log);logs.flush();events.flush();os.fsync(logs.fileno());os.fsync(events.fileno())
                task_bytes+=len(encoded_log);event_bytes+=sum(map(len,encoded_events))
                log_stat,event_stat=os.fstat(logs.fileno()),os.fstat(events.fileno())
                if log_stat.st_ino!=(out/'tasks.jsonl').stat().st_ino or event_stat.st_ino!=(out/'events.jsonl').stat().st_ino:
                    manifest.environment['log_commit_error']='LOG_FILE_REPLACED';raise ProtocolError('LOG_FILE_REPLACED')
                if log_stat.st_size!=task_bytes or event_stat.st_size!=event_bytes:
                    manifest.environment['log_commit_error']='LOG_COMMIT_SIZE';raise ProtocolError('LOG_COMMIT_SIZE')
                task_chain=hashlib.sha256((task_chain+hashlib.sha256(encoded_log).hexdigest()).encode()).hexdigest()
                for value in encoded_events:
                    event_chain=hashlib.sha256((event_chain+hashlib.sha256(value).hexdigest()).encode()).hexdigest()
                atomic_json(out/'log_checkpoint.json',{'committed_task_count':manifest.actual_task_count+1,'tasks_bytes':task_bytes,'events_bytes':event_bytes,'tasks_chain_sha256':task_chain,'events_chain_sha256':event_chain,'last_task_id':log.task_id})
            for scale in config.dataset_scales:
                for budget in config.open_budgets:
                    for seed in config.seeds:
                        for task in stores[scale].tasks(config.task_split):
                            # Each task creates an entirely new gate and process.
                            truth=stores[scale].truth(task.task_id)
                            task_events=[]
                            log=execute_task(task,truth,stores[scale],indexes[scale],budget,seed,config.timeout_ms,
                                lambda e:task_events.append({**e,'dataset_scale_count':scale,'open_budget_count':budget,'seed':seed}),config.query_limit_count,method_identity=identity)
                            commit_bundle(log,task_events);manifest.actual_task_count+=1
            logs.flush();events.flush();os.fsync(logs.fileno());os.fsync(events.fileno())
            if os.fstat(logs.fileno()).st_ino!=(out/'tasks.jsonl').stat().st_ino or os.fstat(events.fileno()).st_ino!=(out/'events.jsonl').stat().st_ino:
                manifest.environment['log_commit_error']='LOG_FILE_REPLACED'
        manifest.environment['task_schedule_sha256']=file_hash(out/'task_schedule.json')
        manifest.environment['tasks_sha256']=file_hash(out/'tasks.jsonl')
        manifest.environment['events_sha256']=file_hash(out/'events.jsonl')
        manifest.environment['emitted_task_count']=str(manifest.actual_task_count)
        with (out/'tasks.jsonl').open(encoding='utf-8') as persisted:
            persisted_count=sum(1 for _ in persisted)
        checkpoint=read_json(out/'log_checkpoint.json')
        if checkpoint['committed_task_count']!=persisted_count or checkpoint['tasks_bytes']!=(out/'tasks.jsonl').stat().st_size or checkpoint['events_bytes']!=(out/'events.jsonl').stat().st_size: raise ProtocolError('LOG_CHECKPOINT_MISMATCH')
        manifest.actual_task_count=persisted_count
        from .audit import audit_run
        try:
            if audit_run(out)!=persisted_count:manifest.environment['log_commit_error']='AUDIT_TASK_COUNT'
        except (ProtocolError,ValueError,KeyError) as exc:manifest.environment['log_commit_error']=str(exc)
        manifest.ended_utc=utc();manifest.status='completed' if persisted_count==expected and 'log_commit_error' not in manifest.environment else 'incomplete'
        atomic_json(out/'run_manifest.json',manifest.to_dict())
        from .reporting import report
        validated_report=report(out)
        from .research_reporting import export_run
        export_run(out,validated_report)
        return out
    except BaseException as exc:
        from .persistence import save_failure
        save_failure(out,'run',exc,[out/'tasks.jsonl',out/'events.jsonl'])
        if manifest is not None:
            manifest.status='incomplete';manifest.ended_utc=utc()
            manifest.environment['failure_diagnostic']='failure.json'
            try:atomic_json(out/'run_manifest.json',manifest.to_dict())
            except OSError as diagnostic_error:exc.add_note('Manifest failure status could not be persisted: '+repr(diagnostic_error))
        raise
    finally:
        for x in indexes.values():x.close()
        for x in stores.values():x.close()

