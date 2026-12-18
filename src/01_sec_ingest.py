"""Ingest SEC IPO prospectuses (424B4 / S-1 / F-1) for the seed IPO list.

Reads data/raw_ipo_seed.csv, locates the final IPO prospectus in SEC EDGAR
submissions (including paginated submission history for older IPOs), caches
raw HTML documents under cache/sec/filings/, extracts clean text snippets,
computes ai_keyword_density, and saves data/01_sec_metadata.csv.
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime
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
INPUT_CSV = DATA_DIR / "raw_ipo_seed.csv"
OUTPUT_CSV = DATA_DIR / "01_sec_metadata.csv"

SEC_MIN_INTERVAL_SEC = 1.0 / 6.0  # Strict max 6 requests/sec
MAX_RETRIES = 5

AI_KEYWORD_RE = re.compile(
    r"(?:(?i:artificial intelligence|machine learning|deep learning|"
    r"neural network|neural|large language model|generative AI|generative|"
    r"foundation model|autonomous (?:driving|vehicle|system)|computer vision|"
    r"robotic|self-driving|inference|accelerat(?:ed|or) computing|"
    r"natural language processing|predictive analytics)|\bAI\b|\bLLM\b|\bGPU\b)"
)

SUMMARY_HEADING_RE = re.compile(
    r"(?:\bprospectus\s+summary\b|\boverview\b)", re.IGNORECASE
)
RISK_FACTORS_RE = re.compile(r"\brisk\s+factors\b", re.IGNORECASE)
CUSTOMER_CONC_RE = re.compile(
    r"(?:concentrat|single\s+customer|largest\s+customer|accounted\s+for)",
    re.IGNORECASE,
)
LEADERSHIP_RE = re.compile(
    r"(?:\bchief\s+executive\s+officer\b|\bfounder\b)", re.IGNORECASE
)


class SecClient:
    """Rate-limited SEC EDGAR HTTP client with exponential backoff on 429/503."""

    def __init__(self, user_agent: str) -> None:
        self.session = requests.Session()
        self.headers = {"User-Agent": user_agent}
        self._last_req = 0.0

    def get(self, url: str) -> requests.Response:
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
                    raise RuntimeError(f"Request failed for {url}: {exc}") from exc
                time.sleep(wait)
                continue

            if resp.status_code in (429, 503):
                wait = min(60.0, 2.0 ** (attempt + 1))
                time.sleep(wait)
                continue

            resp.raise_for_status()
            return resp

        raise RuntimeError(f"Exceeded {MAX_RETRIES} retries for {url}")


def load_json_cached(
    cache_path: Path, url: str, client: SecClient
) -> dict[str, Any]:
    """Load JSON from cache_path or fetch from SEC with rate limiting."""
    if cache_path.exists():
        with cache_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    resp = client.get(url)
    data = resp.json()
    with cache_path.open("w", encoding="utf-8") as f:
        json.dump(data, f)
    return data


def collect_candidate_filings(
    cik: str, ipo_date_str: str, client: SecClient
) -> list[dict[str, str]]:
    """Collect filings from recent + paginated SEC submission files if needed."""
    sub_path = CACHE_SEC_DIR / f"CIK{cik}.json"
    sub_url = f"https://data.sec.gov/submissions/CIK{cik}.json"
    data = load_json_cached(sub_path, sub_url, client)

    filings_root = data.get("filings") or {}
    recent = filings_root.get("recent") or {}
    blocks = [recent]

    # Check if we need older paginated submission files
    recent_dates = recent.get("filingDate") or []
    oldest_recent = min(recent_dates) if recent_dates else "9999-12-31"
    if oldest_recent > ipo_date_str:
        for fmeta in filings_root.get("files") or []:
            f_from = str(fmeta.get("filingFrom") or "")
            f_to = str(fmeta.get("filingTo") or "")
            fname = str(fmeta.get("name") or "")
            if not fname:
                continue
            # Include if file range could contain filings up to ipo_date + 10 days
            if f_from <= ipo_date_str or (f_to and f_from[:4] <= ipo_date_str[:4]):
                page_path = CACHE_SEC_DIR / fname
                page_url = f"https://data.sec.gov/submissions/{fname}"
                try:
                    blocks.append(load_json_cached(page_path, page_url, client))
                except Exception as exc:
                    print(f"[WARN] Could not load {fname} for CIK {cik}: {exc}")

    rows: list[dict[str, str]] = []
    for block in blocks:
        forms = block.get("form") or []
        dates = block.get("filingDate") or []
        accs = block.get("accessionNumber") or []
        docs = block.get("primaryDocument") or []
        for form, fdate, acc, doc in zip(forms, dates, accs, docs):
            if form in {"424B4", "S-1/A", "S-1", "F-1"} and doc:
                rows.append(
                    {
                        "form": form,
                        "filing_date": fdate,
                        "accession": acc,
                        "primary_doc": doc,
                    }
                )
    return rows


def select_ipo_prospectus(
    filings: list[dict[str, str]], ipo_date_str: str
) -> dict[str, str] | None:
    """Prioritize 424B4 in [-5, +10] days of ipo_date; fallback to latest S-1/A, S-1, F-1 <= ipo_date."""
    ipo_dt = datetime.strptime(ipo_date_str, "%Y-%m-%d")

    b4_candidates: list[tuple[int, str, dict[str, str]]] = []
    fallback_candidates: list[tuple[str, int, dict[str, str]]] = []
    fallback_priority = {"S-1/A": 3, "S-1": 2, "F-1": 1}

    for f in filings:
        try:
            f_dt = datetime.strptime(f["filing_date"], "%Y-%m-%d")
        except ValueError:
            continue
        delta = (f_dt - ipo_dt).days
        if f["form"] == "424B4" and -5 <= delta <= 10:
            b4_candidates.append((abs(delta), f["filing_date"], f))
        elif f["form"] in fallback_priority and f["filing_date"] <= ipo_date_str:
            fallback_candidates.append(
                (f["filing_date"], fallback_priority[f["form"]], f)
            )

    if b4_candidates:
        b4_candidates.sort(key=lambda x: (x[0], x[1]))
        return b4_candidates[0][2]

    if fallback_candidates:
        fallback_candidates.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return fallback_candidates[0][2]

    return None


def fetch_prospectus_html(
    cik: str, accession: str, primary_doc: str, client: SecClient
) -> str | None:
    """Download or load cached prospectus HTML document."""
    acc_nodash = accession.replace("-", "")
    safe_doc = re.sub(r"[^A-Za-z0-9._-]", "_", Path(primary_doc).name)
    cache_path = FILINGS_CACHE_DIR / f"{cik}_{acc_nodash}_{safe_doc}"
    if cache_path.exists():
        return cache_path.read_text(encoding="utf-8", errors="replace")

    url = f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{acc_nodash}/{primary_doc}"
    try:
        resp = client.get(url)
        text = resp.text
        cache_path.write_text(text, encoding="utf-8", errors="replace")
        return text
    except Exception as exc:
        print(f"[WARN] Failed downloading {url}: {exc}")
        return None


def html_to_clean_text(raw_html: str) -> str:
    """Strip HTML, CSS, scripts, and data tables; return normalized whitespace text."""
    soup = BeautifulSoup(raw_html, "lxml")
    for tag in soup(["script", "style", "noscript", "head", "meta", "link"]):
        tag.decompose()

    # Work on a copy of tables check: remove tables, but fallback if layout tables held all prose
    soup_no_tables = BeautifulSoup(str(soup), "lxml")
    for tbl in soup_no_tables.find_all("table"):
        tbl.decompose()
    text_no_tables = " ".join(soup_no_tables.get_text(" ", strip=True).split())

    if len(text_no_tables.split()) >= 500:
        return text_no_tables
    return " ".join(soup.get_text(" ", strip=True).split())


def extract_word_window(
    text: str, start_char: int, max_words: int, before_words: int = 0
) -> str:
    """Extract a clean word window around start_char."""
    if before_words > 0:
        prefix_words = text[:start_char].split()
        lead = prefix_words[-before_words:]
        tail = text[start_char:].split()[: max_words - len(lead)]
        return " ".join(lead + tail)
    return " ".join(text[start_char:].split()[:max_words])


def extract_snippets(clean_text: str) -> tuple[str, str, str]:
    """Extract prospectus_summary, customer_conc_snippet, and leadership_snippet."""
    if not clean_text:
        return "", "", ""

    # 1. Prospectus Summary: skip short TOC hits if a later prose occurrence exists
    prospectus_summary = ""
    summary_matches = list(SUMMARY_HEADING_RE.finditer(clean_text))
    if summary_matches:
        chosen = summary_matches[0]
        if len(summary_matches) > 1 and summary_matches[0].start() < 4000:
            # Prefer second match if first is likely in Table of Contents
            chosen = summary_matches[1]
        prospectus_summary = extract_word_window(clean_text, chosen.end(), 1200)

    # 2. Customer concentration in Risk Factors (fallback to full text if no RF heading)
    rf_matches = list(RISK_FACTORS_RE.finditer(clean_text))
    rf_start = 0
    if rf_matches:
        rf_start = rf_matches[1].start() if len(rf_matches) > 1 and rf_matches[0].start() < 4000 else rf_matches[0].start()
    rf_region = clean_text[rf_start:]
    conc_match = CUSTOMER_CONC_RE.search(rf_region)
    if not conc_match and rf_start > 0:
        conc_match = CUSTOMER_CONC_RE.search(clean_text)
        rf_region = clean_text
    customer_conc_snippet = (
        extract_word_window(rf_region, conc_match.start(), 500, before_words=200)
        if conc_match
        else ""
    )

    # 3. Leadership snippet around Chief Executive Officer or Founder
    lead_match = LEADERSHIP_RE.search(clean_text)
    leadership_snippet = (
        extract_word_window(clean_text, lead_match.start(), 300, before_words=100)
        if lead_match
        else ""
    )

    return prospectus_summary, customer_conc_snippet, leadership_snippet


def compute_ai_keyword_density(prospectus_summary: str) -> float:
    """Compute AI keyword occurrences per 1,000 words in prospectus_summary."""
    words = prospectus_summary.split()
    if not words:
        return 0.0
    hits = len(AI_KEYWORD_RE.findall(prospectus_summary))
    return round((hits / len(words)) * 1000.0, 4)


def main() -> None:
    load_dotenv(BASE_DIR / ".env")
    sec_user_agent = os.getenv("SEC_USER_AGENT", "").strip()
    if not sec_user_agent:
        raise RuntimeError("SEC_USER_AGENT is not set in .env.")

    FILINGS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    client = SecClient(sec_user_agent)

    df_seed = pd.read_csv(INPUT_CSV, dtype={"cik": str, "sic_code": str})
    df_seed["cik"] = df_seed["cik"].str.zfill(10)
    total = len(df_seed)
    print(f"Loaded {total} seed IPOs from {INPUT_CSV}")

    rows_out: list[dict[str, Any]] = []
    for idx, row in df_seed.iterrows():
        cik = row["cik"]
        ipo_date = str(row["ipo_date"])
        filings = collect_candidate_filings(cik, ipo_date, client)
        chosen = select_ipo_prospectus(filings, ipo_date)

        form_used = ""
        filing_date = ""
        accession = ""
        primary_doc = ""
        summary = ""
        cust_conc = ""
        leadership = ""
        ai_density = 0.0

        if chosen:
            form_used = chosen["form"]
            filing_date = chosen["filing_date"]
            accession = chosen["accession"]
            primary_doc = chosen["primary_doc"]
            raw_html = fetch_prospectus_html(cik, accession, primary_doc, client)
            if raw_html:
                clean_text = html_to_clean_text(raw_html)
                summary, cust_conc, leadership = extract_snippets(clean_text)
                ai_density = compute_ai_keyword_density(summary)

        rows_out.append(
            {
                "cik": cik,
                "ticker": row["ticker"],
                "company_name": row["company_name"],
                "ipo_date": ipo_date,
                "prospectus_form": form_used,
                "prospectus_filing_date": filing_date,
                "accession_number": accession,
                "primary_document": primary_doc,
                "prospectus_summary": summary,
                "customer_conc_snippet": cust_conc,
                "leadership_snippet": leadership,
                "ai_keyword_density": ai_density,
            }
        )

        if (idx + 1) % 25 == 0 or (idx + 1) == total:
            print(f"  Processed {idx + 1}/{total} companies...")

    df_out = pd.DataFrame(rows_out)
    df_out.to_csv(OUTPUT_CSV, index=False)

    # Coverage report
    has_filing = df_out["prospectus_form"].astype(bool).sum()
    has_summary = df_out["prospectus_summary"].astype(bool).sum()
    has_cust = df_out["customer_conc_snippet"].astype(bool).sum()
    has_lead = df_out["leadership_snippet"].astype(bool).sum()
    has_ai = (df_out["ai_keyword_density"] > 0).sum()

    print(f"\nSaved {len(df_out)} rows to {OUTPUT_CSV}")
    print("\n=== SEC Prospectus Coverage Report ===")
    print(f"Total Seed IPOs:            {total}")
    print(f"Prospectus Located:         {has_filing} ({has_filing / total:.1%})")
    print("Form Breakdown:")
    for form_name, cnt in df_out[df_out["prospectus_form"] != ""]["prospectus_form"].value_counts().items():
        print(f"  {form_name}: {cnt}")
    print(f"prospectus_summary:         {has_summary} ({has_summary / total:.1%})")
    print(f"customer_conc_snippet:      {has_cust} ({has_cust / total:.1%})")
    print(f"leadership_snippet:         {has_lead} ({has_lead / total:.1%})")
    print(f"AI Keywords > 0 / 1k words: {has_ai} ({has_ai / total:.1%})")
    print(f"Mean AI Keyword Density:    {df_out['ai_keyword_density'].mean():.4f}")


if __name__ == "__main__":
    main()
