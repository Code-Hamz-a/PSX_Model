# Announcement experiment: Test A vs Test C

Generated 2026-11-08 16:54. All numbers are out-of-sample walk-forward results on identical rows. Test A = 43 technical and market features. Test C = A + announcement features from PSX announcement titles (ann_material_60, ann_insider_60, ann_mgmt_change_90, ann_unusual_60, ann_bonus_right_90, ann_egm_90, ann_meeting_changed_90, ann_total_30, ann_results_due, ann_days_since_result, ann_result_delay_vs_habit).

Every announcement is used from the signal of the day PSX published it; counts are left missing when an archive gap could hide announcements. Live models are not changed by this experiment.

## Tries against the gate so far

|   try | test   | features                                              | result                         |
|------:|:-------|:------------------------------------------------------|:-------------------------------|
|     1 | B      | 10 fundamental rank features from PSX company pages   | not passed on all six horizons |
|     2 | C      | 11 announcement features from PSX announcement titles | this run                       |

## Horizon 5 sessions

**Gate: NOT PASSED** (AUC gain +0.0010; better in 5 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5563 |    0.1106 |           0.5837 |          0.0110 |
| C      | 0.5573 |    0.1148 |           0.5882 |          0.0120 |

### Rows with announcement data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5571 |    0.1079 |           0.5767 |          0.0124 |
| C      | 0.5569 |    0.1136 |           0.5830 |          0.0127 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36727.0000 |          0.2818 |  0.5510 |  0.5579 |     0.0069 |
|   2019.0000 | 37044.0000 |          0.8441 |  0.5510 |  0.5535 |     0.0024 |
|   2020.0000 | 37644.0000 |          0.8047 |  0.5365 |  0.5356 |    -0.0009 |
|   2021.0000 | 36882.0000 |          0.9192 |  0.5614 |  0.5610 |    -0.0004 |
|   2022.0000 | 37194.0000 |          0.9275 |  0.5700 |  0.5678 |    -0.0022 |
|   2023.0000 | 36581.0000 |          0.8079 |  0.5438 |  0.5411 |    -0.0028 |
|   2024.0000 | 36876.0000 |          0.8932 |  0.5647 |  0.5675 |     0.0028 |
|   2025.0000 | 37476.0000 |          0.7391 |  0.5630 |  0.5656 |     0.0026 |
|   2026.0000 | 30744.0000 |          0.5675 |  0.5712 |  0.5752 |     0.0040 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       C |
|:--------------------------|--------:|--------:|
| total_return              |  8.1186 | 17.0525 |
| cagr                      |  0.2848 |  0.3882 |
| ann_volatility            |  0.2722 |  0.2617 |
| sharpe_rf0                |  1.0647 |  1.3960 |
| max_drawdown              | -0.4363 | -0.3269 |
| periods_beating_benchmark |  0.5286 |  0.5675 |
| avg_turnover              |  0.5812 |  0.5352 |

## Horizon 20 sessions

**Gate: NOT PASSED** (AUC gain -0.0030; better in 4 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5686 |    0.1320 |           0.6078 |          0.0244 |
| C      | 0.5656 |    0.1293 |           0.6067 |          0.0229 |

### Rows with announcement data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5679 |    0.1461 |           0.5935 |          0.0309 |
| C      | 0.5612 |    0.1355 |           0.5797 |          0.0251 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36667.0000 |          0.2823 |  0.5661 |  0.5669 |     0.0008 |
|   2019.0000 | 37029.0000 |          0.8440 |  0.5583 |  0.5477 |    -0.0106 |
|   2020.0000 | 37629.0000 |          0.8046 |  0.5356 |  0.5268 |    -0.0089 |
|   2021.0000 | 36837.0000 |          0.9195 |  0.5841 |  0.5779 |    -0.0062 |
|   2022.0000 | 37167.0000 |          0.9274 |  0.6128 |  0.6039 |    -0.0089 |
|   2023.0000 | 36545.0000 |          0.8077 |  0.5363 |  0.5409 |     0.0046 |
|   2024.0000 | 36809.0000 |          0.8930 |  0.5764 |  0.5804 |     0.0041 |
|   2025.0000 | 37438.0000 |          0.7392 |  0.5794 |  0.5779 |    -0.0015 |
|   2026.0000 | 28489.0000 |          0.5770 |  0.5865 |  0.6031 |     0.0166 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       C |
|:--------------------------|--------:|--------:|
| total_return              |  6.2347 |  4.5401 |
| cagr                      |  0.2539 |  0.2163 |
| ann_volatility            |  0.2728 |  0.2636 |
| sharpe_rf0                |  0.9758 |  0.8826 |
| max_drawdown              | -0.4185 | -0.4089 |
| periods_beating_benchmark |  0.5872 |  0.5872 |
| avg_turnover              |  0.7156 |  0.6734 |

## Horizon 63 sessions

**Gate: NOT PASSED** (AUC gain +0.0018; better in 7 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5692 |    0.1269 |           0.6033 |          0.0359 |
| C      | 0.5709 |    0.1365 |           0.6140 |          0.0475 |

### Rows with announcement data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5661 |    0.1311 |           0.5926 |          0.0410 |
| C      | 0.5637 |    0.1268 |           0.5837 |          0.0439 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36539.0000 |          0.2833 |  0.5744 |  0.5777 |     0.0033 |
|   2019.0000 | 36986.0000 |          0.8438 |  0.5563 |  0.5606 |     0.0043 |
|   2020.0000 | 37614.0000 |          0.8046 |  0.5010 |  0.4888 |    -0.0121 |
|   2021.0000 | 36677.0000 |          0.9204 |  0.5953 |  0.6092 |     0.0139 |
|   2022.0000 | 37075.0000 |          0.9273 |  0.6265 |  0.6272 |     0.0007 |
|   2023.0000 | 36494.0000 |          0.8074 |  0.5447 |  0.5560 |     0.0113 |
|   2024.0000 | 36554.0000 |          0.8927 |  0.5811 |  0.5727 |    -0.0084 |
|   2025.0000 | 37394.0000 |          0.7397 |  0.5793 |  0.5879 |     0.0086 |
|   2026.0000 | 22018.0000 |          0.5472 |  0.5886 |  0.5967 |     0.0081 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       C |
|:--------------------------|--------:|--------:|
| total_return              |  7.4888 |  7.5658 |
| cagr                      |  0.2892 |  0.2906 |
| ann_volatility            |  0.2911 |  0.2993 |
| sharpe_rf0                |  1.0207 |  0.9954 |
| max_drawdown              | -0.3840 | -0.2288 |
| periods_beating_benchmark |  0.5882 |  0.5882 |
| avg_turnover              |  0.7735 |  0.8000 |

## Horizon 1 sessions

**Gate: NOT PASSED** (AUC gain -0.0013; better in 5 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5717 |    0.1384 |           0.6107 |          0.0084 |
| C      | 0.5704 |    0.1390 |           0.6107 |          0.0083 |

### Rows with announcement data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5728 |    0.1321 |           0.6028 |          0.0080 |
| C      | 0.5717 |    0.1346 |           0.6026 |          0.0081 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36552.0000 |          0.2813 |  0.5612 |  0.5546 |    -0.0066 |
|   2019.0000 | 36635.0000 |          0.8429 |  0.5610 |  0.5614 |     0.0004 |
|   2020.0000 | 37527.0000 |          0.8048 |  0.5617 |  0.5608 |    -0.0009 |
|   2021.0000 | 36850.0000 |          0.9191 |  0.5787 |  0.5794 |     0.0007 |
|   2022.0000 | 37046.0000 |          0.9275 |  0.5811 |  0.5809 |    -0.0002 |
|   2023.0000 | 36481.0000 |          0.8077 |  0.5697 |  0.5718 |     0.0020 |
|   2024.0000 | 36878.0000 |          0.8933 |  0.5788 |  0.5786 |    -0.0002 |
|   2025.0000 | 37492.0000 |          0.7391 |  0.5806 |  0.5815 |     0.0009 |
|   2026.0000 | 31499.0000 |          0.5539 |  0.5750 |  0.5764 |     0.0014 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       C |
|:--------------------------|--------:|--------:|
| total_return              | -0.9909 | -0.9932 |
| cagr                      | -0.4121 | -0.4313 |
| ann_volatility            |  0.1800 |  0.1732 |
| sharpe_rf0                | -2.8894 | -3.2043 |
| max_drawdown              | -0.9910 | -0.9934 |
| periods_beating_benchmark |  0.4714 |  0.4737 |
| avg_turnover              |  1.0000 |  1.0000 |

## Horizon 126 sessions

**Gate: NOT PASSED** (AUC gain -0.0138; better in 4 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5545 |    0.1113 |           0.5840 |          0.0230 |
| C      | 0.5407 |    0.0914 |           0.5514 |          0.0116 |

### Rows with announcement data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5569 |    0.1267 |           0.5737 |          0.0375 |
| C      | 0.5422 |    0.0837 |           0.5497 |          0.0140 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36464.0000 |          0.2839 |  0.5282 |  0.5283 |     0.0001 |
|   2019.0000 | 36923.0000 |          0.8436 |  0.4971 |  0.5205 |     0.0234 |
|   2020.0000 | 37519.0000 |          0.8049 |  0.4618 |  0.4397 |    -0.0221 |
|   2021.0000 | 36522.0000 |          0.9203 |  0.6176 |  0.5485 |    -0.0692 |
|   2022.0000 | 36868.0000 |          0.9268 |  0.6405 |  0.6173 |    -0.0232 |
|   2023.0000 | 36334.0000 |          0.8075 |  0.5362 |  0.5509 |     0.0147 |
|   2024.0000 | 36186.0000 |          0.8936 |  0.5747 |  0.5550 |    -0.0198 |
|   2025.0000 | 37290.0000 |          0.7404 |  0.6067 |  0.6191 |     0.0123 |
|   2026.0000 | 12568.0000 |          0.5005 |  0.5563 |  0.5538 |    -0.0024 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       C |
|:--------------------------|--------:|--------:|
| total_return              |  2.0817 |  3.7185 |
| cagr                      |  0.1480 |  0.2096 |
| ann_volatility            |  0.3268 |  0.2792 |
| sharpe_rf0                |  0.5492 |  0.7951 |
| max_drawdown              | -0.2975 | -0.2075 |
| periods_beating_benchmark |  0.5294 |  0.6471 |
| avg_turnover              |  0.8412 |  0.7706 |

## Horizon 252 sessions

**Gate: NOT PASSED** (AUC gain -0.0068; better in 3 of 8 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5314 |    0.0727 |           0.5457 |          0.0310 |
| C      | 0.5246 |    0.0551 |           0.5202 |          0.0141 |

### Rows with announcement data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5397 |    0.0778 |           0.5167 |          0.0294 |
| C      | 0.5299 |    0.0623 |           0.4997 |          0.0277 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36337.0000 |          0.2815 |  0.4893 |  0.5275 |     0.0382 |
|   2019.0000 | 36831.0000 |          0.8436 |  0.4217 |  0.4678 |     0.0461 |
|   2020.0000 | 37317.0000 |          0.8045 |  0.4336 |  0.4598 |     0.0262 |
|   2021.0000 | 36362.0000 |          0.9199 |  0.6278 |  0.5836 |    -0.0442 |
|   2022.0000 | 36493.0000 |          0.9269 |  0.6159 |  0.5347 |    -0.0812 |
|   2023.0000 | 35851.0000 |          0.8078 |  0.5435 |  0.5381 |    -0.0055 |
|   2024.0000 | 35624.0000 |          0.8954 |  0.5816 |  0.5577 |    -0.0239 |
|   2025.0000 | 30850.0000 |          0.7789 |  0.5769 |  0.5579 |    -0.0189 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       C |
|:--------------------------|--------:|--------:|
| total_return              |  3.8310 |  5.4703 |
| cagr                      |  0.2465 |  0.2985 |
| ann_volatility            |  0.4045 |  0.3639 |
| sharpe_rf0                |  0.6501 |  0.8222 |
| max_drawdown              | -0.0898 | -0.0651 |
| periods_beating_benchmark |  0.7500 |  0.6250 |
| avg_turnover              |  0.8625 |  0.7625 |
