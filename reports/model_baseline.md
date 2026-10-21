# LightGBM Baseline: Walk-Forward Results

Generated 2026-10-19 18:04. All numbers are **out-of-sample**: each year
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
| auc                 |  0.5557 |
| accuracy            |  0.5404 |
| log_loss            |  0.6896 |
| top_decile_hit_rate |  0.5810 |
| decile_spread       |  0.0109 |
| rank_ic             |  0.1093 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-11-22  |       134352 |       36727 | 0.5511 |     0.5402 |     0.6925 |                0.5725 |          0.0132 |    0.1045 |
|        2019 | 2018-11-23  |       171079 |       37044 | 0.5515 |     0.5358 |     0.6917 |                0.5444 |          0.0132 |    0.0987 |
|        2020 | 2019-11-25  |       208123 |       37644 | 0.5373 |     0.5253 |     0.6938 |                0.5458 |          0.0104 |    0.0736 |
|        2021 | 2020-11-25  |       245767 |       36882 | 0.5614 |     0.5415 |     0.6884 |                0.5986 |          0.0062 |    0.1139 |
|        2022 | 2021-11-26  |       282655 |       37194 | 0.5686 |     0.5527 |     0.6861 |                0.6298 |          0.0138 |    0.1362 |
|        2023 | 2022-11-25  |       319843 |       36581 | 0.5435 |     0.5308 |     0.6919 |                0.5604 |          0.0078 |    0.0891 |
|        2024 | 2023-11-23  |       356430 |       36876 | 0.5634 |     0.5471 |     0.6873 |                0.5854 |          0.0087 |    0.1146 |
|        2025 | 2024-11-25  |       393312 |       37476 | 0.5617 |     0.5435 |     0.6875 |                0.5795 |          0.0123 |    0.1236 |
|        2026 | 2025-11-25  |       430782 |       28500 | 0.5685 |     0.5483 |     0.6867 |                0.6218 |          0.0127 |    0.1354 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     7.5249 |      2.4824 |
| cagr                      |     0.2770 |      0.1530 |
| ann_volatility            |     0.2714 |      0.2848 |
| sharpe_rf0                |     1.0454 |      0.6472 |
| max_drawdown              |    -0.4300 |     -0.5034 |
| periods_beating_benchmark |     0.5392 |    nan      |
| avg_turnover              |     0.5864 |    nan      |

![equity curve](figures/equity_h5.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| mkt_vol_20               |  0.070 |
| vol_60                   |  0.069 |
| atr_14                   |  0.062 |
| dist_52w_high            |  0.060 |
| mkt_breadth_50           |  0.046 |
| mkt_ret_20               |  0.044 |
| dist_sma_200             |  0.035 |
| log_traded_value_20      |  0.032 |
| rank_log_traded_value_20 |  0.031 |
| sma_20_50                |  0.031 |
| mkt_ret_5                |  0.031 |
| ret_120                  |  0.029 |
| pos_52w                  |  0.027 |
| range_1                  |  0.025 |
| rank_vol_20              |  0.025 |

## Horizon 20 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5674 |
| accuracy            |  0.5481 |
| log_loss            |  0.6883 |
| top_decile_hit_rate |  0.6076 |
| decile_spread       |  0.0242 |
| rank_ic             |  0.1303 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-11-22  |       134232 |       36667 | 0.5643 |     0.5465 |     0.6890 |                0.5976 |          0.0332 |    0.1281 |
|        2019 | 2018-11-23  |       170899 |       37029 | 0.5575 |     0.5338 |     0.6969 |                0.5754 |          0.0230 |    0.1038 |
|        2020 | 2019-11-25  |       207928 |       37629 | 0.5351 |     0.5176 |     0.6992 |                0.5193 |          0.0226 |    0.0714 |
|        2021 | 2020-11-25  |       245557 |       36837 | 0.5839 |     0.5584 |     0.6848 |                0.6458 |          0.0035 |    0.1459 |
|        2022 | 2021-11-26  |       282410 |       37167 | 0.6149 |     0.5813 |     0.6722 |                0.6772 |          0.0438 |    0.2013 |
|        2023 | 2022-11-25  |       319573 |       36545 | 0.5361 |     0.5241 |     0.6985 |                0.5697 |          0.0080 |    0.0739 |
|        2024 | 2023-11-23  |       356127 |       36809 | 0.5738 |     0.5576 |     0.6851 |                0.6347 |          0.0121 |    0.1328 |
|        2025 | 2024-11-25  |       392962 |       37438 | 0.5789 |     0.5557 |     0.6846 |                0.6096 |          0.0362 |    0.1553 |
|        2026 | 2025-11-25  |       430374 |       26250 | 0.5813 |     0.5621 |     0.6833 |                0.6537 |          0.0389 |    0.1719 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     6.8318 |      2.4522 |
| cagr                      |     0.2680 |      0.1537 |
| ann_volatility            |     0.2699 |      0.2932 |
| sharpe_rf0                |     1.0245 |      0.6360 |
| max_drawdown              |    -0.3771 |     -0.4625 |
| periods_beating_benchmark |     0.6111 |    nan      |
| avg_turnover              |     0.7389 |    nan      |

![equity curve](figures/equity_h20.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| vol_60                   |  0.102 |
| mkt_vol_20               |  0.083 |
| dist_52w_high            |  0.071 |
| atr_14                   |  0.062 |
| dist_sma_200             |  0.060 |
| log_traded_value_20      |  0.054 |
| rank_log_traded_value_20 |  0.043 |
| mkt_breadth_50           |  0.042 |
| ret_120                  |  0.037 |
| mkt_ret_20               |  0.037 |
| rank_vol_20              |  0.034 |
| ret_60                   |  0.033 |
| pos_52w                  |  0.032 |
| sma_20_50                |  0.029 |
| rank_ret_60              |  0.027 |
