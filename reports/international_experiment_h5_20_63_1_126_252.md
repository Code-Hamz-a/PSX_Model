# International experiment: Test A vs Test D

Generated 2026-11-08 20:10. All numbers are out-of-sample walk-forward results on identical rows. Test A = 43 technical and market features. Test D = A + international features (stock exposures to world prices; world risk and news) (intl_brent_beta_250, intl_brent_impact_20, intl_usdpkr_beta_250, intl_usdpkr_impact_20, intl_gold_beta_250, intl_gold_impact_20, intl_cotton_beta_250, intl_cotton_impact_20, intl_sp500_beta_250, intl_sp500_impact_20, intl_sensex_beta_250, intl_sensex_impact_20, intl_vix, intl_vix_chg_5, intl_gpr, intl_gpr_india, intl_epu_pakistan, intl_gdelt_security_tone, intl_gdelt_india_tone, intl_gdelt_india_volume, intl_gdelt_economy_tone).

World prices enter only from the PSX session after their date; news windows end the day before; monthly risk indices enter after their publication lag. Live models are not changed by this experiment.

## Tries against the gate so far

|   try | test   | features                                                                                     | result                                                                   |
|------:|:-------|:---------------------------------------------------------------------------------------------|:-------------------------------------------------------------------------|
|     1 | B      | 10 fundamental rank features from PSX company pages                                          | not passed on all six horizons                                           |
|     2 | C      | 11 announcement features from PSX announcement titles                                        | not passed on all six horizons (closest: h63, AUC +0.0018, 7 of 9 years) |
|     3 | B2     | 12 SBP fundamental rank features (balance sheet, profit, cash flow)                          | not passed on all six horizons (AUC lower on five; worst h126 -0.0376)   |
|     4 | D      | 21 international features (12 stock exposures to world prices, 9 world risk and news states) | this run                                                                 |

## Horizon 5 sessions

**Gate: NOT PASSED** (AUC gain -0.0022; better in 3 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5563 |    0.1106 |           0.5837 |          0.0110 |
| D      | 0.5541 |    0.1089 |           0.5820 |          0.0088 |

### Rows with international data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5562 |    0.1105 |           0.5836 |          0.0108 |
| D      | 0.5540 |    0.1088 |           0.5821 |          0.0086 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_D |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36727.0000 |          0.9904 |  0.5510 |  0.5603 |     0.0093 |
|   2019.0000 | 37044.0000 |          0.9951 |  0.5510 |  0.5474 |    -0.0037 |
|   2020.0000 | 37644.0000 |          0.9987 |  0.5365 |  0.5401 |     0.0036 |
|   2021.0000 | 36882.0000 |          0.9889 |  0.5614 |  0.5572 |    -0.0042 |
|   2022.0000 | 37194.0000 |          0.9910 |  0.5700 |  0.5693 |    -0.0006 |
|   2023.0000 | 36581.0000 |          0.9927 |  0.5438 |  0.5426 |    -0.0012 |
|   2024.0000 | 36876.0000 |          0.9915 |  0.5647 |  0.5606 |    -0.0041 |
|   2025.0000 | 37476.0000 |          0.9900 |  0.5630 |  0.5644 |     0.0014 |
|   2026.0000 | 30744.0000 |          0.9914 |  0.5712 |  0.5546 |    -0.0166 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       D |
|:--------------------------|--------:|--------:|
| total_return              |  8.1186 |  4.8982 |
| cagr                      |  0.2848 |  0.2228 |
| ann_volatility            |  0.2722 |  0.2494 |
| sharpe_rf0                |  1.0647 |  0.9392 |
| max_drawdown              | -0.4363 | -0.3711 |
| periods_beating_benchmark |  0.5286 |  0.5195 |
| avg_turnover              |  0.5812 |  0.4961 |

## Horizon 20 sessions

**Gate: NOT PASSED** (AUC gain -0.0036; better in 5 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5686 |    0.1320 |           0.6078 |          0.0244 |
| D      | 0.5650 |    0.1276 |           0.6015 |          0.0183 |

### Rows with international data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5687 |    0.1324 |           0.6082 |          0.0240 |
| D      | 0.5652 |    0.1283 |           0.6010 |          0.0181 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_D |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36667.0000 |          0.9904 |  0.5661 |  0.5793 |     0.0132 |
|   2019.0000 | 37029.0000 |          0.9951 |  0.5583 |  0.5594 |     0.0011 |
|   2020.0000 | 37629.0000 |          0.9987 |  0.5356 |  0.5364 |     0.0008 |
|   2021.0000 | 36837.0000 |          0.9889 |  0.5841 |  0.5509 |    -0.0331 |
|   2022.0000 | 37167.0000 |          0.9910 |  0.6128 |  0.6150 |     0.0022 |
|   2023.0000 | 36545.0000 |          0.9927 |  0.5363 |  0.5362 |    -0.0000 |
|   2024.0000 | 36809.0000 |          0.9915 |  0.5764 |  0.5772 |     0.0008 |
|   2025.0000 | 37438.0000 |          0.9900 |  0.5794 |  0.5733 |    -0.0062 |
|   2026.0000 | 28489.0000 |          0.9923 |  0.5865 |  0.5756 |    -0.0109 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       D |
|:--------------------------|--------:|--------:|
| total_return              |  6.2347 |  6.0407 |
| cagr                      |  0.2539 |  0.2501 |
| ann_volatility            |  0.2728 |  0.2743 |
| sharpe_rf0                |  0.9758 |  0.9585 |
| max_drawdown              | -0.4185 | -0.4415 |
| periods_beating_benchmark |  0.5872 |  0.5872 |
| avg_turnover              |  0.7156 |  0.6495 |

## Horizon 63 sessions

**Gate: NOT PASSED** (AUC gain +0.0025; better in 5 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5692 |    0.1269 |           0.6033 |          0.0359 |
| D      | 0.5716 |    0.1343 |           0.6168 |          0.0304 |

### Rows with international data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5695 |    0.1275 |           0.6052 |          0.0340 |
| D      | 0.5716 |    0.1341 |           0.6170 |          0.0280 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_D |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36539.0000 |          0.9903 |  0.5744 |  0.6349 |     0.0605 |
|   2019.0000 | 36986.0000 |          0.9951 |  0.5563 |  0.5673 |     0.0110 |
|   2020.0000 | 37614.0000 |          0.9987 |  0.5010 |  0.4821 |    -0.0188 |
|   2021.0000 | 36677.0000 |          0.9888 |  0.5953 |  0.5892 |    -0.0061 |
|   2022.0000 | 37075.0000 |          0.9910 |  0.6265 |  0.6336 |     0.0071 |
|   2023.0000 | 36494.0000 |          0.9927 |  0.5447 |  0.5448 |     0.0001 |
|   2024.0000 | 36554.0000 |          0.9914 |  0.5811 |  0.5734 |    -0.0077 |
|   2025.0000 | 37394.0000 |          0.9900 |  0.5793 |  0.5630 |    -0.0163 |
|   2026.0000 | 22018.0000 |          0.9931 |  0.5886 |  0.5950 |     0.0064 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       D |
|:--------------------------|--------:|--------:|
| total_return              |  7.4888 |  5.5920 |
| cagr                      |  0.2892 |  0.2511 |
| ann_volatility            |  0.2911 |  0.2190 |
| sharpe_rf0                |  1.0207 |  1.1353 |
| max_drawdown              | -0.3840 | -0.2299 |
| periods_beating_benchmark |  0.5882 |  0.5588 |
| avg_turnover              |  0.7735 |  0.7294 |

## Horizon 1 sessions

**Gate: NOT PASSED** (AUC gain -0.0020; better in 2 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5717 |    0.1384 |           0.6107 |          0.0084 |
| D      | 0.5697 |    0.1362 |           0.6080 |          0.0081 |

### Rows with international data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5715 |    0.1382 |           0.6103 |          0.0084 |
| D      | 0.5695 |    0.1360 |           0.6078 |          0.0080 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_D |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36552.0000 |          0.9904 |  0.5612 |  0.5566 |    -0.0046 |
|   2019.0000 | 36635.0000 |          0.9951 |  0.5610 |  0.5587 |    -0.0023 |
|   2020.0000 | 37527.0000 |          0.9987 |  0.5617 |  0.5580 |    -0.0037 |
|   2021.0000 | 36850.0000 |          0.9889 |  0.5787 |  0.5760 |    -0.0027 |
|   2022.0000 | 37046.0000 |          0.9910 |  0.5811 |  0.5800 |    -0.0010 |
|   2023.0000 | 36481.0000 |          0.9928 |  0.5697 |  0.5698 |     0.0001 |
|   2024.0000 | 36878.0000 |          0.9915 |  0.5788 |  0.5785 |    -0.0003 |
|   2025.0000 | 37492.0000 |          0.9901 |  0.5806 |  0.5826 |     0.0020 |
|   2026.0000 | 31499.0000 |          0.9911 |  0.5750 |  0.5718 |    -0.0032 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       D |
|:--------------------------|--------:|--------:|
| total_return              | -0.9909 | -0.9957 |
| cagr                      | -0.4121 | -0.4602 |
| ann_volatility            |  0.1800 |  0.1760 |
| sharpe_rf0                | -2.8894 | -3.4490 |
| max_drawdown              | -0.9910 | -0.9958 |
| periods_beating_benchmark |  0.4714 |  0.4586 |
| avg_turnover              |  1.0000 |  1.0000 |

## Horizon 126 sessions

**Gate: NOT PASSED** (AUC gain -0.0003; better in 5 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5545 |    0.1113 |           0.5840 |          0.0230 |
| D      | 0.5542 |    0.1105 |           0.5772 |          0.0389 |

### Rows with international data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5545 |    0.1111 |           0.5850 |          0.0217 |
| D      | 0.5543 |    0.1103 |           0.5784 |          0.0382 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_D |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36464.0000 |          0.9903 |  0.5282 |  0.6142 |     0.0860 |
|   2019.0000 | 36923.0000 |          0.9951 |  0.4971 |  0.5081 |     0.0110 |
|   2020.0000 | 37519.0000 |          0.9987 |  0.4618 |  0.4419 |    -0.0198 |
|   2021.0000 | 36522.0000 |          0.9888 |  0.6176 |  0.6192 |     0.0016 |
|   2022.0000 | 36868.0000 |          0.9912 |  0.6405 |  0.5957 |    -0.0448 |
|   2023.0000 | 36334.0000 |          0.9927 |  0.5362 |  0.5165 |    -0.0197 |
|   2024.0000 | 36186.0000 |          0.9914 |  0.5747 |  0.5505 |    -0.0242 |
|   2025.0000 | 37290.0000 |          0.9900 |  0.6067 |  0.6135 |     0.0067 |
|   2026.0000 | 12568.0000 |          0.9956 |  0.5563 |  0.5698 |     0.0135 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       D |
|:--------------------------|--------:|--------:|
| total_return              |  2.0817 |  4.2960 |
| cagr                      |  0.1480 |  0.2269 |
| ann_volatility            |  0.3268 |  0.3678 |
| sharpe_rf0                |  0.5492 |  0.7076 |
| max_drawdown              | -0.2975 | -0.3304 |
| periods_beating_benchmark |  0.5294 |  0.5882 |
| avg_turnover              |  0.8412 |  0.7941 |

## Horizon 252 sessions

**Gate: NOT PASSED** (AUC gain -0.0016; better in 4 of 8 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### All universe rows

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5314 |    0.0727 |           0.5457 |          0.0310 |
| D      | 0.5299 |    0.0702 |           0.5329 |          0.0376 |

### Rows with international data only

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5310 |    0.0722 |           0.5461 |          0.0267 |
| D      | 0.5296 |    0.0691 |           0.5325 |          0.0319 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_D |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36337.0000 |          0.9903 |  0.4893 |  0.5097 |     0.0204 |
|   2019.0000 | 36831.0000 |          0.9951 |  0.4217 |  0.4574 |     0.0357 |
|   2020.0000 | 37317.0000 |          0.9987 |  0.4336 |  0.4160 |    -0.0176 |
|   2021.0000 | 36362.0000 |          0.9887 |  0.6278 |  0.6675 |     0.0396 |
|   2022.0000 | 36493.0000 |          0.9926 |  0.6159 |  0.5595 |    -0.0564 |
|   2023.0000 | 35851.0000 |          0.9930 |  0.5435 |  0.4992 |    -0.0443 |
|   2024.0000 | 35624.0000 |          0.9912 |  0.5816 |  0.5759 |    -0.0057 |
|   2025.0000 | 30850.0000 |          0.9893 |  0.5769 |  0.6294 |     0.0525 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       D |
|:--------------------------|--------:|--------:|
| total_return              |  3.8310 |  2.0299 |
| cagr                      |  0.2465 |  0.1677 |
| ann_volatility            |  0.4045 |  0.3859 |
| sharpe_rf0                |  0.6501 |  0.4954 |
| max_drawdown              | -0.0898 | -0.0472 |
| periods_beating_benchmark |  0.7500 |  0.6250 |
| avg_turnover              |  0.8625 |  0.8625 |
