"""Research persistence adapter: immutable task bundles, atomic final logs.

Search access and scoring use the unchanged platform execute_task. Unlike the
legacy append writer, no published tasks/events file remains open for a run.
A single immutable bundle is published only after a task has completed. Final
logs are assembled from in-memory committed bytes and atomically published.
"""
import hashlib
import json
import os
import platform
import sqlite3
import time
import uuid
from pathlib import Path
from evidence_platform.config import load_frozen
from evidence_platform.contracts.schemas import RunManifest
from evidence_platform.contracts.constants import VERSIONS,ProtocolError
from evidence_platform.execution import execute_task,source_hash,git_commit,utc
from evidence_platform.generator import validate
from evidence_platform.index import DiskRetrievalIndex
from evidence_platform.storage import ShardedMemoryStore
from evidence_platform.methods.registry import resolve
from evidence_platform.util import atomic_json,canonical,file_hash,read_json
from evidence_platform.audit import audit_run,audit_log_checkpoint


def publish_bytes(path,data):
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    with temp.open('xb') as stream:
        stream.write(data);stream.flush();os.fsync(stream.fileno())
    temp.replace(path)
    if file_hash(path)!=hashlib.sha256(data).hexdigest():raise ProtocolError('ATOMIC_PUBLISH_HASH')


def run_experiment(frozen_file,datasets_root,output_root):
    config,cfg=load_frozen(frozen_file);root=Path(datasets_root);indexes={};stores={};hashes={};costs={}
    identity,_=resolve(config.method_name,config.method_version,config.method_parameters)
    run_id=uuid.uuid4().hex;out=Path(output_root)/run_id;out.mkdir(parents=True,exist_ok=False)
    bundles=[];manifest=None
    try:
        for scale in config.dataset_scales:
            folder=root/str(scale);validate(folder);info=read_json(folder/'dataset_manifest.json')
            if info['purpose']!=config.dataset_purpose or info['generation_mode']!=config.dataset_mode:raise ProtocolError('DATASET_SCOPE_MISMATCH')
            indexes[scale]=DiskRetrievalIndex(folder,config.index_protocol);stores[scale]=ShardedMemoryStore(folder)
            hashes[str(scale)]=file_hash(folder/'dataset_manifest.json');costs[str(scale)]=json.dumps(read_json(folder/'index_manifest.json'),sort_keys=True)
        atomic_json(out/'frozen_config.json',read_json(frozen_file))
        schedule={str(s):stores[s].manifest.task_splits[config.task_split] for s in config.dataset_scales}
        atomic_json(out/'task_schedule.json',schedule)
        expected=sum(len(schedule[str(s)])*len(config.open_budgets)*len(config.seeds) for s in config.dataset_scales)
        manifest=RunManifest(run_id,cfg,dict(VERSIONS),git_commit(),source_hash(),
            {'python':platform.python_version(),'os':platform.platform(),'machine':platform.machine(),
             'cpu_count':str(os.cpu_count()),'sqlite':sqlite3.sqlite_version,
             'persistence_adapter':'immutable_task_bundle_v1; atomic final log publication; no long-lived published append stream',
             'source_scope':'package source hash plus writer SHA256','writer_sha256':file_hash(Path(__file__)),
             'physical_io_cache':'OS cache uniformly permitted; fresh gate/process/body state per task',
             'timeout_scope':'Phase one includes worker startup, IPC and legal I/O, excludes durable task commit',
             'memory_scope':'worker peak plus parent bundle-buffer peak recorded separately'},
             hashes,costs,utc(),'','running','cooperative_subprocess',False,expected,0,identity)
        atomic_json(out/'run_manifest.json',manifest.to_dict());(out/'task_bundles').mkdir()
        for scale in config.dataset_scales:
            for budget in config.open_budgets:
                for seed in config.seeds:
                    for task in stores[scale].tasks(config.task_split):
                        events=[]
                        log=execute_task(task,stores[scale].truth(task.task_id),stores[scale],indexes[scale],budget,seed,
                            config.timeout_ms,lambda e:events.append({**e,'dataset_scale_count':scale,'open_budget_count':budget,'seed':seed}),
                            config.query_limit_count,method_identity=identity)
                        tb=canonical(log.to_dict());eb=b''.join(canonical(e) for e in events)
                        # Retain immutable bytes through final audit, so external
                        # replacement can never be accepted as the original data.
                        bundles.append((tb,eb));ordinal=len(bundles)-1
                        payload=canonical({'task':log.to_dict(),'events':events})
                        publish_bytes(out/'task_bundles'/f'{ordinal:06d}.json',payload)
                        manifest.actual_task_count=len(bundles)
        taskdata=b''.join(t for t,e in bundles);eventdata=b''.join(e for t,e in bundles)
        publish_bytes(out/'tasks.jsonl',taskdata);publish_bytes(out/'events.jsonl',eventdata)
        def chain(data):
            value=''
            for line in data.splitlines(keepends=True):value=hashlib.sha256((value+hashlib.sha256(line).hexdigest()).encode()).hexdigest()
            return value
        atomic_json(out/'log_checkpoint.json',{'committed_task_count':len(bundles),'tasks_bytes':len(taskdata),
            'events_bytes':len(eventdata),'tasks_chain_sha256':chain(taskdata),'events_chain_sha256':chain(eventdata),
            'last_task_id':json.loads(bundles[-1][0])['task_id'] if bundles else None})
        manifest.environment.update(task_schedule_sha256=file_hash(out/'task_schedule.json'),
            tasks_sha256=hashlib.sha256(taskdata).hexdigest(),events_sha256=hashlib.sha256(eventdata).hexdigest(),
            emitted_task_count=str(len(bundles)),buffered_log_bytes=str(len(taskdata)+len(eventdata)),
            parent_peak_memory_bytes=str(__import__('evidence_platform.index',fromlist=['peak_memory_bytes']).peak_memory_bytes()))
        if audit_run(out)!=expected or audit_log_checkpoint(out)['task_count']!=expected:raise ProtocolError('ATOMIC_LOG_AUDIT')
        manifest.status='completed';manifest.ended_utc=utc();atomic_json(out/'run_manifest.json',manifest.to_dict())
        from evidence_platform.reporting import report
        from evidence_platform.research_reporting import export_run
        export_run(out,report(out))
        # Bind each task bundle as well as the canonical replay stream.
        atomic_json(out/'bundle_manifest.json',{'writer_version':'immutable_task_bundle_v1','task_count':len(bundles),
            'bundles':{p.name:file_hash(p) for p in (out/'task_bundles').iterdir()},
            'buffered_log_bytes':len(taskdata)+len(eventdata),'parent_peak_memory_bytes':int(manifest.environment['parent_peak_memory_bytes'])})
        return out
    except BaseException as exc:
        atomic_json(out/'failure.json',{'type':type(exc).__name__,'error':str(exc),'committed_bundle_count':len(bundles)})
        if manifest:
            manifest.status='incomplete';manifest.ended_utc=utc();atomic_json(out/'run_manifest.json',manifest.to_dict())
        raise
    finally:
        for v in indexes.values():v.close()
        for v in stores.values():v.close()
