# Fundamental experiment: Test A vs Test B

Generated 2026-11-08 13:07. All numbers are out-of-sample walk-forward results on identical rows. Test A = 43 technical and market features. Test B = A + fundamental features from archived PSX company pages (fund_ey_ttm_rank, fund_sales_yield_ttm_rank, fund_margin_ttm_rank, fund_profit_growth_ttm_rank, fund_sales_growth_ttm_rank, fund_profit_yoy_q_rank, fund_dividend_yield_rank, fund_ey_ttm_sector_rank, fund_loss, fund_days_since_result).

Every fundamental value enters only from its known_date (the day after the company's result announcement where found). Live models are not changed by this experiment.

## Horizon 1 sessions

**Gate: NOT PASSED** (AUC gain +0.0009; better in 6 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5717 |    0.1384 |           0.6107 |          0.0084 |
| B      | 0.5726 |    0.1395 |           0.6102 |          0.0084 |

### Rows with fundamental data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5715 |    0.1381 |           0.6108 |          0.0083 |
| B      | 0.5725 |    0.1393 |           0.6103 |          0.0082 |

### Per test year

|   test_year |       rows |   share_with_fundamentals |   auc_A |   auc_B |   auc_gain |
|------------:|-----------:|--------------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36552.0000 |                    0.9839 |  0.5612 |  0.5629 |     0.0017 |
|   2019.0000 | 36635.0000 |                    0.9955 |  0.5610 |  0.5605 |    -0.0006 |
|   2020.0000 | 37527.0000 |                    0.9991 |  0.5617 |  0.5632 |     0.0015 |
|   2021.0000 | 36850.0000 |                    1.0000 |  0.5787 |  0.5797 |     0.0009 |
|   2022.0000 | 37046.0000 |                    0.9880 |  0.5811 |  0.5802 |    -0.0009 |
|   2023.0000 | 36481.0000 |                    0.9743 |  0.5697 |  0.5728 |     0.0030 |
|   2024.0000 | 36878.0000 |                    0.9720 |  0.5788 |  0.5783 |    -0.0005 |
|   2025.0000 | 37492.0000 |                    0.9521 |  0.5806 |  0.5811 |     0.0006 |
|   2026.0000 | 31499.0000 |                    0.9681 |  0.5750 |  0.5767 |     0.0017 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       B |
|:--------------------------|--------:|--------:|
| total_return              | -0.9909 | -0.9913 |
| cagr                      | -0.4121 | -0.4153 |
| ann_volatility            |  0.1800 |  0.1747 |
| sharpe_rf0                | -2.8894 | -3.0142 |
| max_drawdown              | -0.9910 | -0.9916 |
| periods_beating_benchmark |  0.4714 |  0.4691 |
| avg_turnover              |  1.0000 |  1.0000 |

## Horizon 126 sessions

**Gate: NOT PASSED** (AUC gain -0.0155; better in 5 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5545 |    0.1113 |           0.5840 |          0.0230 |
| B      | 0.5390 |    0.0775 |           0.5857 |          0.0262 |

### Rows with fundamental data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5534 |    0.1101 |           0.5856 |          0.0237 |
| B      | 0.5385 |    0.0765 |           0.5856 |          0.0235 |

### Per test year

|   test_year |       rows |   share_with_fundamentals |   auc_A |   auc_B |   auc_gain |
|------------:|-----------:|--------------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36464.0000 |                    0.9913 |  0.5282 |  0.5353 |     0.0071 |
|   2019.0000 | 36923.0000 |                    0.9956 |  0.4971 |  0.5267 |     0.0296 |
|   2020.0000 | 37519.0000 |                    0.9991 |  0.4618 |  0.4713 |     0.0096 |
|   2021.0000 | 36522.0000 |                    1.0000 |  0.6176 |  0.5396 |    -0.0780 |
|   2022.0000 | 36868.0000 |                    0.9879 |  0.6405 |  0.5678 |    -0.0727 |
|   2023.0000 | 36334.0000 |                    0.9750 |  0.5362 |  0.5201 |    -0.0161 |
|   2024.0000 | 36186.0000 |                    0.9743 |  0.5747 |  0.5241 |    -0.0507 |
|   2025.0000 | 37290.0000 |                    0.9540 |  0.6067 |  0.6322 |     0.0255 |
|   2026.0000 | 12568.0000 |                    0.9723 |  0.5563 |  0.5866 |     0.0303 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       B |
|:--------------------------|--------:|--------:|
| total_return              |  2.0817 |  5.4752 |
| cagr                      |  0.1480 |  0.2575 |
| ann_volatility            |  0.3268 |  0.3356 |
| sharpe_rf0                |  0.5492 |  0.8234 |
| max_drawdown              | -0.2975 | -0.2710 |
| periods_beating_benchmark |  0.5294 |  0.4706 |
| avg_turnover              |  0.8412 |  0.7353 |

## Horizon 252 sessions

**Gate: NOT PASSED** (AUC gain +0.0056; better in 4 of 8 test years)

- AUC gain >= 0.005: yes
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5314 |    0.0727 |           0.5457 |          0.0310 |
| B      | 0.5371 |    0.0743 |           0.5721 |          0.0026 |

### Rows with fundamental data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5312 |    0.0733 |           0.5486 |          0.0336 |
| B      | 0.5363 |    0.0720 |           0.5727 |         -0.0039 |

### Per test year

|   test_year |       rows |   share_with_fundamentals |   auc_A |   auc_B |   auc_gain |
|------------:|-----------:|--------------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36337.0000 |                    0.9914 |  0.4893 |  0.4942 |     0.0049 |
|   2019.0000 | 36831.0000 |                    0.9955 |  0.4217 |  0.4649 |     0.0432 |
|   2020.0000 | 37317.0000 |                    0.9991 |  0.4336 |  0.5179 |     0.0843 |
|   2021.0000 | 36362.0000 |                    1.0000 |  0.6278 |  0.6172 |    -0.0106 |
|   2022.0000 | 36493.0000 |                    0.9878 |  0.6159 |  0.5040 |    -0.1119 |
|   2023.0000 | 35851.0000 |                    0.9782 |  0.5435 |  0.5320 |    -0.0115 |
|   2024.0000 | 35624.0000 |                    0.9739 |  0.5816 |  0.5581 |    -0.0235 |
|   2025.0000 | 30850.0000 |                    0.9562 |  0.5769 |  0.6283 |     0.0514 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       B |
|:--------------------------|--------:|--------:|
| total_return              |  3.8310 |  1.7401 |
| cagr                      |  0.2465 |  0.1514 |
| ann_volatility            |  0.4045 |  0.2947 |
| sharpe_rf0                |  0.6501 |  0.5568 |
| max_drawdown              | -0.0898 | -0.2232 |
| periods_beating_benchmark |  0.7500 |  0.3750 |
| avg_turnover              |  0.8625 |  0.8500 |
