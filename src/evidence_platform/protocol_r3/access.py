from dataclasses import asdict
import json,sqlite3,time,os,threading
from .core import Fact,digest

class AccessViolation(RuntimeError):pass
class BodyLimit(RuntimeError):pass


def encode(facts):
    return '\n'.join(json.dumps(asdict(f),sort_keys=True,separators=(',',':')) for f in facts)+'\n'


class ExposureGate:
    """Cooperative structured fixture gate, not a hostile-code security sandbox."""
    def __init__(self,db,budget,log_path=None):
        self.db=db;self.budget=budget;self.authorized=set();self.opened=set();self.contents={};self.facts={};self.sources={}
        self.events=[];self.phase='acquisition';self.candidates=set();self.violation=False;self.calls=0;self.log_path=log_path;self.sealed=None
        self._writer_lock=threading.RLock();self._writer_pid=os.getpid();self._bound_path=None;self._byte_count=0
        self.stage_start=time.monotonic();self.deadline=self.stage_start+120

    def event(self,kind,/,**data):
        if not hasattr(self,'_writer_lock'):
            self._writer_lock=threading.RLock();self._writer_pid=os.getpid();self._bound_path=None;self._byte_count=0
        if os.getpid()!=self._writer_pid:raise OSError('SINGLE_WRITER_PROCESS_REQUIRED')
        with self._writer_lock:
            reserved={'seq','phase','kind','previous','hash'}
            if reserved.intersection(data):raise ValueError('RESERVED_EVENT_FIELD')
            body={'seq':len(self.events)+1,'phase':self.phase,'kind':kind,'previous':self.events[-1]['hash'] if self.events else 'GENESIS',**data}
            body['hash']=digest(body)
            if self.log_path:
                path=str(self.log_path)
                if self._bound_path is None:
                    if self.events:raise OSError('CANNOT_BIND_LOG_AFTER_UNPERSISTED_EVENTS')
                    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
                    # Persist the new directory entry as well as later file contents.
                    parent=os.open(os.path.dirname(os.path.abspath(path)) or '.',os.O_RDONLY)
                    try:os.fsync(parent)
                    finally:os.close(parent)
                    self._bound_path=path
                if path!=self._bound_path or os.stat(path).st_size!=self._byte_count:raise OSError('LOG_EXTERNAL_MUTATION')
                raw=(json.dumps(body,sort_keys=True)+'\n').encode('utf-8')
                with open(path,'ab') as f:
                    if f.write(raw)!=len(raw):raise OSError('LOG_SHORT_WRITE')
                    f.flush();os.fsync(f.fileno())
                self._byte_count+=len(raw)
            self.events.append(body)
            return body

    def reject(self,code):
        self.violation=True;self.event('ACCESS_VIOLATION',code=code)
        raise AccessViolation(code)

    def search(self,query,limit=20,offset=0):
        if time.monotonic()>self.deadline:raise TimeoutError('PHASE_DEADLINE')
        if self.phase!='acquisition':self.reject('SEARCH_AFTER_SEAL')
        if not 1<=limit<=100 or not 0<=offset<=1000:self.reject('QUERY_ARGUMENTS')
        import re
        tokens=re.findall(r'\w+',query)[:32]
        if not tokens:return []
        match=' OR '.join('"'+x+'"' for x in tokens)
        rows=self.db.execute('SELECT mid,-bm25(docs) FROM docs WHERE docs MATCH ? ORDER BY bm25(docs),mid LIMIT ? OFFSET ?',(match,limit,offset)).fetchall()
        self.calls+=1;self.authorized.update(x[0] for x in rows)
        self.event('retrieval',query=query,ids=[x[0] for x in rows])
        return [{'memory_id':x[0],'retrieval_score':x[1]} for x in rows]

    def expose_many(self,requests,component='method'):
        if time.monotonic()>self.deadline:raise TimeoutError('PHASE_DEADLINE')
        if self.phase!='acquisition':self.reject('BODY_AFTER_SEAL')
        ids={r[0] for r in requests}
        if not ids<=self.authorized:self.reject('UNAUTHORIZED_SOURCE')
        if len(self.opened|ids)>self.budget:
            self.event('BODY_LIMIT',requested=sorted(ids));raise BodyLimit()
        prepared=[]
        for mid,start,end in requests:
            row=self.db.execute('SELECT text FROM bodies WHERE mid=?',(mid,)).fetchone()
            if row is None:self.reject('MISSING_SOURCE')
            text=row[0];end=len(text) if end is None else end
            if type(start) is not int or type(end) is not int or not 0<=start<=end<=len(text):self.reject('SPAN')
            prepared.append((mid,start,end,text[start:end]))
        # Batch fully authorized and within K before any body is delivered.
        self.opened|=ids
        for mid,start,end,text in prepared:
            ev=self.event('exposure',mid=mid,start=start,end=end,content=text,content_hash=digest(text),component=component)
            self.contents.setdefault(mid,[]).append(ev)
            # Only complete JSON fact lines from the actual delivered fragment.
            for line in text.splitlines():
                if not line.strip():continue
                try:fact=Fact(**json.loads(line))
                except (ValueError,TypeError,json.JSONDecodeError):
                    self.event('UNJUDGED_CONTENT',mid=mid);continue
                self.facts[fact.key]=fact;self.sources.setdefault(fact.key,set()).add(mid)
        return [x[3] for x in prepared]

    def open(self,mid):return self.expose_many([(mid,0,None)])[0]

    def seal(self,candidates):
        if self.phase!='acquisition':self.reject('DOUBLE_SEAL')
        if not set(candidates)<=self.opened:self.reject('UNOPENED_CANDIDATE')
        self.candidates=set(candidates)
        self.sealed=self.event('phase1_sealed',opened=sorted(self.opened),candidates=sorted(self.candidates))['hash']
        self.phase='assembly';self.stage_start=time.monotonic();self.deadline=self.stage_start+120

    def candidate_facts(self):
        return [f for k,f in self.facts.items() if self.sources[k]&self.candidates]

    def source_map(self):
        return {k:sorted(v&self.candidates)[0] for k,v in self.sources.items() if v&self.candidates}

    def submit(self,proofs):
        if self.phase!='assembly':self.reject('SUBMIT_PHASE')
        if time.monotonic()>self.deadline:raise TimeoutError('ASSEMBLY_DEADLINE')
        for p in proofs:
            if not set(p.source_for_fact.values())<=self.candidates:self.reject('PROOF_OUTSIDE_CANDIDATES')
        self.event('proof_submission',proofs=[p.wire() for p in proofs]);return proofs

    def expose_offline_summary(self,summary_id,*,tier):
        """Trusted S-tier preprocessing product, not an online unmetered body read.

        Table prepared only by trusted fixture setup; each fact/source pair is
        certified there. Online caller never supplies its own derived content.
        """
        if tier!='S':self.reject('SEMANTIC_PREPROCESSING_OUTSIDE_S')
        if self.phase!='acquisition':self.reject('SUMMARY_AFTER_SEAL')
        row=self.db.execute('SELECT content,origins FROM offline_summaries WHERE summary_id=?',(summary_id,)).fetchone()
        if row is None:self.reject('UNKNOWN_SUMMARY')
        text,encoded_origins=row;origins=json.loads(encoded_origins)
        ids={mid for mids in origins.values() for mid in mids}
        if not ids<=self.authorized:self.reject('UNAUTHORIZED_SUMMARY_SOURCES')
        if len(self.opened|ids)>self.budget:
            self.event('BODY_LIMIT',requested=sorted(ids));raise BodyLimit()
        parsed=[Fact(**json.loads(line)) for line in text.splitlines() if line.strip()]
        if {f.key for f in parsed}!=set(origins):self.reject('SUMMARY_CERTIFICATE')
        self.opened|=ids
        ev=self.event('offline_summary_exposure',summary_id=summary_id,source_ids=sorted(ids),content=text,content_hash=digest(text),origins=origins,tier='S')
        for f in parsed:
            self.facts[f.key]=f;self.sources.setdefault(f.key,set()).update(origins[f.key])
        for mid in ids:self.contents.setdefault(mid,[]).append(ev)
        return text

    def verify_log(self,events=None):
        """Verify chain and, when configured, the actual durable file bytes."""
        expected=self.events
        supplied=expected if events is None else events
        previous='GENESIS'
        try:
            for i,e in enumerate(supplied,1):
                if not isinstance(e,dict):return False
                body={k:v for k,v in e.items() if k!='hash'}
                if e.get('seq')!=i or e.get('previous')!=previous or digest(body)!=e.get('hash'):return False
                previous=e['hash']
            if len(supplied)!=len(expected) or supplied!=expected:return False
            if self.log_path is not None:
                raw=open(self.log_path,'rb').read()
                if len(raw)!=self._byte_count:return False
                if expected and not raw.endswith(b'\n'):return False
                canonical=b''.join((json.dumps(e,sort_keys=True)+'\n').encode('utf-8') for e in expected)
                if raw!=canonical:return False
            return True
        except (OSError,UnicodeError,ValueError,TypeError,json.JSONDecodeError):
            return False
