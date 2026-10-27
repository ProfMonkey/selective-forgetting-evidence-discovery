"""Wall-clock leaf-span diagnostic; wrappers delegate unchanged operations and retain every event."""
from pathlib import Path
import sys,time,json,collections,functools,os
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'src'),str(R/'scripts')]
import boundary_v3_runtime_acceptance as h
from evidence_platform.protocol_r3 import access,witness
from search_cost_diagnose import OLD,DATA,OUT,write

class SpanMeter:
    def __init__(self,clock=time.perf_counter):self.clock=clock;self.active=False
    def start(self):self.stack=['public_evaluation_runner'];self.totals=collections.Counter();self.calls=collections.Counter();self.last=self.begin=self.clock();self.active=True
    def enter(self,label):
        now=self.clock();self.totals[self.stack[-1]]+=now-self.last;self.last=now;self.stack.append(label);self.calls[label]+=1
    def leave(self):
        now=self.clock();self.totals[self.stack.pop()]+=now-self.last;self.last=now
    def stop(self):
        assert len(self.stack)==1
        now=self.clock();self.totals[self.stack[-1]]+=now-self.last;self.elapsed=now-self.begin;self.active=False
        assert abs(sum(self.totals.values())-self.elapsed)<1e-7
    def wrap(self,label,fn,condition=None):
        @functools.wraps(fn)
        def wrapped(*args,**kwargs):
            if not self.active or condition is not None and not condition():return fn(*args,**kwargs)
            self.enter(label)
            try:return fn(*args,**kwargs)
            finally:self.leave()
        return wrapped

def install(m):
    undo=[]
    def patch(obj,name,new):undo.append((obj,name,getattr(obj,name)));setattr(obj,name,new)
    patch(access.ExposureGate,'search',m.wrap('retrieval_database_exclusive',access.ExposureGate.search))
    patch(access.ExposureGate,'expose_many',m.wrap('body_access_exclusive',access.ExposureGate.expose_many))
    patch(access.ExposureGate,'event',m.wrap('audit_recording_and_IO_exclusive',access.ExposureGate.event))
    logging=lambda:'audit_recording_and_IO_exclusive' in m.stack
    patch(access,'digest',m.wrap('log_serialization_hash_exclusive',access.digest,logging))
    patch(json,'dumps',m.wrap('log_serialization_hash_exclusive',json.dumps,logging))
    patch(os,'fsync',m.wrap('fsync_persistence_exclusive',os.fsync))
    init=witness.RunnerWitness.__init__
    class PrivateProxy:
        def __init__(self,key):self.key=key
        def sign(self,*args,**kwargs):return m.wrap('ed25519_sign_exclusive',self.key.sign)(*args,**kwargs)
        def __getattr__(self,name):return getattr(self.key,name)
    class PublicProxy:
        def __init__(self,key):self.key=key
        def verify(self,*args,**kwargs):return m.wrap('ed25519_verify_exclusive',self.key.verify)(*args,**kwargs)
        def __getattr__(self,name):return getattr(self.key,name)
    public=witness.Ed25519PublicKey
    class Factory:
        @staticmethod
        def from_public_bytes(*args,**kwargs):return PublicProxy(public.from_public_bytes(*args,**kwargs))
    def new_init(self,*args,**kwargs):init(self,*args,**kwargs);self._key=PrivateProxy(self._key)
    patch(witness.RunnerWitness,'__init__',new_init);patch(witness,'Ed25519PublicKey',Factory)
    make=h.make;execute=h.execute
    def measured_make(name):
        method=make(name);method.run=m.wrap('search_core_exclusive',method.run);return method
    def measured_execute(*args,**kwargs):
        m.start()
        try:return execute(*args,**kwargs)
        finally:m.stop()
    patch(h,'make',measured_make);patch(h,'execute',measured_execute)
    return undo

def main():
    out=OUT/'components';out.mkdir(exist_ok=False)
    oldplan=json.loads((OLD/'PLAN.json').read_text());names=['optimized_boundary','rank_aware_v1','rank_best']
    plan=dict(scope='DEVELOPMENT_COST_DIAGNOSTIC_ONLY',old_plan_sha256=h.sha(OLD/'PLAN.json'),task_ids=oldplan['task_ids'],K=[4,8,16,32,64],methods=names,method_order='cyclic balanced by task and budget',instrumentation='exclusive nested wall-clock spans, full source delegation; not used as uninstrumented speed claim',runs=360,data_files=oldplan['data_files'],corpora=oldplan['corpora'])
    write(out/'PLAN.json',plan);h.validate_inputs(plan,DATA);h.DATA=DATA;h.A=out
    tasks={t['task_id']:t for t in json.loads((DATA/'TASKS.json').read_text()) if t['split']=='development'};truth=json.loads((DATA/'TRUTH.json').read_text())
    oldrows={(r['task_id'],r['K'],r['method']):r for r in json.loads((OLD/'timing/ROWS.json').read_text()) if r['repetition']==0}
    if hasattr(os,'sched_getaffinity'):os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    meter=SpanMeter();undo=install(meter);rows=[]
    try:
        for i,tid in enumerate(plan['task_ids']):
            t=tasks[tid]
            for j,K in enumerate(plan['K']):
                rotation=(i+j)%3
                for name in names[rotation:]+names[:rotation]:
                    row,invariant=h.run_one(out,t,truth,name,K,0,'components',profile=False)
                    expected=json.loads((OLD/'timing'/oldrows[tid,K,name]['report']).with_name('INVARIANT.json').read_text())
                    assert invariant==expected,'INSTRUMENTATION_CHANGED_RESULT'
                    row.update(exclusive_wall_seconds=dict(meter.totals),measured_execute_seconds=meter.elapsed,span_calls=dict(meter.calls),instrumentation_exact_output_equal=True);rows.append(row)
            if (i+1)%3==0:print('COMPONENT TASKS',i+1,'runs',len(rows),flush=True)
        h.final_integrity(out,rows);write(out/'ROWS.json',rows)
        summary=[]
        for name in names:
            for K in plan['K']:
                rs=[x for x in rows if x['method']==name and x['K']==K];totals=collections.Counter()
                for x in rs:totals.update(x['exclusive_wall_seconds'])
                summary.append(dict(method=name,K=K,runs=len(rs),mean_ms={k:1000*v/len(rs) for k,v in totals.items()},mean_execute_ms=1000*sum(x['measured_execute_seconds'] for x in rs)/len(rs)))
        write(OUT/'COMPONENT_SUMMARY.json',dict(groups=summary,partition='Mutually exclusive wall spans sum to measured execute; includes wrapper overhead. Public evaluator includes setup, reference evaluation, assembly, verification, metric calculation outside spans. Logging residual includes open/write/flush, event construction, lock/stat; fsync and canonicalization excluded. Crypto spans delegate original Ed25519 sign/verify.'))
        write(out/'COMPLETE.json',dict(runs=len(rows),all_exact_old_outputs=True,final_delivery_verified=True))
    finally:
        for obj,name,fn in reversed(undo):setattr(obj,name,fn)
if __name__=='__main__':main()
