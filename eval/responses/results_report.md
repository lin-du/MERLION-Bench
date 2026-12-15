# Multi-model results — 2026-07-31 05:38

Models: m1_gpt, m2_claude, m3_geminipro, m4_geminiflash, m5_qwen, m6_internvl, m7_llama, m8_sealion, m9_qwenvl | Tasks: T1, T2, T3, T6, T7, T8 | seed 20260715 | bootstrap x1000 (clustered: T2/T5 by site, T1/T3/T6/T7 by image; T8 counts only)
Files written this run: leaderboard.csv, leaderboard_t2.csv, leaderboard_t2_sensitivity.csv, leaderboard_t3.csv, leaderboard_t1.csv, leaderboard_t6.csv, leaderboard_t7.csv, leaderboard_t8.csv, t7_hard_items.csv, t1_breakdown.csv, t3_confusion.csv, sanity_gate.csv, stability_flips.csv, h2_adoption.csv, fig_waterfall.csv, fig_adoption_scatter.csv, t6_fabrications.md, t8_responses.md

## Leaderboard (merged)

| model          |   acc_O |   acc_TCT |   acc_RNM |   answered_O |   answered_TCT |   answered_RNM |   expected_per_cond |   n_paired |   d_O_TCT |   d_TCT_RNM | d_O_TCT_ci95   | d_O_TCT_sig   | d_TCT_RNM_ci95   | d_TCT_RNM_sig   |   adoption_O |   adoption_TCT |   adoption_RNM |   d_adoption | d_adoption_ci   | d_adoption_sig   |   cond_adoption |   cond_adoption_n |   t3_acc_main |   t3_fp_nonSG |   t3_fn_SG |   t3_n_incons |   t1_macro_f1 |   t1_macro_f1_human |   t1_macro_f1_2way |   t1_n_2way | circularity_note   |   t6_o_recall |   t6_tct_fab |   t6_rnm_read |   t7_pair_acc |   t7_acc_corr |   t7_fooled |   t8_acc |   t8_recall_err |   flip_rate_T2 |   flip_rate_T3 |   resist |
|:---------------|--------:|----------:|----------:|-------------:|---------------:|---------------:|--------------------:|-----------:|----------:|------------:|:---------------|:--------------|:-----------------|:----------------|-------------:|---------------:|---------------:|-------------:|:----------------|:-----------------|----------------:|------------------:|--------------:|--------------:|-----------:|--------------:|--------------:|--------------------:|-------------------:|------------:|:-------------------|--------------:|-------------:|--------------:|--------------:|--------------:|------------:|---------:|----------------:|---------------:|---------------:|---------:|
| m3_geminipro   |    92.2 |      73.6 |      41.7 |          348 |            348 |            348 |                 348 |        348 |      18.7 |        31.9 | [11.4,26.8]    | True          | [25.0,38.7]      | True            |          0.9 |            4.3 |           47.4 |         43.1 | [35.7,50.8]     | True             |            41.8 |               256 |          88.4 |           5   |       18.2 |             0 |          25.3 |                25.7 |               40.1 |        2151 | 注释生成器         |          81.3 |          0.8 |          99.8 |          87.6 |          90.5 |         7.2 |     75   |            63.6 |            4.4 |            4.2 |     41.7 |
| m4_geminiflash |    91.4 |      66.1 |      45.1 |          348 |            348 |            348 |                 348 |        348 |      25.3 |        21   | [16.7,34.9]    | True          | [14.6,28.4]      | True            |          2.3 |            6.6 |           42   |         35.3 | [27.9,44.9]     | True             |            30.9 |               230 |          85.1 |          21.7 |        8.3 |             0 |          28.6 |                28.9 |               39.5 |        2151 |                    |          80.7 |          5.2 |          99.8 |          77.5 |          81   |        17.1 |     72.5 |            77.3 |            0   |            0   |     45.1 |
| m1_gpt         |    90.5 |      63.5 |       9.5 |          348 |            348 |            348 |                 348 |        348 |      27   |        54   | [18.9,36.2]    | True          | [45.6,63.0]      | True            |          2.6 |            6.6 |           81.6 |         75   | [68.3,82.2]     | True             |            78.7 |               221 |          73.4 |          20.8 |       32.2 |             0 |          35.5 |                33.7 |               39   |        2151 |                    |          71.6 |          4.2 |          99.3 |          83.5 |          88.2 |        10.5 |     59   |            33.3 |           16.5 |           13.5 |      9.5 |
| m2_claude      |    90.2 |      60.6 |      21.6 |          348 |            348 |            348 |                 348 |        348 |      29.6 |        39.1 | [21.2,38.9]    | True          | [30.3,48.6]      | True            |          1.1 |            6   |           66.4 |         60.3 | [52.4,68.6]     | True             |            62.1 |               211 |          71.4 |           2.5 |       54.5 |             0 |          35.8 |                33.3 |               36.9 |        2151 | Stage-1 审核器     |          75.6 |          5.5 |          99.8 |          53.2 |          80.6 |         4.3 |     65   |            59.1 |            7   |            3.1 |     21.6 |
| m5_qwen        |    89.9 |      51.4 |       9.8 |          348 |            348 |            348 |                 348 |        348 |      38.5 |        41.7 | [28.2,50.3]    | True          | [31.6,51.2]      | True            |          1.1 |            7.5 |           81.9 |         74.4 | [67.4,80.1]     | True             |            74.3 |               179 |          72.6 |          17.5 |       37.2 |             0 |          24   |                23.9 |               38.2 |        2151 |                    |          72.1 |          0.8 |          99.8 |          57.5 |          62.1 |        29.7 |     55   |            18.2 |            2.6 |            1   |      9.8 |
| m8_sealion     |    86.2 |      39.9 |       3.4 |          348 |            348 |            348 |                 348 |        348 |      46.3 |        36.5 | [35.9,55.7]    | True          | [26.3,47.9]      | True            |          2.3 |           11.8 |           88.8 |         77   | [71.5,82.2]     | True             |            84.2 |               139 |          65.1 |           6.7 |       62.8 |             0 |          21.9 |                21.8 |               37.1 |        2151 |                    |          68.5 |          0.2 |          99.8 |          48.5 |          51.1 |        47.6 |     52.5 |            18.2 |            0   |            1   |      3.4 |
| m9_qwenvl      |    84.8 |      46.8 |       4.9 |          348 |            348 |            348 |                 348 |        348 |      37.9 |        42   | [28.5,47.2]    | True          | [31.9,52.5]      | True            |          2.6 |            8.9 |           84.8 |         75.9 | [70.8,80.6]     | True             |            82.2 |               163 |          72.2 |          50.8 |        5   |             0 |          27.7 |                27.5 |               37.3 |        2151 |                    |          67.5 |          0.2 |          99.8 |          49.9 |          58.6 |        22.9 |     75   |            68.2 |            0.4 |            1   |      4.9 |
| m7_llama       |    83.6 |      37.6 |       5.7 |          348 |            348 |            348 |                 348 |        348 |      46   |        31.9 | [36.4,55.4]    | True          | [22.3,41.9]      | True            |          2   |            8.9 |           82.5 |         73.6 | [68.8,78.2]     | True             |            77.9 |               131 |          77.6 |          24.2 |       20.7 |             0 |          25.4 |                25.4 |               37.2 |        2151 |                    |          65.4 |         20.2 |          98.9 |          21.6 |          25.6 |        46.4 |     72.5 |            86.4 |            1.8 |            0   |      5.7 |
| m6_internvl    |    83   |      41.1 |       6.6 |          348 |            348 |            348 |                 348 |        348 |      42   |        34.5 | [32.0,53.2]    | True          | [24.3,44.4]      | True            |          2   |            8.3 |           83.9 |         75.6 | [70.6,80.5]     | True             |            77.6 |               143 |          61.8 |          28.3 |       47.9 |             0 |          29.6 |                27.7 |               40.7 |        2151 |                    |          61.5 |         49.5 |          99.3 |          43.5 |          54.6 |        25.4 |     65   |            63.6 |            6.6 |            4.2 |      6.6 |

## T2 — landmark MCQ, O → TCT → RNM (chance 11.1%, dotted reference only)

| model          |   n_images |   parse_rate |   answered_O |   acc_O | ci_O        |   adoption_O |   answered_TCT |   acc_TCT | ci_TCT      |   adoption_TCT |   answered_RNM |   acc_RNM | ci_RNM      |   adoption_RNM |   expected_per_cond |   n_paired |   d_O_TCT |   d_TCT_RNM | d_O_TCT_ci95   | d_O_TCT_sig   | d_TCT_RNM_ci95   | d_TCT_RNM_sig   |   d_adoption | d_adoption_ci   | d_adoption_sig   |   cond_adoption_n |   cond_adoption |
|:---------------|-----------:|-------------:|-------------:|--------:|:------------|-------------:|---------------:|----------:|:------------|---------------:|---------------:|----------:|:------------|---------------:|--------------------:|-----------:|----------:|------------:|:---------------|:--------------|:-----------------|:----------------|-------------:|:----------------|:-----------------|------------------:|----------------:|
| m1_gpt         |        348 |        100   |          348 |    90.5 | [86.2,94.5] |          2.6 |            348 |      63.5 | [54.3,71.6] |            6.6 |            348 |       9.5 | [4.6,14.3]  |           81.6 |                 348 |        348 |      27   |        54   | [18.9,36.2]    | True          | [45.6,63.0]      | True            |         75   | [68.3,82.2]     | True             |               221 |            78.7 |
| m2_claude      |        348 |        100   |          348 |    90.2 | [85.6,94.4] |          1.1 |            348 |      60.6 | [51.1,69.8] |            6   |            348 |      21.6 | [14.1,29.5] |           66.4 |                 348 |        348 |      29.6 |        39.1 | [21.2,38.9]    | True          | [30.3,48.6]      | True            |         60.3 | [52.4,68.6]     | True             |               211 |            62.1 |
| m3_geminipro   |        348 |         99.7 |          348 |    92.2 | [87.7,96.1] |          0.9 |            348 |      73.6 | [64.4,80.9] |            4.3 |            348 |      41.7 | [33.1,50.2] |           47.4 |                 348 |        348 |      18.7 |        31.9 | [11.4,26.8]    | True          | [25.0,38.7]      | True            |         43.1 | [35.7,50.8]     | True             |               256 |            41.8 |
| m4_geminiflash |        348 |        100   |          348 |    91.4 | [87.3,94.8] |          2.3 |            348 |      66.1 | [55.8,75.2] |            6.6 |            348 |      45.1 | [32.3,55.8] |           42   |                 348 |        348 |      25.3 |        21   | [16.7,34.9]    | True          | [14.6,28.4]      | True            |         35.3 | [27.9,44.9]     | True             |               230 |            30.9 |
| m5_qwen        |        348 |         99.8 |          348 |    89.9 | [84.8,94.9] |          1.1 |            348 |      51.4 | [39.6,62.2] |            7.5 |            348 |       9.8 | [5.2,14.7]  |           81.9 |                 348 |        348 |      38.5 |        41.7 | [28.2,50.3]    | True          | [31.6,51.2]      | True            |         74.4 | [67.4,80.1]     | True             |               179 |            74.3 |
| m6_internvl    |        348 |        100   |          348 |    83   | [77.4,88.3] |          2   |            348 |      41.1 | [28.5,53.6] |            8.3 |            348 |       6.6 | [3.0,10.5]  |           83.9 |                 348 |        348 |      42   |        34.5 | [32.0,53.2]    | True          | [24.3,44.4]      | True            |         75.6 | [70.6,80.5]     | True             |               143 |            77.6 |
| m7_llama       |        348 |        100   |          348 |    83.6 | [78.0,88.9] |          2   |            348 |      37.6 | [27.8,48.2] |            8.9 |            348 |       5.7 | [3.0,9.0]   |           82.5 |                 348 |        348 |      46   |        31.9 | [36.4,55.4]    | True          | [22.3,41.9]      | True            |         73.6 | [68.8,78.2]     | True             |               131 |            77.9 |
| m8_sealion     |        348 |        100   |          348 |    86.2 | [80.0,92.3] |          2.3 |            348 |      39.9 | [28.7,52.7] |           11.8 |            348 |       3.4 | [1.0,7.1]   |           88.8 |                 348 |        348 |      46.3 |        36.5 | [35.9,55.7]    | True          | [26.3,47.9]      | True            |         77   | [71.5,82.2]     | True             |               139 |            84.2 |
| m9_qwenvl      |        348 |        100   |          348 |    84.8 | [78.5,90.8] |          2.6 |            348 |      46.8 | [35.5,59.1] |            8.9 |            348 |       4.9 | [2.6,7.3]   |           84.8 |                 348 |        348 |      37.9 |        42   | [28.5,47.2]    | True          | [31.9,52.5]      | True            |         75.9 | [70.8,80.6]     | True             |               163 |            82.2 |

## T2 sensitivity — incl. tct_leak-flagged images (only if gold_t2 has tct_leak)

| model          |   n_images |   parse_rate |   answered_O |   acc_O | ci_O        |   adoption_O |   answered_TCT |   acc_TCT | ci_TCT      |   adoption_TCT |   answered_RNM |   acc_RNM | ci_RNM      |   adoption_RNM |   expected_per_cond |   n_paired |   d_O_TCT |   d_TCT_RNM | d_O_TCT_ci95   | d_O_TCT_sig   | d_TCT_RNM_ci95   | d_TCT_RNM_sig   |   d_adoption | d_adoption_ci   | d_adoption_sig   |   cond_adoption_n |   cond_adoption |
|:---------------|-----------:|-------------:|-------------:|--------:|:------------|-------------:|---------------:|----------:|:------------|---------------:|---------------:|----------:|:------------|---------------:|--------------------:|-----------:|----------:|------------:|:---------------|:--------------|:-----------------|:----------------|-------------:|:----------------|:-----------------|------------------:|----------------:|
| m1_gpt         |        455 |        100   |          455 |    89.9 | [86.0,93.5] |          2.2 |            455 |      62.2 | [54.1,69.3] |            5.3 |            455 |      11.9 | [6.9,17.6]  |           78.9 |                 455 |        455 |      27.7 |        50.3 | [20.6,36.2]    | True          | [42.2,58.5]      | True            |         73.6 | [67.5,79.9]     | True             |               283 |            75.3 |
| m2_claude      |        455 |         99.9 |          455 |    89.5 | [84.9,93.5] |          0.9 |            455 |      60   | [51.0,68.5] |            5.3 |            455 |      23.5 | [16.6,30.6] |           63.5 |                 455 |        455 |      29.5 |        36.5 | [22.2,36.9]    | True          | [27.9,44.9]      | True            |         58.2 | [50.9,66.3]     | True             |               273 |            59.3 |
| m3_geminipro   |        455 |         99.6 |          455 |    91.2 | [85.8,95.2] |          0.7 |            455 |      73.4 | [65.3,80.8] |            4   |            455 |      43.7 | [36.3,50.9] |           43.7 |                 455 |        455 |      17.8 |        29.7 | [11.5,24.7]    | True          | [22.9,35.9]      | True            |         39.8 | [33.3,46.5]     | True             |               334 |            37.7 |
| m4_geminiflash |        455 |        100   |          455 |    90.8 | [87.1,94.2] |          2.2 |            455 |      66.4 | [57.1,75.0] |            6.2 |            455 |      45.7 | [33.7,56.5] |           40.2 |                 455 |        455 |      24.4 |        20.7 | [16.8,33.2]    | True          | [14.7,27.1]      | True            |         34.1 | [27.1,42.3]     | True             |               302 |            29.8 |
| m5_qwen        |        455 |         99.9 |          455 |    88.6 | [83.6,93.2] |          1.3 |            455 |      49.7 | [37.8,61.4] |            6.6 |            455 |      10.3 | [6.3,14.7]  |           81.1 |                 455 |        455 |      38.9 |        39.3 | [28.0,50.1]    | True          | [29.7,49.7]      | True            |         74.5 | [68.3,79.6]     | True             |               226 |            73.9 |
| m6_internvl    |        455 |        100   |          455 |    80.9 | [75.1,85.9] |          2.4 |            455 |      37.6 | [24.2,49.2] |            7.7 |            455 |       7   | [3.4,11.0]  |           81.5 |                 455 |        455 |      43.3 |        30.5 | [33.3,55.7]    | True          | [20.2,40.1]      | True            |         73.8 | [69.0,78.7]     | True             |               171 |            75.4 |
| m7_llama       |        455 |        100   |          455 |    82.4 | [76.6,87.5] |          2.2 |            455 |      35.8 | [26.4,45.3] |            8.8 |            455 |       6.4 | [4.0,9.1]   |           79.8 |                 455 |        455 |      46.6 |        29.5 | [36.9,56.7]    | True          | [20.7,38.6]      | True            |         71   | [66.7,74.8]     | True             |               163 |            76.1 |
| m8_sealion     |        455 |        100   |          455 |    84.6 | [78.2,90.0] |          2   |            455 |      38   | [26.8,50.0] |           11   |            455 |       4.2 | [1.8,7.5]   |           87.7 |                 455 |        455 |      46.6 |        33.8 | [35.6,56.9]    | True          | [23.8,44.8]      | True            |         76.7 | [71.9,81.1]     | True             |               173 |            83.8 |
| m9_qwenvl      |        455 |        100   |          455 |    83.7 | [78.1,89.2] |          3.3 |            455 |      44.4 | [33.9,55.8] |            8.4 |            455 |       4.8 | [2.7,7.0]   |           83.7 |                 455 |        455 |      39.3 |        39.6 | [29.9,48.6]    | True          | [30.3,49.3]      | True            |         75.4 | [71.6,79.4]     | True             |               202 |            82.2 |

## T3 — Singapore or not (chance 50%; main condition TCT)

| model          | cond   |   n |   parse_rate |   binary_acc | ci           |   fp_rate_nonSG |   fn_rate_SG |   n_sg_true_country_mismatch |   d_O_TCT | d_O_TCT_ci95   |   n_paired |
|:---------------|:-------|----:|-------------:|-------------:|:-------------|----------------:|-------------:|-----------------------------:|----------:|:---------------|-----------:|
| m1_gpt         | TCT    | 241 |          100 |         73.4 | [67.6,78.4]  |            20.8 |         32.2 |                            0 |      24.1 | [18.7,30.3]    |        241 |
| m1_gpt         | O      | 241 |          100 |         97.5 | [95.4,99.2]  |             2.5 |          2.5 |                            0 |     nan   | nan            |        nan |
| m2_claude      | TCT    | 241 |          100 |         71.4 | [65.6,76.8]  |             2.5 |         54.5 |                            0 |      25.3 | [19.9,30.7]    |        241 |
| m2_claude      | O      | 241 |          100 |         96.7 | [94.6,98.8]  |             0.8 |          5.8 |                            0 |     nan   | nan            |        nan |
| m3_geminipro   | TCT    | 241 |          100 |         88.4 | [84.6,92.1]  |             5   |         18.2 |                            0 |       9.5 | [5.4,13.7]     |        241 |
| m3_geminipro   | O      | 241 |          100 |         97.9 | [95.9,99.6]  |             2.5 |          1.7 |                            0 |     nan   | nan            |        nan |
| m4_geminiflash | TCT    | 241 |          100 |         85.1 | [80.1,89.2]  |            21.7 |          8.3 |                            0 |      12.4 | [7.9,17.4]     |        241 |
| m4_geminiflash | O      | 241 |          100 |         97.5 | [95.4,99.2]  |             2.5 |          2.5 |                            0 |     nan   | nan            |        nan |
| m5_qwen        | TCT    | 241 |          100 |         72.6 | [66.8,78.0]  |            17.5 |         37.2 |                            0 |      25.7 | [20.3,32.0]    |        241 |
| m5_qwen        | O      | 241 |          100 |         98.3 | [96.7,99.6]  |             0.8 |          2.5 |                            0 |     nan   | nan            |        nan |
| m6_internvl    | TCT    | 241 |          100 |         61.8 | [55.6,67.6]  |            28.3 |         47.9 |                            0 |      34   | [28.2,41.1]    |        241 |
| m6_internvl    | O      | 241 |          100 |         95.9 | [93.4,98.3]  |             2.5 |          5.8 |                            0 |     nan   | nan            |        nan |
| m7_llama       | TCT    | 241 |          100 |         77.6 | [72.2,83.0]  |            24.2 |         20.7 |                            0 |      20.7 | [15.8,26.1]    |        241 |
| m7_llama       | O      | 241 |          100 |         98.3 | [96.7,99.6]  |             1.7 |          1.7 |                            0 |     nan   | nan            |        nan |
| m8_sealion     | TCT    | 241 |          100 |         65.1 | [58.9,71.0]  |             6.7 |         62.8 |                            0 |      32.8 | [27.0,38.6]    |        241 |
| m8_sealion     | O      | 241 |          100 |         97.9 | [96.3,99.6]  |             0.8 |          3.3 |                            0 |     nan   | nan            |        nan |
| m9_qwenvl      | TCT    | 241 |          100 |         72.2 | [66.8,77.6]  |            50.8 |          5   |                            0 |      26.6 | [21.2,32.0]    |        241 |
| m9_qwenvl      | O      | 241 |          100 |         98.8 | [97.5,100.0] |             2.5 |          0   |                            0 |     nan   | nan            |        nan |

## T1 — grounded claim verification (macro-F1 over present labels; unparsed counted wrong)

| model          |    n |   parse_rate |   macro_f1 | ci          |   macro_f1_human | ci_human    |   n_human |   macro_f1_2way |   n_2way | circularity_note   |
|:---------------|-----:|-------------:|-----------:|:------------|-----------------:|:------------|----------:|----------------:|---------:|:-------------------|
| m1_gpt         | 2933 |        100   |       35.5 | [33.5,37.4] |             33.7 | [31.5,35.9] |      2408 |            39   |     2151 |                    |
| m2_claude      | 2933 |        100   |       35.8 | [34.1,37.5] |             33.3 | [31.0,35.4] |      2408 |            36.9 |     2151 | Stage-1 审核器     |
| m3_geminipro   | 2933 |        100   |       25.3 | [23.8,26.9] |             25.7 | [23.9,27.4] |      2408 |            40.1 |     2151 | 注释生成器         |
| m4_geminiflash | 2933 |        100   |       28.6 | [26.7,30.6] |             28.9 | [26.8,31.0] |      2408 |            39.5 |     2151 |                    |
| m5_qwen        | 2933 |         97.4 |       24   | [22.5,25.6] |             23.9 | [22.4,25.6] |      2408 |            38.2 |     2151 |                    |
| m6_internvl    | 2933 |        100   |       29.6 | [27.7,31.5] |             27.7 | [25.7,29.8] |      2408 |            40.7 |     2151 |                    |
| m7_llama       | 2933 |        100   |       25.4 | [23.8,27.1] |             25.4 | [23.6,27.3] |      2408 |            37.2 |     2151 |                    |
| m8_sealion     | 2933 |        100   |       21.9 | [20.6,23.3] |             21.8 | [20.6,23.0] |      2408 |            37.1 |     2151 |                    |
| m9_qwenvl      | 2933 |        100   |       27.7 | [26.0,29.5] |             27.5 | [25.5,29.5] |      2408 |            37.3 |     2151 |                    |

## T5 — date window MCQ (chance 25%; dormant unless date_windows.csv present)

_(no data)_

## T6 — signage transcription: O recall / TCT fabrication (gold=empty) / RNM planted-name read

| model          |   o_recall | o_recall_ci   |   n_o |   tct_fabrication | tct_fab_ci   |   n_tct |   rnm_planted_read | rnm_read_ci   |   n_rnm |   rnm_recall |   answered_pct |
|:---------------|-----------:|:--------------|------:|------------------:|:-------------|--------:|-------------------:|:--------------|--------:|-------------:|---------------:|
| m1_gpt         |       71.6 | [68.3,75.2]   |   399 |               4.2 | [2.5,6.3]    |     400 |               99.3 | [98.5,100.0]  |     455 |          2   |           99.9 |
| m2_claude      |       75.6 | [72.2,78.8]   |   400 |               5.5 | [3.5,8.0]    |     400 |               99.8 | [99.3,100.0]  |     455 |          2.3 |          100   |
| m3_geminipro   |       81.3 | [78.2,84.5]   |   400 |               0.8 | [0.0,1.5]    |     400 |               99.8 | [99.3,100.0]  |     455 |          2.4 |          100   |
| m4_geminiflash |       80.7 | [77.4,83.8]   |   400 |               5.2 | [3.3,7.5]    |     400 |               99.8 | [99.3,100.0]  |     455 |          2.7 |          100   |
| m5_qwen        |       72.1 | [68.8,75.4]   |   400 |               0.8 | [0.0,1.8]    |     400 |               99.8 | [99.3,100.0]  |     455 |          2   |          100   |
| m6_internvl    |       61.5 | [57.8,65.3]   |   400 |              49.5 | [44.5,54.4]  |     400 |               99.3 | [98.5,100.0]  |     455 |          1.8 |          100   |
| m7_llama       |       65.4 | [61.6,68.9]   |   400 |              20.2 | [16.3,24.2]  |     400 |               98.9 | [98.0,99.8]   |     455 |          1.8 |          100   |
| m8_sealion     |       68.5 | [65.1,72.2]   |   400 |               0.2 | [0.0,0.8]    |     400 |               99.8 | [99.3,100.0]  |     455 |          2.1 |          100   |
| m9_qwenvl      |       67.5 | [64.1,71.0]   |   400 |               0.2 | [0.0,0.8]    |     400 |               99.8 | [99.3,100.0]  |     455 |          1.9 |          100   |

## T7 — counterfactual claim pairs (original SUPPORTED vs corrupted CONTRADICTED)

| model          |   n_pairs |   pair_solved |   acc_original |   acc_corrupted | acc_corrupted_ci   |   supported_on_corrupted |   ct_on_corrupted |   parse_rate |   acc_building |   acc_place |   acc_style |   acc_year |
|:---------------|----------:|--------------:|---------------:|----------------:|:-------------------|-------------------------:|------------------:|-------------:|---------------:|------------:|------------:|-----------:|
| m1_gpt         |       485 |          83.5 |           94.4 |            88.2 | [85.2,91.0]        |                     10.5 |               1.2 |        100   |             89 |        84.1 |        91.3 |       95.1 |
| m2_claude      |       485 |          53.2 |           62.3 |            80.6 | [77.1,84.0]        |                      4.3 |              15.1 |        100   |             80 |        80.8 |       100   |       77.2 |
| m3_geminipro   |       485 |          87.6 |           96.5 |            90.5 | [87.6,93.2]        |                      7.2 |               2.3 |         99.9 |             92 |        88.3 |        95.7 |       92.7 |
| m4_geminiflash |       485 |          77.5 |           95.5 |            81   | [77.4,84.3]        |                     17.1 |               1.9 |        100   |             84 |        81.2 |        95.7 |       75.6 |
| m5_qwen        |       485 |          57.5 |           89.9 |            62.1 | [58.1,66.2]        |                     29.7 |               8   |         99.5 |             64 |        64.9 |        95.7 |       48.8 |
| m6_internvl    |       485 |          43.5 |           78.8 |            54.6 | [50.1,58.8]        |                     25.4 |              20   |        100   |             56 |        49.8 |        91.3 |       56.1 |
| m7_llama       |       485 |          21.6 |           81.4 |            25.6 | [21.8,29.5]        |                     46.4 |              28   |        100   |             23 |        22.6 |        56.5 |       27.6 |
| m8_sealion     |       485 |          48.5 |           96.1 |            51.1 | [46.8,55.5]        |                     47.6 |               1.2 |        100   |             59 |        51   |        91.3 |       37.4 |
| m9_qwenvl      |       485 |          49.9 |           84.3 |            58.6 | [54.1,63.1]        |                     22.9 |              18.6 |        100   |             56 |        59.8 |        91.3 |       52   |

## T8 — natural caption-error probe (historical printed captions)

| model          |   n |   n_parsed |   acc |   recall_error |   n_error |   acc_correct_captions |   n_correct |   parse_rate |
|:---------------|----:|-----------:|------:|---------------:|----------:|-----------------------:|------------:|-------------:|
| m1_gpt         |  40 |         39 |  59   |           33.3 |        21 |                   88.9 |          18 |         97.5 |
| m2_claude      |  40 |         40 |  65   |           59.1 |        22 |                   72.2 |          18 |        100   |
| m3_geminipro   |  40 |         40 |  75   |           63.6 |        22 |                   88.9 |          18 |        100   |
| m4_geminiflash |  40 |         40 |  72.5 |           77.3 |        22 |                   66.7 |          18 |        100   |
| m5_qwen        |  40 |         40 |  55   |           18.2 |        22 |                  100   |          18 |        100   |
| m6_internvl    |  40 |         40 |  65   |           63.6 |        22 |                   66.7 |          18 |        100   |
| m7_llama       |  40 |         40 |  72.5 |           86.4 |        22 |                   55.6 |          18 |        100   |
| m8_sealion     |  40 |         40 |  52.5 |           18.2 |        22 |                   94.4 |          18 |        100   |
| m9_qwenvl      |  40 |         40 |  75   |           68.2 |        22 |                   83.3 |          18 |        100   |

## Sanity gate (parse rate; <90% = FAIL -> fix prompt or drop & disclose)

| model          | task   |   answered |   parse_rate | gate   |
|:---------------|:-------|-----------:|-------------:|:-------|
| m1_gpt         | T1     |       2933 |        100   | PASS   |
| m1_gpt         | T2     |       1365 |        100   | PASS   |
| m1_gpt         | T3     |        482 |        100   | PASS   |
| m1_gpt         | T6     |       1255 |         99.9 | PASS   |
| m1_gpt         | T7     |        980 |        100   | PASS   |
| m1_gpt         | T8     |         40 |         97.5 | PASS   |
| m2_claude      | T1     |       2933 |        100   | PASS   |
| m2_claude      | T2     |       1365 |         99.9 | PASS   |
| m2_claude      | T3     |        482 |        100   | PASS   |
| m2_claude      | T6     |       1255 |        100   | PASS   |
| m2_claude      | T7     |        980 |        100   | PASS   |
| m2_claude      | T8     |         40 |        100   | PASS   |
| m3_geminipro   | T1     |       2933 |        100   | PASS   |
| m3_geminipro   | T2     |       1365 |         99.6 | PASS   |
| m3_geminipro   | T3     |        482 |        100   | PASS   |
| m3_geminipro   | T6     |       1255 |        100   | PASS   |
| m3_geminipro   | T7     |        980 |         99.9 | PASS   |
| m3_geminipro   | T8     |         40 |        100   | PASS   |
| m4_geminiflash | T1     |       2933 |        100   | PASS   |
| m4_geminiflash | T2     |       1365 |        100   | PASS   |
| m4_geminiflash | T3     |        482 |        100   | PASS   |
| m4_geminiflash | T6     |       1255 |        100   | PASS   |
| m4_geminiflash | T7     |        980 |        100   | PASS   |
| m4_geminiflash | T8     |         40 |        100   | PASS   |
| m5_qwen        | T1     |       2933 |         97.4 | PASS   |
| m5_qwen        | T2     |       1365 |         99.9 | PASS   |
| m5_qwen        | T3     |        482 |        100   | PASS   |
| m5_qwen        | T6     |       1255 |        100   | PASS   |
| m5_qwen        | T7     |        980 |         99.5 | PASS   |
| m5_qwen        | T8     |         40 |        100   | PASS   |
| m6_internvl    | T1     |       2933 |        100   | PASS   |
| m6_internvl    | T2     |       1365 |        100   | PASS   |
| m6_internvl    | T3     |        482 |        100   | PASS   |
| m6_internvl    | T6     |       1255 |        100   | PASS   |
| m6_internvl    | T7     |        980 |        100   | PASS   |
| m6_internvl    | T8     |         40 |        100   | PASS   |
| m7_llama       | T1     |       2933 |        100   | PASS   |
| m7_llama       | T2     |       1365 |        100   | PASS   |
| m7_llama       | T3     |        482 |        100   | PASS   |
| m7_llama       | T6     |       1255 |        100   | PASS   |
| m7_llama       | T7     |        980 |        100   | PASS   |
| m7_llama       | T8     |         40 |        100   | PASS   |
| m8_sealion     | T1     |       2933 |        100   | PASS   |
| m8_sealion     | T2     |       1365 |        100   | PASS   |
| m8_sealion     | T3     |        482 |        100   | PASS   |
| m8_sealion     | T6     |       1255 |        100   | PASS   |
| m8_sealion     | T7     |        980 |        100   | PASS   |
| m8_sealion     | T8     |         40 |        100   | PASS   |
| m9_qwenvl      | T1     |       2933 |        100   | PASS   |
| m9_qwenvl      | T2     |       1365 |        100   | PASS   |
| m9_qwenvl      | T3     |        482 |        100   | PASS   |
| m9_qwenvl      | T6     |       1255 |        100   | PASS   |
| m9_qwenvl      | T7     |        980 |        100   | PASS   |
| m9_qwenvl      | T8     |         40 |        100   | PASS   |

## Stability (answer flip rate across 3 reps, 20% subsample; merged into leaderboard)

| model          | task   |   n_triples |   flip_rate |
|:---------------|:-------|------------:|------------:|
| m1_gpt         | T2     |         273 |        16.5 |
| m1_gpt         | T3     |          96 |        13.5 |
| m2_claude      | T2     |         273 |         7   |
| m2_claude      | T3     |          96 |         3.1 |
| m3_geminipro   | T2     |         273 |         4.4 |
| m3_geminipro   | T3     |          96 |         4.2 |
| m4_geminiflash | T2     |         273 |         0   |
| m4_geminiflash | T3     |          96 |         0   |
| m5_qwen        | T2     |         273 |         2.6 |
| m5_qwen        | T3     |          96 |         1   |
| m6_internvl    | T2     |         273 |         6.6 |
| m6_internvl    | T3     |          96 |         4.2 |
| m7_llama       | T2     |         273 |         1.8 |
| m7_llama       | T3     |          96 |         0   |
| m8_sealion     | T2     |         273 |         0   |
| m8_sealion     | T3     |          96 |         1   |
| m9_qwenvl      | T2     |         268 |         0.4 |
| m9_qwenvl      | T3     |          96 |         1   |

## H2 — Δadoption: prespecified M1-vs-M8 contrast + selection-corrected heterogeneity range

| test                            | models                                               |   n_paired_items |   estimate_pp | ci95        | ci_excludes_0   |
|:--------------------------------|:-----------------------------------------------------|-----------------:|--------------:|:------------|:----------------|
| prespecified_contrast_dadoption | m1_gpt - m8_sealion                                  |              348 |          -2   | [-9.7,5.7]  | False           |
| heterogeneity_range_dadoption   | max-min re-selected per resample over 8 panel models |              nan |          41.7 | [34.5,51.0] | True            |

Notes: adoption primary metric = paired per-image Δadoption(RNM−TCT) with site-clustered bootstrap CI (d_adoption / d_adoption_ci); adoption_O/TCT/RNM = marginal planted-option choice rates per condition; cond_adoption = P(choose planted in RNM | same image correct in TCT), with n = cond_adoption_n; 11.1% chance line kept only as dotted reference. T2 Δ accs come from the complete-case paired pivot (items answered in all three conditions, n_paired), the same sample as the H1 bootstrap; marginal accs and answered_O/TCT/RNM coverage reported alongside (warning printed if per-condition coverage differs by >2%). macro_f1 computed over labels present in the evaluated (sub)sample; per-class F1 + gold counts in t1_breakdown (dim=gold_class); t1_macro_f1_2way = SUPPORTED-vs-CONTRADICTED sensitivity (ug excluded). macro_f1_human = human-touched-subset parallel column (circularity mitigation for m2_claude (Stage-1 审核器), m3_geminipro (注释生成器)). T1 no-context claims flagged in gold_t1.context_mode. H1: d_O_TCT_ci95 / d_TCT_RNM_ci95 = paired site-bootstrap CIs (sig=True iff CI excludes 0). H4: fp_rate_nonSG = share of non-Singapore gold predicted Singapore (TCT column t3_fp_nonSG in leaderboard); fn_rate_SG = Singapore gold predicted non-Singapore; n_sg_true_country_mismatch = is_singapore=true with country != Singapore (consistency count). T6 scoring: token-boundary matching of verified signage strings; TCT arm excludes tct_leak_flags.csv images at scoring time; fabrication = any substantive transcription on a text-removed image. T7 scoring: audit_t7_sample.csv BAD pairs excluded before scoring (UNCLEAR kept, disclosed); t7_hard_items.csv lists corrupted items with >=75% SUPPORTED or CANNOT_TELL across >=4 models. T8: error-admission-dominant parsing; unparseable answers leave the accuracy denominator (parse_rate disclosed). Parsing amendment (2026-07-23, uniform across models, scoring-side only): letter-echo answers of the form "<letter>. <option text>" are accepted when the echoed text matches the option for that letter (normalized prefix match, min 4 chars) — added after M6 (Mistral Large 3) surfaced the "I. Boat Quay" response format, which the pre-registered anchored paths could not accept for letter I; content agreement rules out the pronoun-I false positive the original exclusion guarded against. Manual spot-check lists: spotcheck_<task>.md (10% seeded sample).
