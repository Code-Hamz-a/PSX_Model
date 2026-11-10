# Phase3 experiment: Test A vs Test B3

Generated 2026-11-08 21:40. All numbers are out-of-sample walk-forward results on identical rows. Test A = 43 technical and market features. Test B3 = A + SBP fundamentals incl. FY2024-25, bank fundamentals and the earnings surprise (sbp_ey_rank, sbp_bm_rank, sbp_roe_rank, sbp_roa_rank, sbp_gross_margin_rank, sbp_cfo_assets_rank, sbp_liab_assets_rank, sbp_current_ratio_rank, sbp_interest_cover_rank, sbp_sales_growth_rank, sbp_profit_growth_rank, sbp_margin_change_rank, bank_roe_rank, bank_roa_rank, bank_npl_rank, bank_coverage_rank, bank_adr_rank, bank_capital_rank, bank_nim_rank, bank_profit_growth_rank, bank_ey_rank, bank_bm_rank, earn_surprise_rank).

SBP and bank years enter from the day after the annual result announcement (else year end + 150 days) and stop 550 days after the year end; the earnings surprise enters on the quarter's known_date and stops after 200 days or at the next quarter. Live models are not changed by this experiment.

## Tries against the gate so far

|   try | test   | features                                                                                          | result                                                                   |
|------:|:-------|:--------------------------------------------------------------------------------------------------|:-------------------------------------------------------------------------|
|     1 | B      | 10 fundamental rank features from PSX company pages                                               | not passed on all six horizons                                           |
|     2 | C      | 11 announcement features from PSX announcement titles                                             | not passed on all six horizons (closest: h63, AUC +0.0018, 7 of 9 years) |
|     3 | B2     | 12 SBP fundamental rank features (balance sheet, profit, cash flow)                               | not passed on all six horizons (AUC lower on five; worst h126 -0.0376)   |
|     4 | D      | 21 international features (12 stock exposures to world prices, 9 world risk and news states)      | not passed on all six horizons (closest: h63, AUC +0.0025, 5 of 9 years) |
|     5 | B3     | 23 features: Test B2's 12 SBP ranks with FY2024-25 added, 10 bank ranks, 1 earnings surprise rank | this run                                                                 |

## Horizon 5 sessions

**Gate: NOT PASSED** (AUC gain -0.0008; better in 4 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5563 |    0.1106 |           0.5837 |          0.0110 |
| B3     | 0.5555 |    0.1076 |           0.5807 |          0.0101 |

### Rows with phase3 data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5552 |    0.1073 |           0.5808 |          0.0103 |
| B3     | 0.5545 |    0.1043 |           0.5794 |          0.0097 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36727.0000 |          0.7581 |  0.5510 |   0.5452 |    -0.0058 |
|   2019.0000 | 37044.0000 |          0.7741 |  0.5510 |   0.5414 |    -0.0097 |
|   2020.0000 | 37644.0000 |          0.8730 |  0.5365 |   0.5411 |     0.0047 |
|   2021.0000 | 36882.0000 |          0.9782 |  0.5614 |   0.5597 |    -0.0017 |
|   2022.0000 | 37194.0000 |          0.9730 |  0.5700 |   0.5685 |    -0.0015 |
|   2023.0000 | 36581.0000 |          0.9897 |  0.5438 |   0.5453 |     0.0014 |
|   2024.0000 | 36876.0000 |          0.9797 |  0.5647 |   0.5648 |     0.0001 |
|   2025.0000 | 37476.0000 |          0.9428 |  0.5630 |   0.5702 |     0.0071 |
|   2026.0000 | 30744.0000 |          0.9425 |  0.5712 |   0.5684 |    -0.0028 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B3 |
|:--------------------------|--------:|--------:|
| total_return              |  8.1186 | 11.5233 |
| cagr                      |  0.2848 |  0.3318 |
| ann_volatility            |  0.2722 |  0.2925 |
| sharpe_rf0                |  1.0647 |  1.1340 |
| max_drawdown              | -0.4363 | -0.4666 |
| periods_beating_benchmark |  0.5286 |  0.5515 |
| avg_turnover              |  0.5812 |  0.5531 |

## Horizon 20 sessions

**Gate: NOT PASSED** (AUC gain -0.0091; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5686 |    0.1320 |           0.6078 |          0.0244 |
| B3     | 0.5594 |    0.1109 |           0.5934 |          0.0183 |

### Rows with phase3 data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5674 |    0.1272 |           0.6037 |          0.0227 |
| B3     | 0.5574 |    0.1067 |           0.5912 |          0.0173 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36667.0000 |          0.7593 |  0.5661 |   0.5469 |    -0.0192 |
|   2019.0000 | 37029.0000 |          0.7744 |  0.5583 |   0.5407 |    -0.0176 |
|   2020.0000 | 37629.0000 |          0.8730 |  0.5356 |   0.5310 |    -0.0047 |
|   2021.0000 | 36837.0000 |          0.9782 |  0.5841 |   0.5249 |    -0.0592 |
|   2022.0000 | 37167.0000 |          0.9730 |  0.6128 |   0.6055 |    -0.0073 |
|   2023.0000 | 36545.0000 |          0.9901 |  0.5363 |   0.5418 |     0.0055 |
|   2024.0000 | 36809.0000 |          0.9796 |  0.5764 |   0.5711 |    -0.0053 |
|   2025.0000 | 37438.0000 |          0.9427 |  0.5794 |   0.5926 |     0.0132 |
|   2026.0000 | 28489.0000 |          0.9448 |  0.5865 |   0.5918 |     0.0053 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B3 |
|:--------------------------|--------:|--------:|
| total_return              |  6.2347 |  7.6570 |
| cagr                      |  0.2539 |  0.2799 |
| ann_volatility            |  0.2728 |  0.2900 |
| sharpe_rf0                |  0.9758 |  1.0105 |
| max_drawdown              | -0.4185 | -0.5115 |
| periods_beating_benchmark |  0.5872 |  0.6055 |
| avg_turnover              |  0.7156 |  0.6624 |

## Horizon 63 sessions

**Gate: NOT PASSED** (AUC gain -0.0247; better in 2 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5692 |    0.1269 |           0.6033 |          0.0359 |
| B3     | 0.5445 |    0.0779 |           0.5805 |          0.0120 |

### Rows with phase3 data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5685 |    0.1239 |           0.6018 |          0.0351 |
| B3     | 0.5412 |    0.0725 |           0.5785 |          0.0117 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36539.0000 |          0.7620 |  0.5744 |   0.5365 |    -0.0378 |
|   2019.0000 | 36986.0000 |          0.7753 |  0.5563 |   0.5115 |    -0.0448 |
|   2020.0000 | 37614.0000 |          0.8729 |  0.5010 |   0.4954 |    -0.0056 |
|   2021.0000 | 36677.0000 |          0.9781 |  0.5953 |   0.5236 |    -0.0717 |
|   2022.0000 | 37075.0000 |          0.9729 |  0.6265 |   0.5875 |    -0.0390 |
|   2023.0000 | 36494.0000 |          0.9903 |  0.5447 |   0.5244 |    -0.0204 |
|   2024.0000 | 36554.0000 |          0.9795 |  0.5811 |   0.5417 |    -0.0393 |
|   2025.0000 | 37394.0000 |          0.9431 |  0.5793 |   0.5960 |     0.0167 |
|   2026.0000 | 22018.0000 |          0.9487 |  0.5886 |   0.6164 |     0.0278 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B3 |
|:--------------------------|--------:|--------:|
| total_return              |  7.4888 |  3.8390 |
| cagr                      |  0.2892 |  0.2060 |
| ann_volatility            |  0.2911 |  0.3242 |
| sharpe_rf0                |  1.0207 |  0.7327 |
| max_drawdown              | -0.3840 | -0.5359 |
| periods_beating_benchmark |  0.5882 |  0.5000 |
| avg_turnover              |  0.7735 |  0.6882 |

## Horizon 1 sessions

**Gate: NOT PASSED** (AUC gain +0.0010; better in 6 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5717 |    0.1384 |           0.6107 |          0.0084 |
| B3     | 0.5726 |    0.1400 |           0.6096 |          0.0083 |

### Rows with phase3 data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5718 |    0.1373 |           0.6087 |          0.0082 |
| B3     | 0.5730 |    0.1392 |           0.6087 |          0.0083 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36552.0000 |          0.7578 |  0.5612 |   0.5631 |     0.0020 |
|   2019.0000 | 36635.0000 |          0.7742 |  0.5610 |   0.5602 |    -0.0008 |
|   2020.0000 | 37527.0000 |          0.8732 |  0.5617 |   0.5633 |     0.0017 |
|   2021.0000 | 36850.0000 |          0.9782 |  0.5787 |   0.5793 |     0.0006 |
|   2022.0000 | 37046.0000 |          0.9729 |  0.5811 |   0.5807 |    -0.0004 |
|   2023.0000 | 36481.0000 |          0.9895 |  0.5697 |   0.5724 |     0.0027 |
|   2024.0000 | 36878.0000 |          0.9797 |  0.5788 |   0.5776 |    -0.0012 |
|   2025.0000 | 37492.0000 |          0.9428 |  0.5806 |   0.5823 |     0.0017 |
|   2026.0000 | 31499.0000 |          0.9416 |  0.5750 |   0.5764 |     0.0014 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B3 |
|:--------------------------|--------:|--------:|
| total_return              | -0.9909 | -0.9940 |
| cagr                      | -0.4121 | -0.4392 |
| ann_volatility            |  0.1800 |  0.1818 |
| sharpe_rf0                | -2.8894 | -3.1210 |
| max_drawdown              | -0.9910 | -0.9942 |
| periods_beating_benchmark |  0.4714 |  0.4641 |
| avg_turnover              |  1.0000 |  1.0000 |

## Horizon 126 sessions

**Gate: NOT PASSED** (AUC gain -0.0299; better in 2 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5545 |    0.1113 |           0.5840 |          0.0230 |
| B3     | 0.5246 |    0.0496 |           0.5537 |          0.0143 |

### Rows with phase3 data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5602 |    0.1170 |           0.5929 |          0.0287 |
| B3     | 0.5260 |    0.0539 |           0.5549 |          0.0144 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36464.0000 |          0.7635 |  0.5282 |   0.4927 |    -0.0355 |
|   2019.0000 | 36923.0000 |          0.7766 |  0.4971 |   0.4879 |    -0.0092 |
|   2020.0000 | 37519.0000 |          0.8727 |  0.4618 |   0.4445 |    -0.0173 |
|   2021.0000 | 36522.0000 |          0.9780 |  0.6176 |   0.5275 |    -0.0901 |
|   2022.0000 | 36868.0000 |          0.9727 |  0.6405 |   0.5753 |    -0.0652 |
|   2023.0000 | 36334.0000 |          0.9918 |  0.5362 |   0.4998 |    -0.0364 |
|   2024.0000 | 36186.0000 |          0.9793 |  0.5747 |   0.5149 |    -0.0598 |
|   2025.0000 | 37290.0000 |          0.9446 |  0.6067 |   0.6420 |     0.0352 |
|   2026.0000 | 12568.0000 |          0.9446 |  0.5563 |   0.5897 |     0.0334 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B3 |
|:--------------------------|--------:|--------:|
| total_return              |  2.0817 |  2.1775 |
| cagr                      |  0.1480 |  0.1523 |
| ann_volatility            |  0.3268 |  0.3705 |
| sharpe_rf0                |  0.5492 |  0.5400 |
| max_drawdown              | -0.2975 | -0.4280 |
| periods_beating_benchmark |  0.5294 |  0.3529 |
| avg_turnover              |  0.8412 |  0.6765 |

## Horizon 252 sessions

**Gate: NOT PASSED** (AUC gain -0.0030; better in 4 of 8 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5314 |    0.0727 |           0.5457 |          0.0310 |
| B3     | 0.5284 |    0.0487 |           0.5861 |          0.0054 |

### Rows with phase3 data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5418 |    0.0884 |           0.5621 |          0.0486 |
| B3     | 0.5340 |    0.0568 |           0.5897 |          0.0143 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B3 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36337.0000 |          0.7662 |  0.4893 |   0.4346 |    -0.0547 |
|   2019.0000 | 36831.0000 |          0.7762 |  0.4217 |   0.4760 |     0.0543 |
|   2020.0000 | 37317.0000 |          0.8753 |  0.4336 |   0.4667 |     0.0330 |
|   2021.0000 | 36362.0000 |          0.9779 |  0.6278 |   0.5843 |    -0.0435 |
|   2022.0000 | 36493.0000 |          0.9726 |  0.6159 |   0.5268 |    -0.0892 |
|   2023.0000 | 35851.0000 |          0.9948 |  0.5435 |   0.5662 |     0.0226 |
|   2024.0000 | 35624.0000 |          0.9789 |  0.5816 |   0.5680 |    -0.0136 |
|   2025.0000 | 30850.0000 |          0.9441 |  0.5769 |   0.6307 |     0.0539 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B3 |
|:--------------------------|--------:|--------:|
| total_return              |  3.8310 |  3.6314 |
| cagr                      |  0.2465 |  0.2392 |
| ann_volatility            |  0.4045 |  0.4609 |
| sharpe_rf0                |  0.6501 |  0.6096 |
| max_drawdown              | -0.0898 | -0.2787 |
| periods_beating_benchmark |  0.7500 |  0.3750 |
| avg_turnover              |  0.8625 |  0.7125 |
