# Economy experiment: Test A vs Test E

Generated 2026-11-08 22:59. All numbers are out-of-sample walk-forward results on identical rows. Test A = 43 technical and market features. Test E = A + economy features (SBP policy statements, T-bill yield, reserves, rate sensitivity) (econ_policy_rate, econ_rate_chg_180, econ_mps_tone, econ_mps_tone_chg, econ_days_since_mps, econ_tbill_6m, econ_tbill_minus_policy, econ_reserves_chg_13w, econ_rate_sens, econ_rate_impact).

Policy statements enter from the PSX session after their date, T-bill yields from the session after the auction, weekly reserves seven days after the week end. Live models are not changed by this experiment.

## Tries against the gate so far

|   try | test   | features                                                                                             | result                                                                                                |
|------:|:-------|:-----------------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------|
|     1 | B      | 10 fundamental rank features from PSX company pages                                                  | not passed on all six horizons                                                                        |
|     2 | C      | 11 announcement features from PSX announcement titles                                                | not passed on all six horizons (closest: h63, AUC +0.0018, 7 of 9 years)                              |
|     3 | B2     | 12 SBP fundamental rank features (balance sheet, profit, cash flow)                                  | not passed on all six horizons (AUC lower on five; worst h126 -0.0376)                                |
|     4 | D      | 21 international features (12 stock exposures to world prices, 9 world risk and news states)         | not passed on all six horizons (closest: h63, AUC +0.0025, 5 of 9 years)                              |
|     5 | B3     | 23 features: Test B2's 12 SBP ranks with FY2024-25 added, 10 bank ranks, 1 earnings surprise rank    | not passed on all six horizons (h1 +0.0010 with 6 of 9 years but backtest worse; long horizons lower) |
|     6 | E      | 10 economy features (policy rate and statement tone, T-bill yield, reserves, stock rate sensitivity) | this run                                                                                              |

## Horizon 5 sessions

**Gate: NOT PASSED** (AUC gain -0.0005; better in 6 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5563 |    0.1106 |           0.5837 |          0.0110 |
| E      | 0.5558 |    0.1107 |           0.5870 |          0.0105 |

### Rows with economy data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5563 |    0.1106 |           0.5837 |          0.0110 |
| E      | 0.5558 |    0.1107 |           0.5870 |          0.0105 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_E |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36727.0000 |          1.0000 |  0.5510 |  0.5428 |    -0.0082 |
|   2019.0000 | 37044.0000 |          1.0000 |  0.5510 |  0.5507 |    -0.0004 |
|   2020.0000 | 37644.0000 |          1.0000 |  0.5365 |  0.5413 |     0.0048 |
|   2021.0000 | 36882.0000 |          1.0000 |  0.5614 |  0.5616 |     0.0002 |
|   2022.0000 | 37194.0000 |          1.0000 |  0.5700 |  0.5708 |     0.0009 |
|   2023.0000 | 36581.0000 |          1.0000 |  0.5438 |  0.5477 |     0.0039 |
|   2024.0000 | 36876.0000 |          1.0000 |  0.5647 |  0.5627 |    -0.0021 |
|   2025.0000 | 37476.0000 |          1.0000 |  0.5630 |  0.5648 |     0.0017 |
|   2026.0000 | 30744.0000 |          1.0000 |  0.5712 |  0.5718 |     0.0006 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       E |
|:--------------------------|--------:|--------:|
| total_return              |  8.1186 | 10.1910 |
| cagr                      |  0.2848 |  0.3149 |
| ann_volatility            |  0.2722 |  0.2772 |
| sharpe_rf0                |  1.0647 |  1.1341 |
| max_drawdown              | -0.4363 | -0.4564 |
| periods_beating_benchmark |  0.5286 |  0.5149 |
| avg_turnover              |  0.5812 |  0.5725 |

## Horizon 20 sessions

**Gate: NOT PASSED** (AUC gain -0.0077; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5686 |    0.1320 |           0.6078 |          0.0244 |
| E      | 0.5609 |    0.1214 |           0.6015 |          0.0180 |

### Rows with economy data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5686 |    0.1320 |           0.6078 |          0.0244 |
| E      | 0.5609 |    0.1214 |           0.6015 |          0.0180 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_E |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36667.0000 |          1.0000 |  0.5661 |  0.5562 |    -0.0099 |
|   2019.0000 | 37029.0000 |          1.0000 |  0.5583 |  0.5412 |    -0.0171 |
|   2020.0000 | 37629.0000 |          1.0000 |  0.5356 |  0.5235 |    -0.0122 |
|   2021.0000 | 36837.0000 |          1.0000 |  0.5841 |  0.5769 |    -0.0071 |
|   2022.0000 | 37167.0000 |          1.0000 |  0.6128 |  0.6173 |     0.0045 |
|   2023.0000 | 36545.0000 |          1.0000 |  0.5363 |  0.5328 |    -0.0035 |
|   2024.0000 | 36809.0000 |          1.0000 |  0.5764 |  0.5544 |    -0.0219 |
|   2025.0000 | 37438.0000 |          1.0000 |  0.5794 |  0.5803 |     0.0008 |
|   2026.0000 | 28489.0000 |          1.0000 |  0.5865 |  0.5889 |     0.0024 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       E |
|:--------------------------|--------:|--------:|
| total_return              |  6.2347 |  5.6631 |
| cagr                      |  0.2539 |  0.2422 |
| ann_volatility            |  0.2728 |  0.2773 |
| sharpe_rf0                |  0.9758 |  0.9301 |
| max_drawdown              | -0.4185 | -0.4350 |
| periods_beating_benchmark |  0.5872 |  0.5229 |
| avg_turnover              |  0.7156 |  0.7138 |

## Horizon 63 sessions

**Gate: NOT PASSED** (AUC gain -0.0067; better in 6 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5692 |    0.1269 |           0.6033 |          0.0359 |
| E      | 0.5625 |    0.1231 |           0.6110 |          0.0240 |

### Rows with economy data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5692 |    0.1269 |           0.6033 |          0.0359 |
| E      | 0.5625 |    0.1231 |           0.6110 |          0.0240 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_E |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36539.0000 |          1.0000 |  0.5744 |  0.5836 |     0.0092 |
|   2019.0000 | 36986.0000 |          1.0000 |  0.5563 |  0.5489 |    -0.0074 |
|   2020.0000 | 37614.0000 |          1.0000 |  0.5010 |  0.5208 |     0.0199 |
|   2021.0000 | 36677.0000 |          1.0000 |  0.5953 |  0.6002 |     0.0049 |
|   2022.0000 | 37075.0000 |          1.0000 |  0.6265 |  0.5426 |    -0.0838 |
|   2023.0000 | 36494.0000 |          1.0000 |  0.5447 |  0.5453 |     0.0006 |
|   2024.0000 | 36554.0000 |          1.0000 |  0.5811 |  0.5664 |    -0.0147 |
|   2025.0000 | 37394.0000 |          1.0000 |  0.5793 |  0.6005 |     0.0212 |
|   2026.0000 | 22018.0000 |          1.0000 |  0.5886 |  0.6049 |     0.0163 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       E |
|:--------------------------|--------:|--------:|
| total_return              |  7.4888 |  5.5791 |
| cagr                      |  0.2892 |  0.2508 |
| ann_volatility            |  0.2911 |  0.2613 |
| sharpe_rf0                |  1.0207 |  0.9858 |
| max_drawdown              | -0.3840 | -0.2497 |
| periods_beating_benchmark |  0.5882 |  0.5882 |
| avg_turnover              |  0.7735 |  0.7853 |

## Horizon 1 sessions

**Gate: NOT PASSED** (AUC gain -0.0012; better in 2 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5717 |    0.1384 |           0.6107 |          0.0084 |
| E      | 0.5704 |    0.1374 |           0.6081 |          0.0081 |

### Rows with economy data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5717 |    0.1384 |           0.6107 |          0.0084 |
| E      | 0.5704 |    0.1374 |           0.6081 |          0.0081 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_E |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36552.0000 |          1.0000 |  0.5612 |  0.5581 |    -0.0031 |
|   2019.0000 | 36635.0000 |          1.0000 |  0.5610 |  0.5582 |    -0.0028 |
|   2020.0000 | 37527.0000 |          1.0000 |  0.5617 |  0.5583 |    -0.0034 |
|   2021.0000 | 36850.0000 |          1.0000 |  0.5787 |  0.5787 |    -0.0001 |
|   2022.0000 | 37046.0000 |          1.0000 |  0.5811 |  0.5806 |    -0.0005 |
|   2023.0000 | 36481.0000 |          1.0000 |  0.5697 |  0.5690 |    -0.0007 |
|   2024.0000 | 36878.0000 |          1.0000 |  0.5788 |  0.5787 |    -0.0001 |
|   2025.0000 | 37492.0000 |          1.0000 |  0.5806 |  0.5808 |     0.0002 |
|   2026.0000 | 31499.0000 |          1.0000 |  0.5750 |  0.5754 |     0.0004 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       E |
|:--------------------------|--------:|--------:|
| total_return              | -0.9909 | -0.9953 |
| cagr                      | -0.4121 | -0.4549 |
| ann_volatility            |  0.1800 |  0.1830 |
| sharpe_rf0                | -2.8894 | -3.2570 |
| max_drawdown              | -0.9910 | -0.9954 |
| periods_beating_benchmark |  0.4714 |  0.4568 |
| avg_turnover              |  1.0000 |  1.0000 |

## Horizon 126 sessions

**Gate: NOT PASSED** (AUC gain -0.0238; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5545 |    0.1113 |           0.5840 |          0.0230 |
| E      | 0.5307 |    0.0599 |           0.5644 |          0.0236 |

### Rows with economy data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5545 |    0.1113 |           0.5840 |          0.0230 |
| E      | 0.5307 |    0.0599 |           0.5644 |          0.0236 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_E |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36464.0000 |          1.0000 |  0.5282 |  0.5821 |     0.0539 |
|   2019.0000 | 36923.0000 |          1.0000 |  0.4971 |  0.4846 |    -0.0125 |
|   2020.0000 | 37519.0000 |          1.0000 |  0.4618 |  0.5002 |     0.0384 |
|   2021.0000 | 36522.0000 |          1.0000 |  0.6176 |  0.6441 |     0.0264 |
|   2022.0000 | 36868.0000 |          1.0000 |  0.6405 |  0.5136 |    -0.1269 |
|   2023.0000 | 36334.0000 |          1.0000 |  0.5362 |  0.4923 |    -0.0439 |
|   2024.0000 | 36186.0000 |          1.0000 |  0.5747 |  0.4889 |    -0.0859 |
|   2025.0000 | 37290.0000 |          1.0000 |  0.6067 |  0.5449 |    -0.0618 |
|   2026.0000 | 12568.0000 |          1.0000 |  0.5563 |  0.5438 |    -0.0125 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       E |
|:--------------------------|--------:|--------:|
| total_return              |  2.0817 |  3.6878 |
| cagr                      |  0.1480 |  0.2086 |
| ann_volatility            |  0.3268 |  0.2972 |
| sharpe_rf0                |  0.5492 |  0.7662 |
| max_drawdown              | -0.2975 | -0.2618 |
| periods_beating_benchmark |  0.5294 |  0.5882 |
| avg_turnover              |  0.8412 |  0.8471 |

## Horizon 252 sessions

**Gate: NOT PASSED** (AUC gain -0.0396; better in 4 of 8 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5314 |    0.0727 |           0.5457 |          0.0310 |
| E      | 0.4919 |   -0.0111 |           0.5017 |         -0.0270 |

### Rows with economy data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5314 |    0.0727 |           0.5457 |          0.0310 |
| E      | 0.4919 |   -0.0111 |           0.5017 |         -0.0270 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_E |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36337.0000 |          1.0000 |  0.4893 |  0.5293 |     0.0400 |
|   2019.0000 | 36831.0000 |          1.0000 |  0.4217 |  0.4631 |     0.0414 |
|   2020.0000 | 37317.0000 |          1.0000 |  0.4336 |  0.4750 |     0.0413 |
|   2021.0000 | 36362.0000 |          1.0000 |  0.6278 |  0.6565 |     0.0286 |
|   2022.0000 | 36493.0000 |          1.0000 |  0.6159 |  0.4168 |    -0.1992 |
|   2023.0000 | 35851.0000 |          1.0000 |  0.5435 |  0.3984 |    -0.1451 |
|   2024.0000 | 35624.0000 |          1.0000 |  0.5816 |  0.4574 |    -0.1241 |
|   2025.0000 | 30850.0000 |          1.0000 |  0.5769 |  0.5252 |    -0.0517 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       E |
|:--------------------------|--------:|--------:|
| total_return              |  3.8310 |  6.5738 |
| cagr                      |  0.2465 |  0.3274 |
| ann_volatility            |  0.4045 |  0.4768 |
| sharpe_rf0                |  0.6501 |  0.7370 |
| max_drawdown              | -0.0898 | -0.1796 |
| periods_beating_benchmark |  0.7500 |  0.8750 |
| avg_turnover              |  0.8625 |  0.9125 |
