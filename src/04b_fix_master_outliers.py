"""Apply verified row-level fixes to data/master_ipo_dataset.csv.

1. Fix post-IPO total shares (all classes) for DSP, AGMH, TEM, NTCL, SNAL and
   recompute valuation_day1_m and ps_multiple.
2. Recover missing AI_Core fields for Model 1A (TEM, PONY, AMBQ, VERI, CSAI)
   from cached SEC 424B4/F-1 prospectuses.
3. Drop DKI (corrupted Yahoo Finance reverse-split series) from
   master_ipo_dataset.csv and log it to data/excluded_audit_rows.csv.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MASTER_CSV = DATA_DIR / "master_ipo_dataset.csv"
EXCLUDED_CSV = DATA_DIR / "excluded_audit_rows.csv"
NA_VALUES = ["", "NaN", "nan", "null", "None"]


def main() -> None:
    df = pd.read_csv(
        MASTER_CSV,
        dtype={"cik": str, "ticker": str},
        keep_default_na=False,
        na_values=NA_VALUES,
    )

    # 1. Fix shares_out_post_ipo_m (all classes) for DSP, AGMH, TEM, NTCL, SNAL
    share_fixes = {
        "DSP": 58.9356,    # 10,000,000 Class A + 48,935,559 Class B (424B4)
        "AGMH": 20.0100,   # 20,010,000 FY2017 basic shares (XBRL)
        "TEM": 164.8326,   # 159,788,821 Class A + 5,043,789 Class B (424B4)
        "NTCL": 17.5600,   # 15,560,000 Class A + 2,000,000 Class B (424B4)
        "SNAL": 38.0000,   # 9,251,420 Class A + 28,748,580 Class B (424B4)
    }

    print("=== Before / After Post-IPO Shares & P/S Fixes ===")
    for ticker, new_shares in share_fixes.items():
        mask = df["ticker"] == ticker
        if not mask.any():
            continue
        old_shares = df.loc[mask, "shares_out_post_ipo_m"].iloc[0]
        old_val = df.loc[mask, "valuation_day1_m"].iloc[0]
        old_ps = df.loc[mask, "ps_multiple"].iloc[0]
        d1_close = float(df.loc[mask, "day1_close_unadj"].iloc[0])
        ttm_rev = float(df.loc[mask, "ttm_rev_m"].iloc[0])

        new_val = round(d1_close * new_shares, 4)
        new_ps = round(new_val / ttm_rev, 4)
        df.loc[mask, "shares_out_post_ipo_m"] = new_shares
        df.loc[mask, "valuation_day1_m"] = new_val
        df.loc[mask, "ps_multiple"] = new_ps
        print(
            f"  {ticker:4s}: shares {old_shares:.4f}M -> {new_shares:.4f}M | "
            f"val ${old_val:.2f}M -> ${new_val:.2f}M | P/S {old_ps:.4f}x -> {new_ps:.4f}x"
        )

    # 2. Recover dropped AI_Core rows for Model 1A
    # TEM gross_margin_pct = (531,822 - 189,165 - 56,482) / 531,822 * 100 = 53.81%
    df.loc[df["ticker"] == "TEM", "gross_margin_pct"] = 53.81

    # PONY: FY2023 rev = $71.899M, FY2022 = $68.386M (5.14%), 348.9623M ADSs (1:1)
    pony_mask = df["ticker"] == "PONY"
    if pony_mask.any():
        df.loc[pony_mask, "ttm_rev_m"] = 71.8990
        df.loc[pony_mask, "prior_fy_rev_m"] = 68.3860
        df.loc[pony_mask, "yoy_growth_pct"] = 5.14
        df.loc[pony_mask, "shares_out_post_ipo_m"] = 348.9623
        d1_pony = float(df.loc[pony_mask, "day1_close_unadj"].iloc[0])
        val_pony = round(d1_pony * 348.9623, 4)
        df.loc[pony_mask, "valuation_day1_m"] = val_pony
        df.loc[pony_mask, "ps_multiple"] = round(val_pony / 71.8990, 4)

    # AMBQ: FY2024 net sales $76.1M vs FY2023 $65.5M (+16.18%)
    df.loc[df["ticker"] == "AMBQ", "prior_fy_rev_m"] = 65.5000
    df.loc[df["ticker"] == "AMBQ", "yoy_growth_pct"] = 16.18

    # VERI: FY2016 $8.911M vs FY2015 $13.928M (-36.02%)
    df.loc[df["ticker"] == "VERI", "prior_fy_rev_m"] = 13.9280
    df.loc[df["ticker"] == "VERI", "yoy_growth_pct"] = -36.02

    # CSAI: FY2024 $1.3643M vs FY2023 $0.6070M (+124.76%)
    df.loc[df["ticker"] == "CSAI", "prior_fy_rev_m"] = 0.6070
    df.loc[df["ticker"] == "CSAI", "yoy_growth_pct"] = 124.76

    # 3. Drop DKI (corrupted yfinance reverse split) and log to excluded_audit_rows.csv
    dki_mask = df["ticker"] == "DKI"
    if dki_mask.any():
        dki_row = df[dki_mask].copy()
        dki_row["action"] = "EXCLUDE_SPLIT_CORRUPT"
        dki_row["audit_notes"] = (
            "Corrupted yfinance split series: 2025-08-08 Close=$5.48 vs 2026-09-14 "
            "Close=$126.75 with 2026-10-22 0.02 split producing fake +458.5% BHAR."
        )
        if EXCLUDED_CSV.exists():
            df_excl = pd.read_csv(EXCLUDED_CSV, dtype={"cik": str, "ticker": str}, keep_default_na=False, na_values=NA_VALUES)
            common_cols = [c for c in df_excl.columns if c in dki_row.columns]
            df_excl = pd.concat([df_excl, dki_row[common_cols]], ignore_index=True)
        else:
            df_excl = dki_row
        df_excl.to_csv(EXCLUDED_CSV, index=False)
        df = df[~dki_mask].reset_index(drop=True)
        print(f"\nDropped DKI and logged to {EXCLUDED_CSV}")

    df.to_csv(MASTER_CSV, index=False)
    print(f"Saved {len(df)} rows to {MASTER_CSV}")


if __name__ == "__main__":
    main()
