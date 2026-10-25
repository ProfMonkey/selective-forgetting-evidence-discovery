"""Audit signed logical calls versus live shared physical generations."""
from pathlib import Path
import sys,json,zipfile,collections,hashlib
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import digest
A=R/'artifacts/continuation-20261025';groups=collections.defaultdict(list);calls=[];runs=0;binds=0;expected=hashlib.sha256((R/'vendor/ircot/ircot.py').read_bytes()).hexdigest()
for p in sorted(A.glob('native-[01]/native-task-*.zip')):
 with zipfile.ZipFile(p) as z:
  for member in z.namelist():
   if not member.endswith('/report.json'):continue
   report=json.loads(z.read(member));events=[json.loads(s) for s in z.read(member[:-5]+'.jsonl').decode().splitlines()];base=member.rsplit('/',1)[0];gen=base+'/generations.jsonl';generations=[json.loads(s) for s in z.read(gen).decode().splitlines()] if gen in z.namelist() else [];ev=[e for e in events if e['kind']=='method_action' and e.get('action')=='provider_model_call'];bindings=[e for e in events if e['kind']=='method_action' and e.get('action')=='official_core_binding'];assert len(bindings)==1 and bindings[0]['source_sha256']==expected and bindings[0]['official_commit']=='3c1820f698eea5eeddb4fba3c56b64c961e063e4';binds+=1;assert len(ev)==len(generations);seen=set();iterator=iter(generations)
   for e in events:
    if e['kind']=='exposure':seen.add(e['mid'])
    if e['kind']!='method_action' or e.get('action')!='provider_model_call':continue
    g=next(iterator);assert set(g['source_ids'])<=seen;assert e['prompt_hash']==digest(g['prompt']) and e['response_hash']==digest(g['text']);assert e['physical_generation']==g['physical_generation'] and e['shared_live_group']==g['group_id'];assert e['input_tokens']==g['input_tokens'] and e['output_tokens']==g['output_tokens'];groups[g['group_id']].append(g);calls.append({'run_id':report['identity']['run_id'],'K':report['K'],'input_tokens':g['input_tokens'],'output_tokens':g['output_tokens'],'physical':g['physical_generation']})
   runs+=1
for ident,gs in groups.items():
 assert sum(g['physical_generation'] for g in gs)==1
 assert len({(g['prompt'],g['text']) for g in gs})==1
 assert all(g['logical_group_size']==len(gs) for g in gs)
physical_records=[json.loads(line) for path in A.glob('native-[01]/physical-generations.jsonl') for line in path.read_text().splitlines()]
assert len(physical_records)==len(groups) and {p['group_id'] for p in physical_records}==set(groups)
for row in physical_records:
 gs=groups[row['group_id']];assert all(g['prompt']==row['prompt'] and g['text']==row['text'] for g in gs);assert len(row['requests'])==len(gs)
physical=[c for c in calls if c['physical']];out={'runs_audited':runs,'official_core_bindings_verified':binds,'logical_model_calls':len(calls),'physical_model_generations':len(physical),'distinct_live_groups':len(groups),'logical_input_tokens':sum(c['input_tokens'] for c in calls),'logical_output_tokens':sum(c['output_tokens'] for c in calls),'physical_input_tokens':sum(c['input_tokens'] for c in physical),'physical_output_tokens':sum(c['output_tokens'] for c in physical),'source_exposed_before_every_call':True,'all_prompts_responses_match_signed_call_events':True,'only_identical_live_prompts_shared':True,'legacy_paid_model_calls_field':'hardcoded/uninstrumented; NOT USED as local model-call count','external_paid_model_API_calls':0,'not_a_native_paper_reproduction':True};(A/'MODEL_CALL_AUDIT.json').write_text(json.dumps(out,indent=2));print(out)
