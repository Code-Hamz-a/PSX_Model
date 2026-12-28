"""Try 11: fixed-weight blend of saved out-of-sample predictions."""

import pandas as pd

from psx_ai.fundamentals.blend import blended


def test_blend_is_fixed_weight_average_and_keeps_inputs():
    both = pd.DataFrame({"prob_A": [0.2, 0.6], "prob_B3": [0.4, 0.2]})
    out = blended(both, "B3", 0.5, "AB3")
    assert out["prob_AB3"].round(6).tolist() == [0.3, 0.4]
    assert "prob_AB3" not in both.columns  # input frame untouched
    assert blended(both, "B3", 0.25, "X")["prob_X"].round(6).tolist() == [0.25, 0.5]
