"""Test C2 (try 10): a text model on PSX announcement titles, trained on market-reaction labels.

No one labels the titles. The label of an announcement dated d is whether the stock beat the
universe median over the 5 sessions from the close of s, the last session before d (so the
move on day d itself is included). With entry_delay 1, that is label_5 of the row before s.

The text model (TF-IDF of word 1-2 grams + logistic regression, settings in
configs/fundamentals.yaml ``announcement_text``) is retrained once a year: announcements of year
Y are scored by a model fitted only on announcements whose label window ended by the last
session of year Y-1. Scores are probability - 0.5.

Daily features for a stock on signal date t use only announcements dated before t (the time of
day is unknown, so same-day announcements are left out).

Also written, for the report only (not part of the gate): the text model's out-of-sample AUC
per year next to a model on Test C's event type alone, and, once 150+ news headlines are
hand-labelled, the agreement with them next to the word list's.

Output: data/processed/announcement_text_scores.parquet, announcement_text_features.parquet and
reports/announcement_text_model.md.

Usage::

    python -m psx_ai.fundamentals.announcement_text       # build scores and features
    psx-fundamental-experiment --test C2                  # then the walk-forward comparison
"""

from __future__ import annotations

import re
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.preprocessing import OneHotEncoder

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.features.build import FEATURES_FILE
from psx_ai.fundamentals.announcements import ANNOUNCEMENTS_FILE
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

SCORES_FILE = "announcement_text_scores.parquet"
OUTPUT_FILE = "announcement_text_features.parquet"
REPORT_FILE = "announcement_text_model.md"
NEWS_LABELS_FILE = "news_labels_batch1.xlsx"
MIN_NEWS_LABELS = 150
NEWS_THRESHOLD = 0.05

_TOKEN = re.compile(r"[a-z]+|#+")


def _cfg() -> dict:
    return load_config("fundamentals")["announcement_text"]


def model_features() -> list[str]:
    return list(_cfg()["features"])


# ---------------------------------------------------------------------------- text


def name_words(eod: pd.DataFrame) -> dict[str, set[str]]:
    """Lower-case words of each symbol and every company name it has had."""
    pairs = eod[["symbol", "company_name"]].drop_duplicates()
    out: dict[str, set[str]] = {}
    for symbol, name in zip(pairs["symbol"], pairs["company_name"]):
        words = out.setdefault(symbol, {w for w in _TOKEN.findall(str(symbol).lower()) if w != "#"})
        words.update(w for w in _TOKEN.findall(str(name or "").lower()) if w != "#" and len(w) >= 2)
    return out


def clean_title(title: str, drop: set[str] | frozenset[str] = frozenset()) -> str:
    """Lower case, digits as '#', the company's own symbol and name words removed."""
    text = re.sub(r"[0-9]", "#", str(title or "").lower())
    tokens = ["#" if t.startswith("#") else t for t in _TOKEN.findall(text)]
    return " ".join(t for t in tokens if t not in drop)


def text_model(cfg: dict) -> tuple[TfidfVectorizer, LogisticRegression]:
    m = cfg["text_model"]
    vec = TfidfVectorizer(ngram_range=tuple(m["ngram"]), min_df=m["min_df"], token_pattern=r"\S+",
                          lowercase=False)
    clf = LogisticRegression(C=m["C"], max_iter=m["max_iter"])
    return vec, clf


# -------------------------------------------------------------------------- labels


def reaction_labels(ann: pd.DataFrame, panel: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Add ``label``, ``window_end`` (date of session s + horizon) and ``s_date`` to each announcement.

    ``panel`` has one row per symbol and session with ``label_<horizon>`` and ``in_universe``.
    s is the last session of the stock strictly before the announcement date; the label is
    ``label_<horizon>`` of the row before s (labels start one session after their row).
    """
    p = panel.sort_values(["symbol", "date"]).reset_index(drop=True)
    g = p.groupby("symbol", sort=False)
    p["prev_label"] = g[f"label_{horizon}"].shift(1)
    p["prev_universe"] = g["in_universe"].shift(1).fillna(False).astype(bool)
    p["window_end"] = g["date"].shift(-horizon)

    left = ann.reset_index().rename(columns={"index": "_row"}).sort_values("date")
    right = p[["symbol", "date", "prev_label", "prev_universe", "window_end"]].rename(columns={"date": "s_date"})
    m = pd.merge_asof(left, right.sort_values("s_date"), left_on="date", right_on="s_date", by="symbol",
                      direction="backward", allow_exact_matches=False)
    m = m.set_index("_row").reindex(ann.index)
    out = ann.copy()
    out["s_date"] = m["s_date"]
    out["window_end"] = m["window_end"]
    out["label"] = m["prev_label"].where(m["prev_universe"].fillna(False).astype(bool))
    return out


def last_session_of_year(sessions: pd.Series, year: int) -> pd.Timestamp | None:
    s = sessions[sessions.dt.year == year]
    return s.max() if len(s) else None


# -------------------------------------------------------------------------- scores


def yearly_scores(ann: pd.DataFrame, sessions: pd.Series, cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Out-of-sample scores, one model per year; and per-year AUC of the text and type-only models.

    ``ann`` needs date, title_clean, type, label and window_end. Announcements before
    ``first_scored_year`` get no score.
    """
    ann = ann.copy()
    ann["score"] = np.nan
    ann["type_score"] = np.nan
    first = cfg["first_scored_year"]
    last_year = int(ann["date"].dt.year.max())
    rows = []
    for year in range(first, last_year + 1):
        # A year with no session before it in the data (e.g. a gap) uses the day before Jan 1.
        cutoff = last_session_of_year(sessions, year - 1) or pd.Timestamp(year - 1, 12, 31)
        train = ann[ann["label"].notna() & ann["window_end"].notna() & (ann["window_end"] <= cutoff)]
        target = ann["date"].dt.year == year
        if train["label"].nunique() < 2 or not target.any():
            continue
        vec, clf = text_model(cfg)
        x = vec.fit_transform(train["title_clean"])
        clf.fit(x, train["label"].astype(int))
        ann.loc[target, "score"] = clf.predict_proba(vec.transform(ann.loc[target, "title_clean"]))[:, 1] - 0.5

        enc = OneHotEncoder(handle_unknown="ignore")
        tclf = LogisticRegression(C=cfg["text_model"]["C"], max_iter=cfg["text_model"]["max_iter"])
        tclf.fit(enc.fit_transform(train[["type"]]), train["label"].astype(int))
        ann.loc[target, "type_score"] = tclf.predict_proba(enc.transform(ann.loc[target, ["type"]]))[:, 1] - 0.5

        test = ann[target & ann["label"].notna()]
        both = test["label"].nunique() == 2
        rows.append({"year": year, "train_rows": len(train), "vocabulary": len(vec.vocabulary_),
                     "test_rows": len(test),
                     "auc_text": roc_auc_score(test["label"], test["score"]) if both else np.nan,
                     "auc_type_only": roc_auc_score(test["label"], test["type_score"]) if both else np.nan})
        log.info("Scored %d: train %d (window end <= %s), vocabulary %d", year, len(train), cutoff.date(),
                 len(vec.vocabulary_))
    return ann, pd.DataFrame(rows)


# ------------------------------------------------------------------------ features


def daily_features(panel: pd.DataFrame, scored: pd.DataFrame, first_scored_year: int) -> pd.DataFrame:
    """Six features per (symbol, date) from announcements dated before the date.

    ``panel`` has symbol and date; ``scored`` has symbol, date and score (NaN = not scored).
    Rows before ``first_scored_year`` are left missing, including the flag.
    """
    f = pd.DataFrame({"symbol": panel["symbol"].to_numpy(), "date": panel["date"].to_numpy()}, index=panel.index)
    for c in ("ann_text_last_30", "ann_text_mean_7", "ann_text_mean_30", "ann_text_mean_90", "ann_text_min_30",
              "has_ann_text_30"):
        f[c] = np.nan
    ev = scored.dropna(subset=["score"]).sort_values(["symbol", "date"])
    groups = {s: (g["date"].to_numpy(dtype="datetime64[ns]"), g["score"].to_numpy(dtype=float))
              for s, g in ev.groupby("symbol", sort=False)}
    day = np.timedelta64(1, "D")
    out = {c: np.full(len(f), np.nan) for c in f.columns[2:]}
    dates = f["date"].to_numpy(dtype="datetime64[ns]")
    for s, idx in f.reset_index(drop=True).groupby("symbol", sort=False).indices.items():
        t = dates[idx]
        if s not in groups:
            out["has_ann_text_30"][idx] = 0.0
            continue
        d, v = groups[s]
        csum = np.concatenate([[0.0], np.cumsum(v)])
        hi = np.searchsorted(d, t, side="left")  # announcements dated strictly before t
        for days, name in ((7, "ann_text_mean_7"), (30, "ann_text_mean_30"), (90, "ann_text_mean_90")):
            lo = np.searchsorted(d, t - days * day, side="left")  # dated on or after t - days
            n = hi - lo
            with np.errstate(invalid="ignore", divide="ignore"):
                out[name][idx] = np.where(n > 0, (csum[hi] - csum[lo]) / np.maximum(n, 1), np.nan)
            if days == 30:
                out["has_ann_text_30"][idx] = (n > 0).astype(float)
                last = np.where(n > 0, v[np.maximum(hi - 1, 0)], np.nan)
                out["ann_text_last_30"][idx] = last
                mins = np.full(len(idx), np.nan)
                for k in np.flatnonzero(n > 0):
                    mins[k] = v[lo[k]:hi[k]].min()
                out["ann_text_min_30"][idx] = mins
    for c, arr in out.items():
        f[c] = arr
    early = pd.to_datetime(f["date"]).dt.year < first_scored_year
    f.loc[early, list(out)] = np.nan
    return f


# ---------------------------------------------------------------------------- news


def news_check(vec: TfidfVectorizer | None, clf: LogisticRegression | None) -> dict:
    """Agreement with hand-labelled news headlines, if enough exist (reported only)."""
    path = data_path("processed") / NEWS_LABELS_FILE
    if not path.exists() or vec is None:
        return {"labelled": 0}
    df = pd.read_excel(path, sheet_name="Labels")
    df = df[df["Label"].isin(["Positive", "Negative", "Neutral"])]
    if len(df) < MIN_NEWS_LABELS:
        return {"labelled": len(df)}
    score = clf.predict_proba(vec.transform(df["Headline"].map(clean_title)))[:, 1] - 0.5
    pred = np.where(score > NEWS_THRESHOLD, "Positive", np.where(score < -NEWS_THRESHOLD, "Negative", "Neutral"))
    out = {"labelled": len(df), "macro_f1_text_model": f1_score(df["Label"], pred, average="macro")}
    news = pd.read_parquet(data_path("processed") / "news.parquet", columns=["id", "sentiment"])
    words = df.merge(news, on="id", how="left")["sentiment"].fillna("Neutral")
    out["macro_f1_word_list"] = f1_score(df["Label"], words, average="macro")
    return out


# --------------------------------------------------------------------------- build


def write_report(years: pd.DataFrame, scored: pd.DataFrame, news: dict, cfg: dict) -> None:
    labelled = scored["label"].notna()
    lines = [
        "# Test C2 text model: announcement titles with market-reaction labels",
        "",
        f"Generated {datetime.now():%Y-%m-%d %H:%M}. Reported only; the gate is the walk-forward comparison "
        "in announcement_text_experiment_h*.md. Settings fixed in configs/fundamentals.yaml `announcement_text` "
        "before running.",
        "",
        f"- Announcements: {len(scored):,}; with a reaction label: {int(labelled.sum()):,} "
        f"(share beating the median: {scored.loc[labelled, 'label'].mean():.3f}); scored: {int(scored['score'].notna().sum()):,}.",
        "- Each year is scored by a model fitted only on announcements whose 5-session window ended by the "
        "last session of the year before.",
        "- Type only = logistic regression on Test C's event type alone; the gap shows what the words add.",
        "",
        "## Out-of-sample AUC on reaction labels, per year",
        "",
        years.to_markdown(index=False, floatfmt=".4f") if len(years) else "(no year scored)",
        "",
    ]
    if len(years):
        lines += [f"Mean over years: text {years['auc_text'].mean():.4f}, type only {years['auc_type_only'].mean():.4f}.", ""]
    lines += ["## Hand-labelled news headlines", ""]
    if "macro_f1_text_model" in news:
        lines += [f"{news['labelled']} headlines. Macro-F1: text model {news['macro_f1_text_model']:.3f} "
                  f"(score > {NEWS_THRESHOLD} Positive, < -{NEWS_THRESHOLD} Negative), word list "
                  f"{news['macro_f1_word_list']:.3f}. News is a different kind of text from announcement titles.", ""]
    else:
        lines += [f"Not done: {news['labelled']} headlines labelled, {MIN_NEWS_LABELS} needed.", ""]
    path = PROJECT_ROOT / "reports" / REPORT_FILE
    path.write_text("\n".join(lines), encoding="utf-8")
    log.info("Wrote %s", path)


def build() -> pd.DataFrame:
    cfg = _cfg()
    processed = data_path("processed")
    h = cfg["reaction_horizon"]
    panel = pd.read_parquet(processed / FEATURES_FILE, columns=["symbol", "date", "in_universe", f"label_{h}"])
    panel["date"] = panel["date"].astype("datetime64[ns]")
    ann = pd.read_parquet(processed / ANNOUNCEMENTS_FILE)
    ann["date"] = ann["date"].astype("datetime64[ns]")
    eod = pd.read_parquet(processed / "eod_equities.parquet", columns=["symbol", "company_name"])
    names = name_words(eod)
    ann["title_clean"] = [clean_title(t, names.get(s, set())) for t, s in zip(ann["title"], ann["symbol"])]

    ann = reaction_labels(ann, panel, h)
    sessions = pd.Series(np.sort(panel["date"].unique()))
    scored, years = yearly_scores(ann, sessions, cfg)
    scored[["symbol", "date", "category", "type", "title", "title_clean", "label", "window_end", "score",
            "type_score"]].to_parquet(processed / SCORES_FILE, index=False)

    # The latest model (all labels so far) is only used for the news check in the report.
    final = scored[scored["label"].notna() & scored["window_end"].notna()]
    vec = clf = None
    if final["label"].nunique() == 2:
        vec, clf = text_model(cfg)
        clf.fit(vec.fit_transform(final["title_clean"]), final["label"].astype(int))
    write_report(years, scored, news_check(vec, clf), cfg)

    feats = daily_features(panel[["symbol", "date"]], scored, cfg["first_scored_year"])
    feats.to_parquet(processed / OUTPUT_FILE, index=False)
    uni = panel["in_universe"].fillna(False).astype(bool).to_numpy()
    share = feats.loc[uni, "has_ann_text_30"].groupby(feats.loc[uni, "date"].dt.year).mean().round(2)
    log.info("Share of universe rows with a scored announcement in the last 30 days, by year: %s", share.to_dict())
    log.info("Wrote %s (%d rows)", processed / OUTPUT_FILE, len(feats))
    return feats


def main() -> None:
    build()


if __name__ == "__main__":
    main()
