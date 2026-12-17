# LightGBM Baseline: Walk-Forward Results

Generated 2026-12-07 20:59. All numbers are **out-of-sample**: each year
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
| auc                 |  0.5720 |
| accuracy            |  0.5497 |
| log_loss            |  0.6853 |
| top_decile_hit_rate |  0.6107 |
| decile_spread       |  0.0083 |
| rank_ic             |  0.1393 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-11-22  |       133851 |       36552 | 0.5610 |     0.5424 |     0.6881 |                0.5902 |          0.0066 |    0.1144 |
|        2019 | 2018-11-23  |       170410 |       36635 | 0.5618 |     0.5470 |     0.6875 |                0.5769 |          0.0071 |    0.1120 |
|        2020 | 2019-11-25  |       207021 |       37527 | 0.5606 |     0.5411 |     0.6884 |                0.6029 |          0.0081 |    0.1249 |
|        2021 | 2020-11-25  |       244549 |       36850 | 0.5793 |     0.5566 |     0.6833 |                0.6146 |          0.0092 |    0.1486 |
|        2022 | 2021-11-26  |       281408 |       37046 | 0.5804 |     0.5570 |     0.6830 |                0.6255 |          0.0082 |    0.1523 |
|        2023 | 2022-11-25  |       318458 |       36481 | 0.5701 |     0.5489 |     0.6857 |                0.6082 |          0.0081 |    0.1391 |
|        2024 | 2023-11-23  |       354926 |       36878 | 0.5791 |     0.5528 |     0.6842 |                0.6187 |          0.0099 |    0.1537 |
|        2025 | 2024-11-25  |       391800 |       37492 | 0.5813 |     0.5508 |     0.6835 |                0.6333 |          0.0094 |    0.1574 |
|        2026 | 2025-11-25  |       429292 |       34498 | 0.5775 |     0.5504 |     0.6840 |                0.6264 |          0.0085 |    0.1520 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |    -0.9925 |     -0.9885 |
| cagr                      |    -0.4221 |     -0.3936 |
| ann_volatility            |     0.1797 |      0.1977 |
| sharpe_rf0                |    -2.9912 |     -2.4553 |
| max_drawdown              |    -0.9926 |     -0.9892 |
| periods_beating_benchmark |     0.4613 |    nan      |
| avg_turnover              |     1.0000 |    nan      |

![equity curve](figures/equity_h1.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| range_1                  |  0.102 |
| atr_14                   |  0.081 |
| body_1                   |  0.060 |
| vol_60                   |  0.053 |
| mkt_ret_1                |  0.053 |
| mkt_vol_20               |  0.039 |
| dist_52w_high            |  0.039 |
| log_traded_value_20      |  0.035 |
| rank_log_traded_value_20 |  0.034 |
| mkt_ret_5                |  0.033 |
| rank_vol_20              |  0.033 |
| ret_1                    |  0.029 |
| mkt_ret_20               |  0.027 |
| volume_ratio_1_20        |  0.024 |
| dist_sma_10              |  0.023 |

## Horizon 5 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5559 |
| accuracy            |  0.5403 |
| log_loss            |  0.6895 |
| top_decile_hit_rate |  0.5822 |
| decile_spread       |  0.0105 |
| rank_ic             |  0.1099 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-11-22  |       134352 |       36727 | 0.5504 |     0.5414 |     0.6928 |                0.5741 |          0.0126 |    0.1025 |
|        2019 | 2018-11-23  |       171079 |       37044 | 0.5513 |     0.5352 |     0.6920 |                0.5449 |          0.0140 |    0.0999 |
|        2020 | 2019-11-25  |       208123 |       37644 | 0.5369 |     0.5244 |     0.6938 |                0.5458 |          0.0102 |    0.0744 |
|        2021 | 2020-11-25  |       245767 |       36882 | 0.5608 |     0.5406 |     0.6885 |                0.6005 |          0.0058 |    0.1130 |
|        2022 | 2021-11-26  |       282655 |       37194 | 0.5695 |     0.5523 |     0.6857 |                0.6293 |          0.0130 |    0.1374 |
|        2023 | 2022-11-25  |       319843 |       36581 | 0.5426 |     0.5292 |     0.6920 |                0.5568 |          0.0068 |    0.0878 |
|        2024 | 2023-11-23  |       356430 |       36876 | 0.5638 |     0.5475 |     0.6872 |                0.5949 |          0.0089 |    0.1158 |
|        2025 | 2024-11-25  |       393312 |       37476 | 0.5627 |     0.5442 |     0.6872 |                0.5840 |          0.0120 |    0.1261 |
|        2026 | 2025-11-25  |       430782 |       33738 | 0.5698 |     0.5483 |     0.6862 |                0.6119 |          0.0111 |    0.1342 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     7.8644 |      2.5549 |
| cagr                      |     0.2778 |      0.1532 |
| ann_volatility            |     0.2698 |      0.2830 |
| sharpe_rf0                |     1.0511 |      0.6498 |
| max_drawdown              |    -0.4919 |     -0.5034 |
| periods_beating_benchmark |     0.5261 |    nan      |
| avg_turnover              |     0.5848 |    nan      |

![equity curve](figures/equity_h5.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| mkt_vol_20               |  0.074 |
| vol_60                   |  0.070 |
| atr_14                   |  0.061 |
| dist_52w_high            |  0.060 |
| mkt_breadth_50           |  0.044 |
| mkt_ret_20               |  0.044 |
| dist_sma_200             |  0.036 |
| mkt_ret_5                |  0.032 |
| rank_log_traded_value_20 |  0.031 |
| log_traded_value_20      |  0.031 |
| sma_20_50                |  0.030 |
| ret_120                  |  0.027 |
| range_1                  |  0.025 |
| rank_vol_20              |  0.025 |
| rank_ret_60              |  0.024 |

## Horizon 20 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5682 |
| accuracy            |  0.5489 |
| log_loss            |  0.6881 |
| top_decile_hit_rate |  0.6078 |
| decile_spread       |  0.0236 |
| rank_ic             |  0.1314 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-11-22  |       134232 |       36667 | 0.5669 |     0.5475 |     0.6882 |                0.5918 |          0.0343 |    0.1352 |
|        2019 | 2018-11-23  |       170899 |       37029 | 0.5582 |     0.5336 |     0.6966 |                0.5744 |          0.0233 |    0.1055 |
|        2020 | 2019-11-25  |       207928 |       37629 | 0.5362 |     0.5146 |     0.6987 |                0.5291 |          0.0259 |    0.0733 |
|        2021 | 2020-11-25  |       245557 |       36837 | 0.5839 |     0.5586 |     0.6848 |                0.6434 |          0.0001 |    0.1449 |
|        2022 | 2021-11-26  |       282410 |       37167 | 0.6109 |     0.5809 |     0.6737 |                0.6664 |          0.0416 |    0.1930 |
|        2023 | 2022-11-25  |       319573 |       36545 | 0.5357 |     0.5255 |     0.6986 |                0.5697 |          0.0089 |    0.0741 |
|        2024 | 2023-11-23  |       356127 |       36809 | 0.5751 |     0.5597 |     0.6847 |                0.6322 |          0.0088 |    0.1333 |
|        2025 | 2024-11-25  |       392962 |       37438 | 0.5807 |     0.5581 |     0.6843 |                0.6120 |          0.0340 |    0.1579 |
|        2026 | 2025-11-25  |       430374 |       31473 | 0.5840 |     0.5637 |     0.6828 |                0.6594 |          0.0376 |    0.1705 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     8.4087 |      2.5155 |
| cagr                      |     0.2893 |      0.1532 |
| ann_volatility            |     0.2753 |      0.2911 |
| sharpe_rf0                |     1.0718 |      0.6366 |
| max_drawdown              |    -0.4090 |     -0.4625 |
| periods_beating_benchmark |     0.6182 |    nan      |
| avg_turnover              |     0.7264 |    nan      |

![equity curve](figures/equity_h20.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| vol_60                   |  0.103 |
| mkt_vol_20               |  0.084 |
| dist_52w_high            |  0.072 |
| atr_14                   |  0.062 |
| dist_sma_200             |  0.057 |
| log_traded_value_20      |  0.054 |
| rank_log_traded_value_20 |  0.044 |
| mkt_breadth_50           |  0.042 |
| ret_120                  |  0.041 |
| mkt_ret_20               |  0.035 |
| rank_vol_20              |  0.033 |
| pos_52w                  |  0.033 |
| ret_60                   |  0.030 |
| rank_ret_60              |  0.030 |
| sma_20_50                |  0.029 |

## Horizon 63 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5695 |
| accuracy            |  0.5521 |
| log_loss            |  0.6905 |
| top_decile_hit_rate |  0.6071 |
| decile_spread       |  0.0364 |
| rank_ic             |  0.1274 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-09-28  |       128117 |       36539 | 0.5751 |     0.5635 |     0.6931 |                0.5644 |          0.0444 |    0.1473 |
|        2019 | 2018-09-28  |       164635 |       36986 | 0.5558 |     0.5374 |     0.6994 |                0.6073 |          0.0582 |    0.1153 |
|        2020 | 2019-10-01  |       201621 |       37614 | 0.5031 |     0.4925 |     0.7119 |                0.4385 |         -0.0039 |   -0.0097 |
|        2021 | 2020-09-30  |       239235 |       36677 | 0.5934 |     0.5642 |     0.6826 |                0.6556 |         -0.0062 |    0.1368 |
|        2022 | 2021-10-01  |       276001 |       37075 | 0.6242 |     0.5914 |     0.6685 |                0.6922 |          0.0792 |    0.2069 |
|        2023 | 2022-09-30  |       313071 |       36494 | 0.5452 |     0.5360 |     0.7029 |                0.5683 |         -0.0411 |    0.0924 |
|        2024 | 2023-09-27  |       349510 |       36554 | 0.5784 |     0.5599 |     0.6849 |                0.6447 |          0.0550 |    0.1345 |
|        2025 | 2024-10-01  |       386229 |       37394 | 0.5799 |     0.5583 |     0.6867 |                0.6536 |          0.0809 |    0.1614 |
|        2026 | 2025-10-01  |       423473 |       24992 | 0.5944 |     0.5743 |     0.6818 |                0.6563 |          0.0721 |    0.1802 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     6.8478 |      2.7270 |
| cagr                      |     0.2681 |      0.1638 |
| ann_volatility            |     0.3060 |      0.2913 |
| sharpe_rf0                |     0.9264 |      0.6545 |
| max_drawdown              |    -0.4143 |     -0.4253 |
| periods_beating_benchmark |     0.6000 |    nan      |
| avg_turnover              |     0.7800 |    nan      |

![equity curve](figures/equity_h63.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| vol_60                   |  0.129 |
| dist_52w_high            |  0.108 |
| log_traded_value_20      |  0.079 |
| dist_sma_200             |  0.076 |
| mkt_vol_20               |  0.074 |
| atr_14                   |  0.054 |
| rank_log_traded_value_20 |  0.053 |
| ret_120                  |  0.052 |
| pos_52w                  |  0.043 |
| rank_ret_60              |  0.039 |
| rank_vol_20              |  0.031 |
| mkt_breadth_50           |  0.030 |
| vol_20                   |  0.026 |
| ret_60                   |  0.026 |
| sma_20_50                |  0.024 |

## Horizon 126 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5551 |
| accuracy            |  0.5417 |
| log_loss            |  0.6993 |
| top_decile_hit_rate |  0.5838 |
| decile_spread       |  0.0248 |
| rank_ic             |  0.1120 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |    auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|-------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2017-06-22  |       118247 |       36464 | 0.5297 |     0.5163 |     0.7110 |                0.5167 |          0.0500 |    0.0719 |
|        2019 | 2018-06-21  |       154529 |       36923 | 0.4951 |     0.5002 |     0.7334 |                0.5082 |         -0.0068 |    0.0243 |
|        2020 | 2019-06-26  |       191449 |       37519 | 0.4607 |     0.4655 |     0.7374 |                0.3936 |         -0.1060 |   -0.0757 |
|        2021 | 2020-07-01  |       229047 |       36522 | 0.6174 |     0.5889 |     0.6743 |                0.6631 |          0.0534 |    0.2138 |
|        2022 | 2021-06-29  |       265749 |       36868 | 0.6410 |     0.6073 |     0.6673 |                0.7097 |          0.0928 |    0.2378 |
|        2023 | 2022-06-28  |       302639 |       36334 | 0.5355 |     0.5272 |     0.7052 |                0.5691 |         -0.0963 |    0.0746 |
|        2024 | 2023-06-23  |       338843 |       36186 | 0.5747 |     0.5541 |     0.6862 |                0.6366 |          0.0750 |    0.1356 |
|        2025 | 2024-06-28  |       375335 |       37290 | 0.6060 |     0.5733 |     0.6800 |                0.6605 |          0.1360 |    0.2055 |
|        2026 | 2025-07-03  |       412304 |       15542 | 0.5723 |     0.5454 |     0.6970 |                0.6167 |          0.0245 |    0.1344 |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     2.5465 |      3.0633 |
| cagr                      |     0.1680 |      0.1876 |
| ann_volatility            |     0.3212 |      0.3180 |
| sharpe_rf0                |     0.6089 |      0.6753 |
| max_drawdown              |    -0.2848 |     -0.3631 |
| periods_beating_benchmark |     0.6471 |    nan      |
| avg_turnover              |     0.8235 |    nan      |

![equity curve](figures/equity_h126.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| vol_60                   |  0.131 |
| dist_52w_high            |  0.116 |
| log_traded_value_20      |  0.095 |
| dist_sma_200             |  0.084 |
| mkt_vol_20               |  0.069 |
| rank_log_traded_value_20 |  0.060 |
| rank_ret_60              |  0.052 |
| pos_52w                  |  0.044 |
| ret_120                  |  0.042 |
| atr_14                   |  0.040 |
| mkt_breadth_50           |  0.035 |
| rank_vol_20              |  0.033 |
| ret_60                   |  0.028 |
| vol_20                   |  0.024 |
| sector_ret_20            |  0.021 |

## Horizon 252 sessions

### Overall (all test years)

|                     |   value |
|:--------------------|--------:|
| auc                 |  0.5315 |
| accuracy            |  0.5278 |
| log_loss            |  0.7148 |
| top_decile_hit_rate |  0.5450 |
| decile_spread       |  0.0305 |
| rank_ic             |  0.0737 |

### Per test year

|   test_year | train_end   |   train_rows |   test_rows |      auc |   accuracy |   log_loss |   top_decile_hit_rate |   decile_spread |   rank_ic |
|------------:|:------------|-------------:|------------:|---------:|-----------:|-----------:|----------------------:|----------------:|----------:|
|        2018 | 2016-12-26  |        98785 |       36337 |   0.4909 |     0.4950 |     0.7483 |                0.4582 |         -0.0357 |   -0.0258 |
|        2019 | 2017-12-18  |       134910 |       36831 |   0.4231 |     0.4461 |     0.7725 |                0.3803 |         -0.1237 |   -0.1120 |
|        2020 | 2018-12-20  |       171521 |       37317 |   0.4308 |     0.4483 |     0.7579 |                0.3463 |         -0.2925 |   -0.1018 |
|        2021 | 2019-12-27  |       208948 |       36362 |   0.6254 |     0.5930 |     0.6709 |                0.7019 |          0.1991 |    0.2211 |
|        2022 | 2020-12-21  |       245534 |       36493 |   0.6175 |     0.5931 |     0.6767 |                0.6108 |          0.1508 |    0.2287 |
|        2023 | 2021-12-24  |       282175 |       35851 |   0.5436 |     0.5332 |     0.7035 |                0.6079 |         -0.0248 |    0.0989 |
|        2024 | 2022-12-19  |       318090 |       35624 |   0.5795 |     0.5592 |     0.6905 |                0.6203 |          0.2405 |    0.1361 |
|        2025 | 2023-12-19  |       354253 |       33795 |   0.5765 |     0.5607 |     0.6940 |                0.6456 |          0.1443 |    0.1527 |
|        2026 | 2024-12-26  |       390458 |           0 | nan      |   nan      |   nan      |              nan      |        nan      |  nan      |

### Backtest

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     5.0784 |      2.6706 |
| cagr                      |     0.2872 |      0.1995 |
| ann_volatility            |     0.4817 |      0.3978 |
| sharpe_rf0                |     0.6474 |      0.5700 |
| max_drawdown              |    -0.0953 |     -0.2673 |
| periods_beating_benchmark |     0.7500 |    nan      |
| avg_turnover              |     0.8625 |    nan      |

![equity curve](figures/equity_h252.png)

### Top features (final model, share of total gain)

| feature                  |   gain |
|:-------------------------|-------:|
| vol_60                   |  0.168 |
| log_traded_value_20      |  0.098 |
| dist_52w_high            |  0.096 |
| dist_sma_200             |  0.086 |
| rank_log_traded_value_20 |  0.068 |
| mkt_vol_20               |  0.058 |
| rank_ret_60              |  0.055 |
| ret_120                  |  0.044 |
| pos_52w                  |  0.037 |
| atr_14                   |  0.035 |
| rank_vol_20              |  0.035 |
| mkt_breadth_50           |  0.034 |
| ret_60                   |  0.031 |
| sma_20_50                |  0.021 |
| vol_20                   |  0.019 |
