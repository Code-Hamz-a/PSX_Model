"""Data quality report for the processed equity dataset -> reports/data_quality.md."""

from __future__ import annotations

import pandas as pd

from psx_ai.config import PROJECT_ROOT

# PSX circuit breaker is +-10% (or Rs 1 for cheap stocks); bigger moves need a reason.
EXTREME_RETURN = 0.11
MIN_PRICE_FOR_RETURN_CHECK = 10.0


def _table(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False) if len(df) else "_none_"


def quality_report(eq: pd.DataFrame, symbols: pd.DataFrame, events: pd.DataFrame) -> str:
    traded = eq[eq["traded"]]

    per_year = (
        eq.assign(year=eq["date"].dt.year)
        .groupby("year")
        .agg(sessions=("date", "nunique"), symbols=("symbol", "nunique"), rows=("symbol", "size"))
        .reset_index()
    )

    close_outside = traded[
        (traded["close"] > traded["high"] + 1e-6) | (traded["close"] < traded["low"] - 1e-6)
    ]

    ret = eq.groupby("symbol")["adj_close"].pct_change()
    extreme = eq[
        (ret.abs() > EXTREME_RETURN)
        & (eq["prev_close"] >= MIN_PRICE_FOR_RETURN_CHECK)
        & eq["valid_return"]
    ].assign(adj_return=ret)

    flagged_share = eq["adj_event"].eq("missing_session").groupby(eq["date"]).mean()
    missing_sessions = sorted(flagged_share[flagged_share > 0.15].index)
    event_counts = events["adj_event"].value_counts().rename_axis("event").reset_index()
    sector_counts = (
        symbols[symbols["is_active"]].groupby("sector").size()
        .sort_values(ascending=False).rename("active_symbols").reset_index()
    )

    lines = [
        "# Data Quality Report",
        "",
        f"- Date range: **{eq['date'].min().date()} to {eq['date'].max().date()}**",
        f"- Sessions: **{eq['date'].nunique()}**, rows: **{len(eq):,}**",
        f"- Symbols: **{len(symbols)}** total, **{int(symbols['is_active'].sum())}** active, "
        f"**{int((~symbols['is_active']).sum())}** delisted/suspended",
        f"- Rows with no trade (volume 0): **{(~eq['traded']).sum():,}**",
        f"- Bad price prints blanked: **{int(eq['bad_price'].sum())}**",
        f"- Rows without a usable daily return (`valid_return = False`): "
        f"**{(~eq['valid_return']).sum():,}**",
        "",
        "## Coverage per year",
        "Fewer than ~245 sessions in a year means some PSX files are missing.",
        "",
        _table(per_year),
        "",
        "## Corporate actions detected",
        "`marked` = XD/XB/XR on the ex-date, `unmarked` = LDCP gap without marker (splits etc.),",
        "`consolidation` = whole-number increase (2x, 10x); all three are applied.",
        "`suspicious` = implausible factor (not applied; the return that day is marked invalid).",
        "",
        _table(event_counts),
        "",
        f"## Sessions after a missing PSX file ({len(missing_sessions)} dates)",
        "The PSX file for the session before each of these dates does not exist.",
        "",
        ", ".join(pd.Timestamp(d).strftime("%Y-%m-%d") for d in missing_sessions) or "_none_",
        "",
        f"## Close outside the day's high-low range ({len(close_outside):,} traded rows, "
        f"{len(close_outside) / max(len(traded), 1):.1%})",
        "Probably how PSX computes the official closing price (not verified). Kept as-is.",
        "Candlestick features should not assume low <= close <= high.",
        "",
        _table(close_outside[["date", "symbol", "open", "high", "low", "close"]].head(10)),
        "",
        f"## Extreme adjusted daily returns > {EXTREME_RETURN:.0%} ({len(extreme)} rows)",
        "Only rows with `valid_return = True`. Above the circuit breaker, so review before",
        "training (ETFs and post-split sessions are common here).",
        "",
        _table(extreme[["date", "symbol", "prev_close", "ldcp", "close", "adj_return", "adj_event"]]
               .sort_values("adj_return", key=abs, ascending=False).head(30)),
        "",
        "## Active symbols per sector",
        "",
        _table(sector_counts),
        "",
    ]
    return "\n".join(lines)


def write_quality_report(eq: pd.DataFrame, symbols: pd.DataFrame, events: pd.DataFrame) -> str:
    path = PROJECT_ROOT / "reports" / "data_quality.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(quality_report(eq, symbols, events), encoding="utf-8")
    return str(path)
