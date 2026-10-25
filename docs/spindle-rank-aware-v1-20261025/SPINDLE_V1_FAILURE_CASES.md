# 可定位的成功、退化与失败案例

以下为实验全部结束后按各 variant、K8/K16、配置对原版的最大正/负配对差自动选择，用于诊断，不是挑选开发样本或调参。完整事实及事件序列见 DEVELOPMENT_TRACE_CASES.json 和对应家族包。

## task-c4da0c70653013e0bfc2953e3bd0daa8 / K8 / variant 0 / hub

对比 rank_best，SR 差 +100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 66.67%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-86463094eacdc0dba0b8a8e8.zip`，成员 `dev-969d7d3a217a121713d9488b06ab/report.json`。
- rank_best：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-86463094eacdc0dba0b8a8e8.zip`，成员 `dev-52070dff4b68e395a67fcb45db46/report.json`。
## task-f8b96e4f8854f357633332cc2712efd2 / K8 / variant 0 / chain

对比 rank_best，SR 差 -100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-6d542f87e3f89a9eac87924b.zip`，成员 `dev-8ef559be6e7c5a09013ea4b2e666/report.json`。
- rank_best：SR 0.00%，ER 83.33%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-6d542f87e3f89a9eac87924b.zip`，成员 `dev-887b1a1eeed1ea780cc777c6a53c/report.json`。
## task-317f907ed10b1de4f849b79df4338e5f / K8 / variant 0 / hub

对比 spindle_hub_v1，SR 差 +100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 80.00%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 2；包 `family-1b118a1b848cb4ac99a8857e.zip`，成员 `dev-04ae1cbf0c77ff635f3beb6b011a/report.json`。
- spindle_hub_v1：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 2；包 `family-1b118a1b848cb4ac99a8857e.zip`，成员 `dev-47dde6c178497318b51a0532a0a3/report.json`。
## task-d9758b5d9947b31e7910e239e23ce052 / K8 / variant 0 / hub

对比 spindle_hub_v1，SR 差 -100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 2；包 `family-1b9ef32da34c576748e34f86.zip`，成员 `dev-35d56af2877d51b90b619eda1dfb/report.json`。
- spindle_hub_v1：SR 0.00%，ER 66.67%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 2；包 `family-1b9ef32da34c576748e34f86.zip`，成员 `dev-2cf7e8c3278296f7cfe9c3896475/report.json`。
## task-1bb5e412a746711845e52de6aed8940e / K8 / variant 0 / hub

对比 spindle_rank_aware_v1，SR 差 +100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 66.67%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 2；包 `family-738560f7be61c6861b5079d8.zip`，成员 `dev-5c536359217205c4521d6bb6d8d7/report.json`。
- spindle_rank_aware_v1：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-738560f7be61c6861b5079d8.zip`，成员 `dev-5f739e95c3b9f174ace7ea5b8c34/report.json`。
## task-f8b96e4f8854f357633332cc2712efd2 / K8 / variant 0 / chain

对比 spindle_rank_aware_v1，SR 差 -100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-6d542f87e3f89a9eac87924b.zip`，成员 `dev-8ef559be6e7c5a09013ea4b2e666/report.json`。
- spindle_rank_aware_v1：SR 0.00%，ER 83.33%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-6d542f87e3f89a9eac87924b.zip`，成员 `dev-fa0e843b2699c40532c22020a881/report.json`。
## task-1bb5e412a746711845e52de6aed8940e / K8 / variant 0 / hub

对比 spindle_rank_aware_adaptive_hub_v1，SR 差 +100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 66.67%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 2；包 `family-738560f7be61c6861b5079d8.zip`，成员 `dev-5c536359217205c4521d6bb6d8d7/report.json`。
- spindle_rank_aware_adaptive_hub_v1：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-738560f7be61c6861b5079d8.zip`，成员 `dev-74c6f2a06c369ab14d5b6f68bac2/report.json`。
## task-f8b96e4f8854f357633332cc2712efd2 / K8 / variant 0 / chain

对比 spindle_rank_aware_adaptive_hub_v1，SR 差 -100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-6d542f87e3f89a9eac87924b.zip`，成员 `dev-8ef559be6e7c5a09013ea4b2e666/report.json`。
- spindle_rank_aware_adaptive_hub_v1：SR 0.00%，ER 83.33%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-6d542f87e3f89a9eac87924b.zip`，成员 `dev-878656cc8732dadbbc68e39f50c5/report.json`。
## task-64c6f983afcd17efd711b37750ae152a / K8 / variant 1 / hub

对比 rank_best，SR 差 +100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": true, "has_multifact": true, "has_exact_record_copy": true, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 0.00%；缺前提来源关系计数 {'inverse_link': 2, 'link': 1}（跨来源可能重复，非事实去重计数）；死检索 5；包 `family-738560f7be61c6861b5079d8.zip`，成员 `dev-7b56bac4c911bfd153145492fa59/report.json`。
- rank_best：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 2；包 `family-738560f7be61c6861b5079d8.zip`，成员 `dev-79c8cb4ec69b38129050372eb27f/report.json`。
## task-e3a2c037a02e78b633b22dea6a9a04a2 / K8 / variant 1 / hub

对比 rank_best，SR 差 -100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": true, "has_multifact": true, "has_exact_record_copy": true, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 5；包 `family-ad1ea8c21a696e776852fb57.zip`，成员 `dev-db92783f6d758487aa4de7f7ca53/report.json`。
- rank_best：SR 0.00%，ER 66.67%；缺前提来源关系计数 {'inverse_link': 1}（跨来源可能重复，非事实去重计数）；死检索 4；包 `family-ad1ea8c21a696e776852fb57.zip`，成员 `dev-f2b0d88a993a87fd9431bd321ed9/report.json`。
## task-c6c36456b916004876badcf8a6859d30 / K16 / variant 1 / hub

对比 rank_best，SR 差 -50.00 个百分点。离线属性：{"has_alias": false, "has_inverse": true, "has_multifact": true, "has_exact_record_copy": true, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 7；包 `family-4b903ae6769ee39c32bf68c2.zip`，成员 `dev-45ebae6e8f4d56866121a8d97ee8/report.json`。
- rank_best：SR 50.00%，ER 75.00%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 6；包 `family-4b903ae6769ee39c32bf68c2.zip`，成员 `dev-68967a3a4a6456924d2776398004/report.json`。
## task-abd81dcf3638a9f28bd1d29392c7447e / K8 / variant 1 / hub

对比 spindle_hub_v1，SR 差 +100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": true, "has_multifact": true, "has_exact_record_copy": true, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 66.67%；缺前提来源关系计数 {'inverse_link': 1}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-678bc20768e91f04e4e98f20.zip`，成员 `dev-c46195a059efb4dbc0a486272706/report.json`。
- spindle_hub_v1：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-678bc20768e91f04e4e98f20.zip`，成员 `dev-8fc295e9e807fe197c19474dc0aa/report.json`。
## task-e3a2c037a02e78b633b22dea6a9a04a2 / K8 / variant 1 / hub

对比 spindle_hub_v1，SR 差 -100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": true, "has_multifact": true, "has_exact_record_copy": true, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 5；包 `family-ad1ea8c21a696e776852fb57.zip`，成员 `dev-db92783f6d758487aa4de7f7ca53/report.json`。
- spindle_hub_v1：SR 0.00%，ER 66.67%；缺前提来源关系计数 {'inverse_link': 1}（跨来源可能重复，非事实去重计数）；死检索 5；包 `family-ad1ea8c21a696e776852fb57.zip`，成员 `dev-7420c70c1c4402d7bf0abd4d29b1/report.json`。
## task-0bae6508b35e4644cd715be9f615c854 / K8 / variant 1 / hub

对比 spindle_rank_aware_v1，SR 差 +100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": true, "has_multifact": true, "has_exact_record_copy": true, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 66.67%；缺前提来源关系计数 {'inverse_link': 1}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-9f75267c2ea23a7de49ccad2.zip`，成员 `dev-ac1ecfd0018c1bd8bdd535178bb7/report.json`。
- spindle_rank_aware_v1：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-9f75267c2ea23a7de49ccad2.zip`，成员 `dev-a2c495d2719a65b547c164f6f983/report.json`。
## task-80131c5d4139fe0426dc647e7ea73ba9 / K8 / variant 1 / chain

对比 spindle_rank_aware_v1，SR 差 -100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": true, "has_multifact": true, "has_exact_record_copy": true, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 2；包 `family-117b974291a2a73da99bf632.zip`，成员 `dev-2d0e11dc2d76e2c408449d7d42d7/report.json`。
- spindle_rank_aware_v1：SR 0.00%，ER 71.43%；缺前提来源关系计数 {'inverse_link': 1, 'link': 1}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-117b974291a2a73da99bf632.zip`，成员 `dev-313c873043443640782155b6d0e8/report.json`。
## task-c6c36456b916004876badcf8a6859d30 / K16 / variant 1 / hub

对比 spindle_rank_aware_v1，SR 差 -50.00 个百分点。离线属性：{"has_alias": false, "has_inverse": true, "has_multifact": true, "has_exact_record_copy": true, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 7；包 `family-4b903ae6769ee39c32bf68c2.zip`，成员 `dev-45ebae6e8f4d56866121a8d97ee8/report.json`。
- spindle_rank_aware_v1：SR 50.00%，ER 75.00%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 6；包 `family-4b903ae6769ee39c32bf68c2.zip`，成员 `dev-10fe9747c299036f8d06df711e61/report.json`。
## task-0bae6508b35e4644cd715be9f615c854 / K8 / variant 1 / hub

对比 spindle_rank_aware_adaptive_hub_v1，SR 差 +100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": true, "has_multifact": true, "has_exact_record_copy": true, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 66.67%；缺前提来源关系计数 {'inverse_link': 1}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-9f75267c2ea23a7de49ccad2.zip`，成员 `dev-ac1ecfd0018c1bd8bdd535178bb7/report.json`。
- spindle_rank_aware_adaptive_hub_v1：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-9f75267c2ea23a7de49ccad2.zip`，成员 `dev-66ba98d34e15de00d59f908a234f/report.json`。
## task-80131c5d4139fe0426dc647e7ea73ba9 / K8 / variant 1 / chain

对比 spindle_rank_aware_adaptive_hub_v1，SR 差 -100.00 个百分点。离线属性：{"has_alias": false, "has_inverse": true, "has_multifact": true, "has_exact_record_copy": true, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 2；包 `family-117b974291a2a73da99bf632.zip`，成员 `dev-2d0e11dc2d76e2c408449d7d42d7/report.json`。
- spindle_rank_aware_adaptive_hub_v1：SR 0.00%，ER 71.43%；缺前提来源关系计数 {'inverse_link': 1, 'link': 1}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-117b974291a2a73da99bf632.zip`，成员 `dev-41779b195868f471d63a8bd66223/report.json`。
## task-c6c36456b916004876badcf8a6859d30 / K16 / variant 1 / hub

对比 spindle_rank_aware_adaptive_hub_v1，SR 差 -50.00 个百分点。离线属性：{"has_alias": false, "has_inverse": true, "has_multifact": true, "has_exact_record_copy": true, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 7；包 `family-4b903ae6769ee39c32bf68c2.zip`，成员 `dev-45ebae6e8f4d56866121a8d97ee8/report.json`。
- spindle_rank_aware_adaptive_hub_v1：SR 50.00%，ER 75.00%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 6；包 `family-4b903ae6769ee39c32bf68c2.zip`，成员 `dev-d7e3229451d700dab848c89aa582/report.json`。
## task-6da3b3d5fe5aad2b50101f570e6786e9 / K8 / variant 2 / hub

对比 rank_best，SR 差 +100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 75.00%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 5；包 `family-9aa884795e1a0230929fcf57.zip`，成员 `dev-4ed545793748de4979910ef483b9/report.json`。
- rank_best：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-9aa884795e1a0230929fcf57.zip`，成员 `dev-350f824da2a6d8cfc9be4b57e595/report.json`。
## task-b375412f2edff60b20f28a4d8a81c13f / K8 / variant 2 / multiroute

对比 rank_best，SR 差 -100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 2；包 `family-3991c82fe3d8b2f77e977f5e.zip`，成员 `dev-5cd09c531a5b19b0069d210362da/report.json`。
- rank_best：SR 0.00%，ER 60.00%；缺前提来源关系计数 {'link': 2}（跨来源可能重复，非事实去重计数）；死检索 2；包 `family-3991c82fe3d8b2f77e977f5e.zip`，成员 `dev-6c10ab5db21bb71cef25b42df41d/report.json`。
## task-08770208cb6ef4c9e4f47bd9b5a6fe4f / K16 / variant 2 / hub

对比 rank_best，SR 差 +100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 50.00%；缺前提来源关系计数 {'link': 3}（跨来源可能重复，非事实去重计数）；死检索 8；包 `family-9c2e917754657c7ab8521822.zip`，成员 `dev-369663338fb4ad62d8fdf8ecfb87/report.json`。
- rank_best：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 6；包 `family-9c2e917754657c7ab8521822.zip`，成员 `dev-8486ea726068d3e483a2797e6479/report.json`。
## task-f0fc26b1d9a3b22b7fc3c01abc62cad5 / K16 / variant 2 / chain

对比 rank_best，SR 差 -100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 9；包 `family-000ca3874999dbdd9205e89f.zip`，成员 `dev-63813c1f2a725ef2e880d26330d4/report.json`。
- rank_best：SR 0.00%，ER 71.43%；缺前提来源关系计数 {'link': 2}（跨来源可能重复，非事实去重计数）；死检索 8；包 `family-000ca3874999dbdd9205e89f.zip`，成员 `dev-2cce80f32460df2911384b2af9bf/report.json`。
## task-3808f7fc61ec3e4ffb93f480433cf68f / K8 / variant 2 / multiroute

对比 spindle_hub_v1，SR 差 +50.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 40.00%；缺前提来源关系计数 {'link': 2, 'alias': 1}（跨来源可能重复，非事实去重计数）；死检索 5；包 `family-411bd7de8a145f25e61ff0ad.zip`，成员 `dev-41ed311a27a61165388992af12dd/report.json`。
- spindle_hub_v1：SR 50.00%，ER 60.00%；缺前提来源关系计数 {'link': 2}（跨来源可能重复，非事实去重计数）；死检索 5；包 `family-411bd7de8a145f25e61ff0ad.zip`，成员 `dev-5381373ccd7c829e953c11055e15/report.json`。
## task-6355df95afd9455200d460851a595365 / K8 / variant 2 / multiroute

对比 spindle_hub_v1，SR 差 -33.33 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 33.33%，ER 66.67%；缺前提来源关系计数 {'link': 2}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-427e52d225445af2a3080048.zip`，成员 `dev-94403e99568a9eb9276b3f91e89e/report.json`。
- spindle_hub_v1：SR 0.00%，ER 50.00%；缺前提来源关系计数 {'link': 2, 'alias': 1}（跨来源可能重复，非事实去重计数）；死检索 4；包 `family-427e52d225445af2a3080048.zip`，成员 `dev-7bb33bdda6c6c96b5e270951a8f1/report.json`。
## task-7d14147b1d422913198665ee76e0964d / K16 / variant 2 / chain

对比 spindle_hub_v1，SR 差 +100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 75.00%；缺前提来源关系计数 {'link': 2}（跨来源可能重复，非事实去重计数）；死检索 8；包 `family-43022713f559a44aba5b54d1.zip`，成员 `dev-e4ca817ded43cda9d8c46d18dcce/report.json`。
- spindle_hub_v1：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 6；包 `family-43022713f559a44aba5b54d1.zip`，成员 `dev-eacbe4f83ed0bf142ad280105344/report.json`。
## task-b69cc4db733cbecf3ed44bd1fb76527e / K16 / variant 2 / chain

对比 spindle_hub_v1，SR 差 -100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 8；包 `family-360a8aa87fabf5bfa3e610b7.zip`，成员 `dev-1b73c0b8eb7708ffb97ab5c60fbd/report.json`。
- spindle_hub_v1：SR 0.00%，ER 85.71%；缺前提来源关系计数 {'link': 1}（跨来源可能重复，非事实去重计数）；死检索 8；包 `family-360a8aa87fabf5bfa3e610b7.zip`，成员 `dev-26c1873769965ac08d54e4683721/report.json`。
## task-4ad5eda607891505cd3dd3f70cbb1d7d / K8 / variant 2 / hub

对比 spindle_rank_aware_v1，SR 差 +100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 50.00%；缺前提来源关系计数 {'link': 2}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-f31714f7fb20cb2d2fc28dd3.zip`，成员 `dev-4603af036fbe3f8ffb237255bea3/report.json`。
- spindle_rank_aware_v1：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-f31714f7fb20cb2d2fc28dd3.zip`，成员 `dev-3527c36dc6a2938df93c74a039b7/report.json`。
## task-9ec3783c526b6b90f7ee4d7e7fe839db / K8 / variant 2 / hub

对比 spindle_rank_aware_v1，SR 差 -100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-71400481ad0168118eade9c6.zip`，成员 `dev-3bddd183ad17585d8e4635f5c04f/report.json`。
- spindle_rank_aware_v1：SR 0.00%，ER 75.00%；缺前提来源关系计数 {'alias': 1}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-71400481ad0168118eade9c6.zip`，成员 `dev-da021ac2e479373cf61e743b3b13/report.json`。
## task-6500454ab9860cdc67b3c9175673c6f5 / K16 / variant 2 / multiroute

对比 spindle_rank_aware_v1，SR 差 +100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 20.00%；缺前提来源关系计数 {'link': 3, 'alias': 1}（跨来源可能重复，非事实去重计数）；死检索 9；包 `family-e5eb1e681c32acc182a96759.zip`，成员 `dev-fb04087dbc9e6f1a1935b2524d34/report.json`。
- spindle_rank_aware_v1：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 6；包 `family-e5eb1e681c32acc182a96759.zip`，成员 `dev-3248b8ef300f75b58c67bc968c7a/report.json`。
## task-f0fc26b1d9a3b22b7fc3c01abc62cad5 / K16 / variant 2 / chain

对比 spindle_rank_aware_v1，SR 差 -100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 9；包 `family-000ca3874999dbdd9205e89f.zip`，成员 `dev-63813c1f2a725ef2e880d26330d4/report.json`。
- spindle_rank_aware_v1：SR 0.00%，ER 71.43%；缺前提来源关系计数 {'link': 2}（跨来源可能重复，非事实去重计数）；死检索 8；包 `family-000ca3874999dbdd9205e89f.zip`，成员 `dev-c35f196432f7630620823487d3d3/report.json`。
## task-4ad5eda607891505cd3dd3f70cbb1d7d / K8 / variant 2 / hub

对比 spindle_rank_aware_adaptive_hub_v1，SR 差 +100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 50.00%；缺前提来源关系计数 {'link': 2}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-f31714f7fb20cb2d2fc28dd3.zip`，成员 `dev-4603af036fbe3f8ffb237255bea3/report.json`。
- spindle_rank_aware_adaptive_hub_v1：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 1；包 `family-f31714f7fb20cb2d2fc28dd3.zip`，成员 `dev-78d6ffe082e76bb508ba10840bc2/report.json`。
## task-9ec3783c526b6b90f7ee4d7e7fe839db / K8 / variant 2 / hub

对比 spindle_rank_aware_adaptive_hub_v1，SR 差 -100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-71400481ad0168118eade9c6.zip`，成员 `dev-3bddd183ad17585d8e4635f5c04f/report.json`。
- spindle_rank_aware_adaptive_hub_v1：SR 0.00%，ER 75.00%；缺前提来源关系计数 {'alias': 1}（跨来源可能重复，非事实去重计数）；死检索 3；包 `family-71400481ad0168118eade9c6.zip`，成员 `dev-17c6e9be8ecba9fae568c286a90f/report.json`。
## task-6500454ab9860cdc67b3c9175673c6f5 / K16 / variant 2 / multiroute

对比 spindle_rank_aware_adaptive_hub_v1，SR 差 +100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 0.00%，ER 20.00%；缺前提来源关系计数 {'link': 3, 'alias': 1}（跨来源可能重复，非事实去重计数）；死检索 9；包 `family-e5eb1e681c32acc182a96759.zip`，成员 `dev-fb04087dbc9e6f1a1935b2524d34/report.json`。
- spindle_rank_aware_adaptive_hub_v1：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 6；包 `family-e5eb1e681c32acc182a96759.zip`，成员 `dev-24257d2a2a2b5dc3d00061053697/report.json`。
## task-f0fc26b1d9a3b22b7fc3c01abc62cad5 / K16 / variant 2 / chain

对比 spindle_rank_aware_adaptive_hub_v1，SR 差 -100.00 个百分点。离线属性：{"has_alias": true, "has_inverse": false, "has_multifact": false, "has_exact_record_copy": false, "has_time_offset": false, "feature_scope": "offline gold-local authored records; not policy input"}。

- spindle：SR 100.00%，ER 100.00%；缺前提来源关系计数 {}（跨来源可能重复，非事实去重计数）；死检索 9；包 `family-000ca3874999dbdd9205e89f.zip`，成员 `dev-63813c1f2a725ef2e880d26330d4/report.json`。
- spindle_rank_aware_adaptive_hub_v1：SR 0.00%，ER 71.43%；缺前提来源关系计数 {'link': 2}（跨来源可能重复，非事实去重计数）；死检索 8；包 `family-000ca3874999dbdd9205e89f.zip`，成员 `dev-2d0f45756341af2cf202512e0b21/report.json`。
