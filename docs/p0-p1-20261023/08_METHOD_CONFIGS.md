# P1-05 方法配置与版本

状态：仅开发验收与审批候选；不批准D01规则包、D13、正式参数或协议冻结。保留全部既有A/B，不编造AP12原题。

新版本候选配置在configs/p0-p1-20261023/，原configs/formal-preparation保留，不覆盖此前运行身份。五基础方法使用pipeline.execute、公开typed规则v2时间修复、统一组装器/核验器；源码hash文件列全模块SHA256，不能用新的指纹冒充历史旧运行配置。原生算法未改，评估与运行链路版本变化明确披露。

IRCoT继续沿原ircot_l_candidate.json：模型google/flan-t5-large是候选，revision/权重/tokenizer缺失，温度0/context2048/output128/step10/perstep2等只是待审批开发候选，不叫作者原生配置已复现。原提示与SQLite替代Elasticsearch差异必须复核；不能用latest，也不能把model_revision=null配置放行。

原四方法文件保留，不因名字相同自动具备typed新接口资格。正式方法名单、模型/权重/提示/解析/资源/停止/随机重复都要形成最终身份；目前仅有5基础开发候选配置可运行，不足论文主比较。

