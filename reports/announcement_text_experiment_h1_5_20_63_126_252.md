# Announcement_text experiment: Test A vs Test C2

Generated 2026-12-25 05:34. All numbers are out-of-sample walk-forward results on identical rows. Test A = 43 technical and market features. Test C2 = A + announcement text scores (text model trained on market-reaction labels) (ann_text_last_30, ann_text_mean_7, ann_text_mean_30, ann_text_mean_90, ann_text_min_30, has_ann_text_30).

Announcements of year Y are scored by a text model fitted only on announcements whose 5-session reaction window ended by the last session of year Y-1; a stock's features on date t use only announcements dated before t. Live models are not changed by this experiment.

## Tries against the gate so far

|   try | test   | features                                                                                             | result                                                                                                           |
|------:|:-------|:-----------------------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------------------------------|
|     1 | B      | 10 fundamental rank features from PSX company pages                                                  | not passed on all six horizons                                                                                   |
|     2 | C      | 11 announcement features from PSX announcement titles                                                | not passed on all six horizons (closest: h63, AUC +0.0018, 7 of 9 years)                                         |
|     3 | B2     | 12 SBP fundamental rank features (balance sheet, profit, cash flow)                                  | not passed on all six horizons (AUC lower on five; worst h126 -0.0376)                                           |
|     4 | D      | 21 international features (12 stock exposures to world prices, 9 world risk and news states)         | not passed on all six horizons (closest: h63, AUC +0.0025, 5 of 9 years)                                         |
|     5 | B3     | 23 features: Test B2's 12 SBP ranks with FY2024-25 added, 10 bank ranks, 1 earnings surprise rank    | not passed on all six horizons (h1 +0.0010 with 6 of 9 years but backtest worse; long horizons lower)            |
|     6 | E      | 10 economy features (policy rate and statement tone, T-bill yield, reserves, stock rate sensitivity) | not passed on all six horizons (AUC lower on all; h252 -0.0396)                                                  |
|     7 | M      | market timing: KSE-100 price features + world and economy state (phase6)                             | not passed on 5, 20, 63 (h63 AUC +0.063 but 4 of 9 years, lower CAGR)                                            |
|     8 | S      | sector rotation: sector price features + sector world/rate exposures and state (phase6)              | not passed on 20, 63 (B lower AUC on both)                                                                       |
|     9 | L      | LSTM (Colab) with Test B3's 23 fundamental ranks + 3 coverage flags (lstm_fundamental)               | not passed on 5, 20 (AUC -0.0051 / -0.0097, 3 of 9 years each; CAGR higher but drawdown 5.9 / 12.4 points worse) |
|    10 | C2     | 6 announcement text-score features, text model trained on market reaction labels (announcement_text) | not passed on all six horizons (AUC lower on all; h1 -0.0010, worst h252 -0.0121; words added nothing over event type)                                                                                                 |

## Horizon 1 sessions

**Gate: NOT PASSED** (AUC gain -0.0010; better in 1 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5727 |    0.1400 |           0.6117 |          0.0084 |
| C2     | 0.5717 |    0.1385 |           0.6105 |          0.0082 |

### Rows with announcement_text data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5733 |    0.1386 |           0.6109 |          0.0082 |
| C2     | 0.5723 |    0.1372 |           0.6099 |          0.0080 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36552.0000 |          0.7333 |  0.5613 |   0.5613 |     0.0000 |
|   2019.0000 | 36635.0000 |          0.9631 |  0.5615 |   0.5582 |    -0.0032 |
|   2020.0000 | 37527.0000 |          0.9731 |  0.5613 |   0.5591 |    -0.0022 |
|   2021.0000 | 36850.0000 |          0.9800 |  0.5793 |   0.5798 |     0.0005 |
|   2022.0000 | 37046.0000 |          0.9778 |  0.5803 |   0.5790 |    -0.0013 |
|   2023.0000 | 36481.0000 |          0.9853 |  0.5701 |   0.5697 |    -0.0004 |
|   2024.0000 | 36878.0000 |          0.9819 |  0.5790 |   0.5778 |    -0.0012 |
|   2025.0000 | 37492.0000 |          0.9824 |  0.5810 |   0.5804 |    -0.0006 |
|   2026.0000 | 36448.0000 |          0.9839 |  0.5827 |   0.5819 |    -0.0008 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      C2 |
|:--------------------------|--------:|--------:|
| total_return              | -0.9926 | -0.9944 |
| cagr                      | -0.4208 | -0.4386 |
| ann_volatility            |  0.1780 |  0.1783 |
| sharpe_rf0                | -3.0084 | -3.1798 |
| max_drawdown              | -0.9926 | -0.9944 |
| periods_beating_benchmark |  0.4788 |  0.4667 |
| avg_turnover              |  1.0000 |  1.0000 |

## Horizon 5 sessions

**Gate: NOT PASSED** (AUC gain -0.0019; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5567 |    0.1112 |           0.5835 |          0.0107 |
| C2     | 0.5548 |    0.1098 |           0.5865 |          0.0109 |

### Rows with announcement_text data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5578 |    0.1124 |           0.5821 |          0.0107 |
| C2     | 0.5558 |    0.1110 |           0.5854 |          0.0110 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36727.0000 |          0.7342 |  0.5497 |   0.5497 |     0.0000 |
|   2019.0000 | 37044.0000 |          0.9632 |  0.5515 |   0.5518 |     0.0003 |
|   2020.0000 | 37644.0000 |          0.9731 |  0.5369 |   0.5327 |    -0.0041 |
|   2021.0000 | 36882.0000 |          0.9800 |  0.5608 |   0.5584 |    -0.0024 |
|   2022.0000 | 37194.0000 |          0.9779 |  0.5695 |   0.5656 |    -0.0039 |
|   2023.0000 | 36581.0000 |          0.9853 |  0.5426 |   0.5385 |    -0.0041 |
|   2024.0000 | 36876.0000 |          0.9819 |  0.5638 |   0.5628 |    -0.0010 |
|   2025.0000 | 37476.0000 |          0.9824 |  0.5619 |   0.5648 |     0.0028 |
|   2026.0000 | 35688.0000 |          0.9846 |  0.5775 |   0.5787 |     0.0013 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      C2 |
|:--------------------------|--------:|--------:|
| total_return              |  8.7381 |  9.5675 |
| cagr                      |  0.2900 |  0.3018 |
| ann_volatility            |  0.2677 |  0.2717 |
| sharpe_rf0                |  1.0922 |  1.1128 |
| max_drawdown              | -0.4417 | -0.4070 |
| periods_beating_benchmark |  0.5350 |  0.5598 |
| avg_turnover              |  0.5808 |  0.5646 |

## Horizon 20 sessions

**Gate: NOT PASSED** (AUC gain -0.0068; better in 1 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5691 |    0.1329 |           0.6100 |          0.0239 |
| C2     | 0.5623 |    0.1211 |           0.5985 |          0.0197 |

### Rows with announcement_text data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5716 |    0.1368 |           0.6139 |          0.0255 |
| C2     | 0.5645 |    0.1248 |           0.6024 |          0.0207 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36667.0000 |          0.7354 |  0.5645 |   0.5645 |     0.0000 |
|   2019.0000 | 37029.0000 |          0.9632 |  0.5595 |   0.5447 |    -0.0148 |
|   2020.0000 | 37629.0000 |          0.9731 |  0.5363 |   0.5322 |    -0.0041 |
|   2021.0000 | 36837.0000 |          0.9800 |  0.5839 |   0.5742 |    -0.0096 |
|   2022.0000 | 37167.0000 |          0.9779 |  0.6142 |   0.6030 |    -0.0113 |
|   2023.0000 | 36545.0000 |          0.9853 |  0.5357 |   0.5314 |    -0.0043 |
|   2024.0000 | 36809.0000 |          0.9819 |  0.5751 |   0.5702 |    -0.0050 |
|   2025.0000 | 37438.0000 |          0.9824 |  0.5793 |   0.5772 |    -0.0021 |
|   2026.0000 | 33410.0000 |          0.9839 |  0.5900 |   0.5951 |     0.0051 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      C2 |
|:--------------------------|--------:|--------:|
| total_return              |  7.1435 |  4.7431 |
| cagr                      |  0.2684 |  0.2192 |
| ann_volatility            |  0.2692 |  0.2663 |
| sharpe_rf0                |  1.0278 |  0.8848 |
| max_drawdown              | -0.4015 | -0.4042 |
| periods_beating_benchmark |  0.6182 |  0.5909 |
| avg_turnover              |  0.7236 |  0.7245 |

## Horizon 63 sessions

**Gate: NOT PASSED** (AUC gain -0.0054; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5699 |    0.1281 |           0.6070 |          0.0347 |
| C2     | 0.5645 |    0.1213 |           0.6027 |          0.0247 |

### Rows with announcement_text data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5710 |    0.1336 |           0.6109 |          0.0374 |
| C2     | 0.5655 |    0.1265 |           0.6058 |          0.0270 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36539.0000 |          0.7380 |  0.5751 |   0.5751 |     0.0000 |
|   2019.0000 | 36986.0000 |          0.9631 |  0.5558 |   0.5529 |    -0.0029 |
|   2020.0000 | 37614.0000 |          0.9731 |  0.5031 |   0.5005 |    -0.0026 |
|   2021.0000 | 36677.0000 |          0.9808 |  0.5930 |   0.5701 |    -0.0229 |
|   2022.0000 | 37075.0000 |          0.9778 |  0.6242 |   0.6279 |     0.0037 |
|   2023.0000 | 36494.0000 |          0.9853 |  0.5452 |   0.5455 |     0.0002 |
|   2024.0000 | 36554.0000 |          0.9818 |  0.5784 |   0.5737 |    -0.0047 |
|   2025.0000 | 37394.0000 |          0.9824 |  0.5802 |   0.5841 |     0.0039 |
|   2026.0000 | 26916.0000 |          0.9806 |  0.5977 |   0.5961 |    -0.0016 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      C2 |
|:--------------------------|--------:|--------:|
| total_return              |  6.1640 |  5.3709 |
| cagr                      |  0.2549 |  0.2380 |
| ann_volatility            |  0.3073 |  0.2769 |
| sharpe_rf0                |  0.8879 |  0.9024 |
| max_drawdown              | -0.4143 | -0.3634 |
| periods_beating_benchmark |  0.6000 |  0.5714 |
| avg_turnover              |  0.7914 |  0.7543 |

## Horizon 126 sessions

**Gate: NOT PASSED** (AUC gain -0.0086; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5555 |    0.1128 |           0.5844 |          0.0255 |
| C2     | 0.5469 |    0.1026 |           0.5752 |          0.0369 |

### Rows with announcement_text data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5556 |    0.1148 |           0.5863 |          0.0247 |
| C2     | 0.5467 |    0.1047 |           0.5770 |          0.0384 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36464.0000 |          0.7395 |  0.5300 |   0.5300 |     0.0000 |
|   2019.0000 | 36923.0000 |          0.9631 |  0.4951 |   0.5008 |     0.0057 |
|   2020.0000 | 37519.0000 |          0.9730 |  0.4607 |   0.4619 |     0.0012 |
|   2021.0000 | 36522.0000 |          0.9808 |  0.6174 |   0.5694 |    -0.0480 |
|   2022.0000 | 36868.0000 |          0.9777 |  0.6410 |   0.6320 |    -0.0090 |
|   2023.0000 | 36334.0000 |          0.9852 |  0.5355 |   0.5347 |    -0.0008 |
|   2024.0000 | 36186.0000 |          0.9816 |  0.5747 |   0.5696 |    -0.0051 |
|   2025.0000 | 37290.0000 |          0.9829 |  0.6060 |   0.6185 |     0.0126 |
|   2026.0000 | 17466.0000 |          0.9825 |  0.5800 |   0.5728 |    -0.0072 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      C2 |
|:--------------------------|--------:|--------:|
| total_return              |  2.5465 |  1.6102 |
| cagr                      |  0.1680 |  0.1249 |
| ann_volatility            |  0.3212 |  0.2658 |
| sharpe_rf0                |  0.6089 |  0.5468 |
| max_drawdown              | -0.2848 | -0.3329 |
| periods_beating_benchmark |  0.6471 |  0.4118 |
| avg_turnover              |  0.8235 |  0.7647 |

## Horizon 252 sessions

**Gate: NOT PASSED** (AUC gain -0.0121; better in 3 of 8 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5325 |    0.0754 |           0.5473 |          0.0292 |
| C2     | 0.5204 |    0.0608 |           0.5333 |          0.0223 |

### Rows with announcement_text data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5321 |    0.0777 |           0.5455 |          0.0256 |
| C2     | 0.5194 |    0.0631 |           0.5316 |          0.0208 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_C2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36337.0000 |          0.7387 |  0.4909 |   0.4909 |     0.0000 |
|   2019.0000 | 36831.0000 |          0.9631 |  0.4231 |   0.4231 |     0.0000 |
|   2020.0000 | 37317.0000 |          0.9729 |  0.4300 |   0.4316 |     0.0017 |
|   2021.0000 | 36362.0000 |          0.9807 |  0.6254 |   0.5991 |    -0.0263 |
|   2022.0000 | 36493.0000 |          0.9775 |  0.6175 |   0.5820 |    -0.0356 |
|   2023.0000 | 35851.0000 |          0.9850 |  0.5441 |   0.5445 |     0.0004 |
|   2024.0000 | 35624.0000 |          0.9815 |  0.5795 |   0.5720 |    -0.0076 |
|   2025.0000 | 35705.0000 |          0.9829 |  0.5824 |   0.5852 |     0.0028 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      C2 |
|:--------------------------|--------:|--------:|
| total_return              |  5.0631 |  3.3955 |
| cagr                      |  0.2867 |  0.2301 |
| ann_volatility            |  0.4809 |  0.4041 |
| sharpe_rf0                |  0.6471 |  0.6116 |
| max_drawdown              | -0.0953 | -0.0962 |
| periods_beating_benchmark |  0.7500 |  0.7500 |
| avg_turnover              |  0.8625 |  0.8125 |
