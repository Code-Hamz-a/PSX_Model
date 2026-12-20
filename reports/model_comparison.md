# Model comparison (out-of-sample, walk-forward)

Generated 2026-12-20 20:03. Ensemble = average of LightGBM and DL probabilities.

## Horizon 5 sessions

| model                           |    auc |   rank_ic |   top_decile_hit |   cagr |   max_dd |
|:--------------------------------|-------:|----------:|-----------------:|-------:|---------:|
| DL lstm                         | 0.5551 |    0.1067 |           0.5782 | 0.3005 |  -0.3693 |
| LightGBM (same rows)            | 0.5556 |    0.1097 |           0.5816 | 0.2820 |  -0.4919 |
| Ensemble LightGBM + lstm        | 0.5600 |    0.1157 |           0.5847 | 0.2847 |  -0.4313 |
| DL transformer                  | 0.5520 |    0.1021 |           0.5746 | 0.2172 |  -0.4651 |
| Ensemble LightGBM + transformer | 0.5592 |    0.1142 |           0.5873 | 0.2215 |  -0.4670 |

## Horizon 20 sessions

| model                           |    auc |   rank_ic |   top_decile_hit |   cagr |   max_dd |
|:--------------------------------|-------:|----------:|-----------------:|-------:|---------:|
| DL lstm                         | 0.5731 |    0.1368 |           0.6080 | 0.2872 |  -0.2767 |
| LightGBM (same rows)            | 0.5678 |    0.1308 |           0.6070 | 0.2873 |  -0.4090 |
| Ensemble LightGBM + lstm        | 0.5772 |    0.1452 |           0.6170 | 0.2879 |  -0.3256 |
| DL transformer                  | 0.5602 |    0.1192 |           0.5845 | 0.2359 |  -0.3029 |
| Ensemble LightGBM + transformer | 0.5721 |    0.1372 |           0.6121 | 0.2462 |  -0.3238 |
