# Phase 6: market timing (Test M) and sector rotation (Test S)

Generated 2026-11-08 23:09. Out-of-sample walk-forward results (train on all years before the test year; gap = h + 1 sessions). A = price features only; B = A + world and economy information. Settings and gates in configs/fundamentals.yaml (phase6), fixed before running. Live models are not changed.

## Test M, horizon 5 sessions: Market timing (KSE-100 up over the horizon)

**Gate: NOT PASSED** (AUC A 0.5367, B 0.5347, gain -0.0020; better in 3 of 9 test years; features A 12, B 35)

Share of test days with KSE-100 higher after 5 sessions: 54.8%.

- AUC gain >= 0.02: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### Per test year

|   test_year |     rows |   auc_A |   auc_B |   auc_gain |
|------------:|---------:|--------:|--------:|-----------:|
|   2018.0000 | 245.0000 |  0.5591 |  0.4835 |    -0.0756 |
|   2019.0000 | 247.0000 |  0.4098 |  0.3922 |    -0.0177 |
|   2020.0000 | 251.0000 |  0.5401 |  0.5167 |    -0.0234 |
|   2021.0000 | 246.0000 |  0.5594 |  0.5211 |    -0.0383 |
|   2022.0000 | 248.0000 |  0.4378 |  0.4077 |    -0.0301 |
|   2023.0000 | 244.0000 |  0.5030 |  0.6310 |     0.1280 |
|   2024.0000 | 246.0000 |  0.4797 |  0.5817 |     0.1019 |
|   2025.0000 | 250.0000 |  0.5813 |  0.6443 |     0.0631 |
|   2026.0000 | 205.0000 |  0.5781 |  0.4373 |    -0.1408 |

### Backtest (non-overlapping periods, 0.20% cost per side)

|                |        A |        B |   buy_and_hold |
|:---------------|---------:|---------:|---------------:|
| cagr           |   0.1468 |   0.0932 |         0.1831 |
| max_drawdown   |  -0.2740 |  -0.4429 |        -0.4539 |
| ann_volatility |   0.1678 |   0.1658 |         0.2191 |
| periods        | 436.0000 | 436.0000 |       436.0000 |

## Test M, horizon 20 sessions: Market timing (KSE-100 up over the horizon)

**Gate: NOT PASSED** (AUC A 0.5179, B 0.4924, gain -0.0255; better in 3 of 9 test years; features A 12, B 35)

Share of test days with KSE-100 higher after 20 sessions: 59.8%.

- AUC gain >= 0.02: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### Per test year

|   test_year |     rows |   auc_A |   auc_B |   auc_gain |
|------------:|---------:|--------:|--------:|-----------:|
|   2018.0000 | 245.0000 |  0.5100 |  0.5580 |     0.0480 |
|   2019.0000 | 247.0000 |  0.3340 |  0.2874 |    -0.0466 |
|   2020.0000 | 251.0000 |  0.4456 |  0.3116 |    -0.1341 |
|   2021.0000 | 246.0000 |  0.5680 |  0.4735 |    -0.0944 |
|   2022.0000 | 248.0000 |  0.2811 |  0.5001 |     0.2190 |
|   2023.0000 | 244.0000 |  0.4584 |  0.4126 |    -0.0458 |
|   2024.0000 | 246.0000 |  0.5910 |  0.6594 |     0.0684 |
|   2025.0000 | 250.0000 |  0.7364 |  0.3941 |    -0.3424 |
|   2026.0000 | 205.0000 |  0.6894 |  0.5491 |    -0.1403 |

### Backtest (non-overlapping periods, 0.20% cost per side)

|                |        A |        B |   buy_and_hold |
|:---------------|---------:|---------:|---------------:|
| cagr           |   0.0887 |   0.0826 |         0.1831 |
| max_drawdown   |  -0.2914 |  -0.4063 |        -0.3780 |
| ann_volatility |   0.1770 |   0.1785 |         0.2189 |
| periods        | 109.0000 | 109.0000 |       109.0000 |

## Test M, horizon 63 sessions: Market timing (KSE-100 up over the horizon)

**Gate: NOT PASSED** (AUC A 0.4840, B 0.5471, gain +0.0631; better in 4 of 9 test years; features A 12, B 35)

Share of test days with KSE-100 higher after 63 sessions: 61.0%.

- AUC gain >= 0.02: yes
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### Per test year

|   test_year |     rows |   auc_A |   auc_B |   auc_gain |
|------------:|---------:|--------:|--------:|-----------:|
|   2018.0000 | 245.0000 |  0.6058 |  0.2878 |    -0.3180 |
|   2019.0000 | 247.0000 |  0.6580 |  0.5956 |    -0.0625 |
|   2020.0000 | 251.0000 |  0.3857 |  0.2574 |    -0.1283 |
|   2021.0000 | 246.0000 |  0.4049 |  0.5114 |     0.1065 |
|   2022.0000 | 248.0000 |  0.1755 |  0.4601 |     0.2847 |
|   2023.0000 | 244.0000 |  0.6110 |  0.6081 |    -0.0029 |
|   2024.0000 | 246.0000 |  0.6705 |  0.5269 |    -0.1436 |
|   2025.0000 | 250.0000 |  0.3794 |  0.5094 |     0.1299 |
|   2026.0000 | 205.0000 |  0.3733 |  0.6569 |     0.2836 |

### Backtest (non-overlapping periods, 0.20% cost per side)

|                |       A |       B |   buy_and_hold |
|:---------------|--------:|--------:|---------------:|
| cagr           |  0.0878 |  0.0647 |         0.1895 |
| max_drawdown   | -0.4344 | -0.0758 |        -0.3455 |
| ann_volatility |  0.1931 |  0.1229 |         0.2440 |
| periods        | 34.0000 | 34.0000 |        34.0000 |

## Test S, horizon 20 sessions: Sector rotation (sector beats the median sector)

**Gate: NOT PASSED** (AUC A 0.5436, B 0.5304, gain -0.0132; better in 4 of 9 test years; features A 14, B 51)

Median number of sectors per day: 20.

- AUC gain >= 0.01: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### Per test year

|   test_year |      rows |   auc_A |   auc_B |   auc_gain |
|------------:|----------:|--------:|--------:|-----------:|
|   2018.0000 | 5082.0000 |  0.5842 |  0.5266 |    -0.0576 |
|   2019.0000 | 4878.0000 |  0.5291 |  0.5332 |     0.0041 |
|   2020.0000 | 4976.0000 |  0.4704 |  0.4571 |    -0.0132 |
|   2021.0000 | 4993.0000 |  0.5567 |  0.5600 |     0.0032 |
|   2022.0000 | 4862.0000 |  0.5967 |  0.6142 |     0.0175 |
|   2023.0000 | 4998.0000 |  0.5287 |  0.5247 |    -0.0040 |
|   2024.0000 | 5032.0000 |  0.5793 |  0.6070 |     0.0276 |
|   2025.0000 | 5229.0000 |  0.5210 |  0.4840 |    -0.0371 |
|   2026.0000 | 4278.0000 |  0.5503 |  0.5083 |    -0.0420 |

### Backtest (non-overlapping periods, 0.20% cost per side)

|                |        A |        B |   all_sectors_equal |
|:---------------|---------:|---------:|--------------------:|
| cagr           |   0.0925 |   0.0893 |              0.0342 |
| max_drawdown   |  -0.4647 |  -0.4464 |             -0.5111 |
| ann_volatility |   0.2652 |   0.2755 |              0.2848 |
| periods        | 109.0000 | 109.0000 |            109.0000 |

## Test S, horizon 63 sessions: Sector rotation (sector beats the median sector)

**Gate: NOT PASSED** (AUC A 0.5508, B 0.5166, gain -0.0343; better in 3 of 9 test years; features A 14, B 51)

Median number of sectors per day: 20.

- AUC gain >= 0.01: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

### Per test year

|   test_year |      rows |   auc_A |   auc_B |   auc_gain |
|------------:|----------:|--------:|--------:|-----------:|
|   2018.0000 | 5082.0000 |  0.5452 |  0.5208 |    -0.0244 |
|   2019.0000 | 4878.0000 |  0.5295 |  0.4760 |    -0.0535 |
|   2020.0000 | 4976.0000 |  0.5159 |  0.4247 |    -0.0912 |
|   2021.0000 | 4993.0000 |  0.5577 |  0.5720 |     0.0143 |
|   2022.0000 | 4862.0000 |  0.6120 |  0.6299 |     0.0179 |
|   2023.0000 | 4998.0000 |  0.5160 |  0.4971 |    -0.0188 |
|   2024.0000 | 5032.0000 |  0.5585 |  0.5742 |     0.0157 |
|   2025.0000 | 5229.0000 |  0.5705 |  0.4614 |    -0.1090 |
|   2026.0000 | 4278.0000 |  0.5676 |  0.5181 |    -0.0495 |

### Backtest (non-overlapping periods, 0.20% cost per side)

|                |       A |       B |   all_sectors_equal |
|:---------------|--------:|--------:|--------------------:|
| cagr           |  0.1502 |  0.0671 |              0.0484 |
| max_drawdown   | -0.5234 | -0.5015 |             -0.4936 |
| ann_volatility |  0.3263 |  0.3172 |              0.2879 |
| periods        | 34.0000 | 34.0000 |             34.0000 |
