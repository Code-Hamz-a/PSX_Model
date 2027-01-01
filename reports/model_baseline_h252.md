# LightGBM Baseline: Walk-Forward Results

Generated 2027-01-01 23:07. All numbers are **out-of-sample**: each year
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

## Horizon 252 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5761 |
| accuracy            |  0.5578 |
| log_loss            |  0.6901 |
| top_decile_hit_rate |  0.6101 |
| decile_spread       |  0.1102 |
| rank_ic             |  0.1519 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |      auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|---------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2016-12-26  |       451203 |       36337 |   0.6359 |     0.6007 |     0.6682 |                0.6939 |          0.1683 |    0.2394 |
|        2019 | 2017-12-18  |       487328 |       36831 |   0.4349 |     0.4568 |     0.7447 |                0.4181 |         -0.1221 |   -0.0885 |
|        2020 | 2018-12-20  |       523939 |       37317 |   0.4416 |     0.4460 |     0.7443 |                0.3795 |         -0.3158 |   -0.1017 |
|        2021 | 2019-12-27  |       561370 |       36362 |   0.6873 |     0.6439 |     0.6479 |                0.7986 |          0.2858 |    0.3501 |
|        2022 | 2020-12-21  |       597956 |       36493 |   0.6295 |     0.5971 |     0.6713 |                0.6680 |          0.2161 |    0.2576 |
|        2023 | 2021-12-24  |       634597 |       35851 |   0.5515 |     0.5449 |     0.6990 |                0.5929 |          0.0490 |    0.1095 |
|        2024 | 2022-12-19  |       670500 |       35624 |   0.6025 |     0.5728 |     0.6793 |                0.6320 |          0.3323 |    0.1740 |
|        2025 | 2023-12-19  |       706663 |       36436 |   0.6419 |     0.6043 |     0.6643 |                0.7030 |          0.2766 |    0.2799 |
|        2026 | 2024-12-26  |       742868 |           0 | nan      |   nan      |   nan      |              nan      |        nan      |  nan      |
|        2027 | 2025-12-23  |       779593 |           0 | nan      |   nan      |   nan      |              nan      |        nan      |  nan      |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     8.3361 |      2.6706 |
| cagr                      |     0.3668 |      0.1995 |
| ann_volatility            |     0.4070 |      0.3978 |
| sharpe_rf0                |     0.8972 |      0.5700 |
| max_drawdown              |     0.0000 |     -0.2673 |
| periods_beating_benchmark |     0.7500 |    nan      |
| avg_turnover              |     0.8375 |    nan      |

![equity curve](figures/equity_h252.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| dist_52w_high            |  0.156 |
| vol_60                   |  0.129 |
| log_traded_value_20      |  0.101 |
| dist_sma_200             |  0.066 |
| rank_log_traded_value_20 |  0.061 |
| atr_14                   |  0.059 |
| rank_ret_60              |  0.053 |
| mkt_vol_20               |  0.052 |
| mkt_breadth_50           |  0.039 |
| rank_vol_20              |  0.038 |
| pos_52w                  |  0.038 |
| ret_120                  |  0.035 |
| sector_ret_20            |  0.026 |
| sector_rel_ret_20        |  0.023 |
| ret_60                   |  0.018 |
