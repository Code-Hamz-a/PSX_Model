# LightGBM Baseline: Walk-Forward Results

Generated 2027-01-01 21:39. All numbers are **out-of-sample**: each year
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

## Horizon 5 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5623 |
| accuracy            |  0.5440 |
| log_loss            |  0.6874 |
| top_decile_hit_rate |  0.5955 |
| decile_spread       |  0.0118 |
| rank_ic             |  0.1203 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-11-22  |       522630 |       36727 | 0.5693 |     0.5459 |     0.6863 |                0.5997 |          0.0174 |    0.1297 |
|        2019 | 2018-11-23  |       559357 |       37044 | 0.5621 |     0.5435 |     0.6875 |                0.5870 |          0.0183 |    0.1174 |
|        2020 | 2019-11-25  |       596401 |       37644 | 0.5410 |     0.5265 |     0.6911 |                0.5487 |          0.0093 |    0.0798 |
|        2021 | 2020-11-25  |       634045 |       36882 | 0.5632 |     0.5441 |     0.6876 |                0.5962 |          0.0043 |    0.1142 |
|        2022 | 2021-11-26  |       670933 |       37194 | 0.5720 |     0.5543 |     0.6853 |                0.6344 |          0.0129 |    0.1414 |
|        2023 | 2022-11-25  |       708121 |       36581 | 0.5446 |     0.5329 |     0.6908 |                0.5721 |          0.0097 |    0.0906 |
|        2024 | 2023-11-23  |       744708 |       36876 | 0.5665 |     0.5473 |     0.6866 |                0.6049 |          0.0123 |    0.1251 |
|        2025 | 2024-11-25  |       781590 |       37476 | 0.5658 |     0.5484 |     0.6866 |                0.5861 |          0.0111 |    0.1369 |
|        2026 | 2025-11-25  |       819060 |       36288 | 0.5761 |     0.5537 |     0.6846 |                0.6317 |          0.0112 |    0.1478 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |    12.2974 |      2.2871 |
| cagr                      |     0.3349 |      0.1421 |
| ann_volatility            |     0.2631 |      0.2826 |
| sharpe_rf0                |     1.2380 |      0.6155 |
| max_drawdown              |    -0.3270 |     -0.5034 |
| periods_beating_benchmark |     0.5698 |    nan      |
| avg_turnover              |     0.5588 |    nan      |

![equity curve](figures/equity_h5.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| vol_60                   |  0.095 |
| mkt_vol_20               |  0.065 |
| dist_52w_high            |  0.065 |
| atr_14                   |  0.064 |
| mkt_breadth_50           |  0.054 |
| rank_log_traded_value_20 |  0.039 |
| range_1                  |  0.033 |
| mkt_ret_20               |  0.032 |
| rel_ret_5                |  0.031 |
| pos_52w                  |  0.031 |
| mkt_ret_5                |  0.029 |
| rank_vol_20              |  0.029 |
| log_traded_value_20      |  0.027 |
| dist_sma_200             |  0.026 |
| dist_sma_10              |  0.024 |
