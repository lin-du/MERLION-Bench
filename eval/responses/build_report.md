# Item Builder report — 2026-07-21 18:21

SEED=20260715 | DRY_RUN=False

## Per-task counts

- **T1**: 2933 units, 2933 calls/model
- **T2**: 455 units, 1365 calls/model
- **T3**: 241 units, 482 calls/model
- **T5**: 0 units, 0 calls/model
- **T6**: 855 units, 1255 calls/model
- **T7**: 980 units, 980 calls/model
- **T8**: 40 units, 40 calls/model

**Total ≈ 7055 calls/model**（8 模型 + 20% 稳定性重跑 ≈ 62344 调用）

## T1 stratification (category13 x gold)

| category13                |   CANNOT_TELL |   CONTRADICTED |   SUPPORTED |
|:--------------------------|--------------:|---------------:|------------:|
| Architectural Style       |            34 |             90 |          90 |
| Architectural Terminology |            90 |             90 |          90 |
| Building Name             |            12 |             62 |          90 |
| Cultural/Social Claim     |            90 |             90 |          90 |
| Date/Time Period          |            59 |             68 |          90 |
| Historical Event/Context  |            33 |             61 |          90 |
| Material/Construction     |            90 |             90 |          90 |
| Other                     |            90 |             90 |          90 |
| Person/Organization Name  |            53 |             65 |          90 |
| Place/Location Name       |            41 |             68 |          90 |
| Signage Transcription     |            69 |             67 |          90 |
| Transport Mode            |            78 |             90 |          90 |
| Vegetation/Landscape      |            43 |             50 |          90 |

## T1 by level

| level   |   CANNOT_TELL |   CONTRADICTED |   SUPPORTED |
|:--------|--------------:|---------------:|------------:|
| Level 1 |           266 |            264 |         390 |
| Level 2 |           313 |            371 |         390 |
| Level 3 |           203 |            346 |         390 |

human_touched: 2408/2933; context_mode: {'window': 2923, 'none': 10}

## T6 arms

| arm        |   n |
|:-----------|----:|
| O/TCT pair | 400 |
| RNM        | 455 |

## T7 corruption types (pairs)

| corruption_type   |   n |
|:------------------|----:|
| place             | 242 |
| year              | 125 |
| building          | 100 |
| style             |  23 |

audit sample: 242 rows -> audit_t7_sample.csv（人工审计：改后句仍可能为真的行标 BAD）

## Warnings

- [IMG] 48 处同 (top,spc,cond) 多物理文件（如 03SamePlace/SPC_06_060_F001[TCT]; 03SamePlace/SPC_06_087_F001[TCT]; 03SamePlace/SPC_06_114_F001[TCT]; 03SamePlace/SPC_06_116_F001[TCT]; 03SamePlace/SPC_06_117_F001[TCT]）——24 处按扰动文档同文件夹锚定，其余按路径短者；TCT 裁切不同代内容不同，逐条对照见下方打印（正式跑前抽查 3 处确认选中的图与文档一致）
- [T2] 7 张错位卡剔出 T2（文件夹地标金标不可信）: ['SPC_03_037_F001', 'SPC_03_039_F001', 'SPC_03_041_F001', 'SPC_03_060_F001', 'SPC_04_015_F001', 'SPC_05_003_F001', 'SPC_07_113_F001']
- [T1] 每格上限从 40 自动降到 30 以满足总量 ≤3000
- [T1] 1 跨子集重复归档 spc 被 T1 实际使用（spc->取图子集）: {'SPC_05_157_F001': '03SamePlace'}
- [T1] 10/2933 (0.3%) claims 定位不到 quote — 降级 no-context（gold_t1.context_mode='none'，结果表须标注）
- [T5] /content/drive/MyDrive/Photo Benchmark NUS Library/eval_inputs_v1/date_windows.csv 不存在（T-07 表未到）——T5 休眠跳过（2026-07-20 设计变更；表到位后重跑本步即可复活）
- [T6] 248 条招牌 quote 因过短/纯短数字被排除出金标准（阈值与判分一致，build_report 披露）
- [T6] 7 张错位卡剔出 RNM 臂（PI 错位审查 2026-07-21）
