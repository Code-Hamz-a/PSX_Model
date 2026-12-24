# LSTM experiment: Test A vs Test L (try 9)

Generated 2026-12-24 23:15. Out-of-sample walk-forward results on identical rows. Test A = LSTM with the 43 technical and market features. Test L = A + 23 fundamental ranks of Test B3 (sbp_ey_rank, sbp_bm_rank, sbp_roe_rank, sbp_roa_rank, sbp_gross_margin_rank, sbp_cfo_assets_rank, sbp_liab_assets_rank, sbp_current_ratio_rank, sbp_interest_cover_rank, sbp_sales_growth_rank, sbp_profit_growth_rank, sbp_margin_change_rank, bank_roe_rank, bank_roa_rank, bank_npl_rank, bank_coverage_rank, bank_adr_rank, bank_capital_rank, bank_nim_rank, bank_profit_growth_rank, bank_ey_rank, bank_bm_rank, earn_surprise_rank) + coverage flags (has_sbp, has_bank, has_surprise). Same rows, folds, settings and seed. Live models are not changed.

## Tries against the gate so far

|   try | test   | features                                                                                             | result                                                                                                |
|------:|:-------|:-----------------------------------------------------------------------------------------------------|:------------------------------------------------------------------------------------------------------|
|     1 | B      | 10 fundamental rank features from PSX company pages                                                  | not passed on all six horizons                                                                        |
|     2 | C      | 11 announcement features from PSX announcement titles                                                | not passed on all six horizons (closest: h63, AUC +0.0018, 7 of 9 years)                              |
|     3 | B2     | 12 SBP fundamental rank features (balance sheet, profit, cash flow)                                  | not passed on all six horizons (AUC lower on five; worst h126 -0.0376)                                |
|     4 | D      | 21 international features (12 stock exposures to world prices, 9 world risk and news states)         | not passed on all six horizons (closest: h63, AUC +0.0025, 5 of 9 years)                              |
|     5 | B3     | 23 features: Test B2's 12 SBP ranks with FY2024-25 added, 10 bank ranks, 1 earnings surprise rank    | not passed on all six horizons (h1 +0.0010 with 6 of 9 years but backtest worse; long horizons lower) |
|     6 | E      | 10 economy features (policy rate and statement tone, T-bill yield, reserves, stock rate sensitivity) | not passed on all six horizons (AUC lower on all; h252 -0.0396)                                       |
|     7 | M      | market timing: KSE-100 price features + world and economy state (phase6)                             | not passed on 5, 20, 63 (h63 AUC +0.063 but 4 of 9 years, lower CAGR)                                 |
|     8 | S      | sector rotation: sector price features + sector world/rate exposures and state (phase6)              | not passed on 20, 63 (B lower AUC on both)                                                            |
|     9 | L      | LSTM (Colab) with Test B3's 23 fundamental ranks + 3 coverage flags (lstm_fundamental)               | not passed on 5, 20 (AUC -0.0051 / -0.0097, 3 of 9 years each; CAGR higher but drawdown 5.9 / 12.4 points worse)                                                                                 |

## Horizon 5 sessions

**Gate: NOT PASSED** (AUC gain -0.0051; better in 3 of 9 test years; 331,512 rows)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

| test   |    auc |   rank_ic |   top_decile_hit |
|:-------|-------:|----------:|-----------------:|
| A      | 0.5560 |    0.1078 |           0.5796 |
| L      | 0.5509 |    0.0996 |           0.5726 |

### Per test year

|   test_year |       rows |   auc_A |   auc_L |   auc_gain |
|------------:|-----------:|--------:|--------:|-----------:|
|   2018.0000 | 36727.0000 |  0.5462 |  0.5454 |    -0.0007 |
|   2019.0000 | 37044.0000 |  0.5435 |  0.5311 |    -0.0124 |
|   2020.0000 | 37644.0000 |  0.5380 |  0.5433 |     0.0053 |
|   2021.0000 | 36882.0000 |  0.5685 |  0.5697 |     0.0012 |
|   2022.0000 | 37194.0000 |  0.5740 |  0.5579 |    -0.0161 |
|   2023.0000 | 36581.0000 |  0.5407 |  0.5476 |     0.0069 |
|   2024.0000 | 36876.0000 |  0.5615 |  0.5514 |    -0.0101 |
|   2025.0000 | 37476.0000 |  0.5601 |  0.5528 |    -0.0073 |
|   2026.0000 | 35088.0000 |  0.5716 |  0.5700 |    -0.0016 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       L |
|:--------------------------|--------:|--------:|
| total_return              |  9.4862 | 10.4381 |
| cagr                      |  0.3007 |  0.3134 |
| ann_volatility            |  0.2662 |  0.2930 |
| sharpe_rf0                |  1.1282 |  1.0844 |
| max_drawdown              | -0.3693 | -0.4284 |
| periods_beating_benchmark |  0.5418 |  0.5485 |
| avg_turnover              |  0.4492 |  0.4284 |

## Horizon 20 sessions

**Gate: NOT PASSED** (AUC gain -0.0097; better in 3 of 9 test years; 328,935 rows)

- AUC gain >= 0.005: no
- Better in >= 6 test years: no
- Backtest CAGR higher, drawdown not more than 5 points worse: no

| test   |    auc |   rank_ic |   top_decile_hit |
|:-------|-------:|----------:|-----------------:|
| A      | 0.5737 |    0.1377 |           0.6078 |
| L      | 0.5640 |    0.1239 |           0.6014 |

### Per test year

|   test_year |       rows |   auc_A |   auc_L |   auc_gain |
|------------:|-----------:|--------:|--------:|-----------:|
|   2018.0000 | 36667.0000 |  0.5613 |  0.5583 |    -0.0030 |
|   2019.0000 | 37029.0000 |  0.5663 |  0.5341 |    -0.0322 |
|   2020.0000 | 37629.0000 |  0.5299 |  0.5294 |    -0.0005 |
|   2021.0000 | 36837.0000 |  0.5868 |  0.5889 |     0.0021 |
|   2022.0000 | 37167.0000 |  0.6204 |  0.5639 |    -0.0564 |
|   2023.0000 | 36545.0000 |  0.5388 |  0.5621 |     0.0233 |
|   2024.0000 | 36809.0000 |  0.5830 |  0.5785 |    -0.0045 |
|   2025.0000 | 37438.0000 |  0.5774 |  0.5807 |     0.0033 |
|   2026.0000 | 32814.0000 |  0.6023 |  0.5941 |    -0.0082 |

### Backtest (top 10, 0.20% cost per side)

|                           |       A |       L |
|:--------------------------|--------:|--------:|
| total_return              |  9.3438 | 11.6514 |
| cagr                      |  0.3032 |  0.3333 |
| ann_volatility            |  0.2466 |  0.2847 |
| sharpe_rf0                |  1.2059 |  1.1606 |
| max_drawdown              | -0.2767 | -0.4005 |
| periods_beating_benchmark |  0.5545 |  0.6273 |
| avg_turnover              |  0.6827 |  0.6736 |
