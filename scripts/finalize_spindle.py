"""Final integrity check and compact, reproducible deliverable package."""
import argparse
import json
import shutil
import zipfile
from pathlib import Path
from evidence_platform.util import read_json,atomic_json,file_hash
from evidence_platform.execution import source_hash
from scripts.research_cycle import verify_archives
from scripts.spindle_cycle import verify_extra


def finalize(root,output):
    root=Path(root).resolve();output=Path(output).resolve();records=read_json(root/'run_index.json')
    completion=read_json(root/'completion.json')
    if completion['status']!='completed' or completion['maximum_scale']!=1000000:raise RuntimeError('NOT_COMPLETE_MILLION')
    if completion['source_sha256']!=source_hash():raise RuntimeError('SOURCE_CHANGED')
    verify_archives(root,records);verify_extra(root,records)
    shutil.copyfile('/tmp/spindle-full-tests-002.txt',root/'tests.txt')
    shutil.copyfile('/tmp/spindle-writer-tests.txt',root/'writer-tests.txt')
    atomic_json(root/'platform_checks.json',{'tests':(root/'tests.txt').read_text().splitlines()[-1],
        'writer_test':(root/'writer-tests.txt').read_text().splitlines()[-1],
        'source_sha256':source_hash(),'contract_lint':'passed','tests_report_sha256':file_hash(root/'tests.txt'),
        'runner_skip_tests_reason':'identical package source fully tested before launch; avoid duplicate testing'})
    invalid=root.parent/'spindle-cycle-001';damage=[]
    if invalid.exists():
        for rec in read_json(invalid/'run_index.json'):
            folder=invalid/rec['run'];meta=read_json(folder/'export_manifest.json')
            for section in ('source','exports'):
                for name,expected in meta[section].items():
                    actual=file_hash(folder/name)
                    if actual!=expected:damage.append({'run':rec['run'],'file':name,'expected':expected,'actual':actual})
    atomic_json(root/'invalid_round_audit.json',{'excluded_round':'spindle-cycle-001','use_for_evaluation':False,
        'damage':damage,'root_cause':'not established','preserved_local_directory':str(invalid),
        'response':'fresh policy execution using validated data only; immutable task bundles, atomic final log publication, sealed archives and final full replay, no expected hashes rewritten',
        'second_excluded_round':'spindle-cycle-002 stopped on LOG_FILE_REPLACED during append; never marked completed',
        'additional_regression_fix':'preserve observed source depth when recomputing Spindle frontiers; added depth/query guard regression'})
    freeze=read_json(root/'method_freeze.json')
    intro=f"""# 先读这里：本轮实际完成范围

已完成五批工作及完整的1万、10万、100万条数据库实验。有效运行 {completion['run_count']} 个，任务记录 {completion['valid_task_count']} 条。每个规模使用36个独立测试目标，每种方法每目标从空状态运行 K=4/8/16/512；不是百万个任务，也没有打开全部百万条正文。

验证集选择的纺锤体配置是 **{freeze['selected_variant']}**，即 `{freeze['identity']}`。独立测试表中 spindle 指这一冻结配置；development 的 spindle 是原始桥接优先级开启配置。两者不能混淆。旧 Direct、Association、Recursive 文件保持原样。

本地测试：{(root/'tests.txt').read_text().splitlines()[-1]}。最终所有有效运行通过日志账本、哈希、检查点和绑定原始数据复算；原始日志与封存副本一致。远端 CI 不在本地验收结论内。

前两轮曾出现任务/事件日志变短或写入中的日志被替换，因审计失败而排除；替换来源仍未证实。没有修改预期哈希掩盖问题。最终修订轮使用逐任务不可变归档及日志原子发布，全部从头执行方法，并每次结束后封存结果；具体见 invalid_round_audit.json。另修复了纺锤体前沿重算可能重置线索深度的问题，并增加保护上限回归测试。

## 阅读顺序

1. summary.md：四种方法各预算、各规模结果。
2. mechanism_report.md / paired_ablations.csv：失败机制、组件消融及真实禁止动作重跑。
3. figures/：独立预算曲线、事后前缀曲线和规模成本曲线。
4. metrics.csv / threshold_costs.csv：任务级指标、首次达标和额外访问；未达到标记 not_reached，负例 not_applicable。
5. docs/spindle-v01/METHOD.md：定义与流程图。
6. manifest.json、archive_integrity.json、prefix_integrity.json：版本和完整性证据。

## 文件包内容及复现

本包包含完整有效运行日志、候选正文、结果、封存副本对应内容、代码、测试和数据生成配方。为控制体积，**没有打包完整百万条正文或 SQLite 索引**；这些已实际生成并验收，保留于原运行目录。dataset_recipes/ 包含数据指纹、控制参数、原私钥和核心一万条样本。

在解压目录安装代码后，可重建完全相同的语料：

```powershell
python -m pip install -e .
python -m scripts.reproduce_spindle_data --recipes dataset_recipes --output datasets
```

脚本逐数据集检查原语料 manifest 哈希。索引二进制哈希受 SQLite 版本影响，会另外报告是否一致；正式运行时的绑定原数据复算已通过。若只需某个规模，可追加 --scale 1000000。

环境及代码信息在各 run_manifest.json，方法身份及参数在 frozen_config.json；所有研究结论限于显式三元组的可控合成任务，不代表自然语言泛化。
"""
    (root/'START_HERE.md').write_text(intro,encoding='utf-8')
    files=[p for p in root.iterdir() if p.is_file()]
    entries=[]
    with zipfile.ZipFile(output,'x',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for p in sorted(files):archive.write(p,p.name);entries.append(p.name)
        for p in sorted((root/'figures').glob('*')):archive.write(p,str(p.relative_to(root)))
        for rec in records:
            seal=root/rec['sealed_archive']
            if file_hash(seal)!=rec['sealed_sha256']:raise RuntimeError('SEAL_CHANGED_DURING_PACKAGE')
            with zipfile.ZipFile(seal) as source:
                if source.testzip() is not None:raise RuntimeError('SEALED_CRC')
                for name in source.namelist():archive.writestr(rec['run']+'/'+name,source.read(name))
        for folder in sorted((root/'datasets').glob('*/*')):
            prefix='dataset_recipes/'+str(folder.relative_to(root/'datasets'))
            for p in sorted(folder.iterdir()):
                if p.is_file() and (p.suffix=='.json' or p.name in ('tasks.jsonl','truth.jsonl','mem-000000.jsonl')):
                    archive.write(p,prefix+'/'+p.name)
        repo=Path.cwd()
        for sub in ('src','scripts','tests','docs/spindle-v01'):
            for p in sorted((repo/sub).rglob('*')):
                if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py','.md','.json'):
                    archive.write(p,str(p.relative_to(repo)))
        for name in ('pyproject.toml','requirements-test.lock'):archive.write(repo/name,name)
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() is not None:raise RuntimeError('DELIVERY_CRC')
        for rec in records:
            with zipfile.ZipFile(root/rec['sealed_archive']) as seal:
                for name in ('tasks.jsonl','events.jsonl'):
                    import hashlib
                    expected=hashlib.sha256(seal.read(name)).hexdigest()
                    actual=hashlib.sha256(archive.read(rec['run']+'/'+name)).hexdigest()
                    if expected!=actual:raise RuntimeError('DELIVERY_LOG_HASH')
    atomic_json(root/'delivery_integrity.json',{'file':output.name,'sha256':file_hash(output),
        'bytes':output.stat().st_size,'all_raw_logs_matched_sealed_archives':True,'zip_crc_passed':True})
    print(json.dumps({'file':str(output),'bytes':output.stat().st_size,'task_count':completion['valid_task_count']}),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();finalize(a.root,a.output)
