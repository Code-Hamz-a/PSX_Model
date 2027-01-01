# LightGBM Baseline: Walk-Forward Results

Generated 2027-01-01 23:01. All numbers are **out-of-sample**: each year
is predicted by a model trained only on earlier years.

- Target: does the stock beat the median stock of the liquid universe over the horizon
  (entry at the close one session after the signal). Base rate = 50%.
- Universe: top 150 stocks by 60-session median traded value.
- Backtest: top 10 picks, equal weight, rebalanced every horizon,
  0.20% cost per side, taxes excluded.

How to read: AUC 0.50 = coin flip. For daily stock data, 0.52-0.56 is typical of a
real but modest edge. Rank IC above ~0.03 is useful.

Leakage checks (see tests/ and docs): labels shuffled within each date give AUC ~0.50;
features recomputed on data truncated at a cutoff date are identical to the full build.

**Caveats before trusting the backtest:**
- Trades are assumed to fill at the official close with no market impact. Many PSX
  stocks are thin; real fills will be worse, especially for low-priced stocks.
- Capital gains tax and dividend withholding tax are not modelled.
- Stocks delisted inside a holding window are dropped (no exit price), which
  slightly flatters both strategy and benchmark.
- The benchmark is the equal-weight liquid universe, not the KSE-100.

## Horizon 126 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5927 |
| accuracy            |  0.5677 |
| log_loss            |  0.6818 |
| top_decile_hit_rate |  0.6338 |
| decile_spread       |  0.0781 |
| rank_ic             |  0.1809 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |      auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|---------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-06-22  |       490037 |       36464 |   0.6283 |     0.5917 |     0.6721 |                0.6748 |          0.1608 |    0.2645 |
|        2019 | 2018-06-21  |       526319 |       36923 |   0.5645 |     0.5457 |     0.6900 |                0.5717 |          0.0458 |    0.1429 |
|        2020 | 2019-06-26  |       563239 |       37519 |   0.4490 |     0.4582 |     0.7308 |                0.3849 |         -0.1387 |   -0.1132 |
|        2021 | 2020-07-01  |       600837 |       36522 |   0.6626 |     0.6315 |     0.6622 |                0.7480 |          0.1047 |    0.3008 |
|        2022 | 2021-06-29  |       637539 |       36868 |   0.6569 |     0.6145 |     0.6611 |                0.7317 |          0.1437 |    0.2786 |
|        2023 | 2022-06-28  |       674429 |       36334 |   0.5602 |     0.5425 |     0.6940 |                0.5899 |          0.0275 |    0.1187 |
|        2024 | 2023-06-23  |       710633 |       36186 |   0.5907 |     0.5595 |     0.6808 |                0.6561 |          0.1241 |    0.1787 |
|        2025 | 2024-06-28  |       747125 |       37290 |   0.6405 |     0.6034 |     0.6642 |                0.6811 |          0.1863 |    0.2760 |
|        2026 | 2025-07-03  |       784094 |       18202 |   0.6051 |     0.5613 |     0.6792 |                0.7066 |          0.0233 |    0.1891 |
|        2027 | 2026-07-01  |       821053 |           0 | nan      |   nan      |   nan      |              nan      |        nan      |  nan      |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     4.1242 |      3.0633 |
| cagr                      |     0.2219 |      0.1876 |
| ann_volatility            |     0.2750 |      0.3180 |
| sharpe_rf0                |     0.8423 |      0.6753 |
| max_drawdown              |    -0.2424 |     -0.3631 |
| periods_beating_benchmark |     0.5882 |    nan      |
| avg_turnover              |     0.8118 |    nan      |

![equity curve](figures/equity_h126.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| dist_52w_high            |  0.168 |
| vol_60                   |  0.108 |
| log_traded_value_20      |  0.090 |
| dist_sma_200             |  0.066 |
| atr_14                   |  0.062 |
| mkt_vol_20               |  0.058 |
| rank_log_traded_value_20 |  0.054 |
| pos_52w                  |  0.053 |
| mkt_breadth_50           |  0.041 |
| rank_ret_60              |  0.041 |
| ret_120                  |  0.038 |
| rank_vol_20              |  0.033 |
| sector_rel_ret_20        |  0.025 |
| sector_ret_20            |  0.024 |
| ret_60                   |  0.023 |
