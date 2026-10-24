# R00—R16最终符合性矩阵

状态：最终一次性执行授权下的真实开发交付；正式门禁未全部通过，不是正式实验结果。

|规则|原文与实现|实际测试证据|开发范围|正式状态/边界|
|---|---|---|---|---|
|D01-R00|014.txt P018 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/Rules.fingerprint; evaluation.verify_proof|test_R00_wrong_rule_fingerprint；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R01|014.txt P024 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/Rules,closure,assemble; oracle.py/entails|test_R01_monotonic_finite_no_explosion；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R02|014.txt P030 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/Rules,closure,assemble; oracle.py/entails|test_R02_missing_conjunct / test_10_interval_and_conjunction；最新日志匹配2项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R03|014.txt P036 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/Rules,closure,assemble; oracle.py/entails|test_01_type；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R04|014.txt P042 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/unary; oracle.entails|test_11_inverse_conversion；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R05|014.txt P048 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/consequences(alias); access.sources; receipts.bind_receipts|test_03_alias；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R06|014.txt P054 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/unary; oracle.entails|test_11_inverse_conversion；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R07|014.txt P060 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/combine,goal_options; time_codec.py; oracle.entails|test_R07_second_domain_point_boundary; time codec checks: test_09_time, test_21_time_timezone_date, test_22_dst；最新日志匹配4项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R08|014.txt P066 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/combine,goal_options; time_codec.py; oracle.entails|test_10_interval_and_conjunction；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R09|014.txt P072 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/combine,goal_options; time_codec.py; oracle.entails|test_09_time; test_09_time, test_21_time_timezone_date, test_22_dst；最新日志匹配4项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R10|014.txt P078 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/Rules,closure,assemble; oracle.py/entails|test_R10_no_source_proof / test_13_cycle_empty；最新日志匹配2项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R11|014.txt P084 and following paragraph; 015 F1-F6; 016-r3 §2.1；core.py/Rules,closure,assemble; oracle.py/entails|test_R11_cycle_has_no_arbitrary_support；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R12|014.txt P090 and following paragraph; 015 F1-F6; 016-r3 §2.1；evaluation.support_state; development atomic +/- proofs|test_12_conflict；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R13|014.txt P096 and following paragraph; 015 F1-F6; 016-r3 §2.1；evaluation.support_state(ambiguous flag) only|test_12_conflict (state only)；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R14|014.txt P102 and following paragraph; 015 F1-F6; 016-r3 §2.1；oracle.minimal_routes,minimal_record_supports; evaluation.verify_proof|test_R14_inclusion_minimal_not_shortest / test_20_record_minimality；最新日志匹配2项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R15|014.txt P108 and following paragraph; 015 F1-F6; 016-r3 §2.1；oracle.minimal_routes,minimal_record_supports; evaluation.verify_proof|test_02_sources / test_20_record_minimality；最新日志匹配2项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01-R16|014.txt P114 and following paragraph; 015 F1-F6; 016-r3 §2.1；receipts.bind_receipts,verify_submission; access.exposure events|test_R16_receipt_exact_span_and_wrong_goal；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D01|011 P01/R1;014 R00-R16;015 F1-F6;016 §2；core/oracle/time_codec/receipts|R00—R16逐条见上；最新日志匹配0项|PARTIAL|PARTIAL；正式包/数据范围待闭合|
|D02|011 P02;015 RTE1—RTE5;016 §3；core.Fact.key;oracle.minimal_routes|test_02_sources/test_03_alias/test_08_er；最新日志匹配3项|PASS|PARTIAL；正式包/数据范围待闭合|
|D03|011 第二节/P02;016 §3.3；Fact.key;source maps|test_02_sources/test_20_record_minimality；最新日志匹配2项|PASS|PARTIAL；正式包/数据范围待闭合|
|D04|011 P03/P088-P099;016 §4；gate.seal/submit;core.assemble;receipts|test_07_redundancy/test_R16_receipt_exact_span_and_wrong_goal;1000开发run；最新日志匹配2项|PASS|PARTIAL；正式包/数据范围待闭合|
|D05|011 P04a/b;016 §5.7/5.8;AP01；provenance_metrics.source_metrics; prior evaluation.coverage|test_source_unrelated_fragment_not_visible_reference;test_multigroup_and_same_group_dedup;test_proof_minimality_separate_and_no_salvage；最新日志匹配3项|PASS|PARTIAL；正式包/数据范围待闭合|
|D06|011 P04b;014 R12/R13;016 §6；provenance_metrics.negative_output_bounds; prior support_state|test_unknown_fpr_and_observed_false_claim_before_crash；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D07|011 P05;016 §7.1；ExposureGate.expose_many/search|test_04_fragment/test_05_atomic/test_23_s_summary_counts_only_visible；最新日志匹配3项|PASS|PARTIAL；正式包/数据范围待闭合|
|D08|011 P06;016 §7.2/7.3;AP08；Port;fresh per-run gate;trusted offline summary fixture|test_proxy_rejects_unretrieved_and_stage2;500重放；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D09|011 P08;016 §8；5方法共享L gate及组装器；配置分表|pilot-final/summary.json；最新日志匹配0项|PARTIAL|PARTIAL；正式包/数据范围待闭合|
|D10|011 P07/P07b/T1-T5;016 §8；baselines.py;ircot_adapter.py;vendor/bfr|46检查、500重放；BFR官方toy输出；最新日志匹配0项|PARTIAL|PARTIAL；正式包/数据范围待闭合|
|D11|011 P10a/P276/P341/P344/P366-P368;016 §10；DATA_SPLIT_MANIFEST.json;split_exact_task_quotas|test_exact_task_quotas_do_not_split_unequal_families；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D12|011 P10b/P373/P381;016 §10；oracle.minimal_routes;previous full visibility crosscheck|前R3 20案例完整真值证书；test_17_truncation；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D13|用户后续分阶段决定；016 AP10/§10.1；candidate configs;formal gate|test_formal_gate_and_manifest_hash；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|D14|011 P09b;016 §10.2;AP09；resource launch;environment.json;per-run timers|pilot-final/summary;previous R3 preprocessing report；最新日志匹配0项|PARTIAL|PARTIAL；正式包/数据范围待闭合|
|D15|011 P11a/b;016 §9/AP03-06；reliability.score_run,audit_stage_logs (version stage-reliability-0.1); old adjust retained|test_stage_log_damage_and_tail_loss;test_unknown_pollution_scope_uses_clean_evidence;real MemoryError pilot；最新日志匹配2项|PASS|PARTIAL；正式包/数据范围待闭合|
|D16|011 P12a/b;016 §11.1/11.2;统计勘误；statistics.py;preparation.paired_differences|test_18_fixed_weights/test_19_p_holm/test_task_seed_mean_and_failure_in_denominator；最新日志匹配3项|PASS|PARTIAL；正式包/数据范围待闭合|
|D17|011 P12b/P451-P453;016 §13；FORMAL_READINESS.json;require_formal_ready|test_formal_gate_and_manifest_hash；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|AP01|016-r3审批总账/AP节及用户本轮明确约束；provenance_metrics.source_metrics|test_source_unrelated_fragment_not_visible_reference;test_unsubmitted_proof_cannot_gain_source_score；最新日志匹配2项|PASS|PARTIAL；正式包/数据范围待闭合|
|AP02|016-r3审批总账/AP节及用户本轮明确约束；time_codec|time/DST开发用例；最新日志匹配0项|PARTIAL|PARTIAL；正式包/数据范围待闭合|
|AP03|016-r3审批总账/AP节及用户本轮明确约束；reliability.score_run|test_phase1_oom_keeps_diagnostic_but_zeroes_delivery;test_phase2_oom_retains_sealed_search;real MemoryError pilot；最新日志匹配2项|PASS|PARTIAL；正式包/数据范围待闭合|
|AP04|016-r3审批总账/AP节及用户本轮明确约束；reliability.audit_stage_logs,score_run|test_stage_log_damage_and_tail_loss;test_phase2_log_loss_preserves_phase1_and_unknown_is_na；最新日志匹配2项|PASS|PARTIAL；正式包/数据范围待闭合|
|AP05|016-r3审批总账/AP节及用户本轮明确约束；reliability.score_run|test_unknown_pollution_scope_uses_clean_evidence;test_access_stop_cannot_keep_untrusted_raw；最新日志匹配2项|PASS|PARTIAL；正式包/数据范围待闭合|
|AP06|016-r3审批总账/AP节及用户本轮明确约束；provenance_metrics.negative_output_bounds|test_unknown_fpr_and_observed_false_claim_before_crash；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|AP07|016-r3审批总账/AP节及用户本轮明确约束；statistics/preparation|test_18_fixed_weights/test_19_p_holm/test_task_seed_mean_and_failure_in_denominator；最新日志匹配3项|PASS|PARTIAL；正式包/数据范围待闭合|
|AP08|016-r3审批总账/AP节及用户本轮明确约束；gate/Port;cost report|summary/500 replay；最新日志匹配0项|PARTIAL|PARTIAL；正式包/数据范围待闭合|
|AP09|016-r3审批总账/AP节及用户本轮明确约束；development launch|本轮资源报告；最新日志匹配0项|PARTIAL|PARTIAL；正式包/数据范围待闭合|
|AP10|016-r3审批总账/AP节及用户本轮明确约束；split configs|family allocation tests；最新日志匹配0项|PARTIAL|PARTIAL；正式包/数据范围待闭合|
|AP11|016-r3审批总账/AP节及用户本轮明确约束；receipts|test_R16_receipt_exact_span_and_wrong_goal；最新日志匹配1项|PASS|PARTIAL；正式包/数据范围待闭合|
|AP12|016-r3审批总账/AP节及用户本轮明确约束；016附录E、010/011/014/015|原件/Library两次搜索；未取得缺失题文；最新日志匹配0项|PARTIAL|PARTIAL；正式包/数据范围待闭合|
|AP13|016-r3审批总账/AP节及用户本轮明确约束；docs cost split|previous report plus pilot timing；最新日志匹配0项|PARTIAL|PARTIAL；正式包/数据范围待闭合|

不是17条全域均已验收。原文逐字摘录、测试命中清单、新接口及边界见同名JSON；源文件指纹见SOURCE_INDEX.json。专项测试实际139项通过，不能以数量替代语义覆盖。
