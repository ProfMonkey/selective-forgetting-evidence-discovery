"""Prepare blinded human handoff files; no invented identities or judgements."""
import json,hashlib,sys,random
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.core import digest

def main():
 out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);cat=json.loads((R/'artifacts/p0-closure-20261023/catalog-v1/catalog.json').read_text());items=[];private=[]
 for r in cat:
  public={'question':' and '.join(f"{g['subject']} {g['relation']} {g['object']}" for g in r['goals']),'explicit_goal_fields':r['goals'],'sources':[{'source_id':m,'source_sha256':v['sha256'],'text':v['text']} for m,v in r['source_records'].items()],'task_kind':'R13 interpretation audit of existing structured developer fixture; not a complete natural-language interpretation dataset'}
  bid='blind-'+digest(['annotation-blind-v1',r['task_id']])[:16];item={'blind_id':bid,'item_hash':digest(public),'input':public};items.append(item);private.append({'blind_id':bid,'original_task_id':r['task_id'],'family_id':r['family_id'],'reference_routes_omitted_from_reviewer_packet':True})
 # Existing licensed repository demonstration, NOT downloaded external data.
 source=(R/'configs/final-execution-20261023/official-one-demonstration.txt').read_text();source=source[:source.find('\nQ:')];summary={'source_id':'official-ircot-prompt-example','source_text':source,'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'source_commit':'StonyBrookNLP/ircot@3c1820f698eea5eeddb4fba3c56b64c961e063e4','source_path':'prompts/hotpotqa/gold_with_2_distractors_context_cot_qa_flan_t5.txt','proposed_summary':'John Lennon wrote Walls and Bridges during his separation from Yoko Ono.','proposed_facts':[],'task_kind':'R16 human entailment/span/normalization review; proposed summary is UNJUDGED, not a truth label','license_note':'official repository prompt reused from existing read; Wikipedia-derived text needs attribution/share-alike provenance audit before formal derived dataset release'};items.append({'blind_id':'blind-'+digest(summary)[:16],'item_hash':digest(summary),'input':summary})
 for arm,seed in [('reviewer_A',2026102321),('reviewer_B',2026102322)]:
  folder=out/arm;folder.mkdir();ordered=list(items);random.Random(seed).shuffle(ordered)
  (folder/'items.json').write_text(json.dumps(ordered,ensure_ascii=False,indent=2));forms=[{'blind_id':x['blind_id'],'item_hash':x['item_hash'],'annotation_version':'human-review-package-1','reviewer_id':None,'independence_attestation':None,'reviewed_at_ISO8601':None,'decision':None,'reason':None,'interpretations':[],'evidence_spans':[],'normalized_facts':[],'source_dependencies':[],'remaining_ambiguities':[]} for x in ordered];(folder/'responses_to_fill.json').write_text(json.dumps(forms,ensure_ascii=False,indent=2))
 (out/'private_mapping.json').write_text(json.dumps(private,indent=2));(out/'reviewer_registry_to_fill.json').write_text(json.dumps({'status':'NO_HUMAN_ENROLLED','persons':[],'required_fields':['reviewer_id','verified_person_reference','consent','independence_confirmation','role','identity_verification_record'],'warning':'different strings or model personas do not prove different actual people'},indent=2))
 (out/'adjudication_to_fill.json').write_text(json.dumps({'third_reviewer_id':None,'item_hash':None,'initial_review_hashes':[],'adjudicated_at_ISO8601':None,'decision':None,'reason':None,'annotation_version':'human-review-package-1'},indent=2))
 text='''# 独立标注交付说明

当前真实初审0、第三人裁决0、一般摘要人工核验0。所有空值必须由实际人员填写，不得用AI角色补齐。开发夹具21项不等于正式任务或已完成标注。

1. 项目负责人核验两位实际不同人员并记录登记；各自只接收reviewer_A或reviewer_B目录，不互看判断，不接触算法输出、方法名、支持路线真值或成绩。
2. R13：阅读公开问题及必要来源，列出合理解释、歧义、未知字段；不得按算法能找到什么选择解释。每个解释列事实签名、时间/情境、别名依赖及理由。结构化问题只是流程练习，不能证明自由文本解释全集已穷尽。
3. R16：从原文核验候选摘要中的每个事实；记录source_id、Python字符[start,end)跨度、原文摘录、规范事实、别名/时间/情境与依赖。部分蕴含逐事实裁决，无法定位/过度概括/缺来源记UNJUDGED或UNSUPPORTED；hash正确不证明蕴含。正反冲突分别记录。
4. 两人独立完成且各自封存响应hash/时间后才比较。分歧交实际第三人，提供两份初审hash及原文，填写裁决理由；负责人维护保密人员映射。不一致不强行计分。
5. 质量审计逐项检查item hash、来源hash、跨度摘录一致、时间/理由/人员登记、两份独立初审和必要第三人。任何缺失保持UNJUDGED，不设未获批的正确率阈值。
6. 正式前冻结输入清单/版本/hash及裁决；审核信息与搜索可见信息分离，不能把人工参考路线送进方法。private_mapping不发初审人员。自然正文许可和合理解释完整性仍须单独核查。

模板字段及严格检查是工程交付，不是实际标注证据。环境没有真实人类标注服务授权，未发送外部邀请。
''';(out/'INSTRUCTIONS.md').write_text(text)
 (out/'manifest.json').write_text(json.dumps({'status':'READY_FOR_REAL_HUMAN_HANDOFF_NOT_ANNOTATED','items':len(items),'structured_development_items':20,'natural_summary_proposal_items':1,'real_first_reviews':0,'real_adjudications':0,'real_summary_verifications':0,'files':{str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*') if p.is_file()}},indent=2));print('annotation handoff items',len(items),'real human judgements 0')
if __name__=='__main__':main()
