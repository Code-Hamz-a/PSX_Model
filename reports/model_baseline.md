# LightGBM Baseline: Walk-Forward Results

Generated 2026-11-11 13:09. All numbers are **out-of-sample**: each year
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

## Horizon 1 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5716 |
| accuracy            |  0.5491 |
| log_loss            |  0.6854 |
| top_decile_hit_rate |  0.6106 |
| decile_spread       |  0.0083 |
| rank_ic             |  0.1381 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-11-22  |       133851 |       36552 | 0.5609 |     0.5434 |     0.6882 |                0.5951 |          0.0071 |    0.1133 |
|        2019 | 2018-11-23  |       170410 |       36635 | 0.5616 |     0.5461 |     0.6877 |                0.5788 |          0.0070 |    0.1113 |
|        2020 | 2019-11-25  |       207021 |       37527 | 0.5607 |     0.5407 |     0.6883 |                0.6019 |          0.0084 |    0.1243 |
|        2021 | 2020-11-25  |       244549 |       36850 | 0.5795 |     0.5547 |     0.6833 |                0.6195 |          0.0094 |    0.1494 |
|        2022 | 2021-11-26  |       281408 |       37046 | 0.5808 |     0.5571 |     0.6829 |                0.6250 |          0.0081 |    0.1530 |
|        2023 | 2022-11-25  |       318458 |       36481 | 0.5697 |     0.5473 |     0.6858 |                0.6082 |          0.0077 |    0.1389 |
|        2024 | 2023-11-23  |       354926 |       36878 | 0.5784 |     0.5515 |     0.6844 |                0.6228 |          0.0096 |    0.1518 |
|        2025 | 2024-11-25  |       391800 |       37492 | 0.5806 |     0.5525 |     0.6836 |                0.6288 |          0.0094 |    0.1553 |
|        2026 | 2025-11-25  |       429292 |       31649 | 0.5751 |     0.5485 |     0.6846 |                0.6161 |          0.0085 |    0.1466 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |    -0.9903 |     -0.9877 |
| cagr                      |    -0.4075 |     -0.3920 |
| ann_volatility            |     0.1789 |      0.1985 |
| sharpe_rf0                |    -2.8650 |     -2.4311 |
| max_drawdown              |    -0.9905 |     -0.9889 |
| periods_beating_benchmark |     0.4712 |    nan      |
| avg_turnover              |     1.0000 |    nan      |

![equity curve](figures/equity_h1.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| range_1                  |  0.099 |
| atr_14                   |  0.078 |
| body_1                   |  0.060 |
| mkt_ret_1                |  0.055 |
| vol_60                   |  0.053 |
| mkt_vol_20               |  0.041 |
| dist_52w_high            |  0.038 |
| log_traded_value_20      |  0.037 |
| mkt_ret_5                |  0.036 |
| rank_log_traded_value_20 |  0.034 |
| ret_1                    |  0.030 |
| rank_vol_20              |  0.028 |
| mkt_ret_20               |  0.028 |
| volume_ratio_1_20        |  0.024 |
| dist_sma_10              |  0.023 |

## Horizon 5 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5562 |
| accuracy            |  0.5411 |
| log_loss            |  0.6895 |
| top_decile_hit_rate |  0.5840 |
| decile_spread       |  0.0107 |
| rank_ic             |  0.1104 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-11-22  |       134352 |       36727 | 0.5517 |     0.5399 |     0.6922 |                0.5744 |          0.0135 |    0.1046 |
|        2019 | 2018-11-23  |       171079 |       37044 | 0.5522 |     0.5363 |     0.6917 |                0.5482 |          0.0140 |    0.1010 |
|        2020 | 2019-11-25  |       208123 |       37644 | 0.5365 |     0.5248 |     0.6939 |                0.5479 |          0.0101 |    0.0725 |
|        2021 | 2020-11-25  |       245767 |       36882 | 0.5609 |     0.5410 |     0.6886 |                0.6035 |          0.0060 |    0.1131 |
|        2022 | 2021-11-26  |       282655 |       37194 | 0.5694 |     0.5534 |     0.6859 |                0.6315 |          0.0133 |    0.1367 |
|        2023 | 2022-11-25  |       319843 |       36581 | 0.5436 |     0.5321 |     0.6918 |                0.5626 |          0.0080 |    0.0902 |
|        2024 | 2023-11-23  |       356430 |       36876 | 0.5647 |     0.5496 |     0.6871 |                0.5892 |          0.0086 |    0.1169 |
|        2025 | 2024-11-25  |       393312 |       37476 | 0.5630 |     0.5444 |     0.6872 |                0.5843 |          0.0121 |    0.1272 |
|        2026 | 2025-11-25  |       430782 |       30894 | 0.5701 |     0.5505 |     0.6864 |                0.6210 |          0.0111 |    0.1351 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     7.5140 |      2.5234 |
| cagr                      |     0.2748 |      0.1535 |
| ann_volatility            |     0.2717 |      0.2842 |
| sharpe_rf0                |     1.0368 |      0.6493 |
| max_drawdown              |    -0.4437 |     -0.5034 |
| periods_beating_benchmark |     0.5103 |    nan      |
| avg_turnover              |     0.5771 |    nan      |

![equity curve](figures/equity_h5.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| mkt_vol_20               |  0.074 |
| vol_60                   |  0.072 |
| dist_52w_high            |  0.060 |
| atr_14                   |  0.060 |
| mkt_ret_20               |  0.045 |
| mkt_breadth_50           |  0.045 |
| dist_sma_200             |  0.035 |
| rank_log_traded_value_20 |  0.032 |
| mkt_ret_5                |  0.031 |
| log_traded_value_20      |  0.030 |
| ret_120                  |  0.030 |
| sma_20_50                |  0.029 |
| range_1                  |  0.026 |
| pos_52w                  |  0.025 |
| rel_ret_5                |  0.025 |

## Horizon 20 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5682 |
| accuracy            |  0.5491 |
| log_loss            |  0.6881 |
| top_decile_hit_rate |  0.6093 |
| decile_spread       |  0.0242 |
| rank_ic             |  0.1311 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-11-22  |       134232 |       36667 | 0.5653 |     0.5464 |     0.6886 |                0.5995 |          0.0355 |    0.1307 |
|        2019 | 2018-11-23  |       170899 |       37029 | 0.5583 |     0.5345 |     0.6967 |                0.5698 |          0.0221 |    0.1068 |
|        2020 | 2019-11-25  |       207928 |       37629 | 0.5356 |     0.5167 |     0.6987 |                0.5256 |          0.0269 |    0.0730 |
|        2021 | 2020-11-25  |       245557 |       36837 | 0.5828 |     0.5576 |     0.6850 |                0.6469 |          0.0009 |    0.1431 |
|        2022 | 2021-11-26  |       282410 |       37167 | 0.6119 |     0.5822 |     0.6735 |                0.6677 |          0.0408 |    0.1960 |
|        2023 | 2022-11-25  |       319573 |       36545 | 0.5363 |     0.5251 |     0.6982 |                0.5730 |          0.0077 |    0.0737 |
|        2024 | 2023-11-23  |       356127 |       36809 | 0.5761 |     0.5599 |     0.6845 |                0.6369 |          0.0142 |    0.1344 |
|        2025 | 2024-11-25  |       392962 |       37438 | 0.5794 |     0.5564 |     0.6844 |                0.6109 |          0.0356 |    0.1559 |
|        2026 | 2025-11-25  |       430374 |       28638 | 0.5862 |     0.5672 |     0.6818 |                0.6677 |          0.0368 |    0.1763 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     6.5183 |      2.3535 |
| cagr                      |     0.2595 |      0.1484 |
| ann_volatility            |     0.2733 |      0.2922 |
| sharpe_rf0                |     0.9910 |      0.6211 |
| max_drawdown              |    -0.4162 |     -0.4625 |
| periods_beating_benchmark |     0.6147 |    nan      |
| avg_turnover              |     0.7174 |    nan      |

![equity curve](figures/equity_h20.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| vol_60                   |  0.105 |
| mkt_vol_20               |  0.084 |
| dist_52w_high            |  0.071 |
| atr_14                   |  0.062 |
| dist_sma_200             |  0.059 |
| log_traded_value_20      |  0.054 |
| mkt_breadth_50           |  0.045 |
| rank_log_traded_value_20 |  0.043 |
| mkt_ret_20               |  0.036 |
| ret_120                  |  0.036 |
| rank_vol_20              |  0.034 |
| ret_60                   |  0.032 |
| pos_52w                  |  0.031 |
| rank_ret_60              |  0.028 |
| vol_20                   |  0.026 |

## Horizon 63 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5691 |
| accuracy            |  0.5524 |
| log_loss            |  0.6905 |
| top_decile_hit_rate |  0.6028 |
| decile_spread       |  0.0357 |
| rank_ic             |  0.1270 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-09-28  |       128117 |       36539 | 0.5744 |     0.5625 |     0.6929 |                0.5619 |          0.0417 |    0.1458 |
|        2019 | 2018-09-28  |       164635 |       36986 | 0.5563 |     0.5375 |     0.6986 |                0.6059 |          0.0569 |    0.1164 |
|        2020 | 2019-10-01  |       201621 |       37614 | 0.5010 |     0.4903 |     0.7129 |                0.4337 |         -0.0053 |   -0.0156 |
|        2021 | 2020-09-30  |       239235 |       36677 | 0.5959 |     0.5694 |     0.6820 |                0.6466 |         -0.0143 |    0.1426 |
|        2022 | 2021-10-01  |       276001 |       37075 | 0.6265 |     0.5935 |     0.6678 |                0.6890 |          0.0802 |    0.2123 |
|        2023 | 2022-09-30  |       313071 |       36494 | 0.5447 |     0.5353 |     0.7033 |                0.5705 |         -0.0361 |    0.0906 |
|        2024 | 2023-09-27  |       349510 |       36554 | 0.5811 |     0.5639 |     0.6842 |                0.6425 |          0.0589 |    0.1389 |
|        2025 | 2024-10-01  |       386229 |       37394 | 0.5781 |     0.5587 |     0.6870 |                0.6475 |          0.0724 |    0.1562 |
|        2026 | 2025-10-01  |       423473 |       22167 | 0.5892 |     0.5677 |     0.6828 |                0.6459 |          0.0856 |    0.1773 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     7.1252 |      2.7589 |
| cagr                      |     0.2825 |      0.1703 |
| ann_volatility            |     0.2918 |      0.2950 |
| sharpe_rf0                |     1.0000 |      0.6687 |
| max_drawdown              |    -0.3840 |     -0.4253 |
| periods_beating_benchmark |     0.5882 |    nan      |
| avg_turnover              |     0.7706 |    nan      |

![equity curve](figures/equity_h63.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| vol_60                   |  0.133 |
| dist_52w_high            |  0.106 |
| dist_sma_200             |  0.081 |
| mkt_vol_20               |  0.077 |
| log_traded_value_20      |  0.076 |
| rank_log_traded_value_20 |  0.052 |
| ret_120                  |  0.052 |
| atr_14                   |  0.050 |
| pos_52w                  |  0.045 |
| rank_ret_60              |  0.039 |
| rank_vol_20              |  0.032 |
| mkt_breadth_50           |  0.029 |
| vol_20                   |  0.026 |
| ret_60                   |  0.024 |
| mkt_ret_20               |  0.024 |

## Horizon 126 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5545 |
| accuracy            |  0.5414 |
| log_loss            |  0.6997 |
| top_decile_hit_rate |  0.5841 |
| decile_spread       |  0.0231 |
| rank_ic             |  0.1113 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-06-22  |       118247 |       36464 | 0.5282 |     0.5146 |     0.7128 |                0.5072 |          0.0432 |    0.0710 |
|        2019 | 2018-06-21  |       154529 |       36923 | 0.4971 |     0.5003 |     0.7339 |                0.5107 |         -0.0103 |    0.0267 |
|        2020 | 2019-06-26  |       191449 |       37519 | 0.4618 |     0.4646 |     0.7369 |                0.3952 |         -0.1001 |   -0.0743 |
|        2021 | 2020-07-01  |       229047 |       36522 | 0.6176 |     0.5906 |     0.6744 |                0.6740 |          0.0565 |    0.2132 |
|        2022 | 2021-06-29  |       265749 |       36868 | 0.6405 |     0.6069 |     0.6673 |                0.7124 |          0.0967 |    0.2367 |
|        2023 | 2022-06-28  |       302639 |       36334 | 0.5362 |     0.5271 |     0.7050 |                0.5721 |         -0.1033 |    0.0762 |
|        2024 | 2023-06-23  |       338843 |       36186 | 0.5747 |     0.5541 |     0.6862 |                0.6366 |          0.0750 |    0.1356 |
|        2025 | 2024-06-28  |       375335 |       37290 | 0.6067 |     0.5740 |     0.6793 |                0.6603 |          0.1359 |    0.2085 |
|        2026 | 2025-07-03  |       412304 |       12717 | 0.5565 |     0.5433 |     0.7031 |                0.6000 |         -0.0044 |    0.1053 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     2.0817 |      3.0633 |
| cagr                      |     0.1480 |      0.1876 |
| ann_volatility            |     0.3268 |      0.3180 |
| sharpe_rf0                |     0.5492 |      0.6753 |
| max_drawdown              |    -0.2975 |     -0.3631 |
| periods_beating_benchmark |     0.5294 |    nan      |
| avg_turnover              |     0.8412 |    nan      |

![equity curve](figures/equity_h126.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| vol_60                   |  0.140 |
| dist_52w_high            |  0.112 |
| log_traded_value_20      |  0.094 |
| dist_sma_200             |  0.085 |
| mkt_vol_20               |  0.067 |
| rank_log_traded_value_20 |  0.061 |
| rank_ret_60              |  0.052 |
| pos_52w                  |  0.043 |
| ret_120                  |  0.042 |
| atr_14                   |  0.036 |
| mkt_breadth_50           |  0.036 |
| rank_vol_20              |  0.032 |
| ret_60                   |  0.030 |
| vol_20                   |  0.024 |
| sector_ret_20            |  0.023 |

## Horizon 252 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5311 |
| accuracy            |  0.5275 |
| log_loss            |  0.7152 |
| top_decile_hit_rate |  0.5452 |
| decile_spread       |  0.0278 |
| rank_ic             |  0.0718 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |      auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|---------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2016-12-26  |        98785 |       36337 |   0.4893 |     0.4958 |     0.7513 |                0.4563 |         -0.0448 |   -0.0282 |
|        2019 | 2017-12-18  |       134910 |       36831 |   0.4217 |     0.4469 |     0.7728 |                0.3760 |         -0.1461 |   -0.1158 |
|        2020 | 2018-12-20  |       171521 |       37317 |   0.4336 |     0.4489 |     0.7567 |                0.3503 |         -0.2858 |   -0.0987 |
|        2021 | 2019-12-27  |       208948 |       36362 |   0.6267 |     0.5941 |     0.6704 |                0.7008 |          0.1902 |    0.2219 |
|        2022 | 2020-12-21  |       245534 |       36493 |   0.6159 |     0.5924 |     0.6773 |                0.6148 |          0.1560 |    0.2265 |
|        2023 | 2021-12-24  |       282175 |       35851 |   0.5433 |     0.5329 |     0.7031 |                0.6230 |         -0.0252 |    0.0965 |
|        2024 | 2022-12-19  |       318090 |       35624 |   0.5802 |     0.5585 |     0.6908 |                0.6154 |          0.2546 |    0.1355 |
|        2025 | 2023-12-19  |       354253 |       30998 |   0.5767 |     0.5584 |     0.6940 |                0.6447 |          0.1465 |    0.1517 |
|        2026 | 2024-12-26  |       390458 |           0 | nan      |   nan      |   nan      |              nan      |        nan      |  nan      |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     3.4624 |      2.6706 |
| cagr                      |     0.2327 |      0.1995 |
| ann_volatility            |     0.3955 |      0.3978 |
| sharpe_rf0                |     0.6283 |      0.5700 |
| max_drawdown              |    -0.0898 |     -0.2673 |
| periods_beating_benchmark |     0.7500 |    nan      |
| avg_turnover              |     0.8625 |    nan      |

![equity curve](figures/equity_h252.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| vol_60                   |  0.166 |
| log_traded_value_20      |  0.099 |
| dist_52w_high            |  0.094 |
| dist_sma_200             |  0.084 |
| rank_log_traded_value_20 |  0.067 |
| mkt_vol_20               |  0.060 |
| rank_ret_60              |  0.055 |
| ret_120                  |  0.045 |
| pos_52w                  |  0.035 |
| atr_14                   |  0.033 |
| rank_vol_20              |  0.033 |
| mkt_breadth_50           |  0.032 |
| ret_60                   |  0.030 |
| vol_20                   |  0.023 |
| sma_20_50                |  0.020 |
