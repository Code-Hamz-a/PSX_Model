# History experiment (Try 12): Test A vs Test H

Generated 2027-01-01 14:12. Out-of-sample walk-forward results on identical rows (every test year from 2018, expanding window). Test A = the live LightGBM setup trained on PSX files from 2014. Test H = the same features, settings, universe and labels trained from 2003 (ksestocks.com market summaries 2003-2013 joined to the PSX files). Live models are not changed.

Both models score exactly the same test rows: Test A's own rows (the live features file). Test H only trains on the history file, up to the same date as Test A in every fold.

Identity check from 2016-01-01 passed: per-stock features and forward returns equal on 389,836 of 407,100 Test A universe rows (the rest belong to 99 symbols that traded before 2014 and reappear in PSX's files more than 90 days later); all 55 feature and label columns equal on 179,451 rows, i.e. every date those symbols do not affect (1456 of 2714 dates are affected; on 114 of them the universe differs by 228 rows). This only changes Test H's training rows: both tests score Test A's rows.

2003-2013 data rules (configs/data.yaml ksestocks.history, fixed before any result): LDCP = close - change; a drop beyond the daily lower limit (5% or Re 1) is an unrecorded corporate action and adjusted; in mid-2008 to mid-2009 such a drop is marked suspicious; payouts below the limit stay unadjusted; stale closes blanked; incomplete pages dropped.

Data build: universe rows A 471,900, universe rows H 861,470, first universe date H 2003-04-03

## Tries against the gate so far

|   try | test   | features                                                                                                         | result                                                                                                                                                                     |
|------:|:-------|:-----------------------------------------------------------------------------------------------------------------|:---------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|     1 | B      | 10 fundamental rank features from PSX company pages                                                              | not passed on all six horizons                                                                                                                                             |
|     2 | C      | 11 announcement features from PSX announcement titles                                                            | not passed on all six horizons (closest: h63, AUC +0.0018, 7 of 9 years)                                                                                                   |
|     3 | B2     | 12 SBP fundamental rank features (balance sheet, profit, cash flow)                                              | not passed on all six horizons (AUC lower on five; worst h126 -0.0376)                                                                                                     |
|     4 | D      | 21 international features (12 stock exposures to world prices, 9 world risk and news states)                     | not passed on all six horizons (closest: h63, AUC +0.0025, 5 of 9 years)                                                                                                   |
|     5 | B3     | 23 features: Test B2's 12 SBP ranks with FY2024-25 added, 10 bank ranks, 1 earnings surprise rank                | not passed on all six horizons (h1 +0.0010 with 6 of 9 years but backtest worse; long horizons lower)                                                                      |
|     6 | E      | 10 economy features (policy rate and statement tone, T-bill yield, reserves, stock rate sensitivity)             | not passed on all six horizons (AUC lower on all; h252 -0.0396)                                                                                                            |
|     7 | M      | market timing: KSE-100 price features + world and economy state (phase6)                                         | not passed on 5, 20, 63 (h63 AUC +0.063 but 4 of 9 years, lower CAGR)                                                                                                      |
|     8 | S      | sector rotation: sector price features + sector world/rate exposures and state (phase6)                          | not passed on 20, 63 (B lower AUC on both)                                                                                                                                 |
|     9 | L      | LSTM (Colab) with Test B3's 23 fundamental ranks + 3 coverage flags (lstm_fundamental)                           | not passed on 5, 20 (AUC -0.0051 / -0.0097, 3 of 9 years each; CAGR higher but drawdown 5.9 / 12.4 points worse)                                                           |
|    10 | C2     | 6 announcement text-score features, text model trained on market reaction labels (announcement_text)             | not passed on all six horizons (AUC lower on all; h1 -0.0010, worst h252 -0.0121; words added nothing over event type)                                                     |
|    11 | AB3    | 50/50 blend of Test A and Test B3 out-of-sample predictions (blend; nothing retrained)                           | not passed on all six horizons (AUC gain below 0.005 on all; h1 +0.0017 in 9 of 9 years and h5 +0.0016 in 7 of 9 with better backtest, but both too small; h63/h126 lower) |
|    12 | H      | same 43 features and LightGBM settings as live, trained from 2003 instead of 2014 (ksestocks 2003-2013; history) | passed on 5, 126, 252; not passed on 1, 20, 63 (this report)                                                                                                              |

## Horizon 1 sessions

**Gate: NOT PASSED** (AUC gain +0.0011; better in 5 of 9 test years)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

Labelled rows before the first test year: A 137,580, H 519,663.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5727 |    0.1407 |           0.6124 |          0.0085 |
| H      | 0.5739 |    0.1415 |           0.6111 |          0.0086 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_H |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36552.0000 |          1.0000 |  0.5612 |  0.5685 |     0.0073 |
|   2019.0000 | 36635.0000 |          1.0000 |  0.5602 |  0.5669 |     0.0067 |
|   2020.0000 | 37527.0000 |          1.0000 |  0.5614 |  0.5658 |     0.0044 |
|   2021.0000 | 36850.0000 |          1.0000 |  0.5788 |  0.5806 |     0.0018 |
|   2022.0000 | 37046.0000 |          1.0000 |  0.5818 |  0.5808 |    -0.0010 |
|   2023.0000 | 36481.0000 |          1.0000 |  0.5709 |  0.5727 |     0.0018 |
|   2024.0000 | 36878.0000 |          1.0000 |  0.5790 |  0.5777 |    -0.0013 |
|   2025.0000 | 37492.0000 |          1.0000 |  0.5808 |  0.5754 |    -0.0054 |
|   2026.0000 | 37048.0000 |          1.0000 |  0.5827 |  0.5776 |    -0.0052 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       H |
|:--------------------------|--------:|--------:|
| total_return              | -0.9931 | -0.9936 |
| cagr                      | -0.4253 | -0.4299 |
| ann_volatility            |  0.1815 |  0.1761 |
| sharpe_rf0                | -2.9925 | -3.1352 |
| max_drawdown              | -0.9932 | -0.9937 |
| periods_beating_benchmark |  0.4690 |  0.4640 |
| avg_turnover              |  1.0000 |  1.0000 |

### Test H on 2008-2017 (reported only, not part of the gate; AUC 0.5724)

|   test_year |       rows |   auc_H |   rank_ic |
|------------:|-----------:|--------:|----------:|
|   2008.0000 | 26809.0000 |  0.5380 |    0.1059 |
|   2009.0000 | 30849.0000 |  0.5605 |    0.0972 |
|   2010.0000 | 37303.0000 |  0.5882 |    0.1588 |
|   2011.0000 | 36445.0000 |  0.6029 |    0.2009 |
|   2012.0000 | 36682.0000 |  0.5825 |    0.1650 |
|   2013.0000 | 36568.0000 |  0.5800 |    0.1592 |
|   2014.0000 | 36681.0000 |  0.5701 |    0.1315 |
|   2015.0000 | 36588.0000 |  0.5738 |    0.1417 |
|   2016.0000 | 35885.0000 |  0.5668 |    0.1368 |
|   2017.0000 | 37233.0000 |  0.5671 |    0.1253 |

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |    -0.9043 |     -0.9338 |
| cagr                      |    -0.2093 |     -0.2380 |
| ann_volatility            |     0.2800 |      0.2867 |
| sharpe_rf0                |    -0.7190 |     -0.8267 |
| max_drawdown              |    -0.9894 |     -0.9960 |
| periods_beating_benchmark |     0.4795 |    nan      |
| avg_turnover              |     1.0000 |    nan      |

## Horizon 5 sessions

**Gate: PASSED** (AUC gain +0.0053; better in 8 of 9 test years)

- AUC gain >= 0.005: yes
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

Labelled rows before the first test year: A 138,102, H 526,380.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5572 |    0.1115 |           0.5848 |          0.0111 |
| H      | 0.5624 |    0.1203 |           0.5939 |          0.0119 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_H |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36727.0000 |          1.0000 |  0.5493 |  0.5705 |     0.0212 |
|   2019.0000 | 37044.0000 |          1.0000 |  0.5526 |  0.5597 |     0.0071 |
|   2020.0000 | 37644.0000 |          1.0000 |  0.5387 |  0.5429 |     0.0043 |
|   2021.0000 | 36882.0000 |          1.0000 |  0.5628 |  0.5629 |     0.0001 |
|   2022.0000 | 37194.0000 |          1.0000 |  0.5693 |  0.5741 |     0.0049 |
|   2023.0000 | 36581.0000 |          1.0000 |  0.5431 |  0.5441 |     0.0010 |
|   2024.0000 | 36876.0000 |          1.0000 |  0.5624 |  0.5651 |     0.0027 |
|   2025.0000 | 37476.0000 |          1.0000 |  0.5624 |  0.5665 |     0.0042 |
|   2026.0000 | 36288.0000 |          1.0000 |  0.5775 |  0.5757 |    -0.0018 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       H |
|:--------------------------|--------:|--------:|
| total_return              |  6.9549 | 13.9403 |
| cagr                      |  0.2605 |  0.3524 |
| ann_volatility            |  0.2656 |  0.2568 |
| sharpe_rf0                |  1.0123 |  1.3131 |
| max_drawdown              | -0.4826 | -0.2917 |
| periods_beating_benchmark |  0.5383 |  0.5698 |
| avg_turnover              |  0.5725 |  0.5586 |

### Test H on 2008-2017 (reported only, not part of the gate; AUC 0.5576)

|   test_year |       rows |   auc_H |   rank_ic |
|------------:|-----------:|--------:|----------:|
|   2008.0000 | 27741.0000 |  0.5626 |    0.0803 |
|   2009.0000 | 30469.0000 |  0.5528 |    0.1252 |
|   2010.0000 | 37477.0000 |  0.5741 |    0.1359 |
|   2011.0000 | 37038.0000 |  0.5828 |    0.1576 |
|   2012.0000 | 37344.0000 |  0.5359 |    0.0757 |
|   2013.0000 | 37026.0000 |  0.5498 |    0.1047 |
|   2014.0000 | 36894.0000 |  0.5630 |    0.1191 |
|   2015.0000 | 36743.0000 |  0.5583 |    0.1137 |
|   2016.0000 | 35965.0000 |  0.5427 |    0.0882 |
|   2017.0000 | 37350.0000 |  0.5621 |    0.1176 |

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |    11.6140 |      4.7071 |
| cagr                      |     0.2894 |      0.1908 |
| ann_volatility            |     0.2839 |      0.2797 |
| sharpe_rf0                |     1.0450 |      0.7695 |
| max_drawdown              |    -0.4920 |     -0.5661 |
| periods_beating_benchmark |     0.5233 |    nan      |
| avg_turnover              |     0.5602 |    nan      |

## Horizon 20 sessions

**Gate: NOT PASSED** (AUC gain +0.0064; better in 5 of 9 test years)

- AUC gain >= 0.005: yes
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

Labelled rows before the first test year: A 137,982, H 523,757.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5694 |    0.1334 |           0.6082 |          0.0246 |
| H      | 0.5758 |    0.1422 |           0.6163 |          0.0239 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_H |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36667.0000 |          1.0000 |  0.5642 |  0.5881 |     0.0239 |
|   2019.0000 | 37029.0000 |          1.0000 |  0.5594 |  0.5566 |    -0.0028 |
|   2020.0000 | 37629.0000 |          1.0000 |  0.5389 |  0.5263 |    -0.0126 |
|   2021.0000 | 36837.0000 |          1.0000 |  0.5819 |  0.5758 |    -0.0062 |
|   2022.0000 | 37167.0000 |          1.0000 |  0.6118 |  0.6324 |     0.0206 |
|   2023.0000 | 36545.0000 |          1.0000 |  0.5386 |  0.5346 |    -0.0039 |
|   2024.0000 | 36809.0000 |          1.0000 |  0.5746 |  0.5885 |     0.0140 |
|   2025.0000 | 37438.0000 |          1.0000 |  0.5776 |  0.5872 |     0.0095 |
|   2026.0000 | 34008.0000 |          1.0000 |  0.5936 |  0.5959 |     0.0023 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       H |
|:--------------------------|--------:|--------:|
| total_return              |  5.7409 |  9.2048 |
| cagr                      |  0.2391 |  0.2982 |
| ann_volatility            |  0.2725 |  0.2523 |
| sharpe_rf0                |  0.9303 |  1.1733 |
| max_drawdown              | -0.4224 | -0.3994 |
| periods_beating_benchmark |  0.6036 |  0.6577 |
| avg_turnover              |  0.7297 |  0.6523 |

### Test H on 2008-2017 (reported only, not part of the gate; AUC 0.5682)

|   test_year |       rows |   auc_H |   rank_ic |
|------------:|-----------:|--------:|----------:|
|   2008.0000 | 27160.0000 |  0.5333 |    0.1326 |
|   2009.0000 | 29233.0000 |  0.5628 |    0.1929 |
|   2010.0000 | 37432.0000 |  0.6177 |    0.2025 |
|   2011.0000 | 37012.0000 |  0.6194 |    0.2154 |
|   2012.0000 | 37329.0000 |  0.5355 |    0.0724 |
|   2013.0000 | 36966.0000 |  0.5560 |    0.1130 |
|   2014.0000 | 36873.0000 |  0.5805 |    0.1599 |
|   2015.0000 | 36713.0000 |  0.5574 |    0.1249 |
|   2016.0000 | 35890.0000 |  0.5386 |    0.0778 |
|   2017.0000 | 37350.0000 |  0.5819 |    0.1513 |

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |    13.9774 |      3.8005 |
| cagr                      |     0.3113 |      0.1701 |
| ann_volatility            |     0.2465 |      0.2656 |
| sharpe_rf0                |     1.2366 |      0.7294 |
| max_drawdown              |    -0.5755 |     -0.5701 |
| periods_beating_benchmark |     0.5887 |    nan      |
| avg_turnover              |     0.6113 |    nan      |

## Horizon 63 sessions

**Gate: NOT PASSED** (AUC gain +0.0175; better in 8 of 9 test years)

- AUC gain >= 0.005: yes
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: no

Labelled rows before the first test year: A 137,696, H 518,758.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5693 |    0.1265 |           0.6102 |          0.0344 |
| H      | 0.5868 |    0.1586 |           0.6359 |          0.0406 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_H |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36539.0000 |          1.0000 |  0.5769 |  0.6179 |     0.0410 |
|   2019.0000 | 36986.0000 |          1.0000 |  0.5500 |  0.5679 |     0.0179 |
|   2020.0000 | 37614.0000 |          1.0000 |  0.5001 |  0.4928 |    -0.0074 |
|   2021.0000 | 36677.0000 |          1.0000 |  0.5954 |  0.6080 |     0.0126 |
|   2022.0000 | 37075.0000 |          1.0000 |  0.6247 |  0.6397 |     0.0150 |
|   2023.0000 | 36494.0000 |          1.0000 |  0.5463 |  0.5537 |     0.0074 |
|   2024.0000 | 36554.0000 |          1.0000 |  0.5774 |  0.5943 |     0.0169 |
|   2025.0000 | 37394.0000 |          1.0000 |  0.5769 |  0.6076 |     0.0307 |
|   2026.0000 | 27505.0000 |          1.0000 |  0.6019 |  0.6097 |     0.0078 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       H |
|:--------------------------|--------:|--------:|
| total_return              |  6.6228 |  4.3202 |
| cagr                      |  0.2639 |  0.2125 |
| ann_volatility            |  0.2857 |  0.2393 |
| sharpe_rf0                |  0.9584 |  0.9241 |
| max_drawdown              | -0.3800 | -0.3890 |
| periods_beating_benchmark |  0.6286 |  0.4000 |
| avg_turnover              |  0.7971 |  0.7200 |

### Test H on 2008-2017 (reported only, not part of the gate; AUC 0.5790)

|   test_year |       rows |   auc_H |   rank_ic |
|------------:|-----------:|--------:|----------:|
|   2008.0000 | 24963.0000 |  0.5508 |    0.0762 |
|   2009.0000 | 28630.0000 |  0.5681 |    0.1312 |
|   2010.0000 | 37304.0000 |  0.6721 |    0.2868 |
|   2011.0000 | 36945.0000 |  0.6295 |    0.2273 |
|   2012.0000 | 37301.0000 |  0.5533 |    0.0942 |
|   2013.0000 | 36727.0000 |  0.5506 |    0.1093 |
|   2014.0000 | 36820.0000 |  0.5967 |    0.1878 |
|   2015.0000 | 36627.0000 |  0.5310 |    0.0781 |
|   2016.0000 | 35716.0000 |  0.5357 |    0.0579 |
|   2017.0000 | 37329.0000 |  0.5885 |    0.1561 |

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     1.6860 |      2.2628 |
| cagr                      |     0.1042 |      0.1259 |
| ann_volatility            |     0.2651 |      0.3331 |
| sharpe_rf0                |     0.5147 |      0.5182 |
| max_drawdown              |    -0.6369 |     -0.6349 |
| periods_beating_benchmark |     0.4750 |    nan      |
| avg_turnover              |     0.7350 |    nan      |

## Horizon 126 sessions

**Gate: PASSED** (AUC gain +0.0360; better in 8 of 9 test years)

- AUC gain >= 0.005: yes
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

Labelled rows before the first test year: A 137,102, H 508,892.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5569 |    0.1155 |           0.5893 |          0.0286 |
| H      | 0.5928 |    0.1813 |           0.6314 |          0.0770 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_H |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36464.0000 |          1.0000 |  0.5296 |  0.6331 |     0.1036 |
|   2019.0000 | 36923.0000 |          1.0000 |  0.4916 |  0.5635 |     0.0719 |
|   2020.0000 | 37519.0000 |          1.0000 |  0.4641 |  0.4475 |    -0.0166 |
|   2021.0000 | 36522.0000 |          1.0000 |  0.6203 |  0.6648 |     0.0445 |
|   2022.0000 | 36868.0000 |          1.0000 |  0.6414 |  0.6566 |     0.0152 |
|   2023.0000 | 36334.0000 |          1.0000 |  0.5374 |  0.5599 |     0.0225 |
|   2024.0000 | 36186.0000 |          1.0000 |  0.5776 |  0.5895 |     0.0118 |
|   2025.0000 | 37290.0000 |          1.0000 |  0.6120 |  0.6398 |     0.0278 |
|   2026.0000 | 18055.0000 |          1.0000 |  0.5784 |  0.6038 |     0.0255 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       H |
|:--------------------------|--------:|--------:|
| total_return              |  2.1481 |  3.7151 |
| cagr                      |  0.1510 |  0.2095 |
| ann_volatility            |  0.3359 |  0.2652 |
| sharpe_rf0                |  0.5496 |  0.8267 |
| max_drawdown              | -0.3431 | -0.2583 |
| periods_beating_benchmark |  0.4706 |  0.5294 |
| avg_turnover              |  0.8471 |  0.8294 |

### Test H on 2008-2017 (reported only, not part of the gate; AUC 0.5755)

|   test_year |       rows |   auc_H |   rank_ic |
|------------:|-----------:|--------:|----------:|
|   2008.0000 | 18592.0000 |  0.6063 |    0.0930 |
|   2009.0000 | 28582.0000 |  0.5796 |    0.0741 |
|   2010.0000 | 37095.0000 |  0.6936 |    0.3404 |
|   2011.0000 | 36757.0000 |  0.5461 |    0.0750 |
|   2012.0000 | 37201.0000 |  0.5356 |    0.0800 |
|   2013.0000 | 36465.0000 |  0.5721 |    0.1574 |
|   2014.0000 | 36799.0000 |  0.5947 |    0.1964 |
|   2015.0000 | 36446.0000 |  0.5253 |    0.0672 |
|   2016.0000 | 35521.0000 |  0.5361 |    0.0637 |
|   2017.0000 | 37111.0000 |  0.5783 |    0.1455 |

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     3.4207 |      3.1824 |
| cagr                      |     0.1650 |      0.1584 |
| ann_volatility            |     0.3571 |      0.3728 |
| sharpe_rf0                |     0.6440 |      0.5861 |
| max_drawdown              |    -0.6490 |     -0.5578 |
| periods_beating_benchmark |     0.6000 |    nan      |
| avg_turnover              |     0.8350 |    nan      |

## Horizon 252 sessions

**Gate: PASSED** (AUC gain +0.0435; better in 8 of 8 test years)

- AUC gain >= 0.005: yes
- Better in >= 6 test years: yes
- Backtest CAGR higher, drawdown not more than 5 points worse: yes

Labelled rows before the first test year: A 136,078, H 488,496.

### All test rows (2018 onwards)

| test   |    auc |   rank_ic |   top_decile_hit |   decile_spread |
|:-------|-------:|----------:|-----------------:|----------------:|
| A      | 0.5330 |    0.0749 |           0.5454 |          0.0318 |
| H      | 0.5765 |    0.1536 |           0.6102 |          0.1115 |

### Per test year

|   test_year |       rows |   share_covered |   auc_A |   auc_H |   auc_gain |
|------------:|-----------:|----------------:|--------:|--------:|-----------:|
|   2018.0000 | 36337.0000 |          1.0000 |  0.4927 |  0.6348 |     0.1421 |
|   2019.0000 | 36831.0000 |          1.0000 |  0.4172 |  0.4352 |     0.0180 |
|   2020.0000 | 37317.0000 |          1.0000 |  0.4315 |  0.4413 |     0.0098 |
|   2021.0000 | 36362.0000 |          1.0000 |  0.6255 |  0.6874 |     0.0619 |
|   2022.0000 | 36493.0000 |          1.0000 |  0.6151 |  0.6335 |     0.0184 |
|   2023.0000 | 35851.0000 |          1.0000 |  0.5444 |  0.5564 |     0.0120 |
|   2024.0000 | 35624.0000 |          1.0000 |  0.5793 |  0.6017 |     0.0223 |
|   2025.0000 | 36290.0000 |          1.0000 |  0.5890 |  0.6398 |     0.0508 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |      H |
|:--------------------------|--------:|-------:|
| total_return              |  5.2654 | 7.1744 |
| cagr                      |  0.2927 | 0.3417 |
| ann_volatility            |  0.3885 | 0.3686 |
| sharpe_rf0                |  0.7726 | 0.9188 |
| max_drawdown              | -0.0750 | 0.0000 |
| periods_beating_benchmark |  0.7500 | 0.8750 |
| avg_turnover              |  0.8375 | 0.8375 |

### Test H on 2008-2017 (reported only, not part of the gate; AUC 0.5722)

|   test_year |       rows |   auc_H |   rank_ic |
|------------:|-----------:|--------:|----------:|
|   2008.0000 |  8380.0000 |  0.5582 |    0.1625 |
|   2009.0000 | 28461.0000 |  0.6130 |    0.0858 |
|   2010.0000 | 36557.0000 |  0.7136 |    0.4080 |
|   2011.0000 | 36611.0000 |  0.4545 |   -0.1247 |
|   2012.0000 | 36769.0000 |  0.5403 |    0.0870 |
|   2013.0000 | 36043.0000 |  0.5867 |    0.2064 |
|   2014.0000 | 36698.0000 |  0.5792 |    0.1619 |
|   2015.0000 | 36152.0000 |  0.5223 |    0.0346 |
|   2016.0000 | 35294.0000 |  0.5691 |    0.1385 |
|   2017.0000 | 36697.0000 |  0.5968 |    0.2015 |

|                           |   strategy |   benchmark |
|:--------------------------|-----------:|------------:|
| total_return              |     1.1337 |      3.3803 |
| cagr                      |     0.0857 |      0.1738 |
| ann_volatility            |     0.4492 |      0.5000 |
| sharpe_rf0                |     0.3849 |      0.5335 |
| max_drawdown              |    -0.2309 |     -0.1573 |
| periods_beating_benchmark |     0.3000 |    nan      |
| avg_turnover              |     0.8000 |    nan      |
