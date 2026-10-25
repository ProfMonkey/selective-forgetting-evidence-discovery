from pathlib import Path
import json,csv,shutil,hashlib
R=Path(__file__).resolve().parents[1];A=R/'artifacts/continuation-20261025';O=A/'delivery';rows=json.loads((A/'analysis/PER_CELL.json').read_text());agg=json.loads((O/'13_AGGREGATE_RESULTS.json').read_text());matrix=json.loads((O/'03_PROTOCOL_CONFORMANCE_MATRIX.json').read_text())
cols=['cell_id','task_id','family_id','stratum','variant','method','K','seed','status','run_id','SR','proof_SR','ER','source_coverage','opened','queries','acquisition_seconds','pipeline_seconds','phase1_stop','phase2_stop','positive_claim_raw','positive_claim','proofs','log_sha256','archive']
with (O/'PER_CELL_METRICS.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(rows)
with (O/'AGGREGATE_RESULTS.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(agg[0]));w.writeheader();w.writerows(agg)
with (O/'RULE_CONFORMANCE_MATRIX.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(matrix[0]));w.writeheader()
 for row in matrix:w.writerow({**row,'actual_current_passed_nodes':';'.join(row['actual_current_passed_nodes'])})
for name in ['MODEL_CALL_AUDIT.json','FULL_CORPUS_TRUTH_AUDIT.json','ORACLE_COST_DIAGNOSIS.json','PREPROCESSING_PROFILE.json','POSTRUN_RECONCILIATION.json']:
 shutil.copy2(A/name,O/name)
for name in ['result.json','test-events.json','pytest.txt']:shutil.copy2(A/'full-suite'/name,O/('TEST_'+name))
for p in (R/'evidence/continuation-20261025').iterdir():
 if p.is_file():(O/'execution-evidence').mkdir(exist_ok=True);shutil.copy2(p,O/'execution-evidence'/p.name)
md='# 各方法完整预算曲线（固定结构化基准）\n\nSR为任务内路线覆盖比例的宏平均，不是“全部任务成功百分比”。除Yen域外资格不同外，正例完整参考队列为164项；Yen须看原表n，不与混合域直接作总分比较。所有31名称包括配置和消融，非31种独立论文算法。\n\n|配置|K4|K8|K16|K32|K64|K16证明SR|\n|---|---:|---:|---:|---:|---:|---:|\n'
for n in sorted({r['method'] for r in agg}):
 vals=[next(r for r in agg if r['method']==n and r['K']==K) for K in [4,8,16,32,64]]
 def p(x):return 'NA' if x is None else f'{100*x:.2f}%'
 md+='|'+n+'|'+'|'.join(p(r['SR_positive_macro']) for r in vals)+'|'+p(vals[2]['proof_SR_positive_macro'])+'|\n'
(O/'ALL_METHOD_RESULTS.md').write_text(md)
p=O/'01_DELIVERY_REPORT.md';s=p.read_text();s+='''\n## 如何理解这次结果\n\n主层45项中，纺锤体、递归、best-first均为100%，实际观察差为0个百分点，不代表已证明总体等效。164项完整参考正例的辅助层中，纺锤体88.57%、递归79.98%、best-first92.43%；纺锤体高于递归8.59个百分点，低于best-first3.86个百分点。这里是路线宏平均，不是任务成功率。\n\n事后成本诊断发现主层每任务本地构造记录最多13条，参考路线并集的最小正文覆盖下界最多10条；K16足以让多种充分探索方法饱和。该下界只作诊断，不给搜索方法，不是合法搜索基线。\n\n全表见ALL_METHOD_RESULTS.md、CSV；正反SR/ER、证明成功率与FPR分母分别报告。FPR只判断证明型正向提交误报，不是自然语言问答正确率。\n\n本次37200计划单元中36250为实际运行并独立重算，950为预先规定的不适用（含未知时间与Yen域外），没有缺失或重复。IRCoT发生2868次逻辑调用，对717次实时共享计算；所有源记录先合法暴露，提示词、输出和调用事件哈希已逐项核对，没有历史答案回放。\n\n首批8个结构化任务完成核验并保存后继续余批；IRCoT按每任务五预算核验保存后续跑，没有另造“独立单单元冒烟”历史。一个全NA分片在归档完成后复制可选索引失败，原exit1保留；索引补建和保存均未执行搜索或改分。\n\n旧runner的scope字符串仍写DEVELOPMENT_ONLY，原始文件未追改。本次资格由formal_admission=True、formal_scope.manifest_hash及任务／语料／规则绑定确认。不能只凭旧显示字符串判定，也不能据此声称整体协议已经冻结。\n\n限定范围：当前是四层受控结构化基准，不是原五层计划或全部困难场景的完整实现。自然语言独立金标准、同名歧义、多目标及复杂真实关系等未覆盖范围仍保留，未静默删除或算作通过。\n''';p.write_text(s)
p=O/'05_DATA_CARD.md';p.write_text(p.read_text()+'''\n本次四层结构化范围不是原五层规划全部实现。纯副本仍按来源记录ID计首次暴露，关系路线按规范事实去重，不以不同存储ID增加路线。真实来源事件及转载链的完整归一化未因合成分组自动获得认证。\n''')
p=O/'02_ROOT_CAUSE_AND_REPAIR.md';p.write_text(p.read_text()+'''\n全NA分片188的可选PROGRESS索引缺失导致子进程exit1；其150条不适用资格及归档全部完整。补建衍生索引并另存真实上传凭据，未覆盖首失败记录、未重跑或重评分。辅助全语料检查脚本曾误读assemble返回的操作数为截断标记；错误日志保留，修正后2390项全语料检查全部一致。\n''')
(O/'RAW_DATA_ACCESS.md').write_text('原始单元归档逐文件索引见RAW_ARCHIVE_INDEX.json；完整冻结配置与验证包：libfile_b361177f4b2c8191bb91d04d50033f87；原始数据检查点：libfile_8dea44bb1ee88191a9214b3f19926749。01—17仅为本交付包条目索引，不是新协议编号。\n')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
names=['direct','association','recursive','spindle','rank_best','ircot_official_core_budgeted'];fig,axes=plt.subplots(1,2,figsize=(11,4.2))
for ax,col,title in [(axes[0],'primary_SR','Primary: noncopy multi-route (n=45)'),(axes[1],'SR_positive_macro','Secondary: complete positive tasks (n=164)')]:
 for name in names:
  rs=[next(r for r in agg if r['method']==name and r['K']==K) for K in [4,8,16,32,64]];ax.plot([r['K'] for r in rs],[100*r[col] for r in rs],marker='o',label=name)
 ax.set_xscale('log',base=2);ax.set_xticks([4,8,16,32,64],labels=['4','8','16','32','64']);ax.set_ylim(0,103);ax.set_xlabel('Unique-record body budget K');ax.set_ylabel('Mean complete-route coverage (%)');ax.set_title(title,fontsize=10);ax.axvline(16,color='gray',linestyle=':',linewidth=1);ax.grid(alpha=.2)
axes[1].legend(fontsize=7);fig.tight_layout();fig.savefig(O/'BUDGET_CURVES.png',dpi=180);plt.close(fig)
print('EXTRA_OUTPUTS',len(rows),len(agg),len(matrix))
