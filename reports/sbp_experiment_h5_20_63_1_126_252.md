# Sbp experiment: Test A vs Test B2

Generated 2026-11-08 18:02. All numbers are out-of-sample walk-forward results on identical rows. Test A = 43 technical and market features. Test B2 = A + fundamental features from SBP's analysis of listed non-financial companies (sbp_ey_rank, sbp_bm_rank, sbp_roe_rank, sbp_roa_rank, sbp_gross_margin_rank, sbp_cfo_assets_rank, sbp_liab_assets_rank, sbp_current_ratio_rank, sbp_interest_cover_rank, sbp_sales_growth_rank, sbp_profit_growth_rank, sbp_margin_change_rank).

Every SBP fiscal year enters only from its known_date (the day after the company's annual result announcement where found, else fiscal year end + 150 days) and stops being used 550 days after the fiscal year end. Live models are not changed by this experiment.

## Tries against the gate so far

|   try | test   | features                                                            | result                                                                   |
|------:|:-------|:--------------------------------------------------------------------|:-------------------------------------------------------------------------|
|     1 | B      | 10 fundamental rank features from PSX company pages                 | not passed on all six horizons                                           |
|     2 | C      | 11 announcement features from PSX announcement titles               | not passed on all six horizons (closest: h63, AUC +0.0018, 7 of 9 years) |
|     3 | B2     | 12 SBP fundamental rank features (balance sheet, profit, cash flow) | this run                                                                 |

## Horizon 5 sessions

**Gate: NOT PASSED** (AUC gain -0.0016; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5563 |    0.1106 |           0.5837 |          0.0110 |
| B2     | 0.5547 |    0.1073 |           0.5795 |          0.0099 |

### Rows with sbp data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5521 |    0.1055 |           0.5798 |          0.0114 |
| B2     | 0.5496 |    0.1008 |           0.5762 |          0.0104 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36727.0000 |          0.7648 |  0.5510 |   0.5494 |    -0.0017 |
|   2019.0000 | 37044.0000 |          0.7808 |  0.5510 |   0.5408 |    -0.0102 |
|   2020.0000 | 37644.0000 |          0.7798 |  0.5365 |   0.5408 |     0.0043 |
|   2021.0000 | 36882.0000 |          0.7759 |  0.5614 |   0.5618 |     0.0003 |
|   2022.0000 | 37194.0000 |          0.7876 |  0.5700 |   0.5685 |    -0.0015 |
|   2023.0000 | 36581.0000 |          0.7989 |  0.5438 |   0.5446 |     0.0008 |
|   2024.0000 | 36876.0000 |          0.7751 |  0.5647 |   0.5599 |    -0.0048 |
|   2025.0000 | 37476.0000 |          0.0872 |  0.5630 |   0.5630 |    -0.0000 |
|   2026.0000 | 30744.0000 |          0.0000 |  0.5712 |   0.5710 |    -0.0002 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B2 |
|:--------------------------|--------:|--------:|
| total_return              |  8.1186 | 11.0984 |
| cagr                      |  0.2848 |  0.3266 |
| ann_volatility            |  0.2722 |  0.2839 |
| sharpe_rf0                |  1.0647 |  1.1452 |
| max_drawdown              | -0.4363 | -0.4482 |
| periods_beating_benchmark |  0.5286 |  0.5309 |
| avg_turnover              |  0.5812 |  0.5494 |

## Horizon 20 sessions

**Gate: NOT PASSED** (AUC gain -0.0093; better in 1 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5686 |    0.1320 |           0.6078 |          0.0244 |
| B2     | 0.5593 |    0.1122 |           0.5877 |          0.0157 |

### Rows with sbp data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5623 |    0.1233 |           0.6024 |          0.0223 |
| B2     | 0.5478 |    0.0925 |           0.5788 |          0.0150 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36667.0000 |          0.7660 |  0.5661 |   0.5553 |    -0.0108 |
|   2019.0000 | 37029.0000 |          0.7811 |  0.5583 |   0.5392 |    -0.0191 |
|   2020.0000 | 37629.0000 |          0.7797 |  0.5356 |   0.5335 |    -0.0021 |
|   2021.0000 | 36837.0000 |          0.7769 |  0.5841 |   0.5659 |    -0.0182 |
|   2022.0000 | 37167.0000 |          0.7878 |  0.6128 |   0.6054 |    -0.0074 |
|   2023.0000 | 36545.0000 |          0.7995 |  0.5363 |   0.5336 |    -0.0027 |
|   2024.0000 | 36809.0000 |          0.7751 |  0.5764 |   0.5547 |    -0.0217 |
|   2025.0000 | 37438.0000 |          0.0869 |  0.5794 |   0.5806 |     0.0012 |
|   2026.0000 | 28489.0000 |          0.0000 |  0.5865 |   0.5861 |    -0.0004 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B2 |
|:--------------------------|--------:|--------:|
| total_return              |  6.2347 |  5.8991 |
| cagr                      |  0.2539 |  0.2472 |
| ann_volatility            |  0.2728 |  0.2779 |
| sharpe_rf0                |  0.9758 |  0.9447 |
| max_drawdown              | -0.4185 | -0.4762 |
| periods_beating_benchmark |  0.5872 |  0.5505 |
| avg_turnover              |  0.7156 |  0.6440 |

## Horizon 63 sessions

**Gate: NOT PASSED** (AUC gain -0.0271; better in 2 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5692 |    0.1269 |           0.6033 |          0.0359 |
| B2     | 0.5421 |    0.0809 |           0.5603 |          0.0081 |

### Rows with sbp data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5614 |    0.1213 |           0.5969 |          0.0323 |
| B2     | 0.5222 |    0.0459 |           0.5354 |         -0.0032 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36539.0000 |          0.7687 |  0.5744 |   0.5382 |    -0.0362 |
|   2019.0000 | 36986.0000 |          0.7820 |  0.5563 |   0.5133 |    -0.0430 |
|   2020.0000 | 37614.0000 |          0.7796 |  0.5010 |   0.4875 |    -0.0135 |
|   2021.0000 | 36677.0000 |          0.7793 |  0.5953 |   0.5579 |    -0.0374 |
|   2022.0000 | 37075.0000 |          0.7886 |  0.6265 |   0.5964 |    -0.0301 |
|   2023.0000 | 36494.0000 |          0.8007 |  0.5447 |   0.5157 |    -0.0291 |
|   2024.0000 | 36554.0000 |          0.7747 |  0.5811 |   0.5305 |    -0.0506 |
|   2025.0000 | 37394.0000 |          0.0864 |  0.5793 |   0.5852 |     0.0059 |
|   2026.0000 | 22018.0000 |          0.0000 |  0.5886 |   0.5894 |     0.0008 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B2 |
|:--------------------------|--------:|--------:|
| total_return              |  7.4888 |  3.7719 |
| cagr                      |  0.2892 |  0.2040 |
| ann_volatility            |  0.2911 |  0.3073 |
| sharpe_rf0                |  1.0207 |  0.7537 |
| max_drawdown              | -0.3840 | -0.5116 |
| periods_beating_benchmark |  0.5882 |  0.5294 |
| avg_turnover              |  0.7735 |  0.7059 |

## Horizon 1 sessions

**Gate: NOT PASSED** (AUC gain +0.0003; better in 4 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5717 |    0.1384 |           0.6107 |          0.0084 |
| B2     | 0.5720 |    0.1392 |           0.6093 |          0.0083 |

### Rows with sbp data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5687 |    0.1349 |           0.6046 |          0.0083 |
| B2     | 0.5698 |    0.1370 |           0.6050 |          0.0082 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36552.0000 |          0.7645 |  0.5612 |   0.5643 |     0.0031 |
|   2019.0000 | 36635.0000 |          0.7810 |  0.5610 |   0.5604 |    -0.0006 |
|   2020.0000 | 37527.0000 |          0.7797 |  0.5617 |   0.5636 |     0.0019 |
|   2021.0000 | 36850.0000 |          0.7757 |  0.5787 |   0.5781 |    -0.0006 |
|   2022.0000 | 37046.0000 |          0.7883 |  0.5811 |   0.5820 |     0.0009 |
|   2023.0000 | 36481.0000 |          0.7988 |  0.5697 |   0.5722 |     0.0024 |
|   2024.0000 | 36878.0000 |          0.7750 |  0.5788 |   0.5767 |    -0.0021 |
|   2025.0000 | 37492.0000 |          0.0873 |  0.5806 |   0.5792 |    -0.0014 |
|   2026.0000 | 31499.0000 |          0.0000 |  0.5750 |   0.5738 |    -0.0012 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B2 |
|:--------------------------|--------:|--------:|
| total_return              | -0.9909 | -0.9932 |
| cagr                      | -0.4121 | -0.4313 |
| ann_volatility            |  0.1800 |  0.1822 |
| sharpe_rf0                | -2.8894 | -3.0366 |
| max_drawdown              | -0.9910 | -0.9933 |
| periods_beating_benchmark |  0.4714 |  0.4518 |
| avg_turnover              |  1.0000 |  1.0000 |

## Horizon 126 sessions

**Gate: NOT PASSED** (AUC gain -0.0376; better in 2 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5545 |    0.1113 |           0.5840 |          0.0230 |
| B2     | 0.5169 |    0.0438 |           0.5205 |          0.0009 |

### Rows with sbp data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5422 |    0.0985 |           0.5524 |          0.0169 |
| B2     | 0.4942 |    0.0035 |           0.4909 |         -0.0122 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36464.0000 |          0.7703 |  0.5282 |   0.4871 |    -0.0411 |
|   2019.0000 | 36923.0000 |          0.7833 |  0.4971 |   0.4944 |    -0.0027 |
|   2020.0000 | 37519.0000 |          0.7807 |  0.4618 |   0.4468 |    -0.0150 |
|   2021.0000 | 36522.0000 |          0.7814 |  0.6176 |   0.5335 |    -0.0841 |
|   2022.0000 | 36868.0000 |          0.7913 |  0.6405 |   0.5754 |    -0.0651 |
|   2023.0000 | 36334.0000 |          0.8020 |  0.5362 |   0.4967 |    -0.0395 |
|   2024.0000 | 36186.0000 |          0.7751 |  0.5747 |   0.5113 |    -0.0634 |
|   2025.0000 | 37290.0000 |          0.0867 |  0.6067 |   0.6121 |     0.0054 |
|   2026.0000 | 12568.0000 |          0.0000 |  0.5563 |   0.5585 |     0.0022 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B2 |
|:--------------------------|--------:|--------:|
| total_return              |  2.0817 |  5.7584 |
| cagr                      |  0.1480 |  0.2641 |
| ann_volatility            |  0.3268 |  0.3192 |
| sharpe_rf0                |  0.5492 |  0.8787 |
| max_drawdown              | -0.2975 | -0.3259 |
| periods_beating_benchmark |  0.5294 |  0.4118 |
| avg_turnover              |  0.8412 |  0.7706 |

## Horizon 252 sessions

**Gate: NOT PASSED** (AUC gain -0.0273; better in 3 of 8 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5314 |    0.0727 |           0.5457 |          0.0310 |
| B2     | 0.5042 |    0.0221 |           0.5020 |         -0.0704 |

### Rows with sbp data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5155 |    0.0590 |           0.5013 |          0.0196 |
| B2     | 0.4848 |   -0.0101 |           0.4772 |         -0.0908 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_B2 |   auc_gain |
|------------:|-----------:|----------------:|--------:|---------:|-----------:|
|   2018.0000 | 36337.0000 |          0.7730 |  0.4893 |   0.4341 |    -0.0552 |
|   2019.0000 | 36831.0000 |          0.7829 |  0.4217 |   0.4629 |     0.0413 |
|   2020.0000 | 37317.0000 |          0.7843 |  0.4336 |   0.4650 |     0.0314 |
|   2021.0000 | 36362.0000 |          0.7846 |  0.6278 |   0.5711 |    -0.0567 |
|   2022.0000 | 36493.0000 |          0.7980 |  0.6159 |   0.5459 |    -0.0700 |
|   2023.0000 | 35851.0000 |          0.8041 |  0.5435 |   0.4926 |    -0.0510 |
|   2024.0000 | 35624.0000 |          0.7794 |  0.5816 |   0.5298 |    -0.0517 |
|   2025.0000 | 30850.0000 |          0.1048 |  0.5769 |   0.6013 |     0.0245 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      B2 |
|:--------------------------|--------:|--------:|
| total_return              |  3.8310 |  1.9338 |
| cagr                      |  0.2465 |  0.1625 |
| ann_volatility            |  0.4045 |  0.3434 |
| sharpe_rf0                |  0.6501 |  0.5377 |
| max_drawdown              | -0.0898 | -0.2250 |
| periods_beating_benchmark |  0.7500 |  0.3750 |
| avg_turnover              |  0.8625 |  0.9000 |
