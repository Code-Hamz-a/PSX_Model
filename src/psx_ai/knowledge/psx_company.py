"""Parse a PSX company page (https://dps.psx.com.pk/company/<SYMBOL>).

Sections used: company profile (description, key people, address, website, registrar,
auditor, fiscal year end), equity profile (market cap, shares, free float), announcements
(financial results, board meetings, others), financials (annual and quarterly sales,
profit after tax, EPS) and ratios.

Financials on the page are "powered by Capital Stake" and may be standardised; the
issuer's own reports remain the authoritative source.
"""

from __future__ import annotations

import html
import re

BASE_URL = "https://dps.psx.com.pk"


def clean_text(fragment: str) -> str:
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", fragment, flags=re.S | re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t).strip()


def parse_number(value: str) -> float | None:
    """'1,290,321.5' -> 1290321.5, '(18.71)' -> -18.71, '15.00%' -> 15.0, '' -> None."""
    v = clean_text(value).replace(",", "").replace("%", "").strip()
    if not v or v in {"-", "N/A"}:
        return None
    neg = v.startswith("(") and v.endswith(")")
    try:
        x = float(v.strip("()"))
    except ValueError:
        return None
    return -x if neg else x


def _section(page: str, start_marker: str, end_marker: str | None = None) -> str:
    i = page.find(start_marker)
    if i < 0:
        return ""
    j = page.find(end_marker, i + len(start_marker)) if end_marker else -1
    return page[i:j] if j > 0 else page[i:]


def _panels(section: str) -> dict[str, str]:
    """Tab panels (<div class="tabs__panel" data-name="...">) of a section, by name."""
    marks = list(re.finditer(r'<div class="tabs__panel" data-name="([^"]+)">', section))
    return {
        m.group(1): section[m.end(): marks[k + 1].start() if k + 1 < len(marks) else len(section)]
        for k, m in enumerate(marks)
    }


def _table(fragment: str) -> tuple[list[str], list[list[str]]]:
    """(header cells, body rows) of the first table in `fragment`, as raw HTML cells."""
    head = [clean_text(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", fragment, flags=re.S)]
    body = fragment[fragment.find("tbl__body"):] if "tbl__body" in fragment else fragment
    rows = [re.findall(r"<td[^>]*>(.*?)</td>", r, flags=re.S) for r in re.findall(r"<tr>(.*?)</tr>", body, flags=re.S)]
    return head, [r for r in rows if r]


def _period_table(fragment: str) -> dict[str, dict[str, float | None]]:
    """Metric rows x period columns -> {period: {metric: value}}."""
    head, rows = _table(fragment)
    periods = head[1:]
    out: dict[str, dict[str, float | None]] = {p: {} for p in periods}
    for r in rows:
        metric = clean_text(r[0])
        for p, cell in zip(periods, r[1:]):
            out[p][metric] = parse_number(cell)
    return out


def parse_company_page(page: str) -> dict:
    profile_html = _section(page, 'class="company__profile"', 'id="equity"')
    items = dict(
        (clean_text(k).upper(), clean_text(v))
        # Heading text has no tags; [^<]* stops a heading without a <p> (KEY PEOPLE has a
        # table) from swallowing the next item.
        for k, v in re.findall(r'<div class="item__head">([^<]*)</div>\s*<p>(.*?)</p>', profile_html, flags=re.S)
    )
    people_html = _section(profile_html, "profile__item--people", "</table>")
    people = [
        {"name": clean_text(n), "role": clean_text(r)}
        for n, r in re.findall(r"<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*</tr>", people_html, flags=re.S)
    ]

    equity_html = _section(page, 'id="equity"', 'id="announcements"')
    stats = [
        (clean_text(k), parse_number(v))
        for k, v in re.findall(r'<div class="stats_label">(.*?)</div>\s*<div class="stats_value">(.*?)</div>', equity_html, flags=re.S)
    ]
    equity = {}
    for label, value in stats:
        if label.startswith("Market Cap"):
            equity["market_cap_thousands"] = value
        elif label == "Shares":
            equity["shares"] = value
        elif label == "Free Float":
            equity["free_float_pct" if "free_float_shares" in equity else "free_float_shares"] = value

    announcements = []
    for category, panel in _panels(_section(page, 'id="announcementsTab"', 'class="company__financials"')).items():
        _, rows = _table(panel)
        for r in rows:
            if len(r) < 2:
                continue
            pdf = re.search(r'href="(/download/document/[^"]+\.pdf)"', r[2] if len(r) > 2 else "")
            announcements.append({
                "category": category, "date": clean_text(r[0]), "title": clean_text(r[1]),
                "pdf_url": BASE_URL + pdf.group(1) if pdf else None,
            })

    fin_panels = _panels(_section(page, 'class="company__financials"', 'class="company__ratios"'))
    financials = {name.lower(): _period_table(panel) for name, panel in fin_panels.items()}
    ratios = _period_table(_section(page, 'class="company__ratios"', "</table>"))

    return {
        "profile": {
            "description": items.get("BUSINESS DESCRIPTION"),
            "key_people": people,
            "address": items.get("ADDRESS"),
            "website": items.get("WEBSITE"),
            "registrar": items.get("REGISTRAR"),
            "auditor": items.get("AUDITOR"),
            "fiscal_year_end": items.get("FISCAL YEAR END"),
        },
        "equity": equity,
        "financials": financials,
        "ratios": ratios,
        "announcements": announcements,
    }
