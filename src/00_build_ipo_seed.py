"""Build a US Tech & AI IPO seed dataset (1999-01 to 2026-05).

Uses the public NASDAQ IPO calendar API, SEC EDGAR submissions API, and
Vertex AI (Gemini 3.5 Flash-Lite) batch pre-screening, caching all raw
API and LLM responses locally under cache/sec/ and cache/llm/.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from dotenv import load_dotenv
from google import genai
from google.genai import types

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CACHE_SEC_DIR = BASE_DIR / "cache" / "sec"
NASDAQ_CACHE_DIR = CACHE_SEC_DIR / "nasdaq_ipo"
CACHE_LLM_DIR = BASE_DIR / "cache" / "llm"
OUTPUT_CSV = DATA_DIR / "raw_ipo_seed.csv"
ISSUANCE_CSV = DATA_DIR / "nasdaq_issuance_counts.csv"

START_YM = "1999-01"
END_YM = "2026-05"

NASDAQ_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Origin": "https://www.nasdaq.com",
    "Referer": "https://www.nasdaq.com/",
}

NASDAQ_SLEEP_SEC = 0.5
SEC_MIN_INTERVAL_SEC = 1.0 / 6.0  # Max 6 requests/sec

GEMINI_MODEL = "gemini-3.5-flash-lite"
BATCH_SIZE = 50

CORP_SUFFIX_RE = re.compile(
    r"\b(?:INC|INCORPORATED|CORP|CORPORATION|LTD|LIMITED|LLC|PLC|LP|"
    r"CO|COMPANY|HOLDINGS|HOLDING|GROUP|SA|NV|AG|SE|CLASS\s+[AB]|NEW)\b"
)
NON_ALNUM_RE = re.compile(r"[^A-Z0-9\s]")

NON_OPERATING_NAME_RE = re.compile(
    r"(?:acquisition\s+corp|\bspac\b|\btrust\b|\bfund\b|\betf\b|\breit\b)",
    re.IGNORECASE,
)


def iter_months(start_ym: str, end_ym: str) -> list[str]:
    """Generate inclusive YYYY-MM strings from start_ym to end_ym."""
    sy, sm = map(int, start_ym.split("-"))
    ey, em = map(int, end_ym.split("-"))
    months: list[str] = []
    y, m = sy, sm
    while (y, m) <= (ey, em):
        months.append(f"{y:04d}-{m:02d}")
        m += 1
        if m > 12:
            m = 1
            y += 1
    return months


def fetch_nasdaq_month(ym: str, session: requests.Session) -> dict[str, Any]:
    """Fetch or load cached NASDAQ IPO calendar JSON for a given YYYY-MM."""
    cache_path = NASDAQ_CACHE_DIR / f"{ym}.json"
    if cache_path.exists():
        with cache_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    url = f"https://api.nasdaq.com/api/ipo/calendar?date={ym}"
    try:
        resp = session.get(url, headers=NASDAQ_HEADERS, timeout=20)
        resp.raise_for_status()
        payload = resp.json()
    except Exception as exc:
        print(f"[WARN] Failed NASDAQ fetch for {ym}: {exc}")
        time.sleep(NASDAQ_SLEEP_SEC)
        return {}

    with cache_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f)
    time.sleep(NASDAQ_SLEEP_SEC)
    return payload


def parse_price(raw: Any) -> float | None:
    """Parse numeric issue price from NASDAQ proposedSharePrice field."""
    if raw is None:
        return None
    text = str(raw).replace("$", "").replace(",", "").strip()
    if not text or text.lower() in {"n/a", "na", "-", "tbd"}:
        return None
    if "-" in text:
        parts = [p.strip() for p in text.split("-") if p.strip()]
        nums: list[float] = []
        for part in parts:
            try:
                nums.append(float(part))
            except ValueError:
                pass
        if nums:
            return round(sum(nums) / len(nums), 4)
        return None
    try:
        return float(text)
    except ValueError:
        return None


def parse_shares(raw: Any) -> int | None:
    """Parse integer shares offered from NASDAQ sharesOffered field."""
    if raw is None:
        return None
    text = str(raw).replace(",", "").strip()
    if not text or text.lower() in {"n/a", "na", "-", "tbd"}:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def parse_ipo_date(raw: Any) -> str | None:
    """Normalize NASDAQ pricedDate (e.g. '6/30/2021') to 'YYYY-MM-DD'."""
    if not raw:
        return None
    text = str(raw).strip()
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            return pd.to_datetime(text, format=fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    parsed = pd.to_datetime(text, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.strftime("%Y-%m-%d")


def normalize_company_name(name: str) -> str:
    """Normalize a company name for fallback matching against SEC tickers."""
    s = name.upper().replace("&", " AND ")
    s = NON_ALNUM_RE.sub(" ", s)
    s = CORP_SUFFIX_RE.sub(" ", s)
    return " ".join(s.split())


def load_sec_ticker_maps(
    session: requests.Session, sec_headers: dict[str, str]
) -> tuple[dict[str, str], dict[str, str]]:
    """Download/load SEC company_tickers.json and build ticker->CIK & name->CIK maps."""
    cache_path = CACHE_SEC_DIR / "company_tickers.json"
    if cache_path.exists():
        with cache_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        url = "https://www.sec.gov/files/company_tickers.json"
        resp = session.get(url, headers=sec_headers, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        with cache_path.open("w", encoding="utf-8") as f:
            json.dump(data, f)
        time.sleep(SEC_MIN_INTERVAL_SEC)

    ticker_map: dict[str, str] = {}
    name_map: dict[str, str] = {}
    for entry in data.values():
        cik = str(entry["cik_str"]).zfill(10)
        ticker = str(entry.get("ticker", "")).upper().strip()
        title = str(entry.get("title", "")).strip()
        if ticker and ticker not in ticker_map:
            ticker_map[ticker] = cik
        norm_title = normalize_company_name(title)
        if norm_title and norm_title not in name_map:
            name_map[norm_title] = cik

    return ticker_map, name_map


def lookup_cik(
    ticker: str,
    company_name: str,
    ticker_map: dict[str, str],
    name_map: dict[str, str],
) -> str | None:
    """Resolve a 10-digit zero-padded CIK by ticker, then normalized company name."""
    t = ticker.upper().strip()
    if t in ticker_map:
        return ticker_map[t]
    t_dash = t.replace(".", "-")
    if t_dash in ticker_map:
        return ticker_map[t_dash]
    norm = normalize_company_name(company_name)
    if norm in name_map:
        return name_map[norm]
    return None


def fetch_sec_sic(
    cik: str,
    session: requests.Session,
    sec_headers: dict[str, str],
    last_req_time: list[float],
) -> tuple[str, str]:
    """Fetch (sic_code, sic_description) from SEC submissions JSON, with caching."""
    cache_path = CACHE_SEC_DIR / f"CIK{cik}.json"
    if cache_path.exists():
        with cache_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        elapsed = time.monotonic() - last_req_time[0]
        if elapsed < SEC_MIN_INTERVAL_SEC:
            time.sleep(SEC_MIN_INTERVAL_SEC - elapsed)
        url = f"https://data.sec.gov/submissions/CIK{cik}.json"
        try:
            resp = session.get(url, headers=sec_headers, timeout=20)
            last_req_time[0] = time.monotonic()
            if resp.status_code == 404:
                return "", ""
            resp.raise_for_status()
            data = resp.json()
            with cache_path.open("w", encoding="utf-8") as f:
                json.dump(data, f)
        except Exception as exc:
            last_req_time[0] = time.monotonic()
            print(f"[WARN] Failed SEC submissions fetch for CIK {cik}: {exc}")
            return "", ""

    sic_code = str(data.get("sic") or "").strip()
    sic_desc = str(data.get("sicDescription") or "").strip()
    return sic_code, sic_desc


def screen_batch_with_gemini(
    batch_idx: int,
    batch_rows: list[dict[str, Any]],
    client: genai.Client,
) -> set[str]:
    """Screen a batch of up to 50 IPOs via Vertex AI Gemini, caching to cache/llm/."""
    cache_path = CACHE_LLM_DIR / f"seed_batch_{batch_idx}.json"
    if cache_path.exists():
        with cache_path.open("r", encoding="utf-8") as f:
            cached = json.load(f)
        return {str(t).upper().strip() for t in cached}

    payload_rows = [
        {
            "ticker": r["ticker"],
            "company_name": r["company_name"],
            "ipo_year": r["ipo_date"][:4],
            "sic_description": r["sic_description"],
        }
        for r in batch_rows
    ]

    prompt = (
        "You are an equity research analyst screening US IPOs.\n"
        "From the JSON array of companies below, return a strict JSON list of ONLY "
        "the tickers that are genuine Technology or AI companies (software, SaaS, "
        "cloud, semiconductors, hardware, internet platforms, cybersecurity, "
        "data/analytics, robotics, or AI-native firms).\n"
        "Explicitly EXCLUDE traditional pharma/biotech, banks/financials, oil/gas, "
        "retail, real estate, SPACs, and traditional industrials.\n"
        "Return ONLY a JSON array of ticker strings, e.g. [\"TWLO\", \"NTNX\"].\n\n"
        f"Companies:\n{json.dumps(payload_rows, ensure_ascii=False)}"
    )

    resp = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.0,
            thinking_config=types.ThinkingConfig(thinking_budget=0),
            response_mime_type="application/json",
            response_schema=list[str],
        ),
    )

    raw_text = (resp.text or "[]").strip()
    approved_list = json.loads(raw_text)
    if not isinstance(approved_list, list):
        approved_list = []
    approved_clean = [str(t).upper().strip() for t in approved_list if str(t).strip()]

    with cache_path.open("w", encoding="utf-8") as f:
        json.dump(approved_clean, f, indent=2)

    return set(approved_clean)


def main() -> None:
    load_dotenv(BASE_DIR / ".env")
    sec_user_agent = os.getenv("SEC_USER_AGENT", "").strip()
    if not sec_user_agent:
        raise RuntimeError(
            "SEC_USER_AGENT is not set in .env. "
            "Add SEC_USER_AGENT='YourName email@domain.com' to .env."
        )
    sec_headers = {
        "User-Agent": sec_user_agent,
        "Accept": "application/json",
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    NASDAQ_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_LLM_DIR.mkdir(parents=True, exist_ok=True)

    session = requests.Session()
    months = iter_months(START_YM, END_YM)
    print(
        f"Fetching/loading NASDAQ IPO calendar for {len(months)} months "
        f"({START_YM} to {END_YM})..."
    )

    raw_rows: list[dict[str, Any]] = []
    for ym in months:
        payload = fetch_nasdaq_month(ym, session)
        priced = (payload.get("data") or {}).get("priced") or {}
        rows = priced.get("rows") or []
        for row in rows:
            company_name = str(row.get("companyName") or "").strip()
            ticker = str(row.get("proposedTickerSymbol") or "").strip()
            ipo_date = parse_ipo_date(row.get("pricedDate"))
            if not company_name or not ticker or not ipo_date:
                continue
            if NON_OPERATING_NAME_RE.search(company_name):
                continue
            raw_rows.append(
                {
                    "ticker": ticker,
                    "company_name": company_name,
                    "ipo_date": ipo_date,
                    "issue_price": parse_price(row.get("proposedSharePrice")),
                    "shares_offered": parse_shares(row.get("sharesOffered")),
                    "exchange": str(row.get("proposedExchange") or "").strip(),
                }
            )

    print(f"Parsed {len(raw_rows)} priced non-SPAC/Trust/Fund/ETF IPO rows from NASDAQ.")

    print("Loading SEC company_tickers.json...")
    ticker_map, name_map = load_sec_ticker_maps(session, sec_headers)

    matched_rows: list[dict[str, Any]] = []
    unmatched_count = 0
    for row in raw_rows:
        cik = lookup_cik(row["ticker"], row["company_name"], ticker_map, name_map)
        if cik:
            row["cik"] = cik
            matched_rows.append(row)
        else:
            unmatched_count += 1

    print(f"Matched {len(matched_rows)} rows to SEC CIKs ({unmatched_count} unmatched).")

    # Deduplicate by CIK (earliest IPO date) before SEC SIC fetch & LLM screening
    df_matched = (
        pd.DataFrame(matched_rows)
        .sort_values(["ipo_date", "cik"], ascending=[True, True])
        .drop_duplicates(subset=["cik"], keep="first")
        .reset_index(drop=True)
    )

    print(f"Fetching/loading SEC submissions for {len(df_matched)} unique CIKs...")
    last_req_time = [0.0]
    sic_codes: list[str] = []
    sic_descs: list[str] = []
    for idx, cik in enumerate(df_matched["cik"], start=1):
        sc, sd = fetch_sec_sic(cik, session, sec_headers, last_req_time)
        sic_codes.append(sc)
        sic_descs.append(sd)
        if idx % 200 == 0:
            print(f"  Processed {idx}/{len(df_matched)} CIKs...")

    df_matched["sic_code"] = sic_codes
    df_matched["sic_description"] = sic_descs

    # Drop Blank Check companies (SIC 6770)
    df_matched = df_matched[df_matched["sic_code"] != "6770"].reset_index(drop=True)
    print(f"{len(df_matched)} unique operating-entity CIKs ready for Vertex AI screening.")

    client = genai.Client(
        vertexai=True,
        project=os.getenv("GOOGLE_CLOUD_PROJECT"),
        location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"),
    )

    records = df_matched.to_dict(orient="records")
    total_batches = (len(records) + BATCH_SIZE - 1) // BATCH_SIZE
    print(f"Screening {len(records)} companies in {total_batches} batches of {BATCH_SIZE}...")

    approved_records: list[dict[str, Any]] = []
    for b_idx in range(total_batches):
        batch = records[b_idx * BATCH_SIZE : (b_idx + 1) * BATCH_SIZE]
        approved_tickers = screen_batch_with_gemini(b_idx, batch, client)
        for rec in batch:
            if rec["ticker"].upper().strip() in approved_tickers:
                approved_records.append(rec)
        if (b_idx + 1) % 10 == 0 or (b_idx + 1) == total_batches:
            print(
                f"  Batch {b_idx + 1}/{total_batches} done "
                f"(approved so far: {len(approved_records)})"
            )

    df_out = pd.DataFrame(approved_records)
    if df_out.empty:
        print("No Tech/AI IPOs approved.")
        return

    cols = [
        "cik",
        "ticker",
        "company_name",
        "ipo_date",
        "issue_price",
        "shares_offered",
        "exchange",
        "sic_code",
        "sic_description",
    ]
    df_out = (
        df_out[cols]
        .sort_values("ipo_date", ascending=True)
        .drop_duplicates(subset=["cik"], keep="first")
        .reset_index(drop=True)
    )
    df_out.to_csv(OUTPUT_CSV, index=False)

    print(f"\nSaved {len(df_out)} unique US Tech/AI IPOs to {OUTPUT_CSV}")
    by_year = df_out["ipo_date"].str.slice(0, 4).value_counts().sort_index()
    print("\nTotal Tech/AI IPOs found by year:")
    for yr, cnt in by_year.items():
        print(f"  {yr}: {cnt}")
    print(f"  TOTAL: {len(df_out)}")


def export_nasdaq_issuance_counts() -> pd.DataFrame:
    """Aggregate real market-wide NASDAQ IPO calendar counts (1997-2026) from cache."""
    rows: list[dict[str, Any]] = []
    for fp in sorted(NASDAQ_CACHE_DIR.glob("*.json")):
        ym = fp.stem
        try:
            year = int(ym[:4])
            month = int(ym[5:7])
        except ValueError:
            continue
        with fp.open("r", encoding="utf-8") as f:
            payload = json.load(f)
        priced = ((payload.get("data") or {}).get("priced") or {}).get("rows") or []
        n_all = len(priced)
        n_op = sum(
            1 for r in priced if not NON_OPERATING_NAME_RE.search(str(r.get("companyName") or ""))
        )
        rows.append(
            {
                "ym": ym,
                "ipo_year": year,
                "ipo_month": month,
                "n_all_ipos": n_all,
                "n_operating_ipos": n_op,
            }
        )
    df_iss = pd.DataFrame(rows).sort_values("ym").reset_index(drop=True)
    df_iss.to_csv(ISSUANCE_CSV, index=False)
    print(f"Exported {len(df_iss)} monthly NASDAQ IPO issuance rows to {ISSUANCE_CSV.name}")
    return df_iss


if __name__ == "__main__":
    export_nasdaq_issuance_counts()
    main()
