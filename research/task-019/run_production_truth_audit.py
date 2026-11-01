"""Direct production generator audit. Run from repository root; refuses overwrite."""
from __future__ import annotations
import contextlib,hashlib,json,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"artifacts"/"task019-production-truth-audit"
SIZE,SEED,SHARD_SIZE=1000,20261029,1000
IDENTIFIER_KEY="task019-independent-validation-key-20261029-not-secret"
sys.path[:0]=[str(ROOT/"src"),str(ROOT/"research"/"task-018")]
def sha(path):
 h=hashlib.sha256()
 with path.open("rb") as f:
  for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
 return h.hexdigest()
def parse_fact(record):
 text=record.get("content",record.get("text",record.get("body","")))
 if not isinstance(text,str) or " | " not in text:raise ValueError(f"FACT_SUFFIX_MISSING:{record.get('memory_id','<unknown>')}")
 subject,relation,obj=json.loads(text.rsplit(" | ",1)[1]);polarity=1
 if relation=="not_link":relation,polarity="link",-1
 return subject,relation,obj,polarity
class Writer:
 def __init__(self,target):self.target=target
 def write(self,value):self.target.append(value);return len(value)
 def flush(self):pass
def main():
 if OUT.exists():raise FileExistsError(f"Refusing to overwrite prior evidence: {OUT}")
 OUT.mkdir(parents=True);data_dir=OUT/"dataset"
 params={"size":SIZE,"seed":SEED,"shard_size":SHARD_SIZE,"generation_mode":"throughput","purpose":"interface_acceptance",
 "identifier_key_commitment":hashlib.sha256(IDENTIFIER_KEY.encode()).hexdigest(),"production_commit":"060b1aa59813a06befdee814406c329cf683cf7e"}
 (OUT/"parameters.json").write_text(json.dumps(params,indent=2)+"\n",encoding="utf-8")
 stdout_path,stderr_path=OUT/"generator.stdout.txt",OUT/"generator.stderr.txt"
 result={"status":"NOT_STARTED","exit_code":None,"production_validation":None,"task_count_compared":0,"differences":[],"unsupported":[]}
 stdout,stderr=[],[]
 try:
  from evidence_platform import generator
 except Exception:
  stderr.append(traceback.format_exc());result.update(status="BLOCKED_IMPORT",exit_code=2,limitations=["Production package imports unavailable; no production output generated."])
  stdout_path.write_text("",encoding="utf-8");stderr_path.write_text("".join(stderr),encoding="utf-8")
  hashes={str(p.relative_to(OUT)):sha(p) for p in sorted(OUT.rglob("*")) if p.is_file() and p.name not in ("artifact_hashes.json","run_status.json")}
  (OUT/"artifact_hashes.json").write_text(json.dumps(hashes,indent=2,sort_keys=True)+"\n",encoding="utf-8")
  result["stdout_sha256"],result["stderr_sha256"]=sha(stdout_path),sha(stderr_path);result["artifact_hashes_sha256"]=sha(OUT/"artifact_hashes.json")
  (OUT/"run_status.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8");return 2
 try:
  from finite_oracle import Fact,Rules,minimal_supports
  with contextlib.redirect_stdout(Writer(stdout)),contextlib.redirect_stderr(Writer(stderr)):
   generated=generator.generate(data_dir,size=SIZE,seed=SEED,shard_size=SHARD_SIZE,generation_mode="throughput",purpose="interface_acceptance",identifier_key=IDENTIFIER_KEY)
   validated=generator.validate(data_dir)
  result["production_validation"],result["generated_manifest"]=validated,generated
  rows={}
  for shard in sorted(data_dir.glob("mem-*.jsonl")):
   for line in shard.read_text(encoding="utf-8").splitlines():
    row=json.loads(line);rows[row["memory_id"]]=row
  # Select connected inferential records from the actual corpus, not the
  # generator's related_memory_ids or declared support list.
  inferential={}
  unstructured=0
  for rid,row in rows.items():
   text=row.get('text','')
   if ' | ' not in text:
    unstructured+=1;continue  # Outside the declared structured fact decoder.
   s,r,o,p=parse_fact(row)
   if r in {'link','alias','inverse_link'}:inferential[rid]=(s,r,o,p)
  differences,unsupported,compared,subsets=[],[],0,0
  with (data_dir/"truth.jsonl").open(encoding="utf-8") as f:
   for line_no,line in enumerate(f,1):
    truth=json.loads(line);tid=truth["task_id"];records={}
    goals=tuple(Fact(g["subject"],g["relation"],g["object"],polarity=g.get("polarity",1),start=0,end=1,context="development") for g in truth.get("goal_edges",[]))
    entities={v for g in goals for v in (g.subject,g.object)}
    while True:
     expanded=entities|{v for s,r,o,p in inferential.values() if s in entities or o in entities for v in (s,o)}
     if expanded==entities:break
     entities=expanded
    for rid,(s,r,o,p) in inferential.items():
     if s in entities or o in entities:records[rid]=(Fact(s,r,o,polarity=p,start=0,end=1,context="development"),)
    if len(records)>16:
     unsupported.append({'task_id':tid,'reason':'BOUNDED_ORACLE_COMPONENT_EXCEEDS_16'});continue
    subsets+=2**len(records)
    try:
     rules=Rules(transitive=frozenset({"link"}),inverse=(("inverse_link","link"),),alias=True,interval_coverage=frozenset({"link"}))
     oracle=sorted([sorted(s) for s in minimal_supports(records,goals,rules)])
    except Exception as exc:
     unsupported.append({"task_id":tid,"line":line_no,"reason":type(exc).__name__+":"+str(exc)});continue
    compared+=1;production=sorted([sorted(s) for s in truth.get("supports",[])])
    if production!=oracle:differences.append({"task_id":tid,"line":line_no,"production_supports":production,"independent_supports":oracle,
     "production_only":[x for x in production if x not in oracle],"oracle_only":[x for x in oracle if x not in production]})
  result.update(status="COMPLETED" if compared and not differences and not unsupported else "AUDIT_REJECTED",exit_code=0 if compared and not differences and not unsupported else 1,task_count_compared=compared,enumerated_subsets=subsets,differences=differences,unsupported=unsupported,
   candidate_selection='Whole-corpus undirected components over admitted inferential relations; independent of declared related_memory_ids.',unstructured_rows_outside_decoder=unstructured,
   source_sha256={name:sha(path) for name,path in [('generator',Path(generator.__file__)),('independent_oracle',ROOT/'research/task-018/finite_oracle.py')]},
   limitations=["Synthetic interface-acceptance data only; not a confirmation experiment.","Oracle completeness is limited to its explicit finite rule fragment and structured decoder; free text is not interpreted."])
 except Exception:
  stderr.append(traceback.format_exc());result.update(status="FAILED_DURING_AUDIT",exit_code=1)
 stdout_path.write_text("".join(stdout),encoding="utf-8");stderr_path.write_text("".join(stderr),encoding="utf-8")
 hashes={str(p.relative_to(OUT)):sha(p) for p in sorted(OUT.rglob("*")) if p.is_file() and p.name not in ("artifact_hashes.json","run_status.json")}
 (OUT/"artifact_hashes.json").write_text(json.dumps(hashes,indent=2,sort_keys=True)+"\n",encoding="utf-8")
 result["stdout_sha256"],result["stderr_sha256"]=sha(stdout_path),sha(stderr_path);result["artifact_hashes_sha256"]=sha(OUT/"artifact_hashes.json")
 (OUT/"run_status.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8");return int(result["exit_code"] or 0)
if __name__=="__main__":raise SystemExit(main())
