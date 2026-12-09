"""Extract pre-IPO fundamentals from SEC EDGAR XBRL companyfacts API.

Reads data/01_sec_metadata.csv, fetches and caches
https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json in cache/xbrl/
(max 6 req/sec), applies strict anti-look-ahead date filters, computes
fundamentals in USD millions, flags rows missing ttm_rev_m or
shares_out_post_ipo_m, exports S-1 summary tables to
data/missing_xbrl_tables.md, and saves data/02_fundamentals.csv.
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CACHE_SEC_DIR = BASE_DIR / "cache" / "sec"
FILINGS_CACHE_DIR = CACHE_SEC_DIR / "filings"
CACHE_XBRL_DIR = BASE_DIR / "cache" / "xbrl"
INPUT_CSV = DATA_DIR / "01_sec_metadata.csv"
OUTPUT_CSV = DATA_DIR / "02_fundamentals.csv"
MISSING_TABLES_MD = DATA_DIR / "missing_xbrl_tables.md"

SEC_MIN_INTERVAL_SEC = 1.0 / 6.0  # Max 6 requests/sec
MAX_RETRIES = 5

REVENUE_TAGS = [
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "Revenues",
    "SalesRevenueNet",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
    "Revenue",
]
GROSS_PROFIT_TAGS = ["GrossProfit"]
COST_OF_REV_TAGS = ["CostOfRevenue", "CostOfGoodsAndServicesSold"]
RD_TAGS = [
    "ResearchAndDevelopmentExpense",
    "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost",
]
CAPEX_TAGS = ["PaymentsToAcquirePropertyPlantAndEquipment"]
OP_INC_TAGS = ["OperatingIncomeLoss"]
NET_INC_TAGS = ["NetIncomeLoss", "ProfitLoss"]
LT_DEBT_TAGS = ["LongTermDebtNoncurrent", "LongTermDebt"]
CURR_DEBT_TAGS = ["DebtCurrent"]
CASH_TAGS = [
    "CashAndCashEquivalentsAtCarryingValue",
    "CashCashEquivalentsAndShortTermInvestments",
]
SHARES_TAGS = [
    "EntityCommonStockSharesOutstanding",
    "CommonStockSharesOutstanding",
    "WeightedAverageNumberOfSharesOutstandingBasic",
]

FIN_TABLE_HEADING_RE = re.compile(
    r"(?:summary\s+(?:consolidated\s+)?financial\s+data|"
    r"selected\s+(?:consolidated\s+)?financial\s+data|"
    r"consolidated\s+statements?\s+of\s+operations)",
    re.IGNORECASE,
)


class SecClient:
    """Rate-limited SEC EDGAR HTTP client with exponential backoff on 429/503."""

    def __init__(self, user_agent: str) -> None:
        self.session = requests.Session()
        self.headers = {"User-Agent": user_agent}
        self._last_req = 0.0

    def get(self, url: str) -> requests.Response | None:
        for attempt in range(MAX_RETRIES):
            elapsed = time.monotonic() - self._last_req
            if elapsed < SEC_MIN_INTERVAL_SEC:
                time.sleep(SEC_MIN_INTERVAL_SEC - elapsed)

            try:
                resp = self.session.get(url, headers=self.headers, timeout=30)
                self._last_req = time.monotonic()
            except requests.RequestException as exc:
                self._last_req = time.monotonic()
                wait = min(30.0, 2.0 ** attempt)
                if attempt == MAX_RETRIES - 1:
                    print(f"[WARN] Request failed for {url}: {exc}")
                    return None
                time.sleep(wait)
                continue

            if resp.status_code == 404:
                return None
            if resp.status_code in (429, 503):
                wait = min(60.0, 2.0 ** (attempt + 1))
                time.sleep(wait)
                continue

            resp.raise_for_status()
            return resp

        return None


def load_companyfacts(cik: str, client: SecClient) -> dict[str, Any] | None:
    """Load or fetch SEC XBRL companyfacts JSON for CIK."""
    cache_path = CACHE_XBRL_DIR / f"CIK{cik}.json"
    if cache_path.exists():
        text = cache_path.read_text(encoding="utf-8")
        if text == "{}":
            return None
        return json.loads(text)

    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
    resp = client.get(url)
    if resp is None:
        cache_path.write_text("{}", encoding="utf-8")
        return None

    data = resp.json()
    with cache_path.open("w", encoding="utf-8") as f:
        json.dump(data, f)
    return data


def _iter_tag_facts(
    facts_root: dict[str, Any],
    tags: list[str],
    taxonomies: tuple[str, ...],
    unit_key: str,
) -> list[dict[str, Any]]:
    """Return raw fact dicts from the first taxonomy/tag that has entries."""
    for tax in taxonomies:
        tax_block = facts_root.get(tax) or {}
        for tag in tags:
            tag_block = tax_block.get(tag)
            if not tag_block:
                continue
            units = (tag_block.get("units") or {}).get(unit_key)
            if units:
                return units
    return []


def extract_annual_flow_series(
    facts_root: dict[str, Any],
    tags: list[str],
    cutoff_end_str: str,
) -> list[tuple[str, float]]:
    """Extract sorted (descending by end date) distinct full-year (350-380d) values <= cutoff_end_str."""
    for tax in ("us-gaap", "ifrs-full"):
        tax_block = facts_root.get(tax) or {}
        for tag in tags:
            units = ((tax_block.get(tag) or {}).get("units") or {}).get("USD")
            if not units:
                continue

            # Map end_date -> (filed_date, val) keeping earliest filing for each end_date
            by_end: dict[str, tuple[str, float]] = {}
            for fact in units:
                start = fact.get("start")
                end = fact.get("end")
                val = fact.get("val")
                filed = str(fact.get("filed") or "9999-12-31")
                if not start or not end or val is None:
                    continue
                if end > cutoff_end_str:
                    continue
                try:
                    dur = (
                        datetime.strptime(end, "%Y-%m-%d")
                        - datetime.strptime(start, "%Y-%m-%d")
                    ).days
                except ValueError:
                    continue
                if not (350 <= dur <= 380):
                    continue

                prev = by_end.get(end)
                if prev is None or filed < prev[0]:
                    by_end[end] = (filed, float(val))

            if by_end:
                # Sort descending by end date and ensure distinct fiscal years (~>=300d apart)
                sorted_items = sorted(by_end.items(), key=lambda x: x[0], reverse=True)
                distinct: list[tuple[str, float]] = []
                for end_str, (_, v) in sorted_items:
                    if not distinct:
                        distinct.append((end_str, v))
                    else:
                        last_dt = datetime.strptime(distinct[-1][0], "%Y-%m-%d")
                        cur_dt = datetime.strptime(end_str, "%Y-%m-%d")
                        if (last_dt - cur_dt).days >= 300:
                            distinct.append((end_str, v))
                return distinct
    return []


def extract_latest_instant(
    facts_root: dict[str, Any],
    tags: list[str],
    cutoff_end_str: str,
) -> float | None:
    """Extract most recent instant USD value with end <= cutoff_end_str."""
    for tax in ("us-gaap", "ifrs-full"):
        tax_block = facts_root.get(tax) or {}
        for tag in tags:
            units = ((tax_block.get(tag) or {}).get("units") or {}).get("USD")
            if not units:
                continue

            by_end: dict[str, tuple[str, float]] = {}
            for fact in units:
                end = fact.get("end")
                val = fact.get("val")
                filed = str(fact.get("filed") or "9999-12-31")
                if not end or val is None or end > cutoff_end_str:
                    continue
                prev = by_end.get(end)
                if prev is None or filed < prev[0]:
                    by_end[end] = (filed, float(val))

            if by_end:
                latest_end = max(by_end.keys())
                return by_end[latest_end][1]
    return None


def extract_post_ipo_shares(
    facts_root: dict[str, Any],
    ipo_date_str: str,
    window_end_str: str,
) -> float | None:
    """Take earliest share count filing within [ipo_date, ipo_date + 120 days]."""
    for tax in ("dei", "us-gaap", "ifrs-full"):
        tax_block = facts_root.get(tax) or {}
        for tag in SHARES_TAGS:
            units = ((tax_block.get(tag) or {}).get("units") or {}).get("shares")
            if not units:
                continue

            candidates: list[tuple[str, str, float]] = []
            for fact in units:
                filed = str(fact.get("filed") or "")
                end = str(fact.get("end") or "")
                val = fact.get("val")
                if val is None or float(val) <= 0:
                    continue
                ref_date = filed or end
                if ipo_date_str <= ref_date <= window_end_str:
                    candidates.append((ref_date, end, float(val)))

            if candidates:
                candidates.sort(key=lambda x: (x[0], x[1]))
                return candidates[0][2]
    return None


def extract_s1_financial_table_md(row: pd.Series) -> str:
    """Extract S-1/prospectus financial summary table text from cached HTML."""
    cik = str(row["cik"]).zfill(10)
    acc = str(row.get("accession_number") or "")
    doc = str(row.get("primary_document") or "")
    if not acc or acc == "nan" or not doc or doc == "nan":
        return "_No cached prospectus filing located._"

    acc_nodash = acc.replace("-", "")
    safe_doc = re.sub(r"[^A-Za-z0-9._-]", "_", Path(doc).name)
    cache_path = FILINGS_CACHE_DIR / f"{cik}_{acc_nodash}_{safe_doc}"
    if not cache_path.exists():
        return "_Cached prospectus file not found on disk._"

    raw_html = cache_path.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(raw_html, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    # Locate financial summary heading and collect nearby tables/text
    matches = []
    for el in soup.find_all(["p", "div", "span", "b", "strong", "h1", "h2", "h3", "td"]):
        txt = " ".join(el.get_text(" ", strip=True).split())
        if len(txt) <= 120 and FIN_TABLE_HEADING_RE.search(txt):
            matches.append(el)

    if matches:
        # Prefer second match if first is in TOC
        anchor = matches[1] if len(matches) > 1 else matches[0]
        table = anchor.find_next("table")
        if table:
            lines: list[str] = []
            for tr in table.find_all("tr")[:45]:
                cells = [
                    " ".join(td.get_text(" ", strip=True).split())
                    for td in tr.find_all(["th", "td"])
                ]
                cells = [c for c in cells if c]
                if cells:
                    lines.append(" | ".join(cells))
            if lines:
                return "```text\n" + "\n".join(lines) + "\n```"

    # Fallback: plain text snippet around financial summary heading
    full_text = " ".join(soup.get_text(" ", strip=True).split())
    m = FIN_TABLE_HEADING_RE.search(full_text)
    if m:
        snippet = " ".join(full_text[m.start() :].split()[:350])
        return f"```text\n{snippet}\n```"

    return "_Summary financial table heading not detected in prospectus._"


def to_millions(val: float | None) -> float | None:
    if val is None:
        return None
    return round(val / 1_000_000.0, 4)


def main() -> None:
    load_dotenv(BASE_DIR / ".env")
    sec_user_agent = os.getenv("SEC_USER_AGENT", "").strip()
    if not sec_user_agent:
        raise RuntimeError("SEC_USER_AGENT is not set in .env.")

    CACHE_XBRL_DIR.mkdir(parents=True, exist_ok=True)
    client = SecClient(sec_user_agent)

    df_meta = pd.read_csv(INPUT_CSV, dtype={"cik": str})
    df_meta["cik"] = df_meta["cik"].str.zfill(10)
    total = len(df_meta)
    print(f"Loaded {total} rows from {INPUT_CSV}")

    out_rows: list[dict[str, Any]] = []
    missing_md_sections: list[str] = [
        "# Missing XBRL Financials — S-1 Summary Financial Tables\n"
    ]

    for idx, row in df_meta.iterrows():
        cik = row["cik"]
        ipo_date_str = str(row["ipo_date"])
        ipo_dt = datetime.strptime(ipo_date_str, "%Y-%m-%d")
        cutoff_end_str = (ipo_dt + timedelta(days=45)).strftime("%Y-%m-%d")
        shares_window_end_str = (ipo_dt + timedelta(days=120)).strftime("%Y-%m-%d")

        facts_json = load_companyfacts(cik, client)
        facts_root = (facts_json or {}).get("facts") or {}

        rev_series = extract_annual_flow_series(facts_root, REVENUE_TAGS, cutoff_end_str)
        ttm_rev = rev_series[0][1] if len(rev_series) >= 1 else None
        prior_rev = rev_series[1][1] if len(rev_series) >= 2 else None

        gp_series = extract_annual_flow_series(facts_root, GROSS_PROFIT_TAGS, cutoff_end_str)
        gross_profit = gp_series[0][1] if gp_series else None
        if gross_profit is None and ttm_rev is not None:
            cor_series = extract_annual_flow_series(
                facts_root, COST_OF_REV_TAGS, cutoff_end_str
            )
            if cor_series:
                gross_profit = ttm_rev - cor_series[0][1]

        rd_series = extract_annual_flow_series(facts_root, RD_TAGS, cutoff_end_str)
        rd_exp = rd_series[0][1] if rd_series else None

        capex_series = extract_annual_flow_series(facts_root, CAPEX_TAGS, cutoff_end_str)
        capex = capex_series[0][1] if capex_series else None

        op_series = extract_annual_flow_series(facts_root, OP_INC_TAGS, cutoff_end_str)
        op_inc = op_series[0][1] if op_series else None

        ni_series = extract_annual_flow_series(facts_root, NET_INC_TAGS, cutoff_end_str)
        net_inc = ni_series[0][1] if ni_series else None

        lt_debt = extract_latest_instant(facts_root, LT_DEBT_TAGS, cutoff_end_str)
        curr_debt = extract_latest_instant(facts_root, CURR_DEBT_TAGS, cutoff_end_str)
        if lt_debt is not None or curr_debt is not None:
            total_debt = (lt_debt or 0.0) + (curr_debt or 0.0)
        else:
            total_debt = None

        cash = extract_latest_instant(facts_root, CASH_TAGS, cutoff_end_str)
        shares_post = extract_post_ipo_shares(
            facts_root, ipo_date_str, shares_window_end_str
        )

        ttm_rev_m = to_millions(ttm_rev)
        prior_fy_rev_m = to_millions(prior_rev)
        total_debt_m = to_millions(total_debt)
        cash_m = to_millions(cash)
        shares_out_post_ipo_m = to_millions(shares_post)

        yoy_growth_pct = (
            round(((ttm_rev_m - prior_fy_rev_m) / abs(prior_fy_rev_m)) * 100.0, 2)
            if ttm_rev_m is not None and prior_fy_rev_m is not None and prior_fy_rev_m > 0
            else None
        )
        gross_margin_pct = (
            round((gross_profit / ttm_rev) * 100.0, 2)
            if gross_profit is not None and ttm_rev is not None and ttm_rev > 0
            else None
        )
        rd_intensity_pct = (
            round((rd_exp / ttm_rev) * 100.0, 2)
            if rd_exp is not None and ttm_rev is not None and ttm_rev > 0
            else None
        )
        capex_intensity_pct = (
            round((abs(capex) / ttm_rev) * 100.0, 2)
            if capex is not None and ttm_rev is not None and ttm_rev > 0
            else None
        )
        operating_margin_pct = (
            round((op_inc / ttm_rev) * 100.0, 2)
            if op_inc is not None and ttm_rev is not None and ttm_rev > 0
            else None
        )
        is_profitable = (
            (1 if net_inc > 0 else 0) if net_inc is not None else None
        )

        needs_manual_fix = (ttm_rev_m is None) or (shares_out_post_ipo_m is None)
        if needs_manual_fix:
            table_md = extract_s1_financial_table_md(row)
            missing_md_sections.append(
                f"## {row['ticker']} — {row['company_name']} (CIK {cik}, IPO {ipo_date_str})\n\n"
                f"{table_md}\n"
            )

        out_rows.append(
            {
                "cik": cik,
                "ticker": row["ticker"],
                "company_name": row["company_name"],
                "ipo_date": ipo_date_str,
                "ttm_rev_m": ttm_rev_m,
                "prior_fy_rev_m": prior_fy_rev_m,
                "yoy_growth_pct": yoy_growth_pct,
                "gross_margin_pct": gross_margin_pct,
                "rd_intensity_pct": rd_intensity_pct,
                "capex_intensity_pct": capex_intensity_pct,
                "operating_margin_pct": operating_margin_pct,
                "is_profitable": is_profitable,
                "total_debt_m": total_debt_m,
                "cash_m": cash_m,
                "shares_out_post_ipo_m": shares_out_post_ipo_m,
                "needs_manual_fix": needs_manual_fix,
            }
        )

        if (idx + 1) % 50 == 0 or (idx + 1) == total:
            print(f"  Processed {idx + 1}/{total} companies...")

    df_out = pd.DataFrame(out_rows)
    df_out.to_csv(OUTPUT_CSV, index=False)
    MISSING_TABLES_MD.write_text("\n".join(missing_md_sections), encoding="utf-8")

    print(f"\nSaved {len(df_out)} rows to {OUTPUT_CSV}")
    print(f"Exported missing XBRL S-1 tables to {MISSING_TABLES_MD}")
    print("\n=== XBRL Fundamentals Completeness Report ===")
    metric_cols = [
        "ttm_rev_m",
        "prior_fy_rev_m",
        "yoy_growth_pct",
        "gross_margin_pct",
        "rd_intensity_pct",
        "capex_intensity_pct",
        "operating_margin_pct",
        "is_profitable",
        "total_debt_m",
        "cash_m",
        "shares_out_post_ipo_m",
    ]
    for col in metric_cols:
        non_null = df_out[col].notna().sum()
        print(f"  {col:24s}: {non_null:3d}/{total} ({non_null / total:.1%})")
    manual_cnt = int(df_out["needs_manual_fix"].sum())
    print(f"  {'needs_manual_fix':24s}: {manual_cnt:3d}/{total} ({manual_cnt / total:.1%})")


if __name__ == "__main__":
    main()
