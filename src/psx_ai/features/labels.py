"""Prediction targets.

For horizon h and entry delay d (signal after close t, trade at close t+d):

    fwd_ret_h  = adj_close[t+d+h] / adj_close[t+d] - 1
    label_h    = 1 if fwd_ret_h beats the median fwd_ret_h of the universe that day

The label is relative (outperform vs underperform) so the model learns stock selection
rather than the overall market direction, which dominates absolute returns.

Horizon 1 is the intraday target: the next session's open-to-close return (buy at the open
of t+1, sell at its close), valid only if the stock traded that session.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


INTRADAY = 1


def add_labels(panel: pd.DataFrame, horizons: list[int], entry_delay: int) -> pd.DataFrame:
    panel = panel.copy()
    g = panel.groupby("symbol", sort=False)
    for h in horizons:
        if h == INTRADAY:
            # Same session, so corporate-action adjustment cancels out.
            fwd = g["adj_close"].shift(-1) / g["adj_open"].shift(-1) - 1
            fwd = fwd.where(g["traded"].shift(-1).fillna(False).astype(bool))
            window = 1
        else:
            entry = g["adj_close"].shift(-entry_delay)
            exit_ = g["adj_close"].shift(-(entry_delay + h))
            fwd = exit_ / entry - 1
            window = entry_delay + h

        # Invalid if the holding window contains a price reset / implausible LDCP gap.
        bad_ahead = (
            g["suspicious"].transform(
                lambda s, w=window: s[::-1].astype(float).rolling(w, min_periods=1).max()[::-1].shift(-1)
            )
            .fillna(0)
            .astype(bool)
        )
        fwd = fwd.where(~bad_ahead)

        median = fwd.where(panel["in_universe"]).groupby(panel["date"]).transform("median")
        panel[f"fwd_ret_{h}"] = fwd
        panel[f"label_{h}"] = np.where(fwd.isna(), np.nan, (fwd > median).astype(float))
    return panel
