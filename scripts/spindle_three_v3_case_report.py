"""Choose diagnostic examples deterministically after locked analysis; no retuning."""
from pathlib import Path
import json,zipfile,csv,collections
R=Path(__file__).resolve().parents[1];A=R/'artifacts/spindle-three-v3-20261026'
D=R.parent/'dev-inputs/artifacts/closure-20261024/new-benchmark-v2'

def main():
    plan=json.loads((R/'configs/spindle-three-v3-20261026/FROZEN_PLAN.json').read_text());tasks={t['task_id']:t for t in json.loads((D/'TASKS.json').read_text()) if t['split']=='development'}
    truth=json.loads((D/'TRUTH.json').read_text());rows=[r for p in sorted((A/'rows').glob('*.json')) for r in json.loads(p.read_text())];idx={(r['task_id'],r['method'],r['K']):r for r in rows}
    out=['# 三种调度的逐例轨迹诊断\n\n案例仅解释已观察动作；没有重新运行反事实干预，不把相关性当成因果。按K16相对v1差值最差/最好、task ID打破平局选例，不能用于修改本轮参数。\n'];details=[]
    for m in plan['methods'][3:]:
        positive=[t for t in tasks.values() if t['complete'] and t['positive_routes']>0]
        ranking=sorted(positive,key=lambda t:(idx[t['task_id'],m,16]['SR']-idx[t['task_id'],'spindle_rank_aware_v1',16]['SR'],t['task_id']))
        chosen=[('worst',ranking[0]),('best',sorted(positive,key=lambda t:(-(idx[t['task_id'],m,16]['SR']-idx[t['task_id'],'spindle_rank_aware_v1',16]['SR']),t['task_id']))[0])]
        for label,t in chosen:
            rr=idx[t['task_id'],m,16];bb=idx[t['task_id'],'spindle_rank_aware_v1',16];ref=truth[t['task_id']]['positive'];ids=set(ref['ids'])
            with zipfile.ZipFile(A/'raw'/(t['family_id']+'.zip')) as z:
                r=json.loads(z.read(rr['run_id']+'/report.json'));base=json.loads(z.read(bb['run_id']+'/report.json'))
                es=[json.loads(s) for s in z.read(rr['run_id']+'/report.jsonl').splitlines()]
                native=[e['native'] for e in es if e['kind']=='method_action' and e.get('action')=='native_policy_trace'];selected=[e for e in native if e['kind']=='candidate_selected'];states=[e for e in native if e['kind']=='v3_selection_state']
                missing=sorted(ids-set(r['candidate_ids']));onlycandidate=sorted(set(r['candidate_ids'])-set(base['candidate_ids']));onlybase=sorted(set(base['candidate_ids'])-set(r['candidate_ids']))
                case=dict(method=m,label=label,task_id=t['task_id'],family_id=t['family_id'],stratum=t['stratum'],variant=t['variant'],K=16,SR=rr['SR'],v1_SR=bb['SR'],missing_reference_sources=missing,opened_only_new=onlycandidate,opened_only_v1=onlybase,raw_archive=str((A/'raw'/(t['family_id']+'.zip')).relative_to(R)),run_id=rr['run_id'],selections=selected,selection_states=states)
                details.append(case)
                out.append(f"\n## {m} / {label}\n\n任务 `{t['task_id']}`；family `{t['family_id']}`；{t['stratum']} / variant {t['variant']}。K16 SR={rr['SR']:.6f}，v1={bb['SR']:.6f}。\n\n")
                out.append('|打开次序|来源ID|查询内排名|分支权重|公平轮|属于参考来源并集|\n|---:|---|---|---|---|---|\n')
                for i,e in enumerate(selected,1):out.append(f"|{i}|`{e['memory_id']}`|{e['query_ranks']}|{e['branch_weights']}|{e['fairness_turn']}|{e['memory_id'] in ids}|\n")
                out.append(f"\n仍未打开参考来源：`{missing}`。新方法独有打开：`{onlycandidate}`；v1独有打开：`{onlybase}`。来源缺失不等于路线必然缺失，副本和多事实记录仍按原验证器判定。非参考来源可能有导航价值，不能仅凭该列认定浪费。\n")
                if m.endswith('boundary_priority_v3'):out.append('边界只表示当前观察图压缩分量的外缘，不保证真实收益；误识别的程序错误由独立轨迹审核检查，观察边界最终无收益则是启发式风险，两者分开。\n')
                if m.endswith('budget_focus_v3'):out.append('前8次选择与v1完全相同；第9次开始，候选消费过的分支获得1.5权重。该状态不是证明贡献标签，可能强化早期错误方向。\n')
                if m.endswith('candidate_window_v3'):out.append('只有当前原始排名窗口的贡献参与RRF，低排名alias可被延迟；绝对排名、窗口推进及分页由独立日志重构检查。\n')
    # Show a concrete rank>=7 alias if one was returned, including an unopened one.
    alias_example=None
    for t in sorted(tasks.values(),key=lambda t:t['task_id']):
        rr=idx[t['task_id'],'spindle_candidate_window_v3',16]
        if rr['status']!='EXECUTED_REPLAYED':continue
        alias_ids={m for m,fs in truth[t['task_id']]['records'].items() if any(f['relation']=='alias' for f in fs)}
        if not alias_ids:continue
        with zipfile.ZipFile(A/'raw'/(t['family_id']+'.zip')) as z:
            es=[json.loads(s) for s in z.read(rr['run_id']+'/report.jsonl').splitlines()];native=[e['native'] for e in es if e['kind']=='method_action' and e.get('action')=='native_policy_trace']
            ranked=[dict(memory_id=mid,query=e['query'],rank=e['offset']+i+1) for e in native if e['kind']=='ranking_observed' for i,mid in enumerate(e['ranked_ids']) if mid in alias_ids and e['offset']+i+1>=7]
            if ranked:
                ss=[e for e in native if e['kind']=='candidate_selected'];alias_example=dict(task_id=t['task_id'],run_id=rr['run_id'],ranked=ranked,opened=[dict(step=i+1,memory_id=e['memory_id'],ranks=e['query_ranks']) for i,e in enumerate(ss) if e['memory_id'] in alias_ids]);break
    out.append('\n## 低排名alias窗口例\n\n```json\n'+json.dumps(alias_example,ensure_ascii=False,indent=2)+'\n```\n\n若未打开，不能声称它已被发现；若因另一查询更早打开，也不等于未开放窗口提前贡献RRF。\n')
    out.append('\n## 程序性误判与死分支的报告边界\n\n分页/耗尽误判、越权、窗口提前参与和图更新错误以独立轨迹断言结果为准；没有观察到这类错误时明确报告未观察到，不编造失败案例。查询空结果属于可观察死查询，但一条非参考记忆是否可以省略，仍需另开预登记干预实验。此次不组合或调整组件。\n')
    (A/'CASES.md').write_text(''.join(out));(A/'CASE_DETAILS.json').write_text(json.dumps({'cases':details,'late_alias':alias_example},indent=2))
    print('WROTE',len(details),'cases')
if __name__=='__main__':main()
