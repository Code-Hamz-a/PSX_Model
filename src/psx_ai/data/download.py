"""Download PSX daily market summary files into ``data/raw``.

Raw files are saved exactly as PSX serves them and are never modified:

    data/raw/psx/market_summary/<YYYY>/<YYYY-MM-DD>.Z

The download is resumable: dates already on disk are skipped, and dates for which
PSX has no file (weekends are skipped up front; holidays return 404) are recorded in
``_no_file_dates.txt`` so they are not requested again.

Usage::

    psx-download                         # from configs start_date until today
    psx-download --start 2024-01-01
    psx-download --start 2026-10-01 --end 2026-10-15
"""

from __future__ import annotations

import argparse
import time
from datetime import date, timedelta
from pathlib import Path

import requests

from psx_ai.config import data_path, load_config
from psx_ai.data.parsers import is_valid_archive
from psx_ai.logging_utils import get_logger

log = get_logger(__name__)

# A missing file this recent may simply not be published yet, so retry it next run.
RECENT_DAYS = 7


def market_summary_dir() -> Path:
    path = data_path("raw") / "psx" / "market_summary"
    path.mkdir(parents=True, exist_ok=True)
    return path


def raw_file_path(day: date) -> Path:
    return market_summary_dir() / f"{day:%Y}" / f"{day:%Y-%m-%d}.Z"


def _no_file_log() -> Path:
    return market_summary_dir() / "_no_file_dates.txt"


def load_no_file_dates() -> set[str]:
    path = _no_file_log()
    return set(path.read_text().split()) if path.exists() else set()


def record_no_file_date(day: date) -> None:
    with open(_no_file_log(), "a", encoding="utf-8") as f:
        f.write(f"{day:%Y-%m-%d}\n")


def trading_day_candidates(start: date, end: date) -> list[date]:
    """All weekdays between start and end (inclusive). Holidays are discovered via 404."""
    days, day = [], start
    while day <= end:
        if day.weekday() < 5:
            days.append(day)
        day += timedelta(days=1)
    return days


def fetch(session: requests.Session, url: str, timeout: float, max_retries: int) -> bytes | None:
    """Return file bytes, or None if PSX has no file for that date."""
    for attempt in range(1, max_retries + 1):
        try:
            resp = session.get(url, timeout=timeout)
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            # PSX answers some missing dates with an HTML page instead of a 404.
            return resp.content if is_valid_archive(resp.content) else None
        except requests.RequestException as exc:
            wait = 2**attempt
            log.warning("Attempt %d/%d failed for %s: %s (retry in %ds)",
                        attempt, max_retries, url, exc, wait)
            time.sleep(wait)
    raise RuntimeError(f"Giving up on {url} after {max_retries} attempts")


def download_market_summaries(start: date, end: date) -> dict[str, int]:
    cfg = load_config("data")["psx"]
    session = requests.Session()
    session.headers["User-Agent"] = cfg["user_agent"]

    no_file = load_no_file_dates()
    stats = {"downloaded": 0, "skipped": 0, "no_file": 0}
    recent_cutoff = date.today() - timedelta(days=RECENT_DAYS)

    for day in trading_day_candidates(start, end):
        key = f"{day:%Y-%m-%d}"
        target = raw_file_path(day)
        if target.exists() or key in no_file:
            stats["skipped"] += 1
            continue

        url = cfg["market_summary_url"].format(date=key)
        payload = fetch(session, url, cfg["timeout_seconds"], cfg["max_retries"])
        if payload is None:
            stats["no_file"] += 1
            if day < recent_cutoff:
                record_no_file_date(day)
            log.info("%s: no file (holiday or not published)", key)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_suffix(".part")
            tmp.write_bytes(payload)
            tmp.replace(target)  # atomic: never leave half-written files
            stats["downloaded"] += 1
            log.info("%s: saved %s (%d KB)", key, target.name, len(payload) // 1024)

        time.sleep(cfg["request_delay_seconds"])

    log.info("Done: %s", stats)
    return stats


def main() -> None:
    cfg = load_config("data")["psx"]
    parser = argparse.ArgumentParser(description="Download PSX daily market summary files")
    parser.add_argument("--start", type=date.fromisoformat,
                        default=date.fromisoformat(cfg["start_date"]))
    parser.add_argument("--end", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    download_market_summaries(args.start, args.end)


if __name__ == "__main__":
    main()
