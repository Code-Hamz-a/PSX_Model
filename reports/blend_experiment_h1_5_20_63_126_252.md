# Blend experiment: Test A vs Test AB3

Generated 2026-12-28 23:12. All numbers are out-of-sample walk-forward results on identical rows. Test A = 43 technical and market features. Test AB3 = 50% of the Test B3 model (SBP fundamentals incl. FY2024-25, bank fundamentals and the earnings surprise) blended with 50% of the Test A model, using try 5's saved out-of-sample predictions; no feature is added to a model and nothing is retrained (sbp_ey_rank, sbp_bm_rank, sbp_roe_rank, sbp_roa_rank, sbp_gross_margin_rank, sbp_cfo_assets_rank, sbp_liab_assets_rank, sbp_current_ratio_rank, sbp_interest_cover_rank, sbp_sales_growth_rank, sbp_profit_growth_rank, sbp_margin_change_rank, bank_roe_rank, bank_roa_rank, bank_npl_rank, bank_coverage_rank, bank_adr_rank, bank_capital_rank, bank_nim_rank, bank_profit_growth_rank, bank_ey_rank, bank_bm_rank, earn_surprise_rank).

SBP and bank years enter from the day after the annual result announcement (else year end + 150 days) and stop 550 days after the year end; the earnings surprise enters on the quarter's known_date and stops after 200 days or at the next quarter. Live models are not changed by this experiment.

## Tries against the gate so far

|   try | test   | features                                                                                             | result                                                                                                                 |
|------:|:-------|:-----------------------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------------------------------------|
|     1 | B      | 10 fundamental rank features from PSX company pages                                                  | not passed on all six horizons                                                                                         |
|     2 | C      | 11 announcement features from PSX announcement titles                                                | not passed on all six horizons (closest: h63, AUC +0.0018, 7 of 9 years)                                               |
|     3 | B2     | 12 SBP fundamental rank features (balance sheet, profit, cash flow)                                  | not passed on all six horizons (AUC lower on five; worst h126 -0.0376)                                                 |
|     4 | D      | 21 international features (12 stock exposures to world prices, 9 world risk and news states)         | not passed on all six horizons (closest: h63, AUC +0.0025, 5 of 9 years)                                               |
|     5 | B3     | 23 features: Test B2's 12 SBP ranks with FY2024-25 added, 10 bank ranks, 1 earnings surprise rank    | not passed on all six horizons (h1 +0.0010 with 6 of 9 years but backtest worse; long horizons lower)                  |
|     6 | E      | 10 economy features (policy rate and statement tone, T-bill yield, reserves, stock rate sensitivity) | not passed on all six horizons (AUC lower on all; h252 -0.0396)                                                        |
|     7 | M      | market timing: KSE-100 price features + world and economy state (phase6)                             | not passed on 5, 20, 63 (h63 AUC +0.063 but 4 of 9 years, lower CAGR)                                                  |
|     8 | S      | sector rotation: sector price features + sector world/rate exposures and state (phase6)              | not passed on 20, 63 (B lower AUC on both)                                                                             |
|     9 | L      | LSTM (Colab) with Test B3's 23 fundamental ranks + 3 coverage flags (lstm_fundamental)               | not passed on 5, 20 (AUC -0.0051 / -0.0097, 3 of 9 years each; CAGR higher but drawdown 5.9 / 12.4 points worse)       |
|    10 | C2     | 6 announcement text-score features, text model trained on market reaction labels (announcement_text) | not passed on all six horizons (AUC lower on all; h1 -0.0010, worst h252 -0.0121; words added nothing over event type) |
|    11 | AB3    | 50/50 blend of Test A and Test B3 out-of-sample predictions (blend; nothing retrained) | not passed on all six horizons (AUC gain below 0.005 on all; h1 +0.0017 in 9 of 9 years and h5 +0.0016 in 7 of 9 with better backtest, but both too small; h63/h126 lower) |

## Horizon 1 sessions

**Gate: NOT PASSED** (AUC gain +0.0017; better in 9 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5717 |    0.1384 |           0.6107 |          0.0084 |
| AB3    | 0.5734 |    0.1417 |           0.6109 |          0.0085 |

### Rows with blend data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5718 |    0.1373 |           0.6087 |          0.0082 |
| AB3    | 0.5737 |    0.1409 |           0.6097 |          0.0084 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_AB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36552.0000 |          0.7578 |  0.5612 |    0.5633 |     0.0022 |
|   2019.0000 | 36635.0000 |          0.7742 |  0.5610 |    0.5620 |     0.0010 |
|   2020.0000 | 37527.0000 |          0.8732 |  0.5617 |    0.5637 |     0.0020 |
|   2021.0000 | 36850.0000 |          0.9782 |  0.5787 |    0.5803 |     0.0016 |
|   2022.0000 | 37046.0000 |          0.9729 |  0.5811 |    0.5819 |     0.0008 |
|   2023.0000 | 36481.0000 |          0.9895 |  0.5697 |    0.5723 |     0.0026 |
|   2024.0000 | 36878.0000 |          0.9797 |  0.5788 |    0.5794 |     0.0006 |
|   2025.0000 | 37492.0000 |          0.9428 |  0.5806 |    0.5830 |     0.0024 |
|   2026.0000 | 31499.0000 |          0.9416 |  0.5750 |    0.5767 |     0.0017 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |     AB3 |
|:--------------------------|--------:|--------:|
| total_return              | -0.9909 | -0.9922 |
| cagr                      | -0.4121 | -0.4227 |
| ann_volatility            |  0.1800 |  0.1821 |
| sharpe_rf0                | -2.8894 | -2.9554 |
| max_drawdown              | -0.9910 | -0.9924 |
| periods_beating_benchmark |  0.4714 |  0.4728 |
| avg_turnover              |  1.0000 |  1.0000 |

## Horizon 5 sessions

**Gate: NOT PASSED** (AUC gain +0.0016; better in 7 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5563 |    0.1106 |           0.5837 |          0.0110 |
| AB3    | 0.5579 |    0.1134 |           0.5848 |          0.0111 |

### Rows with blend data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5552 |    0.1073 |           0.5808 |          0.0103 |
| AB3    | 0.5570 |    0.1102 |           0.5829 |          0.0104 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_AB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36727.0000 |          0.7581 |  0.5510 |    0.5504 |    -0.0006 |
|   2019.0000 | 37044.0000 |          0.7741 |  0.5510 |    0.5479 |    -0.0032 |
|   2020.0000 | 37644.0000 |          0.8730 |  0.5365 |    0.5395 |     0.0031 |
|   2021.0000 | 36882.0000 |          0.9782 |  0.5614 |    0.5635 |     0.0021 |
|   2022.0000 | 37194.0000 |          0.9730 |  0.5700 |    0.5710 |     0.0010 |
|   2023.0000 | 36581.0000 |          0.9897 |  0.5438 |    0.5461 |     0.0023 |
|   2024.0000 | 36876.0000 |          0.9797 |  0.5647 |    0.5680 |     0.0033 |
|   2025.0000 | 37476.0000 |          0.9428 |  0.5630 |    0.5695 |     0.0064 |
|   2026.0000 | 30744.0000 |          0.9425 |  0.5712 |    0.5719 |     0.0007 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |     AB3 |
|:--------------------------|--------:|--------:|
| total_return              |  8.1186 | 11.6496 |
| cagr                      |  0.2848 |  0.3333 |
| ann_volatility            |  0.2722 |  0.2833 |
| sharpe_rf0                |  1.0647 |  1.1647 |
| max_drawdown              | -0.4363 | -0.4161 |
| periods_beating_benchmark |  0.5286 |  0.5538 |
| avg_turnover              |  0.5812 |  0.5540 |

## Horizon 20 sessions

**Gate: NOT PASSED** (AUC gain +0.0010; better in 5 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5686 |    0.1320 |           0.6078 |          0.0244 |
| AB3    | 0.5696 |    0.1322 |           0.6067 |          0.0219 |

### Rows with blend data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5674 |    0.1272 |           0.6037 |          0.0227 |
| AB3    | 0.5682 |    0.1277 |           0.6034 |          0.0203 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_AB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36667.0000 |          0.7593 |  0.5661 |    0.5618 |    -0.0043 |
|   2019.0000 | 37029.0000 |          0.7744 |  0.5583 |    0.5521 |    -0.0063 |
|   2020.0000 | 37629.0000 |          0.8730 |  0.5356 |    0.5347 |    -0.0010 |
|   2021.0000 | 36837.0000 |          0.9782 |  0.5841 |    0.5637 |    -0.0204 |
|   2022.0000 | 37167.0000 |          0.9730 |  0.6128 |    0.6163 |     0.0035 |
|   2023.0000 | 36545.0000 |          0.9901 |  0.5363 |    0.5422 |     0.0059 |
|   2024.0000 | 36809.0000 |          0.9796 |  0.5764 |    0.5810 |     0.0046 |
|   2025.0000 | 37438.0000 |          0.9427 |  0.5794 |    0.5941 |     0.0147 |
|   2026.0000 | 28489.0000 |          0.9448 |  0.5865 |    0.5951 |     0.0086 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |     AB3 |
|:--------------------------|--------:|--------:|
| total_return              |  6.2347 |  6.5067 |
| cagr                      |  0.2539 |  0.2593 |
| ann_volatility            |  0.2728 |  0.2841 |
| sharpe_rf0                |  0.9758 |  0.9624 |
| max_drawdown              | -0.4185 | -0.5381 |
| periods_beating_benchmark |  0.5872 |  0.5963 |
| avg_turnover              |  0.7156 |  0.6908 |

## Horizon 63 sessions

**Gate: NOT PASSED** (AUC gain -0.0070; better in 2 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5692 |    0.1269 |           0.6033 |          0.0359 |
| AB3    | 0.5622 |    0.1099 |           0.6033 |          0.0238 |

### Rows with blend data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5685 |    0.1239 |           0.6018 |          0.0351 |
| AB3    | 0.5599 |    0.1055 |           0.6014 |          0.0203 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_AB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36539.0000 |          0.7620 |  0.5744 |    0.5591 |    -0.0152 |
|   2019.0000 | 36986.0000 |          0.7753 |  0.5563 |    0.5350 |    -0.0213 |
|   2020.0000 | 37614.0000 |          0.8729 |  0.5010 |    0.4961 |    -0.0049 |
|   2021.0000 | 36677.0000 |          0.9781 |  0.5953 |    0.5619 |    -0.0334 |
|   2022.0000 | 37075.0000 |          0.9729 |  0.6265 |    0.6155 |    -0.0110 |
|   2023.0000 | 36494.0000 |          0.9903 |  0.5447 |    0.5379 |    -0.0069 |
|   2024.0000 | 36554.0000 |          0.9795 |  0.5811 |    0.5656 |    -0.0155 |
|   2025.0000 | 37394.0000 |          0.9431 |  0.5793 |    0.6008 |     0.0215 |
|   2026.0000 | 22018.0000 |          0.9487 |  0.5886 |    0.6149 |     0.0263 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |     AB3 |
|:--------------------------|--------:|--------:|
| total_return              |  7.4888 |  3.1061 |
| cagr                      |  0.2892 |  0.1827 |
| ann_volatility            |  0.2911 |  0.3055 |
| sharpe_rf0                |  1.0207 |  0.6990 |
| max_drawdown              | -0.3840 | -0.5368 |
| periods_beating_benchmark |  0.5882 |  0.5000 |
| avg_turnover              |  0.7735 |  0.7441 |

## Horizon 126 sessions

**Gate: NOT PASSED** (AUC gain -0.0111; better in 2 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5545 |    0.1113 |           0.5840 |          0.0230 |
| AB3    | 0.5434 |    0.0865 |           0.5824 |          0.0263 |

### Rows with blend data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5602 |    0.1170 |           0.5929 |          0.0287 |
| AB3    | 0.5472 |    0.0919 |           0.5887 |          0.0300 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_AB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36464.0000 |          0.7635 |  0.5282 |    0.5044 |    -0.0238 |
|   2019.0000 | 36923.0000 |          0.7766 |  0.4971 |    0.4881 |    -0.0089 |
|   2020.0000 | 37519.0000 |          0.8727 |  0.4618 |    0.4453 |    -0.0165 |
|   2021.0000 | 36522.0000 |          0.9780 |  0.6176 |    0.5746 |    -0.0431 |
|   2022.0000 | 36868.0000 |          0.9727 |  0.6405 |    0.6217 |    -0.0188 |
|   2023.0000 | 36334.0000 |          0.9918 |  0.5362 |    0.5197 |    -0.0165 |
|   2024.0000 | 36186.0000 |          0.9793 |  0.5747 |    0.5426 |    -0.0321 |
|   2025.0000 | 37290.0000 |          0.9446 |  0.6067 |    0.6470 |     0.0403 |
|   2026.0000 | 12568.0000 |          0.9446 |  0.5563 |    0.5917 |     0.0354 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |     AB3 |
|:--------------------------|--------:|--------:|
| total_return              |  2.0817 |  2.7429 |
| cagr                      |  0.1480 |  0.1757 |
| ann_volatility            |  0.3268 |  0.3457 |
| sharpe_rf0                |  0.5492 |  0.6104 |
| max_drawdown              | -0.2975 | -0.3783 |
| periods_beating_benchmark |  0.5294 |  0.3529 |
| avg_turnover              |  0.8412 |  0.7294 |

## Horizon 252 sessions

**Gate: NOT PASSED** (AUC gain +0.0042; better in 4 of 8 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5314 |    0.0727 |           0.5457 |          0.0310 |
| AB3    | 0.5357 |    0.0673 |           0.5928 |          0.0308 |

### Rows with blend data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5418 |    0.0884 |           0.5621 |          0.0486 |
| AB3    | 0.5446 |    0.0804 |           0.6051 |          0.0416 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_AB3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|----------:|-----------:|
|   2018.0000 | 36337.0000 |          0.7662 |  0.4893 |    0.4490 |    -0.0404 |
|   2019.0000 | 36831.0000 |          0.7762 |  0.4217 |    0.4399 |     0.0182 |
|   2020.0000 | 37317.0000 |          0.8753 |  0.4336 |    0.4509 |     0.0173 |
|   2021.0000 | 36362.0000 |          0.9779 |  0.6278 |    0.6187 |    -0.0091 |
|   2022.0000 | 36493.0000 |          0.9726 |  0.6159 |    0.5760 |    -0.0399 |
|   2023.0000 | 35851.0000 |          0.9948 |  0.5435 |    0.5678 |     0.0243 |
|   2024.0000 | 35624.0000 |          0.9789 |  0.5816 |    0.5811 |    -0.0005 |
|   2025.0000 | 30850.0000 |          0.9441 |  0.5769 |    0.6355 |     0.0586 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |     AB3 |
|:--------------------------|--------:|--------:|
| total_return              |  3.8310 |  6.9964 |
| cagr                      |  0.2465 |  0.3375 |
| ann_volatility            |  0.4045 |  0.4372 |
| sharpe_rf0                |  0.6501 |  0.8002 |
| max_drawdown              | -0.0898 | -0.1096 |
| periods_beating_benchmark |  0.7500 |  0.7500 |
| avg_turnover              |  0.8625 |  0.7250 |
