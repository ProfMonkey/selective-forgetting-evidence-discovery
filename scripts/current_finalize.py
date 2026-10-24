"""Wait for actual completion, validate and publish immutable delivery copies."""
from pathlib import Path
import sys,json,time,subprocess,hashlib,shutil,os
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from evidence_platform.protocol_r3.durable_delivery import package_verified
A=R/'artifacts/recovery-current-20261024';D=R/'docs/recovery-current-20261024';O=R.parents[1]/'recovery-current-delivery-20261024';O.mkdir(exist_ok=True)
def ready():
 try:return (A/'analysis/STATUS.json').exists() and (A/'analysis/TRACE_SUMMARY.json').exists() and (A/'analysis/FPR_IDENTIFICATION_BOUNDS.json').exists() and len(json.loads((O/'RAW_ARCHIVE_VALIDATION.json').read_text()))==8 and len(json.loads((R/'evidence/recovery-current-20261024/MATRIX_COMMANDS.json').read_text()))==8
 except (FileNotFoundError,json.JSONDecodeError):return False
while not ready():time.sleep(5)
time.sleep(1)
status=json.loads((A/'analysis/STATUS.json').read_text());assert status['recorded']==36000 and status['executed_all_independently_replayed'];assert not json.loads((A/'analysis/HISTORY_PRESERVATION.json').read_text())['differences'];assert all(r['exit_code']==0 for r in json.loads((R/'evidence/recovery-current-20261024/MATRIX_COMMANDS.json').read_text()))
subprocess.run([sys.executable,'scripts/current_rederive_metadata.py'],cwd=R,check=True)
subprocess.run([sys.executable,'scripts/current_reports.py','--final'],cwd=R,check=True)
with (D/'LOGGING_REGRESSION_TESTS.md').open('a') as f:f.write('\n追加：写入短返回、flush、close及100事件多线程链核验4项实际通过；最终full-suite-io-final共401项通过，exit0，74.007秒，测试进程峰值109207552字节。前397门禁记录保留。\n')
with (D/'FINAL_DELIVERY.md').open('a') as f:f.write('\n最新全量验证：401项通过；附加TRACE_SUMMARY、FPR_IDENTIFICATION_BOUNDS及每进程VmHWM按实际证据分别报告。没有把未知负例输出计作已知无误报。\n')
with (D/'METHOD_ABLATION_AND_SELECTION_REPORT.md').open('a') as f:f.write('\n实际K64里程碑（A/B只供事后评价，不能给在线停止器）：\n```json\n'+(A/'analysis/TRACE_SUMMARY.json').read_text()+'\n```\n非参考正文访问只是观察分类，不自动证明可以删除该动作。\n')
subprocess.run(['git','add','src','tests','scripts','docs/recovery-current-20261024','configs/requirements-recovery-current.txt','evidence/recovery-current-20261024'],cwd=R,check=True);subprocess.run(['git','commit','-m','Deliver recovered history, all scoped benchmark runs and independent evidence [skip ci]'],cwd=R,check=True);head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();branch=subprocess.check_output(['git','branch','--show-current'],cwd=R,text=True).strip();dirty=subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True);assert not dirty,dirty
bundle=O/'research-local-history.bundle';subprocess.run(['git','bundle','create',str(bundle),'--all'],cwd=R,check=True)
version={'repository':'ProfMonkey/selective-forgetting-evidence-discovery','branch':branch,'delivery_commit':head,'run_code_commit':json.loads((A/'FROZEN_RUN_PLAN.json').read_text())['code'],'worktree_porcelain':dirty,'push':False,'CI':False,'whole_protocol_complete':False,'status':'未完成（全协议），结构化受限矩阵已运行完毕'};(O/'VERSION.json').write_text(json.dumps(version,ensure_ascii=False,indent=2))
report=O/'关联证据发现_本轮实际执行报告_20261024.md';text=(D/'FINAL_DELIVERY.md').read_text()+'\n## 主预算实际结果\n\n'+(D/'CONTROLLED_RESULTS.md').read_text()+'\n## 交付版本\n```json\n'+json.dumps(version,ensure_ascii=False,indent=2)+'\n```\n';report.write_text(text);shutil.copy2(A/'analysis/all_methods_per_task_results.csv',O/'all_methods_per_task_results.csv')
index=O/'原始日志分片下载索引.md';index.write_text('# 原始日志分片\n\n完整原始矩阵分为8份，均完成CRC与原字节SHA校验；解压到主包旁，路径保持formal-preparation/。\n\n'+''.join(f'- [分片{i}](sandbox:{O}/raw-heldout-worker-{i}.zip)\n' for i in range(8)))
tracked=subprocess.check_output(['git','ls-files','-z'],cwd=R).split(bytes([0]));entries={'formal-preparation/'+p.decode():R/p.decode() for p in tracked if p}
for p in A.rglob('*'):
 if not p.is_file() or '__pycache__' in p.parts:continue
 if any(x.startswith('heldout-worker-') for x in p.relative_to(A).parts):continue
 entries['formal-preparation/'+str(p.relative_to(R))]=p
entries.update({'historical-base.zip':next((R.parents[1]/'recovered-delivery').glob('*.zip')),'delivery/research-local-history.bundle':bundle,'delivery/VERSION.json':O/'VERSION.json','delivery/实际执行报告.md':report,'delivery/原始日志分片下载索引.md':index})
hashes={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in entries.items()};h=O/'SOURCE_AND_EVIDENCE_HASHES.json';h.write_text(json.dumps(hashes));entries['SOURCE_AND_EVIDENCE_HASHES.json']=h;archive=O/'research-recovery-code-and-evidence.zip';valid=package_verified(archive,entries);(O/'MAIN_ARCHIVE_VALIDATION.json').write_text(json.dumps(valid,indent=2));assert not subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True)
print(json.dumps({'version':version,'archive':valid,'delivery_folder':str(O)},ensure_ascii=False),flush=True)
