# Fundamental experiment: Test A vs Test B

Generated 2026-11-08 12:53. All numbers are out-of-sample walk-forward results on identical rows. Test A = 43 technical and market features. Test B = A + fundamental features from archived PSX company pages (fund_ey_ttm_rank, fund_sales_yield_ttm_rank, fund_margin_ttm_rank, fund_profit_growth_ttm_rank, fund_sales_growth_ttm_rank, fund_profit_yoy_q_rank, fund_dividend_yield_rank, fund_ey_ttm_sector_rank, fund_loss, fund_days_since_result).

Every fundamental value enters only from its known_date (the day after the company's result announcement where found). Live models are not changed by this experiment.

## Horizon 5 sessions

**Gate: NOT PASSED** (AUC gain -0.0002; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5563 |    0.1106 |           0.5837 |          0.0110 |
| B      | 0.5561 |    0.1109 |           0.5888 |          0.0103 |

### Rows with fundamental data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5560 |    0.1097 |           0.5835 |          0.0106 |
| B      | 0.5559 |    0.1104 |           0.5888 |          0.0099 |

### Per test year

|   test_year |       rows |   share_with_fundamentals |   auc_A |   auc_B |   auc_gain |
|------------:|-----------:|--------------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36727.0000 |                    0.9842 |  0.5510 |  0.5468 |    -0.0042 |
|   2019.0000 | 37044.0000 |                    0.9956 |  0.5510 |  0.5486 |    -0.0025 |
|   2020.0000 | 37644.0000 |                    0.9991 |  0.5365 |  0.5359 |    -0.0006 |
|   2021.0000 | 36882.0000 |                    1.0000 |  0.5614 |  0.5594 |    -0.0020 |
|   2022.0000 | 37194.0000 |                    0.9880 |  0.5700 |  0.5692 |    -0.0008 |
|   2023.0000 | 36581.0000 |                    0.9744 |  0.5438 |  0.5477 |     0.0038 |
|   2024.0000 | 36876.0000 |                    0.9721 |  0.5647 |  0.5644 |    -0.0003 |
|   2025.0000 | 37476.0000 |                    0.9521 |  0.5630 |  0.5674 |     0.0043 |
|   2026.0000 | 30744.0000 |                    0.9685 |  0.5712 |  0.5790 |     0.0079 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       B |
|:--------------------------|--------:|--------:|
| total_return              |  8.1186 | 15.5534 |
| cagr                      |  0.2848 |  0.3746 |
| ann_volatility            |  0.2722 |  0.2817 |
| sharpe_rf0                |  1.0647 |  1.2811 |
| max_drawdown              | -0.4363 | -0.3774 |
| periods_beating_benchmark |  0.5286 |  0.5767 |
| avg_turnover              |  0.5812 |  0.5121 |

## Horizon 20 sessions

**Gate: NOT PASSED** (AUC gain -0.0048; better in 5 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5686 |    0.1320 |           0.6078 |          0.0244 |
| B      | 0.5637 |    0.1272 |           0.6156 |          0.0212 |

### Rows with fundamental data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5684 |    0.1316 |           0.6084 |          0.0233 |
| B      | 0.5636 |    0.1272 |           0.6161 |          0.0210 |

### Per test year

|   test_year |       rows |   share_with_fundamentals |   auc_A |   auc_B |   auc_gain |
|------------:|-----------:|--------------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36667.0000 |                    0.9858 |  0.5661 |  0.5432 |    -0.0229 |
|   2019.0000 | 37029.0000 |                    0.9956 |  0.5583 |  0.5467 |    -0.0116 |
|   2020.0000 | 37629.0000 |                    0.9991 |  0.5356 |  0.5382 |     0.0026 |
|   2021.0000 | 36837.0000 |                    1.0000 |  0.5841 |  0.5640 |    -0.0201 |
|   2022.0000 | 37167.0000 |                    0.9880 |  0.6128 |  0.6023 |    -0.0105 |
|   2023.0000 | 36545.0000 |                    0.9744 |  0.5363 |  0.5442 |     0.0079 |
|   2024.0000 | 36809.0000 |                    0.9725 |  0.5764 |  0.5801 |     0.0037 |
|   2025.0000 | 37438.0000 |                    0.9521 |  0.5794 |  0.5909 |     0.0115 |
|   2026.0000 | 28489.0000 |                    0.9697 |  0.5865 |  0.6028 |     0.0163 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       B |
|:--------------------------|--------:|--------:|
| total_return              |  6.2347 |  7.9941 |
| cagr                      |  0.2539 |  0.2856 |
| ann_volatility            |  0.2728 |  0.2836 |
| sharpe_rf0                |  0.9758 |  1.0386 |
| max_drawdown              | -0.4185 | -0.3949 |
| periods_beating_benchmark |  0.5872 |  0.6147 |
| avg_turnover              |  0.7156 |  0.6495 |

## Horizon 63 sessions

**Gate: NOT PASSED** (AUC gain -0.0133; better in 4 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5692 |    0.1269 |           0.6033 |          0.0359 |
| B      | 0.5559 |    0.1055 |           0.6133 |          0.0369 |

### Rows with fundamental data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5686 |    0.1267 |           0.6042 |          0.0355 |
| B      | 0.5568 |    0.1087 |           0.6145 |          0.0387 |

### Per test year

|   test_year |       rows |   share_with_fundamentals |   auc_A |   auc_B |   auc_gain |
|------------:|-----------:|--------------------------:|--------:|--------:|-----------:|
|   2018.0000 | 36539.0000 |                    0.9893 |  0.5744 |  0.5372 |    -0.0372 |
|   2019.0000 | 36986.0000 |                    0.9956 |  0.5563 |  0.5624 |     0.0061 |
|   2020.0000 | 37614.0000 |                    0.9991 |  0.5010 |  0.5055 |     0.0045 |
|   2021.0000 | 36677.0000 |                    1.0000 |  0.5953 |  0.5569 |    -0.0384 |
|   2022.0000 | 37075.0000 |                    0.9880 |  0.6265 |  0.6033 |    -0.0232 |
|   2023.0000 | 36494.0000 |                    0.9743 |  0.5447 |  0.5426 |    -0.0021 |
|   2024.0000 | 36554.0000 |                    0.9736 |  0.5811 |  0.5433 |    -0.0378 |
|   2025.0000 | 37394.0000 |                    0.9524 |  0.5793 |  0.5885 |     0.0093 |
|   2026.0000 | 22018.0000 |                    0.9720 |  0.5886 |  0.6011 |     0.0125 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       B |
|:--------------------------|--------:|--------:|
| total_return              |  7.4888 |  6.4510 |
| cagr                      |  0.2892 |  0.2694 |
| ann_volatility            |  0.2911 |  0.3024 |
| sharpe_rf0                |  1.0207 |  0.9346 |
| max_drawdown              | -0.3840 | -0.3798 |
| periods_beating_benchmark |  0.5882 |  0.7059 |
| avg_turnover              |  0.7735 |  0.6735 |
