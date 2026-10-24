"""Read historical artifacts and audit current delivery. No regeneration or annotation."""
import json,hashlib,subprocess,sys,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import digest

def main():
 A=R/'artifacts/gminus-20261023';E=R/'evidence/gminus-20261023';old=R/'artifacts/p0-closure-20261023';checks=[]
 def load(p):return json.loads(p.read_text())
 def check(name,yes,detail):
  checks.append(dict(check=name,status='PASS' if yes else 'FAIL',detail=detail))
 hashes=load(R/'evidence/p0-closure-20261023/EXECUTION_HASHES_FINAL.json');bad=[f for f,h in hashes.items() if not (R/f).is_file() or hashlib.sha256((R/f).read_bytes()).hexdigest()!=h]
 check('historical_execution_bytes_unchanged',not bad,dict(files=len(hashes),mismatches=bad))
 h=old/'human-handoff-v1';hm=load(h/'manifest.json');bad=[f for f,v in hm['files'].items() if hashlib.sha256((h/f).read_bytes()).hexdigest()!=v];arms=[load(h/arm/'items.json') for arm in ['reviewer_A','reviewer_B']];forms=[load(h/arm/'responses_to_fill.json') for arm in ['reviewer_A','reviewer_B']]
 check('human_handoff_integrity',not bad and {x['blind_id'] for x in arms[0]}=={x['blind_id'] for x in arms[1]} and all(digest(x['input'])==x['item_hash'] for arm in arms for x in arm),dict(items=len(arms[0]),mismatches=bad))
 real=sum(bool(f.get('reviewer_id') and f.get('decision')) for arm in forms for f in arm)
 check('no_fabricated_people_or_judgements',real==0 and not load(h/'reviewer_registry_to_fill.json')['persons'],dict(completed_first_reviews=real,real_adjudications=0,real_summary_verifications=0))
 # Copy handoff unchanged and add only a versioned policy guide, never relabel tasks as universal.
 nh=A/'human-handoff-v2'
 if not nh.exists():
  shutil.copytree(h,nh)
  (nh/'GMINUS_POLICY_ADDENDUM.md').write_text('''# 新增G−政策提示（非标注结果）

用户本轮已选A：只有显式forall区间目标才可由区间内有效局部反例反驳。不是整段皆否定。
既有21项输入、盲ID和空响应原样保留，不把既有起止时间自动解释为forall。
正式任务须另有目标语义/精度/上下文清单和规则hash。审核者分别检查量词、来源跨度、反例时间、实体/类型/方向/情境、必要alias及推理授权。
没有反例不等于支持；unknown/存在/平均/累计/趋势不套用全称规则。不看算法输出或参考路线决定解释。
两位实际不同人员独立封存，分歧由实际第三人裁决；目前真实审查0。此补充不创建正式数据或新的已批准标签。
负责人仅将reviewer_A/B各自目录分发对应人员；private_mapping和人员登记由负责人保管。
''')
  (nh/'package-v2-manifest.json').write_text(json.dumps(dict(version='human-handoff-2-gminus-guide',original_items=21,real_reviews=0,files={str(p.relative_to(nh)):hashlib.sha256(p.read_bytes()).hexdigest() for p in nh.rglob('*') if p.is_file()}),indent=2))
 cat=load(old/'catalog-v1/catalog.json');dep=load(old/'catalog-v1/dependencies.json');cr=load(old/'catalog-v1/report.json')
 check('catalog_and_family_dependence_not_inflated',len(cat)==20 and len(dep['family_groups'])==1 and cr['formal_tasks']==0,dict(existing_development_tasks=20,conservative_components=1,independently_sampled_families=None,formal_tasks=0,formal_split=None))
 db=R/'artifacts/reference-r3/development.sqlite';dbhash=hashlib.sha256(db.read_bytes()).hexdigest();check('existing_10000_record_development_DB_hash',dbhash=='bd88a624e318fefc6a09aa0775e2459f1688299b661eeb465018495399bd20df',dict(sha256=dbhash,new_formal_generation=False))
 model=R.parent/'flan-t5-base-7bcac572/model.safetensors';mh=hashlib.sha256(model.read_bytes()).hexdigest();check('existing_model_weight_pin',mh=='1dfb70afdcedceb9f9fae2f9b68e004ad934361fb35b9b2bd50b45ea90790fc8',dict(bytes=model.stat().st_size,sha256=mh,new_download=False,new_generation=False))
 for stem,expected in [('historical-method-replay',400),('historical-ircot-replay',2)]:
  rep=load(A/(stem+'.json'));check(stem,rep['runs']==expected and rep['ledger']==expected and rep['signatures']==expected,rep)
 for folder,expected in [('interval-pilot-status-final',10),('new-multifact-status-final',45),('point-regression-status-final',4)]:
  rep=load(A/folder/'independent-replay.json');check(folder,rep['runs']==expected and rep.get('ledgers',rep.get('ledger'))==expected and rep['signatures']==expected,rep)
 full=load(A/'full-suite-status-final/result.json');check('current_full_suite',full['exit_status']==0 and full['failed']==0 and full['collected']==332,full)
 unit=(A/'unit-status-final.txt').read_text();check('current_R3_unit', 'Ran 170 tests' in unit and unit.rstrip().endswith('OK'),dict(tests=170,exit_code=0))
 protected=[R/'src/evidence_platform/protocol_r3/statistics.py',*sorted((R/'evidence/protocols').glob('*'))];bad=[str(p.relative_to(R)) for p in protected if p.is_file() and p.read_bytes()!=subprocess.check_output(['git','show','b0d3d17:'+str(p.relative_to(R))],cwd=R)]
 check('original_protocol_and_production_statistics_unchanged',not bad,dict(files=len(protected),mismatches=bad))
 source={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((R/'src').rglob('*.py'))}
 for folder in ['interval-pilot-status-final','new-multifact-status-final']:
  check(folder+'_source_binding',source==load(A/folder/'source-fingerprints.json'),dict(source_hash=digest(source)))
 report=dict(status='PASS_EVIDENCE_INTEGRITY' if all(c['status']=='PASS' for c in checks) else 'FAIL_EVIDENCE_INTEGRITY',scope='integrity_and_development_only_NOT_formal_admission',checks=checks)
 (E/'SOURCE_FINGERPRINTS.json').write_text(json.dumps(source,indent=2));(E/'DELIVERY_BINDING_AUDIT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(dict(status=report['status'],checks=len(checks),failures=[x for x in checks if x['status']=='FAIL']),ensure_ascii=False))
 if report['status'].startswith('FAIL'):raise SystemExit(1)
if __name__=='__main__':main()
