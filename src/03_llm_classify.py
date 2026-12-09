"""Classify IPOs into AI_Core vs. Trad_Tech using Vertex AI (Gemini 3.5 Flash-Lite).

Reads data/02_fundamentals.csv (joined with text snippets from
data/01_sec_metadata.csv), enforces a strict Pydantic schema with
ThinkingConfig(thinking_budget=0), caches every company's JSON to
cache/llm/{ticker}.json, supports --dry-run cost estimation with a $1.50
guardrail, merges results into data/03_classified_fundamentals.csv, and
exports confidence <= 3 rows to data/audit_low_confidence.md.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path
from typing import Any, Literal, Optional

import pandas as pd
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
CACHE_LLM_DIR = BASE_DIR / "cache" / "llm"
META_CSV = DATA_DIR / "01_sec_metadata.csv"
FUND_CSV = DATA_DIR / "02_fundamentals.csv"
OUTPUT_CSV = DATA_DIR / "03_classified_fundamentals.csv"
AUDIT_MD = DATA_DIR / "audit_low_confidence.md"

GEMINI_MODEL = "gemini-3.5-flash-lite"
MAX_TOTAL_WORDS = 2200
MAX_PROJECTED_COST_USD = 1.50

# Conservative Gemini Flash-Lite pricing ($ / 1M tokens)
INPUT_USD_PER_1M = 0.15
OUTPUT_USD_PER_1M = 0.60


class IPOClassification(BaseModel):
    category: Literal["AI_Core", "Trad_Tech"]
    ai_tier: Literal["AI_Infrastructure", "AI_Application", "Non_AI"]
    customer_conc_flag: bool
    top_customer_pct: Optional[float] = None
    founder_led: Optional[bool] = None
    confidence: int = Field(ge=1, le=5)
    rationale: str


def truncate_words(text: Any, max_words: int) -> str:
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    words = str(text).split()
    return " ".join(words[:max_words])


def build_prompt(row: pd.Series) -> str:
    """Build classification prompt using ONLY allowed fields, capped at 2,200 words."""
    company_name = str(row.get("company_name") or "").strip()
    summary = truncate_words(row.get("prospectus_summary"), 1200)
    cust_conc = truncate_words(row.get("customer_conc_snippet"), 500)
    leadership = truncate_words(row.get("leadership_snippet"), 300)

    # Enforce hard 2,200-word cap across all four fields combined
    used_words = len(company_name.split())
    parts: list[str] = []
    for label, txt in [
        ("prospectus_summary", summary),
        ("customer_conc_snippet", cust_conc),
        ("leadership_snippet", leadership),
    ]:
        remaining = max(0, MAX_TOTAL_WORDS - used_words)
        clipped = truncate_words(txt, remaining)
        used_words += len(clipped.split())
        parts.append(f"{label}: {clipped if clipped else 'N/A'}")

    return (
        "You are an equity research analyst classifying a US IPO strictly at its IPO date.\n"
        "Apply the Standstill Test:\n"
        "- category = 'AI_Core' ONLY if removing AI/ML completely halts the core product/revenue.\n"
        "  Cloud databases, standard SaaS, fintech, or e-commerce with AI add-ons MUST be 'Trad_Tech'.\n"
        "- ai_tier: 'AI_Infrastructure' (chips, compute, foundational AI infra), "
        "'AI_Application' (AI-first apps/verticals), or 'Non_AI'.\n"
        "- customer_conc_flag: true if a single customer >= 10% or top 3 customers >= 30% of revenue.\n"
        "- top_customer_pct: numeric percentage of largest customer if disclosed, else null.\n"
        "- founder_led: true if CEO/leader is a founder, false if explicitly non-founder, else null.\n"
        "- confidence: integer 1 (very low / missing text) to 5 (high confidence from prospectus text).\n"
        "- rationale: concise explanation in at most 25 words.\n\n"
        f"company_name: {company_name}\n"
        + "\n\n".join(parts)
    )


def safe_cache_filename(ticker: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", str(ticker).strip()) + ".json"


def classify_one(
    row: pd.Series, client: genai.Client
) -> tuple[dict[str, Any], dict[str, int]]:
    """Classify a single company, using cache/llm/{ticker}.json if present."""
    ticker = str(row["ticker"]).strip()
    cache_path = CACHE_LLM_DIR / safe_cache_filename(ticker)
    if cache_path.exists():
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        return data, {"prompt_tokens": 0, "output_tokens": 0, "total_tokens": 0, "cached": 1}

    prompt = build_prompt(row)
    for attempt in range(4):
        try:
            resp = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.0,
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
                    response_mime_type="application/json",
                    response_schema=IPOClassification,
                ),
            )
            break
        except Exception as exc:
            if attempt == 3:
                raise
            wait = 2.0 ** (attempt + 1)
            print(f"[WARN] Retry {attempt + 1} for {ticker} after error: {exc}")
            time.sleep(wait)

    parsed = IPOClassification.model_validate_json((resp.text or "{}").strip())
    result = parsed.model_dump()
    cache_path.write_text(json.dumps(result, indent=2), encoding="utf-8")

    um = getattr(resp, "usage_metadata", None)
    prompt_toks = int(getattr(um, "prompt_token_count", 0) or 0)
    cand_toks = int(getattr(um, "candidates_token_count", 0) or 0)
    total_toks = int(getattr(um, "total_token_count", 0) or 0)

    return result, {
        "prompt_tokens": prompt_toks,
        "output_tokens": cand_toks,
        "total_tokens": total_toks,
        "cached": 0,
    }


def estimate_cost_usd(prompt_tokens: int, output_tokens: int) -> float:
    return (prompt_tokens / 1_000_000.0) * INPUT_USD_PER_1M + (
        output_tokens / 1_000_000.0
    ) * OUTPUT_USD_PER_1M


def main() -> None:
    parser = argparse.ArgumentParser(description="Classify IPOs via Vertex AI Gemini.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Process only 5 companies, print usage_metadata & projected full-run cost.",
    )
    args = parser.parse_args()

    load_dotenv(BASE_DIR / ".env")
    CACHE_LLM_DIR.mkdir(parents=True, exist_ok=True)

    df_fund = pd.read_csv(FUND_CSV, dtype={"cik": str})
    df_meta = pd.read_csv(
        META_CSV,
        dtype={"cik": str},
        usecols=[
            "cik",
            "prospectus_summary",
            "customer_conc_snippet",
            "leadership_snippet",
            "ai_keyword_density",
        ],
    )
    df_fund["cik"] = df_fund["cik"].str.zfill(10)
    df_meta["cik"] = df_meta["cik"].str.zfill(10)
    df = df_fund.merge(df_meta, on="cik", how="left")

    client = genai.Client(
        vertexai=True,
        project=os.getenv("GOOGLE_CLOUD_PROJECT"),
        location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"),
    )

    if args.dry_run:
        # Pick 5 companies that have prospectus_summary so token projection is realistic
        sample = df[df["prospectus_summary"].fillna("").astype(str).str.len() > 100].head(5)
        if len(sample) < 5:
            sample = df.head(5)

        tot_prompt = 0
        tot_output = 0
        tot_all = 0
        uncached_cnt = 0
        print(f"Running --dry-run on {len(sample)} companies...")
        for _, row in sample.iterrows():
            res, usage = classify_one(row, client)
            print(
                f"  {row['ticker']:6s} | cat={res['category']:9s} | tier={res['ai_tier']:17s} "
                f"| conf={res['confidence']} | usage={usage}"
            )
            if usage["cached"] == 0:
                uncached_cnt += 1
                tot_prompt += usage["prompt_tokens"]
                tot_output += usage["output_tokens"]
                tot_all += usage["total_tokens"]

        if uncached_cnt > 0:
            avg_prompt = tot_prompt / uncached_cnt
            avg_output = tot_output / uncached_cnt
            proj_prompt = int(avg_prompt * len(df))
            proj_output = int(avg_output * len(df))
            proj_cost = estimate_cost_usd(proj_prompt, proj_output)
        else:
            proj_prompt = 0
            proj_output = 0
            proj_cost = 0.0

        print("\n=== Dry-Run Token & Cost Projection ===")
        print(f"Dry-run uncached calls: {uncached_cnt}/{len(sample)}")
        print(f"Dry-run tokens:         prompt={tot_prompt}, output={tot_output}, total={tot_all}")
        print(f"Projected full ({len(df)}):  prompt={proj_prompt}, output={proj_output}")
        print(f"Projected full cost:    ${proj_cost:.4f} (limit: ${MAX_PROJECTED_COST_USD:.2f})")
        if proj_cost > MAX_PROJECTED_COST_USD:
            raise SystemExit(
                f"ABORTED: Projected cost ${proj_cost:.4f} exceeds ${MAX_PROJECTED_COST_USD:.2f}."
            )
        return

    # Full run
    total = len(df)
    print(f"Classifying {total} companies (cached results in cache/llm/ will be reused)...")
    results: list[dict[str, Any]] = []
    tot_prompt = 0
    tot_output = 0
    cache_hits = 0

    for idx, (_, row) in enumerate(df.iterrows(), start=1):
        res, usage = classify_one(row, client)
        results.append(res)
        tot_prompt += usage["prompt_tokens"]
        tot_output += usage["output_tokens"]
        cache_hits += usage["cached"]

        if idx % 50 == 0 or idx == total:
            print(f"  Processed {idx}/{total} (cache hits: {cache_hits})...")

    df_cls = pd.DataFrame(results)
    df_out = pd.concat([df_fund.reset_index(drop=True), df_cls.reset_index(drop=True)], axis=1)
    # Also include ai_keyword_density from 01_sec_metadata.csv for downstream analysis
    df_out["ai_keyword_density"] = df["ai_keyword_density"].values
    df_out.to_csv(OUTPUT_CSV, index=False)

    # Export low-confidence rows (confidence <= 3)
    df_low = df_out[df_out["confidence"] <= 3]
    audit_lines = [
        f"# Low Confidence IPO Classifications (confidence <= 3)\n",
        f"Total flagged: {len(df_low)} / {len(df_out)}\n",
    ]
    for _, r in df_low.iterrows():
        audit_lines.append(
            f"- **{r['ticker']}** ({r['company_name']}, IPO `{r['ipo_date']}`) — "
            f"`{r['category']}` / `{r['ai_tier']}`, confidence={r['confidence']}: {r['rationale']}"
        )
    AUDIT_MD.write_text("\n".join(audit_lines) + "\n", encoding="utf-8")

    actual_cost = estimate_cost_usd(tot_prompt, tot_output)
    print(f"\nSaved {len(df_out)} classified rows to {OUTPUT_CSV}")
    print(f"Exported {len(df_low)} low-confidence rows to {AUDIT_MD}")
    print(f"Uncached LLM calls: {total - cache_hits} | Cache hits: {cache_hits}")
    print(f"Tokens billed this run: prompt={tot_prompt}, output={tot_output} (est. ${actual_cost:.4f})")
    print("\n=== Classification Breakdown ===")
    print(df_out["category"].value_counts().to_string())
    print("\n=== AI Tier Breakdown ===")
    print(df_out["ai_tier"].value_counts().to_string())


if __name__ == "__main__":
    main()
