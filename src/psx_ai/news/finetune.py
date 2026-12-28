"""Fine-tune FinBERT on our own headline labels (Phase 7b) and test it against the word list.

The labels are Hamza Arif's: 460 headlines in data/processed/news_labels_batch1.xlsx, labelled
for Pakistan's economy / PSX, by his own judgement (after review he kept all first-pass labels;
the Guide sheet's rules R0-R13 were suggestions only). Settings and the pass
rule are fixed in configs/data.yaml (news.sentiment.finetune) before any run.

How the test works:
- 5-fold cross-validation (StratifiedGroupKFold): every headline is scored once by a model that
  never saw it, and repeated templates stay in one fold.
- Three methods are scored on the same headlines: the news page's word list, FinBERT as-is, and
  FinBERT fine-tuned on the other folds.
- Pass: fine-tuned macro-F1 at least min_f1_gain above the word list (pooled over folds) and
  higher than the word list in at least min_folds_better folds. Only then is a final model
  trained on all headlines and saved for the news page.

Runs on Colab (GPU); the laptop exports the bundle. Usage::

    python -m psx_ai.news.finetune export                 # laptop: dist/colab_finbert.zip
    python -m psx_ai.news.finetune run [--smoke]          # Colab: folds, report, final model
"""

from __future__ import annotations

import argparse
import json
import math
import re
import zipfile
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from psx_ai.config import PROJECT_ROOT, data_path, load_config
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

LABELS = ["Positive", "Neutral", "Negative"]
CSV_FILE = "news_labels_pk.csv"
NOTEBOOK = "notebooks/finbert_finetune_colab.ipynb"
BUNDLE = PROJECT_ROOT / "dist" / "colab_finbert.zip"
REPORT = "news_finbert_finetune.md"
WEEKDAYS = r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b"


def cfg() -> dict:
    return load_config("data")["news"]["sentiment"]


def group_key(title: str) -> str:
    """Headline template: lower case, digits as '#', weekday names dropped, spaces squeezed."""
    t = re.sub(r"\d+([.,]\d+)*", "#", title.lower())
    t = re.sub(WEEKDAYS, "", t)
    return re.sub(r"\s+", " ", t).strip()


def load_labels(xlsx: Path) -> pd.DataFrame:
    """The labelled headlines; every row must carry one of the three labels."""
    raw = pd.read_excel(xlsx, sheet_name="Labels")
    df = pd.DataFrame({"id": raw["id"], "title": raw["Headline"].astype(str).str.strip(),
                       "source": raw["Source"], "date": raw["Date"],
                       "label": raw["Label"].astype(str).str.strip()})
    bad = df[~df["label"].isin(LABELS)]
    if len(bad):
        raise ValueError(f"{len(bad)} headlines without a valid label, e.g. row #{bad.index[0] + 1}")
    if df["id"].duplicated().any():
        raise ValueError("duplicate ids in the labels file")
    return df


def review_left(xlsx: Path) -> int:
    """Rows on the 'Dobara dekhein' sheet whose label still differs from the rule (information only)."""
    try:
        sheet = pd.read_excel(xlsx, sheet_name="Dobara dekhein")
    except ValueError:
        return 0
    now = pd.read_excel(xlsx, sheet_name="Labels").set_index("#")["Label"].astype(str).str.strip()
    return int((now.reindex(sheet["#"]).to_numpy() != sheet["Rule ke hisaab se"].to_numpy()).sum())


def make_folds(df: pd.DataFrame, n_folds: int, seed: int) -> np.ndarray:
    from sklearn.model_selection import StratifiedGroupKFold

    folds = np.full(len(df), -1)
    splitter = StratifiedGroupKFold(n_splits=n_folds, shuffle=True, random_state=seed)
    for k, (_, test) in enumerate(splitter.split(df, df["label"], df["title"].map(group_key))):
        folds[test] = k
    return folds


def word_list(titles: list[str]) -> list[str]:
    from psx_ai.news.feeds import tag

    return [tag({"title": t, "summary": ""}, set())["sentiment"] for t in titles]


# ---------------------------------------------------------------- export (laptop)

def export(out: Path = BUNDLE) -> Path:
    from psx_ai.dl.export import _code_files

    c = cfg()["finetune"]
    xlsx = data_path("processed") / c["labels_xlsx"]
    df = load_labels(xlsx)
    csv = data_path("processed") / CSV_FILE
    df.to_csv(csv, index=False, encoding="utf-8")
    left = review_left(xlsx)
    log.info("%d headlines %s; %d review rows still differ from the rules (kept as labelled)",
             len(df), df["label"].value_counts().to_dict(), left)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in dict.fromkeys([*_code_files(), PROJECT_ROOT / NOTEBOOK, csv]):
            zf.write(f, f.relative_to(PROJECT_ROOT).as_posix())
    log.info("Wrote %s (%.1f MB). Upload it to Google Drive > PSX_AI/", out, out.stat().st_size / 1e6)
    return out


# ---------------------------------------------------------------- model (Colab)

def _load_base(name: str, device: str):
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(name)
    model = AutoModelForSequenceClassification.from_pretrained(name).to(device)
    # Our labels map onto FinBERT's own positive / neutral / negative outputs.
    label2id = {k.lower(): int(v) for k, v in model.config.label2id.items()}
    ids = {lab: label2id[lab.lower()] for lab in LABELS}
    return tok, model, ids


def predict(tok, model, titles: list[str], max_length: int, device: str, batch: int = 64) -> list[str]:
    import torch

    id2label = {int(k): v.capitalize() for k, v in model.config.id2label.items()}
    model.eval()
    out = []
    for i in range(0, len(titles), batch):
        enc = tok(titles[i: i + batch], padding=True, truncation=True, max_length=max_length, return_tensors="pt").to(device)
        with torch.no_grad():
            out += [id2label[int(j)] for j in model(**enc).logits.argmax(-1).cpu()]
    return out


def train(titles: list[str], labels: list[str], c: dict, device: str, seed: int):
    """Fine-tune a fresh copy of the base model with the fixed settings."""
    import torch

    torch.manual_seed(seed)
    np.random.seed(seed)
    tok, model, ids = _load_base(c["base_model"], device)
    y = torch.tensor([ids[lab] for lab in labels])
    counts = torch.bincount(y, minlength=len(LABELS)).float()
    weights = None
    if c.get("class_weights") == "balanced":
        weights = (len(y) / (len(LABELS) * counts.clamp(min=1))).to(device)
    loss_fn = torch.nn.CrossEntropyLoss(weight=weights)
    opt = torch.optim.AdamW(model.parameters(), lr=c["learning_rate"], weight_decay=c["weight_decay"])
    bs = c["batch_size"]
    steps = c["epochs"] * math.ceil(len(titles) / bs)
    warm = max(1, int(steps * c["warmup_ratio"]))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warm if s < warm else max(0.0, (steps - s) / max(1, steps - warm)))
    gen = torch.Generator().manual_seed(seed)
    model.train()
    for epoch in range(c["epochs"]):
        order = torch.randperm(len(titles), generator=gen).tolist()
        total = 0.0
        for i in range(0, len(order), bs):
            idx = order[i: i + bs]
            enc = tok([titles[j] for j in idx], padding=True, truncation=True, max_length=c["max_length"],
                      return_tensors="pt").to(device)
            loss = loss_fn(model(**enc).logits, y[idx].to(device))
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            total += loss.item() * len(idx)
        log.info("  epoch %d/%d loss %.4f", epoch + 1, c["epochs"], total / len(titles))
    return tok, model


# ---------------------------------------------------------------- the test (Colab)

def _settings(smoke: bool) -> dict:
    c = dict(cfg()["finetune"])
    if smoke:
        c.update(folds=2, epochs=1)
    return c


def fingerprint(csv: Path, c: dict) -> str:
    """Labels file + settings: a resumed run must use exactly the same of both."""
    import hashlib

    h = hashlib.sha256(csv.read_bytes())
    h.update(json.dumps(c, sort_keys=True).encode())
    return h.hexdigest()[:16]


def run(out_root: Path, csv: Path, smoke: bool = False, device: str | None = None,
        base_model: str | None = None) -> dict:
    """Cross-validated test (resumable: finished folds are kept), report, final model if it passes."""
    import torch

    device = device or ("cuda" if torch.cuda.is_available() else "cpu")
    c = _settings(smoke)
    if base_model:
        c["base_model"] = base_model
    df = pd.read_csv(csv)
    if smoke:
        df = df.groupby("label").head(12).reset_index(drop=True)
    df["fold"] = make_folds(df, c["folds"], c["seed"])
    tag = "_smoke" if smoke else ""
    fold_dir = out_root / "runs" / f"finbert_pk{tag}" / "folds"
    fold_dir.mkdir(parents=True, exist_ok=True)
    stamp, fp = fold_dir.parent / "fingerprint.txt", fingerprint(csv, c)
    if stamp.exists() and stamp.read_text().strip() != fp:
        raise SystemExit(f"{fold_dir.parent} holds a run with other labels or settings. Delete that folder "
                         "to start this run fresh (finished folds of the old run cannot be reused).")
    stamp.write_text(fp)
    log.info("%d headlines, %d folds, device %s", len(df), c["folds"], device)

    base_file = fold_dir.parent / "baselines.csv"
    if base_file.exists():
        base = pd.read_csv(base_file)
    else:
        tok, model, _ = _load_base(c["base_model"], device)
        base = pd.DataFrame({"id": df["id"], "pred_words": word_list(df["title"].tolist()),
                             "pred_asis": predict(tok, model, df["title"].tolist(), c["max_length"], device)})
        base.to_csv(base_file, index=False)
        del model

    for k in range(c["folds"]):
        f = fold_dir / f"fold_{k}.csv"
        if f.exists():
            log.info("Fold %d done earlier, kept", k)
            continue
        tr, te = df[df["fold"] != k], df[df["fold"] == k]
        log.info("Fold %d: train %d, test %d", k, len(tr), len(te))
        tok, model = train(tr["title"].tolist(), tr["label"].tolist(), c, device, c["seed"] + k)
        pd.DataFrame({"id": te["id"], "fold": k,
                      "pred_tuned": predict(tok, model, te["title"].tolist(), c["max_length"], device)}).to_csv(f, index=False)
        del model
        if device == "cuda":
            torch.cuda.empty_cache()

    tuned = pd.concat([pd.read_csv(fold_dir / f"fold_{k}.csv") for k in range(c["folds"])])
    res = df.merge(base, on="id").merge(tuned.drop(columns="fold"), on="id")
    result = evaluate(res, c)
    write_report(res, result, c, out_root / "reports" / (REPORT.replace(".md", f"{tag}.md")), smoke)

    if result["passed"]:
        model_dir = out_root / c["output_dir"]
        model_dir = model_dir.with_name(model_dir.name + tag)
        log.info("Passed: training the final model on all %d headlines -> %s", len(df), model_dir)
        tok, model = train(df["title"].tolist(), df["label"].tolist(), c, device, c["seed"])
        model.save_pretrained(model_dir)
        tok.save_pretrained(model_dir)
        (model_dir / "stocknova_meta.json").write_text(json.dumps({
            "trained": f"{datetime.now():%Y-%m-%d %H:%M}", "headlines": len(df),
            "labels": df["label"].value_counts().to_dict(), "cv": result["pooled"],
            "rule": "Pakistan economy / PSX, labeller's own judgement"}, indent=2), encoding="utf-8")
    else:
        log.info("Not passed: no model saved; the news page keeps the word list")
    return result


def evaluate(res: pd.DataFrame, c: dict) -> dict:
    from sklearn.metrics import accuracy_score, f1_score

    def scores(d: pd.DataFrame) -> dict:
        return {m: {"macro_f1": f1_score(d["label"], d[f"pred_{m}"], labels=LABELS, average="macro", zero_division=0),
                    "accuracy": accuracy_score(d["label"], d[f"pred_{m}"])}
                for m in ("words", "asis", "tuned")}

    pooled = scores(res)
    per_fold = {int(k): scores(g) for k, g in res.groupby("fold")}
    gain = pooled["tuned"]["macro_f1"] - pooled["words"]["macro_f1"]
    better = sum(s["tuned"]["macro_f1"] > s["words"]["macro_f1"] for s in per_fold.values())
    min_gain = cfg()["min_f1_gain"]
    need = min(c["min_folds_better"], len(per_fold))
    passed = gain >= min_gain and better >= need
    log.info("Macro-F1: word list %.3f, FinBERT as-is %.3f, fine-tuned %.3f (gain %+.3f, better in %d of %d folds) -> %s",
             pooled["words"]["macro_f1"], pooled["asis"]["macro_f1"], pooled["tuned"]["macro_f1"], gain, better,
             len(per_fold), "PASSED" if passed else "not passed")
    return {"pooled": pooled, "per_fold": per_fold, "gain": gain, "folds_better": better, "folds_needed": need,
            "min_gain": min_gain, "passed": passed}


NAMES = {"words": "Word list (news page now)", "asis": "FinBERT as-is", "tuned": "FinBERT fine-tuned"}


def write_report(res: pd.DataFrame, r: dict, c: dict, path: Path, smoke: bool) -> None:
    from sklearn.metrics import confusion_matrix

    path.parent.mkdir(parents=True, exist_ok=True)
    pooled = pd.DataFrame({NAMES[m]: v for m, v in r["pooled"].items()}).T
    folds = pd.DataFrame({f"fold {k}": {NAMES[m]: v[m]["macro_f1"] for m in v} for k, v in r["per_fold"].items()})
    lines = [f"# FinBERT fine-tuned on our headline labels{' (SMOKE TEST: meaningless)' if smoke else ''}", "",
             (f"Generated {datetime.now():%Y-%m-%d %H:%M}. {len(res)} headlines labelled by Hamza Arif for "
             "Pakistan's economy / PSX, by his own judgement (first-pass labels kept after review). Settings and "
             "pass rule fixed in configs/data.yaml "
             "(news.sentiment.finetune) before the run."), "",
             f"Labels: {res['label'].value_counts().to_dict()}", "",
             (f"Settings: base {c['base_model']}, {c['folds']} folds (StratifiedGroupKFold, seed {c['seed']}), "
             f"{c['epochs']} epochs, lr {c['learning_rate']}, batch {c['batch_size']}, max length {c['max_length']}, "
             f"weight decay {c['weight_decay']}, warm-up {c['warmup_ratio']}, class weights {c['class_weights']}."), "",
             "## Result (every headline scored by a model that did not see it)", "",
             pooled.to_markdown(floatfmt=".3f"), "",
             "Macro-F1 per fold:", "", folds.to_markdown(floatfmt=".3f"), "",
             (f"Pass rule: fine-tuned macro-F1 at least {r['min_gain']:.2f} above the word list, and higher in at least "
             f"{r['folds_needed']} of {len(r['per_fold'])} folds."), "",
             (f"**Gain {r['gain']:+.3f}; better in {r['folds_better']} of {len(r['per_fold'])} folds. "
             f"Decision: {'PASSED: final model trained on all headlines' if r['passed'] else 'not passed: the news page keeps the word list'}.**"), ""]
    for m in ("words", "asis", "tuned"):
        cm = pd.DataFrame(confusion_matrix(res["label"], res[f"pred_{m}"], labels=LABELS),
                          index=[f"true {x}" for x in LABELS], columns=[f"pred {x}" for x in LABELS])
        lines += [f"## {NAMES[m]}: confusion matrix", "", cm.to_markdown(), ""]
    wrong = res[res["pred_tuned"] != res["label"]][["title", "label", "pred_tuned", "pred_words"]]
    lines += [f"## Headlines the fine-tuned model got wrong ({len(wrong)})", "",
              wrong.rename(columns={"pred_tuned": "fine-tuned", "pred_words": "word list"}).to_markdown(index=False), ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    log.info("Report: %s", path)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export", help="laptop: write dist/colab_finbert.zip")
    e.add_argument("--out", type=Path, default=BUNDLE)
    r = sub.add_parser("run", help="Colab: cross-validated test, report, final model if it passes")
    r.add_argument("--output-dir", type=Path, default=PROJECT_ROOT)
    r.add_argument("--labels", type=Path, default=None, help=f"default data/processed/{CSV_FILE}")
    r.add_argument("--smoke", action="store_true", help="2 folds, 1 epoch, 36 headlines: checks the code only")
    r.add_argument("--device", default=None)
    r.add_argument("--base-model", default=None, help="local copy of the base model (default: from the config)")
    a = p.parse_args()
    if a.cmd == "export":
        export(a.out)
    else:
        run(a.output_dir, a.labels or data_path("processed") / CSV_FILE, a.smoke, a.device, a.base_model)


if __name__ == "__main__":
    main()
