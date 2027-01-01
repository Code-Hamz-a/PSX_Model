# History + fundamentals experiment (Try 13): Test H vs Test HB3

Generated 2027-01-02 02:25. Out-of-sample walk-forward results on identical rows (every test year from 2018, expanding window). Test H = the 43 live features trained on the history file (2003 onwards, try 12). Test HB3 = the same plus Test B3's 23 fundamental ranks (12 SBP, 10 bank, 1 earnings surprise). Both train on the history file up to the live train_end in every fold and score exactly the live file's test rows (the rows of try 12). Live models are not changed.

Fundamentals exist only from 2014-08 (SBP), 2020 (earnings surprise) and 2021 (banks); the feature files end 2026-11-06. Rows outside that have them missing. 'Covered' below = test rows with at least one fundamental value.

Gate per horizon (HB3 against H); on 1, 20, 63 also against Test A (the live model there, try 12's saved predictions). Rules: configs/fundamentals.yaml history_fundamental, declared before the run.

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
|    13 | HB3    | Test H (trained from 2003) + Test B3's 23 fundamental ranks; baseline H, and also A on 1, 20, 63 (history_fundamental) | not passed on all six horizons (this report)                                                                                                                                                                                                 |

## Horizon 1 sessions

**Gate: NOT PASSED**. Test rows with fundamentals: 89.6%.

### HB3 against H: not passed (AUC gain +0.0012; better in 6 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

All test rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5738 |    0.1414 |           0.6111 |          0.0086 |
| HB3    | 0.5750 |    0.1438 |           0.6143 |          0.0088 |

Covered rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5731 |    0.1391 |           0.6099 |          0.0086 |
| HB3    | 0.5744 |    0.1416 |           0.6119 |          0.0087 |

Per test year:

|   test_year |       rows |   share_covered |   auc_H |   auc_HB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36552.0000 |          0.7578 |  0.5685 |    0.5692 |     0.0007 |
|   2019.0000 | 36635.0000 |          0.7742 |  0.5669 |    0.5667 |    -0.0001 |
|   2020.0000 | 37527.0000 |          0.8732 |  0.5658 |    0.5668 |     0.0011 |
|   2021.0000 | 36850.0000 |          0.9782 |  0.5806 |    0.5826 |     0.0021 |
|   2022.0000 | 37046.0000 |          0.9729 |  0.5808 |    0.5796 |    -0.0011 |
|   2023.0000 | 36481.0000 |          0.9895 |  0.5727 |    0.5736 |     0.0009 |
|   2024.0000 | 36878.0000 |          0.9797 |  0.5777 |    0.5776 |    -0.0001 |
|   2025.0000 | 37492.0000 |          0.9428 |  0.5754 |    0.5791 |     0.0037 |
|   2026.0000 | 37198.0000 |          0.8010 |  0.5773 |    0.5803 |     0.0030 |

Backtest (top 10, 0.20% cost per side):

|                           |       H |     HB3 |
|:--------------------------|--------:|--------:|
| total_return              | -0.9936 | -0.9929 |
| cagr                      | -0.4298 | -0.4227 |
| ann_volatility            |  0.1760 |  0.1728 |
| sharpe_rf0                | -3.1344 | -3.1247 |
| max_drawdown              | -0.9937 | -0.9930 |
| periods_beating_benchmark |  0.4643 |  0.4656 |
| avg_turnover              |  1.0000 |  1.0000 |

### HB3 against A: not passed (AUC gain +0.0023; better in 5 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

All test rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5727 |    0.1407 |           0.6124 |          0.0085 |
| HB3    | 0.5750 |    0.1438 |           0.6143 |          0.0088 |

Covered rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5721 |    0.1383 |           0.6088 |          0.0083 |
| HB3    | 0.5744 |    0.1416 |           0.6119 |          0.0087 |

Per test year:

|   test_year |       rows |   share_covered |   auc_A |   auc_HB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36552.0000 |          0.7578 |  0.5612 |    0.5692 |     0.0080 |
|   2019.0000 | 36635.0000 |          0.7742 |  0.5602 |    0.5667 |     0.0066 |
|   2020.0000 | 37527.0000 |          0.8732 |  0.5614 |    0.5668 |     0.0055 |
|   2021.0000 | 36850.0000 |          0.9782 |  0.5788 |    0.5826 |     0.0039 |
|   2022.0000 | 37046.0000 |          0.9729 |  0.5818 |    0.5796 |    -0.0021 |
|   2023.0000 | 36481.0000 |          0.9895 |  0.5709 |    0.5736 |     0.0027 |
|   2024.0000 | 36878.0000 |          0.9797 |  0.5790 |    0.5776 |    -0.0014 |
|   2025.0000 | 37492.0000 |          0.9428 |  0.5808 |    0.5791 |    -0.0017 |
|   2026.0000 | 37198.0000 |          0.8010 |  0.5823 |    0.5803 |    -0.0020 |

Backtest (top 10, 0.20% cost per side):

|                           |       A |     HB3 |
|:--------------------------|--------:|--------:|
| total_return              | -0.9931 | -0.9929 |
| cagr                      | -0.4253 | -0.4227 |
| ann_volatility            |  0.1814 |  0.1728 |
| sharpe_rf0                | -2.9922 | -3.1247 |
| max_drawdown              | -0.9932 | -0.9930 |
| periods_beating_benchmark |  0.4692 |  0.4656 |
| avg_turnover              |  1.0000 |  1.0000 |

## Horizon 5 sessions

**Gate: NOT PASSED**. Test rows with fundamentals: 89.6%.

### HB3 against H: not passed (AUC gain -0.0009; better in 5 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

All test rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5624 |    0.1203 |           0.5938 |          0.0119 |
| HB3    | 0.5615 |    0.1175 |           0.5944 |          0.0115 |

Covered rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5598 |    0.1153 |           0.5870 |          0.0109 |
| HB3    | 0.5589 |    0.1121 |           0.5879 |          0.0104 |

Per test year:

|   test_year |       rows |   share_covered |   auc_H |   auc_HB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36727.0000 |          0.7581 |  0.5705 |    0.5650 |    -0.0055 |
|   2019.0000 | 37044.0000 |          0.7741 |  0.5597 |    0.5524 |    -0.0074 |
|   2020.0000 | 37644.0000 |          0.8730 |  0.5429 |    0.5452 |     0.0022 |
|   2021.0000 | 36882.0000 |          0.9782 |  0.5629 |    0.5586 |    -0.0043 |
|   2022.0000 | 37194.0000 |          0.9730 |  0.5741 |    0.5683 |    -0.0059 |
|   2023.0000 | 36581.0000 |          0.9897 |  0.5441 |    0.5461 |     0.0020 |
|   2024.0000 | 36876.0000 |          0.9797 |  0.5651 |    0.5673 |     0.0022 |
|   2025.0000 | 37476.0000 |          0.9428 |  0.5665 |    0.5729 |     0.0064 |
|   2026.0000 | 36438.0000 |          0.8176 |  0.5755 |    0.5774 |     0.0019 |

Backtest (top 10, 0.20% cost per side):

|                           |       H |     HB3 |
|:--------------------------|--------:|--------:|
| total_return              | 13.9403 | 15.6478 |
| cagr                      |  0.3524 |  0.3688 |
| ann_volatility            |  0.2568 |  0.2829 |
| sharpe_rf0                |  1.3131 |  1.2594 |
| max_drawdown              | -0.2917 | -0.3293 |
| periods_beating_benchmark |  0.5698 |  0.5698 |
| avg_turnover              |  0.5586 |  0.5297 |

## Horizon 20 sessions

**Gate: NOT PASSED**. Test rows with fundamentals: 89.6%.

### HB3 against H: not passed (AUC gain -0.0098; better in 4 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

All test rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5759 |    0.1424 |           0.6164 |          0.0239 |
| HB3    | 0.5661 |    0.1218 |           0.5953 |          0.0174 |

Covered rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5726 |    0.1343 |           0.6042 |          0.0214 |
| HB3    | 0.5621 |    0.1135 |           0.5893 |          0.0154 |

Per test year:

|   test_year |       rows |   share_covered |   auc_H |   auc_HB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36667.0000 |          0.7593 |  0.5881 |    0.5686 |    -0.0196 |
|   2019.0000 | 37029.0000 |          0.7744 |  0.5566 |    0.5334 |    -0.0232 |
|   2020.0000 | 37629.0000 |          0.8730 |  0.5263 |    0.5279 |     0.0016 |
|   2021.0000 | 36837.0000 |          0.9782 |  0.5758 |    0.5406 |    -0.0352 |
|   2022.0000 | 37167.0000 |          0.9730 |  0.6324 |    0.6126 |    -0.0198 |
|   2023.0000 | 36545.0000 |          0.9901 |  0.5346 |    0.5390 |     0.0044 |
|   2024.0000 | 36809.0000 |          0.9796 |  0.5885 |    0.5768 |    -0.0117 |
|   2025.0000 | 37438.0000 |          0.9427 |  0.5872 |    0.5965 |     0.0094 |
|   2026.0000 | 34158.0000 |          0.8715 |  0.5968 |    0.5995 |     0.0028 |

Backtest (top 10, 0.20% cost per side):

|                           |       H |     HB3 |
|:--------------------------|--------:|--------:|
| total_return              |  9.2048 |  5.6365 |
| cagr                      |  0.2982 |  0.2369 |
| ann_volatility            |  0.2523 |  0.2892 |
| sharpe_rf0                |  1.1733 |  0.8876 |
| max_drawdown              | -0.3994 | -0.4649 |
| periods_beating_benchmark |  0.6577 |  0.5766 |
| avg_turnover              |  0.6523 |  0.6468 |

### HB3 against A: not passed (AUC gain -0.0034; better in 6 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: no

All test rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5695 |    0.1335 |           0.6083 |          0.0247 |
| HB3    | 0.5661 |    0.1218 |           0.5953 |          0.0174 |

Covered rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5674 |    0.1269 |           0.6012 |          0.0226 |
| HB3    | 0.5621 |    0.1135 |           0.5893 |          0.0154 |

Per test year:

|   test_year |       rows |   share_covered |   auc_A |   auc_HB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36667.0000 |          0.7593 |  0.5642 |    0.5686 |     0.0044 |
|   2019.0000 | 37029.0000 |          0.7744 |  0.5594 |    0.5334 |    -0.0260 |
|   2020.0000 | 37629.0000 |          0.8730 |  0.5389 |    0.5279 |    -0.0110 |
|   2021.0000 | 36837.0000 |          0.9782 |  0.5819 |    0.5406 |    -0.0413 |
|   2022.0000 | 37167.0000 |          0.9730 |  0.6118 |    0.6126 |     0.0008 |
|   2023.0000 | 36545.0000 |          0.9901 |  0.5386 |    0.5390 |     0.0004 |
|   2024.0000 | 36809.0000 |          0.9796 |  0.5746 |    0.5768 |     0.0023 |
|   2025.0000 | 37438.0000 |          0.9427 |  0.5776 |    0.5965 |     0.0189 |
|   2026.0000 | 34158.0000 |          0.8715 |  0.5945 |    0.5995 |     0.0050 |

Backtest (top 10, 0.20% cost per side):

|                           |       A |     HB3 |
|:--------------------------|--------:|--------:|
| total_return              |  5.7409 |  5.6365 |
| cagr                      |  0.2391 |  0.2369 |
| ann_volatility            |  0.2725 |  0.2892 |
| sharpe_rf0                |  0.9303 |  0.8876 |
| max_drawdown              | -0.4224 | -0.4649 |
| periods_beating_benchmark |  0.6036 |  0.5766 |
| avg_turnover              |  0.7297 |  0.6468 |

## Horizon 63 sessions

**Gate: NOT PASSED**. Test rows with fundamentals: 89.6%.

### HB3 against H: not passed (AUC gain -0.0288; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

All test rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5868 |    0.1587 |           0.6360 |          0.0407 |
| HB3    | 0.5580 |    0.1045 |           0.5858 |          0.0159 |

Covered rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5863 |    0.1552 |           0.6334 |          0.0376 |
| HB3    | 0.5547 |    0.0977 |           0.5873 |          0.0158 |

Per test year:

|   test_year |       rows |   share_covered |   auc_H |   auc_HB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36539.0000 |          0.7620 |  0.6179 |    0.5556 |    -0.0623 |
|   2019.0000 | 36986.0000 |          0.7753 |  0.5679 |    0.5181 |    -0.0498 |
|   2020.0000 | 37614.0000 |          0.8729 |  0.4928 |    0.5029 |     0.0101 |
|   2021.0000 | 36677.0000 |          0.9781 |  0.6080 |    0.5347 |    -0.0733 |
|   2022.0000 | 37075.0000 |          0.9729 |  0.6397 |    0.5942 |    -0.0455 |
|   2023.0000 | 36494.0000 |          0.9903 |  0.5537 |    0.5301 |    -0.0236 |
|   2024.0000 | 36554.0000 |          0.9795 |  0.5943 |    0.5546 |    -0.0397 |
|   2025.0000 | 37394.0000 |          0.9431 |  0.6076 |    0.6167 |     0.0091 |
|   2026.0000 | 27652.0000 |          0.9462 |  0.6098 |    0.6270 |     0.0172 |

Backtest (top 10, 0.20% cost per side):

|                           |       H |     HB3 |
|:--------------------------|--------:|--------:|
| total_return              |  4.3202 |  3.7342 |
| cagr                      |  0.2125 |  0.1963 |
| ann_volatility            |  0.2393 |  0.2852 |
| sharpe_rf0                |  0.9241 |  0.7652 |
| max_drawdown              | -0.3890 | -0.5406 |
| periods_beating_benchmark |  0.4000 |  0.4571 |
| avg_turnover              |  0.7200 |  0.6486 |

### HB3 against A: not passed (AUC gain -0.0113; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

All test rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5694 |    0.1266 |           0.6103 |          0.0345 |
| HB3    | 0.5580 |    0.1045 |           0.5858 |          0.0159 |

Covered rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5687 |    0.1236 |           0.6088 |          0.0325 |
| HB3    | 0.5547 |    0.0977 |           0.5873 |          0.0158 |

Per test year:

|   test_year |       rows |   share_covered |   auc_A |   auc_HB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36539.0000 |          0.7620 |  0.5769 |    0.5556 |    -0.0213 |
|   2019.0000 | 36986.0000 |          0.7753 |  0.5500 |    0.5181 |    -0.0319 |
|   2020.0000 | 37614.0000 |          0.8729 |  0.5001 |    0.5029 |     0.0027 |
|   2021.0000 | 36677.0000 |          0.9781 |  0.5954 |    0.5347 |    -0.0607 |
|   2022.0000 | 37075.0000 |          0.9729 |  0.6247 |    0.5942 |    -0.0305 |
|   2023.0000 | 36494.0000 |          0.9903 |  0.5463 |    0.5301 |    -0.0162 |
|   2024.0000 | 36554.0000 |          0.9795 |  0.5774 |    0.5546 |    -0.0228 |
|   2025.0000 | 37394.0000 |          0.9431 |  0.5769 |    0.6167 |     0.0398 |
|   2026.0000 | 27652.0000 |          0.9462 |  0.6020 |    0.6270 |     0.0250 |

Backtest (top 10, 0.20% cost per side):

|                           |       A |     HB3 |
|:--------------------------|--------:|--------:|
| total_return              |  6.6228 |  3.7342 |
| cagr                      |  0.2639 |  0.1963 |
| ann_volatility            |  0.2857 |  0.2852 |
| sharpe_rf0                |  0.9584 |  0.7652 |
| max_drawdown              | -0.3800 | -0.5406 |
| periods_beating_benchmark |  0.6286 |  0.4571 |
| avg_turnover              |  0.7971 |  0.6486 |

## Horizon 126 sessions

**Gate: NOT PASSED**. Test rows with fundamentals: 89.6%.

### HB3 against H: not passed (AUC gain -0.0487; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

All test rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5929 |    0.1814 |           0.6316 |          0.0770 |
| HB3    | 0.5442 |    0.0827 |           0.5647 |          0.0389 |

Covered rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5937 |    0.1768 |           0.6320 |          0.0744 |
| HB3    | 0.5395 |    0.0743 |           0.5683 |          0.0367 |

Per test year:

|   test_year |       rows |   share_covered |   auc_H |   auc_HB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36464.0000 |          0.7635 |  0.6331 |    0.5322 |    -0.1009 |
|   2019.0000 | 36923.0000 |          0.7766 |  0.5635 |    0.5004 |    -0.0631 |
|   2020.0000 | 37519.0000 |          0.8727 |  0.4475 |    0.4539 |     0.0064 |
|   2021.0000 | 36522.0000 |          0.9780 |  0.6648 |    0.5406 |    -0.1242 |
|   2022.0000 | 36868.0000 |          0.9727 |  0.6566 |    0.5713 |    -0.0853 |
|   2023.0000 | 36334.0000 |          0.9918 |  0.5599 |    0.5219 |    -0.0380 |
|   2024.0000 | 36186.0000 |          0.9793 |  0.5895 |    0.5299 |    -0.0595 |
|   2025.0000 | 37290.0000 |          0.9446 |  0.6398 |    0.6592 |     0.0194 |
|   2026.0000 | 18202.0000 |          0.9493 |  0.6047 |    0.6170 |     0.0123 |

Backtest (top 10, 0.20% cost per side):

|                           |       H |     HB3 |
|:--------------------------|--------:|--------:|
| total_return              |  3.7151 |  3.0775 |
| cagr                      |  0.2095 |  0.1881 |
| ann_volatility            |  0.2652 |  0.3377 |
| sharpe_rf0                |  0.8267 |  0.6569 |
| max_drawdown              | -0.2583 | -0.3903 |
| periods_beating_benchmark |  0.5294 |  0.4118 |
| avg_turnover              |  0.8294 |  0.7588 |

## Horizon 252 sessions

**Gate: NOT PASSED**. Test rows with fundamentals: 89.6%.

### HB3 against H: not passed (AUC gain -0.0279; better in 4 of 8 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

All test rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5765 |    0.1537 |           0.6103 |          0.1113 |
| HB3    | 0.5486 |    0.0819 |           0.6013 |          0.0562 |

Covered rows:

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| H      | 0.5827 |    0.1575 |           0.6194 |          0.1130 |
| HB3    | 0.5487 |    0.0791 |           0.6028 |          0.0521 |

Per test year:

|   test_year |       rows |   share_covered |   auc_H |   auc_HB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36337.0000 |          0.7662 |  0.6348 |    0.4873 |    -0.1476 |
|   2019.0000 | 36831.0000 |          0.7762 |  0.4352 |    0.4782 |     0.0431 |
|   2020.0000 | 37317.0000 |          0.8753 |  0.4413 |    0.4582 |     0.0169 |
|   2021.0000 | 36362.0000 |          0.9779 |  0.6874 |    0.6065 |    -0.0808 |
|   2022.0000 | 36493.0000 |          0.9726 |  0.6335 |    0.5263 |    -0.1072 |
|   2023.0000 | 35851.0000 |          0.9948 |  0.5564 |    0.5691 |     0.0127 |
|   2024.0000 | 35624.0000 |          0.9789 |  0.6017 |    0.5861 |    -0.0156 |
|   2025.0000 | 36436.0000 |          0.9444 |  0.6397 |    0.6608 |     0.0212 |

Backtest (top 10, 0.20% cost per side):

|                           |      H |     HB3 |
|:--------------------------|-------:|--------:|
| total_return              | 7.1744 |  2.3423 |
| cagr                      | 0.3417 |  0.1839 |
| ann_volatility            | 0.3686 |  0.4339 |
| sharpe_rf0                | 0.9188 |  0.5133 |
| max_drawdown              | 0.0000 | -0.2733 |
| periods_beating_benchmark | 0.8750 |  0.3750 |
| avg_turnover              | 0.8375 |  0.7625 |
