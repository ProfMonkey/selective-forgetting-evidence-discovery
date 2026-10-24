# 实际测试与首次失败

- RACE_COMMANDS.json：真实旧commit_delivery返回完成后截尾，before退出1断言FALSE_SUCCESS；同一故障在新核验路径after退出0，状态INCOMPLETE。
- regression-before.txt是新增检查API缺失的首次红记录；它不代替上项真实缺陷复现。
- relocation-red.txt/green.txt：运输副本截尾，旧路径指向原件造成错误通过；修复后检查副本本身。
- targeted-green 12项；最终relocation-green 13项。write/permission/fsync/link异常注入与实际子进程中断须区分，不能把全部都称为真实磁盘故障。
- 全量v1=385项、final=396项、portable=397项均实际通过；每次stdout、测试节点、退出码、资源在对应full-suite*/result.json，不互相替代。
- FAULT_CAMPAIGN.json 64实际子进程控制；FAULT_CAMPAIGN_RANDOM.json另64随机选择中断阶段，seed2026102421。实际SIGKILL(-9)、退出7、正常及提交后kill均记录。不是128个研究任务。
- 当前阶段没有真实电源故障/磁盘硬件损坏测试，不能扩大测试结论。统计函数单元通过不等于置信区间校准通过。

追加：写入短返回、flush、close及100事件多线程链核验4项实际通过；最终full-suite-io-final共401项通过，exit0，74.007秒，测试进程峰值109207552字节。前397门禁记录保留。
