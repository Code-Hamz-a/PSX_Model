# StockNova: AI-Powered PSX Assistant

Prediction platform for the Pakistan Stock Exchange (PSX): data pipeline, machine learning,
deep learning and NLP models, and a dashboard that serves their output.

> Research project. Predictions are not investment advice.

## Project structure

```
PSX_Project/
├── configs/                 YAML config (paths, data sources, model params)
├── data/                    NOT in git; rebuilt by the pipeline
│   ├── raw/                 files exactly as downloaded (never edited)
│   ├── interim/             parsed but uncleaned tables
│   ├── processed/           clean, model-ready datasets
│   └── external/            third-party data (macro, news, manual downloads)
├── docs/                    setup guides and design notes
├── frontend/                dashboard UI
├── models/                  trained model artifacts (NOT in git)
├── notebooks/               exploration only; reusable code goes in src/
├── reports/figures/         charts and backtest reports
├── src/psx_ai/
│   ├── config.py            paths + config loading
│   ├── data/                download, parse, build datasets
│   ├── features/            technical / fundamental / sentiment features
│   ├── models/              LightGBM baseline, deep learning, NLP
│   ├── evaluation/          walk-forward validation, backtesting
│   └── api/                 FastAPI service for the dashboard
└── tests/
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -e ".[dev,ml]"
```

## Data pipeline

```bash
psx-download                    # PSX daily market summaries, 2014 -> today (resumable)
psx-build-dataset               # -> data/processed/eod_equities.parquet
pytest                          # run tests
```

`psx-download` can be re-run any time; it only fetches dates that are missing.

### Data sources

| Data | Source | Coverage |
|---|---|---|
| Daily OHLCV, all symbols | PSX market summary (`dps.psx.com.pk/download/mkt_summary/<date>.Z`) | 2014 to today |
| Pre-2014 prices, KSE-100 history | Investing.com / Kaggle (manual, into `data/external/`) | planned |
| Payouts, financial reports | PSX company pages | planned |
| Macro (policy rate, USD/PKR, CPI) | SBP EasyData, PBS | planned |
| News | Business Recorder, Dawn, PSX announcements | planned |

### Pipeline outputs

| File | Contents |
|---|---|
| `data/processed/eod_equities.parquet` | one row per (symbol, date): raw OHLCV, `ldcp`, XD/XB/XR flags, `traded`, `adj_factor`, `adj_open/high/low/close` |
| `data/processed/corporate_actions.parquet` | detected dividend / bonus / right / split events |
| `data/processed/symbols.parquet` | symbol master incl. delisted symbols (sector, first/last date, liquidity) |
| `reports/data_quality.md` | coverage, missing PSX files, bad prices, extreme returns |

**Use `adj_*` prices for returns and model features**; raw prices are what was quoted.

### Corporate-action adjustment

On an ex-date PSX publishes an adjusted LDCP (e.g. OGDC closed 315.91, Rs 6 dividend,
next LDCP 309.91). The factor `ldcp_t / close_(t-1)` is applied backwards to all earlier
prices (multiplicative, CRSP-style), so no external payouts table is needed.
See [adjustments.py](src/psx_ai/data/adjustments.py).

Known data gaps: PSX is missing files for some real trading sessions (mostly 2015-2016).
Rows right after such a gap are flagged `adj_event = "missing_session"`.

## Model pipeline (Phase 2)

```bash
psx-build-features              # -> data/processed/features.parquet (universe, features, labels)
psx-train                       # walk-forward eval + backtest + final models -> reports/model_baseline.md
psx-predict                     # latest BUY/HOLD/SELL -> data/processed/predictions_latest.parquet
```

Daily routine after market close (files appear on the PSX portal in the evening):

```bash
psx-daily              # download -> dataset -> features -> predictions (~3 min)
psx-daily --retrain    # same, plus walk-forward evaluation and retraining (~8 min); weekly/monthly
```

- Target: probability a stock beats the median of the liquid universe over 5 / 20 sessions.
- Live signals: 50/50 ensemble of LightGBM and the LSTM (falls back to LightGBM alone if the
  LSTM is missing or older than 60 days; see `live` in configs/model.yaml). Every run is also
  saved to `data/processed/prediction_log/<date>.parquet` to measure live performance later.
- `psx-evaluate-ensemble` recomputes the ensemble's walk-forward results after retraining.
- Validation: expanding-window walk-forward by year with an embargo gap; see
  [walk_forward.py](src/psx_ai/evaluation/walk_forward.py).
- Settings: [configs/model.yaml](configs/model.yaml).

## Dashboard (Phase 3)

Two processes, in two terminals:

```bash
# 1. API (FastAPI) -> http://127.0.0.1:8010, interactive docs at /docs
#    (8000 is left free for the HRMS project; change with the PSX_API_PORT env variable)
.venv\Scripts\psx-api

# 2. Frontend (React + Vite) -> http://localhost:5173
cd frontend
npm install        # first time only
npm run dev
```

The API reads the parquet/model files produced by the pipeline and reloads them when they
change, so after the daily pipeline run just refresh the browser.

| Endpoint | Used by |
|---|---|
| `GET /api/overview` | dashboard stat cards |
| `GET /api/index/history?range=1Y` | market index chart |
| `GET /api/movers` | market movers |
| `GET /api/symbols?q=` | search, all listed companies |
| `GET /api/stocks/{symbol}` and `/history` | stock details |
| `GET /api/predictions?horizon=5&signal=BUY` | AI recommendations |
| `GET /api/model/performance` | model performance |
| `GET /api/screener` | stock screener, heat map, virtual portfolio prices |
| `GET /api/sectors` | sectors performance (median stock return, market cap, 30-session trend per sector) |
| `GET /api/dividends` | Top Dividends: 12-month yield, 5-year record and AI signals of dividend-paying companies |
| `GET /api/news?category=PSX` | News & Research: RSS business news (Dawn, Business Recorder), tagged by category, ticker, sector and word-list sentiment |
| `GET /api/announcements?symbols=OGDC,LUCK` | PSX company announcements / filings (PDF links) from the knowledge base |
| `POST /api/chat` | AI chatbot: answers from our own data (picks, market, sectors, companies) in English or Roman Urdu; other questions go to the local LLM (Ollama) if running |
| `GET /api/market/breadth?range=3M` | market overview breadth chart |

Frontend structure: `src/api` (types + React Query hooks), `src/components` (layout, charts,
UI), `src/pages` (one file per page), `src/nav.tsx` (sidebar; pages not built yet show which
phase delivers them).

Machine notes: `cmd.exe` is disabled on the development laptop, so `frontend/.npmrc` runs npm
scripts through PowerShell, and `vite.config.ts` has a small workaround for `vite build` not
exiting on Windows + Node 24.

## Deep learning (Phase 4, Google Colab GPU)

LSTM and Transformer sequence models (last 60 sessions of features per stock) are trained on
the same walk-forward folds and targets as LightGBM, on a Colab GPU:

```bash
psx-export-colab                  # -> dist/colab_bundle.zip, upload to Google Drive/PSX_AI
# in Colab: notebooks/train_dl_colab.ipynb (resumable; results saved to Drive)
psx-train-dl --arch lstm --smoke  # local end-to-end check on CPU (a few minutes)
```

Step-by-step guide: [docs/colab_training.md](docs/colab_training.md). Code: [src/psx_ai/dl/](src/psx_ai/dl/),
settings: [configs/dl.yaml](configs/dl.yaml). Results appear on the dashboard's Model Performance
page next to LightGBM, plus `reports/model_comparison.md` (LightGBM vs DL vs ensemble).

## Company knowledge base (step towards the AI chat bot)

```bash
psx-build-knowledge                # download PSX company pages, parse, write knowledge cards
psx-build-knowledge --cards-only   # refresh cards with the latest prices and signals
```

For every active company: business description, key people, auditor, fiscal year end,
market cap and free float, 4 years + 4 quarters of sales / profit / EPS, ratios, recent PSX
announcements (with PDF links), our market data, dividend history (estimated from PSX price
adjustments) and the AI signal. Outputs: `data/processed/knowledge/companies/<SYMBOL>.json`
and `data/processed/knowledge/cards/<SYMBOL>.md`. `psx-daily` refreshes the cards daily and
the pages weekly (`--retrain`).

Source: https://dps.psx.com.pk/company/<SYMBOL>. PSX Terms of Use apply and financials are
"powered by Capital Stake"; a public or commercial product needs a PSX data licence.

## News

```bash
psx-update-news                  # fetch RSS feeds into data/processed/news.parquet (also run by psx-daily)
```

Feeds are listed under `news` in configs/data.yaml. Only the headline, a short summary and the
link are stored. Sentiment is a simple finance word-list score for now; a trained NLP model is
Phase 5.

Watchlist, price alerts, notifications, profile and settings are stored in the browser
(localStorage); there are no user accounts yet. Alerts are checked against the latest daily close.

## Indices (KSE-100, KSE-30, KMI-30, All Share)

```bash
psx-update-indices               # official snapshot + constituents from dps.psx.com.pk, rebuild history
psx-update-indices --history-only
```

Official values come from the PSX indices page (run daily inside `psx-daily`, so a real
history builds up). PSX's historical index downloads are not accessible, so earlier history
is reconstructed: a free-float cap-weighted price index of today's constituents over our
daily prices (cash dividends lower it, bonus/rights/splits do not), anchored to the official
close. It is approximate (constituents and free floats change; index capping is ignored) and
the dashboard says so. Outputs: `data/processed/indices_official.parquet`,
`index_constituents.parquet`, `indices_history.parquet`.

## Roadmap

1. Data pipeline (done)
2. Features + LightGBM baseline with walk-forward backtest (done)
3. Dashboard connected to the model API (done: Dashboard, Stock Details, AI Recommendation,
   Model Performance, Watchlist, All Listed Companies)
3b. Market Overview, Stock Screener, Sectors, Heat Map, Technical Analysis, Virtual Portfolio
   (done; portfolio is paper trading stored in the browser)
4. Deep learning (LSTM / Transformer) on GPU (code ready; train on Colab)
5. NLP news sentiment
6. Intraday model
