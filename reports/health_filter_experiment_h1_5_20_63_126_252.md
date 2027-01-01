# Health filter experiment (Try 14): live model vs Test F

Generated 2027-01-02 02:43. Out-of-sample walk-forward predictions of try 12 (every test year from 2018, expanding window; the same rows for both). Baseline = the live LightGBM of each horizon (H on 5, 126, 252; A on 1, 20, 63). Test F = the same ranking with stocks whose company-health badge is Weak moved below all others that day. Nothing is retrained. Live models are not changed.

Point-in-time badge: SBP year Y's badges are used from the last fiscal year end of that SBP year + 150 days and not after 550 days from the company's own year end. Rules: configs/fundamentals.yaml health_filter, declared before the run.

Badges per SBP year (companies and banks):

|   year |   Average |   Strong |   Weak |
|-------:|----------:|---------:|-------:|
|   2014 |       122 |       75 |    107 |
|   2015 |       117 |       81 |    108 |
|   2016 |       121 |       84 |    106 |
|   2017 |       135 |       73 |    107 |
|   2018 |       131 |       84 |    109 |
|   2019 |       117 |       82 |    123 |
|   2020 |       135 |       84 |    124 |
|   2021 |       136 |       90 |    122 |
|   2022 |       154 |       80 |    115 |
|   2023 |       123 |       98 |    123 |
|   2024 |       132 |       81 |    133 |
|   2025 |       117 |       58 |    103 |

## Tries against the gate so far

|   try | test   | features                                                                                                               | result                                                                                                                                                                                                                        |
|------:|:-------|:-----------------------------------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|     1 | B      | 10 fundamental rank features from PSX company pages                                                                    | not passed on all six horizons                                                                                                                                                                                                |
|     2 | C      | 11 announcement features from PSX announcement titles                                                                  | not passed on all six horizons (closest: h63, AUC +0.0018, 7 of 9 years)                                                                                                                                                      |
|     3 | B2     | 12 SBP fundamental rank features (balance sheet, profit, cash flow)                                                    | not passed on all six horizons (AUC lower on five; worst h126 -0.0376)                                                                                                                                                        |
|     4 | D      | 21 international features (12 stock exposures to world prices, 9 world risk and news states)                           | not passed on all six horizons (closest: h63, AUC +0.0025, 5 of 9 years)                                                                                                                                                      |
|     5 | B3     | 23 features: Test B2's 12 SBP ranks with FY2024-25 added, 10 bank ranks, 1 earnings surprise rank                      | not passed on all six horizons (h1 +0.0010 with 6 of 9 years but backtest worse; long horizons lower)                                                                                                                         |
|     6 | E      | 10 economy features (policy rate and statement tone, T-bill yield, reserves, stock rate sensitivity)                   | not passed on all six horizons (AUC lower on all; h252 -0.0396)                                                                                                                                                               |
|     7 | M      | market timing: KSE-100 price features + world and economy state (phase6)                                               | not passed on 5, 20, 63 (h63 AUC +0.063 but 4 of 9 years, lower CAGR)                                                                                                                                                         |
|     8 | S      | sector rotation: sector price features + sector world/rate exposures and state (phase6)                                | not passed on 20, 63 (B lower AUC on both)                                                                                                                                                                                    |
|     9 | L      | LSTM (Colab) with Test B3's 23 fundamental ranks + 3 coverage flags (lstm_fundamental)                                 | not passed on 5, 20 (AUC -0.0051 / -0.0097, 3 of 9 years each; CAGR higher but drawdown 5.9 / 12.4 points worse)                                                                                                              |
|    10 | C2     | 6 announcement text-score features, text model trained on market reaction labels (announcement_text)                   | not passed on all six horizons (AUC lower on all; h1 -0.0010, worst h252 -0.0121; words added nothing over event type)                                                                                                        |
|    11 | AB3    | 50/50 blend of Test A and Test B3 out-of-sample predictions (blend; nothing retrained)                                 | not passed on all six horizons (AUC gain below 0.005 on all; h1 +0.0017 in 9 of 9 years and h5 +0.0016 in 7 of 9 with better backtest, but both too small; h63/h126 lower)                                                    |
|    12 | H      | same 43 features and LightGBM settings as live, trained from 2003 instead of 2014 (ksestocks 2003-2013; history)       | passed on 5, 126, 252 (h5 +0.0053 in 8 of 9 years, CAGR 26.1->35.2%, drawdown -48.3->-29.2%; h126 +0.0360 8/9; h252 +0.0435 8/8); not passed on 1 (+0.0011, 5/9), 20 (+0.0064 but 5/9), 63 (+0.0175 8/9 but CAGR 26.4->21.3%) |
|    13 | HB3    | Test H (trained from 2003) + Test B3's 23 fundamental ranks; baseline H, and also A on 1, 20, 63 (history_fundamental) | not passed on all six horizons (h1 +0.0012 vs H, 6 of 9 years, +0.0023 vs A, 5 of 9; lower on 5, 20, 63, 126, 252, worst h126 -0.0487)                                                                                        |
|    14 | F      | live LightGBM ranking with Weak company-health stocks moved to the bottom (point-in-time SBP badge; health_filter)     | not passed on all six horizons (this report)                                                                                                                                                                                                 |

## Horizon 1 sessions

**Gate: NOT PASSED** (F against A; AUC gain -0.0081; better in 0 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

rows with a badge: 59.4%, rows with Weak: 16.5%, Weak rows beating the median: 45.7%, other rows beating the median: 50.7%.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5727 |    0.1407 |           0.6124 |          0.0085 |
| F      | 0.5646 |    0.1248 |           0.6113 |          0.0068 |

### Rows with a badge

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5738 |    0.1448 |           0.6116 |          0.0083 |
| F      | 0.5650 |    0.1259 |           0.6124 |          0.0072 |

### Per test year

|   test_year |       rows |   share_with_badge |   auc_A |   auc_F |   auc_gain |
|------------:|-----------:|-------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36552.0000 |             0.5092 |  0.5612 |  0.5581 |    -0.0030 |
|   2019.0000 | 36635.0000 |             0.5197 |  0.5602 |  0.5559 |    -0.0043 |
|   2020.0000 | 37527.0000 |             0.5533 |  0.5614 |  0.5544 |    -0.0070 |
|   2021.0000 | 36850.0000 |             0.5829 |  0.5788 |  0.5728 |    -0.0059 |
|   2022.0000 | 37046.0000 |             0.6310 |  0.5818 |  0.5752 |    -0.0066 |
|   2023.0000 | 36481.0000 |             0.6534 |  0.5709 |  0.5647 |    -0.0062 |
|   2024.0000 | 36878.0000 |             0.6360 |  0.5790 |  0.5663 |    -0.0127 |
|   2025.0000 | 37492.0000 |             0.6108 |  0.5808 |  0.5688 |    -0.0120 |
|   2026.0000 | 37048.0000 |             0.6464 |  0.5827 |  0.5670 |    -0.0158 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       F |
|:--------------------------|--------:|--------:|
| total_return              | -0.9931 | -0.9942 |
| cagr                      | -0.4253 | -0.4358 |
| ann_volatility            |  0.1815 |  0.1751 |
| sharpe_rf0                | -2.9925 | -3.2142 |
| max_drawdown              | -0.9932 | -0.9943 |
| periods_beating_benchmark |  0.4690 |  0.4672 |
| avg_turnover              |  1.0000 |  1.0000 |

## Horizon 5 sessions

**Gate: NOT PASSED** (F against H; AUC gain -0.0082; better in 0 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

rows with a badge: 59.4%, rows with Weak: 16.5%, Weak rows beating the median: 47.0%, other rows beating the median: 50.6%.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5624 |    0.1203 |           0.5939 |          0.0119 |
| F      | 0.5542 |    0.1043 |           0.5924 |          0.0079 |

### Rows with a badge

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5624 |    0.1206 |           0.6009 |          0.0114 |
| F      | 0.5545 |    0.1035 |           0.5968 |          0.0078 |

### Per test year

|   test_year |       rows |   share_with_badge |   auc_H |   auc_F |   auc_gain |
|------------:|-----------:|-------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36727.0000 |             0.5100 |  0.5705 |  0.5659 |    -0.0046 |
|   2019.0000 | 37044.0000 |             0.5199 |  0.5597 |  0.5571 |    -0.0027 |
|   2020.0000 | 37644.0000 |             0.5530 |  0.5429 |  0.5346 |    -0.0083 |
|   2021.0000 | 36882.0000 |             0.5831 |  0.5629 |  0.5565 |    -0.0064 |
|   2022.0000 | 37194.0000 |             0.6308 |  0.5741 |  0.5684 |    -0.0057 |
|   2023.0000 | 36581.0000 |             0.6534 |  0.5441 |  0.5407 |    -0.0034 |
|   2024.0000 | 36876.0000 |             0.6358 |  0.5651 |  0.5568 |    -0.0083 |
|   2025.0000 | 37476.0000 |             0.6110 |  0.5665 |  0.5507 |    -0.0158 |
|   2026.0000 | 36288.0000 |             0.6466 |  0.5757 |  0.5577 |    -0.0180 |

### Backtest (top 10, 0.20% cost per side)

|                           |       H |       F |
|:--------------------------|--------:|--------:|
| total_return              | 13.9403 | 13.1446 |
| cagr                      |  0.3524 |  0.3441 |
| ann_volatility            |  0.2568 |  0.2480 |
| sharpe_rf0                |  1.3131 |  1.3265 |
| max_drawdown              | -0.2917 | -0.3208 |
| periods_beating_benchmark |  0.5698 |  0.5698 |
| avg_turnover              |  0.5586 |  0.5493 |

## Horizon 20 sessions

**Gate: NOT PASSED** (F against A; AUC gain -0.0057; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

rows with a badge: 59.4%, rows with Weak: 16.5%, Weak rows beating the median: 45.9%, other rows beating the median: 50.7%.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5694 |    0.1334 |           0.6082 |          0.0246 |
| F      | 0.5637 |    0.1185 |           0.6055 |          0.0137 |

### Rows with a badge

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5724 |    0.1381 |           0.6296 |          0.0230 |
| F      | 0.5688 |    0.1310 |           0.6320 |          0.0180 |

### Per test year

|   test_year |       rows |   share_with_badge |   auc_A |   auc_F |   auc_gain |
|------------:|-----------:|-------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36667.0000 |             0.5109 |  0.5642 |  0.5626 |    -0.0016 |
|   2019.0000 | 37029.0000 |             0.5201 |  0.5594 |  0.5639 |     0.0045 |
|   2020.0000 | 37629.0000 |             0.5529 |  0.5389 |  0.5216 |    -0.0173 |
|   2021.0000 | 36837.0000 |             0.5838 |  0.5819 |  0.5825 |     0.0006 |
|   2022.0000 | 37167.0000 |             0.6308 |  0.6118 |  0.6091 |    -0.0027 |
|   2023.0000 | 36545.0000 |             0.6540 |  0.5386 |  0.5468 |     0.0082 |
|   2024.0000 | 36809.0000 |             0.6356 |  0.5746 |  0.5654 |    -0.0092 |
|   2025.0000 | 37438.0000 |             0.6112 |  0.5776 |  0.5637 |    -0.0139 |
|   2026.0000 | 34008.0000 |             0.6471 |  0.5936 |  0.5665 |    -0.0272 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       F |
|:--------------------------|--------:|--------:|
| total_return              |  5.7409 |  6.5772 |
| cagr                      |  0.2391 |  0.2555 |
| ann_volatility            |  0.2725 |  0.2625 |
| sharpe_rf0                |  0.9303 |  1.0062 |
| max_drawdown              | -0.4224 | -0.4100 |
| periods_beating_benchmark |  0.6036 |  0.6306 |
| avg_turnover              |  0.7297 |  0.7225 |

## Horizon 63 sessions

**Gate: NOT PASSED** (F against A; AUC gain +0.0004; better in 4 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

rows with a badge: 59.4%, rows with Weak: 16.5%, Weak rows beating the median: 43.9%, other rows beating the median: 51.1%.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5693 |    0.1265 |           0.6102 |          0.0344 |
| F      | 0.5697 |    0.1219 |           0.6119 |          0.0230 |

### Rows with a badge

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5791 |    0.1275 |           0.6556 |          0.0348 |
| F      | 0.5867 |    0.1411 |           0.6596 |          0.0310 |

### Per test year

|   test_year |       rows |   share_with_badge |   auc_A |   auc_F |   auc_gain |
|------------:|-----------:|-------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36539.0000 |             0.5127 |  0.5769 |  0.5898 |     0.0130 |
|   2019.0000 | 36986.0000 |             0.5207 |  0.5500 |  0.5613 |     0.0113 |
|   2020.0000 | 37614.0000 |             0.5527 |  0.5001 |  0.4837 |    -0.0164 |
|   2021.0000 | 36677.0000 |             0.5854 |  0.5954 |  0.6148 |     0.0194 |
|   2022.0000 | 37075.0000 |             0.6312 |  0.6247 |  0.6237 |    -0.0010 |
|   2023.0000 | 36494.0000 |             0.6550 |  0.5463 |  0.5537 |     0.0074 |
|   2024.0000 | 36554.0000 |             0.6350 |  0.5774 |  0.5683 |    -0.0092 |
|   2025.0000 | 37394.0000 |             0.6117 |  0.5769 |  0.5704 |    -0.0065 |
|   2026.0000 | 27505.0000 |             0.6480 |  0.6019 |  0.5706 |    -0.0313 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       F |
|:--------------------------|--------:|--------:|
| total_return              |  6.6228 |  6.4355 |
| cagr                      |  0.2639 |  0.2602 |
| ann_volatility            |  0.2857 |  0.2833 |
| sharpe_rf0                |  0.9584 |  0.9534 |
| max_drawdown              | -0.3800 | -0.3584 |
| periods_beating_benchmark |  0.6286 |  0.6000 |
| avg_turnover              |  0.7971 |  0.7771 |

## Horizon 126 sessions

**Gate: NOT PASSED** (F against H; AUC gain -0.0013; better in 4 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

rows with a badge: 59.4%, rows with Weak: 16.5%, Weak rows beating the median: 42.1%, other rows beating the median: 51.4%.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5928 |    0.1813 |           0.6314 |          0.0770 |
| F      | 0.5915 |    0.1672 |           0.6335 |          0.0265 |

### Rows with a badge

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.6039 |    0.1737 |           0.6562 |          0.0809 |
| F      | 0.6078 |    0.1722 |           0.6597 |          0.0546 |

### Per test year

|   test_year |       rows |   share_with_badge |   auc_H |   auc_F |   auc_gain |
|------------:|-----------:|-------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36464.0000 |             0.5137 |  0.6331 |  0.6454 |     0.0123 |
|   2019.0000 | 36923.0000 |             0.5216 |  0.5635 |  0.5652 |     0.0017 |
|   2020.0000 | 37519.0000 |             0.5532 |  0.4475 |  0.4451 |    -0.0024 |
|   2021.0000 | 36522.0000 |             0.5868 |  0.6648 |  0.6749 |     0.0101 |
|   2022.0000 | 36868.0000 |             0.6336 |  0.6566 |  0.6503 |    -0.0062 |
|   2023.0000 | 36334.0000 |             0.6557 |  0.5599 |  0.5700 |     0.0101 |
|   2024.0000 | 36186.0000 |             0.6368 |  0.5895 |  0.5768 |    -0.0127 |
|   2025.0000 | 37290.0000 |             0.6123 |  0.6398 |  0.6218 |    -0.0179 |
|   2026.0000 | 18055.0000 |             0.6403 |  0.6038 |  0.5825 |    -0.0213 |

### Backtest (top 10, 0.20% cost per side)

|                           |       H |       F |
|:--------------------------|--------:|--------:|
| total_return              |  3.7151 |  3.7466 |
| cagr                      |  0.2095 |  0.2105 |
| ann_volatility            |  0.2652 |  0.2859 |
| sharpe_rf0                |  0.8267 |  0.7854 |
| max_drawdown              | -0.2583 | -0.2586 |
| periods_beating_benchmark |  0.5294 |  0.5294 |
| avg_turnover              |  0.8294 |  0.8294 |

## Horizon 252 sessions

**Gate: NOT PASSED** (F against H; AUC gain +0.0034; better in 5 of 8 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

rows with a badge: 59.4%, rows with Weak: 16.5%, Weak rows beating the median: 42.0%, other rows beating the median: 51.3%.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5765 |    0.1536 |           0.6102 |          0.1115 |
| F      | 0.5799 |    0.1477 |           0.6098 |          0.0428 |

### Rows with a badge

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5812 |    0.1591 |           0.6472 |          0.1239 |
| F      | 0.5967 |    0.1717 |           0.6516 |          0.1065 |

### Per test year

|   test_year |       rows |   share_with_badge |   auc_H |   auc_F |   auc_gain |
|------------:|-----------:|-------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36337.0000 |             0.5155 |  0.6348 |  0.6543 |     0.0194 |
|   2019.0000 | 36831.0000 |             0.5205 |  0.4352 |  0.4580 |     0.0229 |
|   2020.0000 | 37317.0000 |             0.5556 |  0.4413 |  0.4481 |     0.0068 |
|   2021.0000 | 36362.0000 |             0.5894 |  0.6874 |  0.6895 |     0.0021 |
|   2022.0000 | 36493.0000 |             0.6401 |  0.6335 |  0.6274 |    -0.0061 |
|   2023.0000 | 35851.0000 |             0.6557 |  0.5564 |  0.5597 |     0.0033 |
|   2024.0000 | 35624.0000 |             0.6425 |  0.6017 |  0.5827 |    -0.0190 |
|   2025.0000 | 36290.0000 |             0.6114 |  0.6398 |  0.6216 |    -0.0182 |

### Backtest (top 10, 0.20% cost per side)

|                           |      H |      F |
|:--------------------------|-------:|-------:|
| total_return              | 7.1744 | 7.1744 |
| cagr                      | 0.3417 | 0.3417 |
| ann_volatility            | 0.3686 | 0.3686 |
| sharpe_rf0                | 0.9188 | 0.9188 |
| max_drawdown              | 0.0000 | 0.0000 |
| periods_beating_benchmark | 0.8750 | 0.8750 |
| avg_turnover              | 0.8375 | 0.8375 |
