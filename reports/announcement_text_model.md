# Test C2 text model: announcement titles with market-reaction labels

Generated 2026-12-25 04:59. Reported only; the gate is the walk-forward comparison in announcement_text_experiment_h*.md. Settings fixed in configs/fundamentals.yaml `announcement_text` before running.

- Announcements: 71,988; with a reaction label: 39,990 (share beating the median: 0.502); scored: 71,325.
- Each year is scored by a model fitted only on announcements whose 5-session window ended by the last session of the year before.
- Type only = logistic regression on Test C's event type alone; the gap shows what the words add.

## Out-of-sample AUC on reaction labels, per year

|      year |   train_rows |   vocabulary |   test_rows |   auc_text |   auc_type_only |
|----------:|-------------:|-------------:|------------:|-----------:|----------------:|
| 2018.0000 |     259.0000 |      30.0000 |   2061.0000 |     0.5048 |          0.5170 |
| 2019.0000 |    2308.0000 |     187.0000 |   4175.0000 |     0.5036 |          0.5159 |
| 2020.0000 |    6480.0000 |     353.0000 |   4396.0000 |     0.4878 |          0.4970 |
| 2021.0000 |   10848.0000 |     489.0000 |   5151.0000 |     0.5185 |          0.5193 |
| 2022.0000 |   15994.0000 |     693.0000 |   5057.0000 |     0.5145 |          0.5212 |
| 2023.0000 |   21047.0000 |     843.0000 |   5198.0000 |     0.5235 |          0.5157 |
| 2024.0000 |   26253.0000 |     988.0000 |   5177.0000 |     0.5222 |          0.5287 |
| 2025.0000 |   31426.0000 |    1130.0000 |   4838.0000 |     0.5321 |          0.5423 |
| 2026.0000 |   36290.0000 |    1229.0000 |   3675.0000 |     0.5328 |          0.5203 |

Mean over years: text 0.5155, type only 0.5197.

## Hand-labelled news headlines

Not done: 0 headlines labelled, 150 needed.
