# Model comparison (out-of-sample, walk-forward)

Generated 2026-10-20 10:51. Ensemble = average of LightGBM and DL probabilities.

## Horizon 5 sessions

| model                           |    auc |   rank_ic |   top_decile_hit |   cagr |   max_dd |
|:--------------------------------|-------:|----------:|-----------------:|-------:|---------:|
| DL lstm                         | 0.5551 |    0.1067 |           0.5782 | 0.3005 |  -0.3693 |
| LightGBM (same rows)            | 0.5557 |    0.1093 |           0.5811 | 0.2770 |  -0.4300 |
| Ensemble LightGBM + lstm        | 0.5600 |    0.1155 |           0.5847 | 0.2874 |  -0.3774 |
| DL transformer                  | 0.5520 |    0.1021 |           0.5746 | 0.2172 |  -0.4651 |
| Ensemble LightGBM + transformer | 0.5592 |    0.1140 |           0.5871 | 0.2309 |  -0.4249 |

## Horizon 20 sessions

| model                           |    auc |   rank_ic |   top_decile_hit |   cagr |   max_dd |
|:--------------------------------|-------:|----------:|-----------------:|-------:|---------:|
| DL lstm                         | 0.5731 |    0.1368 |           0.6080 | 0.2872 |  -0.2767 |
| LightGBM (same rows)            | 0.5674 |    0.1303 |           0.6077 | 0.2680 |  -0.3771 |
| Ensemble LightGBM + lstm        | 0.5770 |    0.1448 |           0.6172 | 0.2587 |  -0.3407 |
| DL transformer                  | 0.5602 |    0.1192 |           0.5845 | 0.2359 |  -0.3029 |
| Ensemble LightGBM + transformer | 0.5720 |    0.1366 |           0.6101 | 0.2397 |  -0.3348 |
