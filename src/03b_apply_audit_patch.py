"""Apply manual audit patch to 03_classified_fundamentals.csv.

Loads data/03_classified_fundamentals.csv and data/manual_audit_patch.csv
with keep_default_na=False, na_values=[""] so ticker 'NA' (Nano Labs) is
preserved. Drops EXCLUDE_SPAC / EXCLUDE_NON_TECH rows (logging them to
data/excluded_audit_rows.csv), fixes Nano Labs ticker to 'NA', overwrites
non-null patched columns for RECLASSIFY / KEEP / PATCH_FINANCIALS /
FIX_TICKER_NA matching on (ticker, ipo_date), saves
data/03b_patched_fundamentals.csv, and prints updated completeness and
AI_Core vs. Trad_Tech counts.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
INPUT_CSV = DATA_DIR / "03_classified_fundamentals.csv"
PATCH_CSV = DATA_DIR / "manual_audit_patch.csv"
EXCLUDED_CSV = DATA_DIR / "excluded_audit_rows.csv"
OUTPUT_CSV = DATA_DIR / "03b_patched_fundamentals.csv"

PATCH_COLS = [
    "category",
    "ai_tier",
    "ttm_rev_m",
    "prior_fy_rev_m",
    "yoy_growth_pct",
    "gross_margin_pct",
    "rd_intensity_pct",
    "net_income_m",
    "is_profitable",
    "shares_out_post_ipo_m",
]

NUMERIC_PATCH_COLS = {
    "ttm_rev_m",
    "prior_fy_rev_m",
    "yoy_growth_pct",
    "gross_margin_pct",
    "rd_intensity_pct",
    "net_income_m",
    "is_profitable",
    "shares_out_post_ipo_m",
}


NA_VALUES = ["", "NaN", "nan", "null", "None"]


def main() -> None:
    df = pd.read_csv(
        INPUT_CSV,
        dtype={"cik": str, "ticker": str},
        keep_default_na=False,
        na_values=NA_VALUES,
    )
    df["cik"] = df["cik"].str.zfill(10)

    patch = pd.read_csv(
        PATCH_CSV,
        dtype={"ticker": str},
        keep_default_na=False,
        na_values=NA_VALUES,
    )

    # Fix ticker == "nan" or missing for Nano Labs to "NA"
    nano_mask = (
        df["ticker"].isna()
        | (df["ticker"].astype(str).str.strip().str.lower() == "nan")
        | df["company_name"].str.contains("Nano Labs", case=False, na=False)
    )
    fixed_nano = int(nano_mask.sum())
    df.loc[nano_mask, "ticker"] = "NA"
    print(f"Fixed Nano Labs ticker to 'NA' for {fixed_nano} row(s).")

    # Ensure net_income_m column exists
    if "net_income_m" not in df.columns:
        df["net_income_m"] = np.nan

    # 1. Drop EXCLUDE_SPAC and EXCLUDE_NON_TECH
    exclude_patch = patch[patch["action"].isin(["EXCLUDE_SPAC", "EXCLUDE_NON_TECH"])].copy()
    exclude_keys = set(zip(exclude_patch["ticker"].str.strip(), exclude_patch["ipo_date"].str.strip()))
    row_keys = list(zip(df["ticker"].astype(str).str.strip(), df["ipo_date"].astype(str).str.strip()))
    drop_mask = pd.Series([k in exclude_keys for k in row_keys], index=df.index)

    df_excluded = df[drop_mask].merge(
        exclude_patch[["ticker", "ipo_date", "action", "audit_notes"]],
        on=["ticker", "ipo_date"],
        how="left",
    )
    df_excluded.to_csv(EXCLUDED_CSV, index=False)
    df = df[~drop_mask].copy().reset_index(drop=True)
    print(f"Dropped {len(df_excluded)} EXCLUDE_SPAC / EXCLUDE_NON_TECH rows -> {EXCLUDED_CSV}")

    # 2. Apply RECLASSIFY, KEEP, PATCH_FINANCIALS, FIX_TICKER_NA
    apply_actions = {"RECLASSIFY", "KEEP", "PATCH_FINANCIALS", "FIX_TICKER_NA"}
    apply_patch = patch[patch["action"].isin(apply_actions)].copy()

    matched_updates = 0
    for _, prow in apply_patch.iterrows():
        t_key = str(prow["ticker"]).strip()
        d_key = str(prow["ipo_date"]).strip()
        mask = (df["ticker"].astype(str).str.strip() == t_key) & (
            df["ipo_date"].astype(str).str.strip() == d_key
        )
        if not mask.any():
            print(f"[WARN] Patch row not found in master table: ({t_key}, {d_key})")
            continue
        matched_updates += int(mask.sum())
        for col in PATCH_COLS:
            val = prow.get(col)
            if pd.notna(val) and str(val).strip() != "":
                if col in NUMERIC_PATCH_COLS:
                    df.loc[mask, col] = float(val)
                else:
                    df.loc[mask, col] = str(val).strip()

    # Recompute needs_manual_fix after patching
    df["needs_manual_fix"] = df["ttm_rev_m"].isna() | df["shares_out_post_ipo_m"].isna()
    df.to_csv(OUTPUT_CSV, index=False)

    total = len(df)
    print(f"\nApplied {matched_updates} patch records. Saved {total} rows to {OUTPUT_CSV}")
    print("\n=== Updated Completeness Report ===")
    for col in [
        "ttm_rev_m",
        "prior_fy_rev_m",
        "yoy_growth_pct",
        "gross_margin_pct",
        "rd_intensity_pct",
        "net_income_m",
        "is_profitable",
        "shares_out_post_ipo_m",
    ]:
        cnt = int(df[col].notna().sum())
        print(f"  {col:24s}: {cnt:3d}/{total} ({cnt / total:.1%})")
    print(f"  {'needs_manual_fix':24s}: {int(df['needs_manual_fix'].sum()):3d}/{total} ({df['needs_manual_fix'].mean():.1%})")

    print("\n=== Updated Category Counts (AI_Core vs. Trad_Tech) ===")
    print(df["category"].value_counts().to_string())
    print("\n=== Updated AI Tier Counts ===")
    print(df["ai_tier"].value_counts().to_string())


if __name__ == "__main__":
    main()
