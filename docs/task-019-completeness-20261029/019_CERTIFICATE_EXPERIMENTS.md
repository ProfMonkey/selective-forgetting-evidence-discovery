# 019_CERTIFICATE_EXPERIMENTS — 实际测试记录

环境：Linux x86_64、Python 3.13.5、标准库，无第三方依赖。命令：

    cd research/task-019
    python -m unittest -v

结果：19 tests, OK（约 0.003 秒）。逐项记录在 research/task-019/TEST_RUN.txt，机器结果在 research/task-019/RESULTS.json。

覆盖：完整支持族；漏一条最小路线；无效 record ID；非最小支持；重复支持；重复来源作为不同记录支持；不支持规则；空 scope；证书缺失/损坏；枚举提前停止；规模上限；访问预算耗尽；可信 HMAC、伪造签名和 scope 不匹配；普通哈希不能替代可信声明；有限域内无支持的目标；非空有向环不能由空路径证明。

这些测试验证的是有限原型，不是生产真值通过测试。原型不实现正式规则包，也未进行大型性能实验。HMAC 密钥仅用于测试，不得用于真实部署。
