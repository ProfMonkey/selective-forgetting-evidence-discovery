# 真实修复

|层|实际修改|边界|
|---|---|---|
|事件|access.py独占初次绑定、单进程所有权、线程锁；写入/flush/fsync/close成功后进入内存；拒绝外部尺寸变动|合作式代理，不是恶意进程安全沙箱|
|终态|pipeline.py显式run_terminal绑定proof/receipt哈希，保留原阶段失败码|失败终态不是科研成功|
|持久化|durable_delivery.py独占交付目录；内容寻址只读副本；proof文件；manifest后SQLite PENDING、发布report后VERIFIED|终态含义为运输完整，research_success单独记录|
|消费|verify_delivery复核活文件、proof、备份、manifest与SQLite状态|不能仅看report存在|
|异地副本|从调用者实际report目录定位对应日志，按原哈希核验新副本|不错误地检查旧绝对路径；有实际red/green回归|
|归档|pending独占写、flush/fsync、CRC及逐成员原字节哈希后硬链接发布|不覆盖历史，半成品不发布|

新矩阵每个实际单元立即调用verify_delivery，并以独立runner注册表复核事件签名、逐来源正文跨度、预算、C⊆O、实际提交与receipt、最小证明和SR/ER。评估器不补证、不裁剪冗余证明。缺日志/备份/manifest不能静默跳过。旧文件不会因为有新副本而追溯改成成功。
