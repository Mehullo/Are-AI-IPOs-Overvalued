"""Multi-Horizon (6M, 1Y, 2Y, 3Y) Investor BHAR & Drawdown Market Data Engine.

Reads data/03b_patched_fundamentals.csv (fallback: 03_classified_fundamentals.csv)
and data/raw_ipo_seed.csv using keep_default_na=False so ticker "NA" is never
corrupted. Applies audited share-count, AI_Core, and DKI split-corruption fixes,
downloads daily prices from ipo_date - 2d to min(ipo_date + 1,150d, today) via
yfinance alongside ^GSPC and ^IXIC, and computes zero-survivorship-bias multi-horizon
returns & BHARs at 6M (Day 126), 1Y (Day 252), 2Y (Day 504), and 3Y (Day 756)
following Ritter (1991) / Barber & Lyon (1997) eligibility and truncation rules.

Exports:
- data/master_ipo_dataset.csv
- data/daily_bhar_curves.parquet (Days 0..756)
- data/pre_revenue_cohort.csv
- data/early_delistings.csv
- data/too_recent_ipos.csv
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

INPUT_PATCHED_CSV = DATA_DIR / "03b_patched_fundamentals.csv"
INPUT_CLS_CSV = DATA_DIR / "03_classified_fundamentals.csv"
INPUT_SEED_CSV = DATA_DIR / "raw_ipo_seed.csv"
EXCLUDED_CSV = DATA_DIR / "excluded_audit_rows.csv"

TOO_RECENT_CSV = DATA_DIR / "too_recent_ipos.csv"
EARLY_DELIST_CSV = DATA_DIR / "early_delistings.csv"
PRE_REV_CSV = DATA_DIR / "pre_revenue_cohort.csv"
MASTER_CSV = DATA_DIR / "master_ipo_dataset.csv"
CURVES_PARQUET = DATA_DIR / "daily_bhar_curves.parquet"

NA_VALUES = ["", "NaN", "nan", "null", "None"]

HORIZONS: dict[str, int] = {
    "6m": 126,
    "1y": 252,
    "2y": 504,
    "3y": 756,
}

# Verified post-IPO total shares (all share classes) & AI_Core S-1/424B4 recoveries
AUDITED_ROW_FIXES: dict[str, dict[str, float]] = {
    "DSP": {"shares_out_post_ipo_m": 58.9356},
    "AGMH": {"shares_out_post_ipo_m": 20.0100},
    "TEM": {"shares_out_post_ipo_m": 164.8326, "gross_margin_pct": 53.81},
    "NTCL": {"shares_out_post_ipo_m": 17.5600},
    "SNAL": {"shares_out_post_ipo_m": 38.0000},
    "PONY": {
        "ttm_rev_m": 71.8990,
        "prior_fy_rev_m": 68.3860,
        "yoy_growth_pct": 5.14,
        "shares_out_post_ipo_m": 348.9623,
    },
    "AMBQ": {"prior_fy_rev_m": 65.5000, "yoy_growth_pct": 16.18},
    "VERI": {"prior_fy_rev_m": 13.9280, "yoy_growth_pct": -36.02},
    "CSAI": {"prior_fy_rev_m": 0.6070, "yoy_growth_pct": 124.76},
    # A15: Verified all-class post-IPO total share counts from SEC Form 424B4
    "AI": {"shares_out_post_ipo_m": 95.8480},     # C3.ai: 92,348,010 Class A + 3,499,992 Class B (Dec 2020 424B4)
    "CRWV": {"shares_out_post_ipo_m": 464.0994},  # CoreWeave: 345,997,406 Class A + 118,102,040 Class B (Mar 2025 424B4)
    "GFS": {"shares_out_post_ipo_m": 530.2500},   # GLOBALFOUNDRIES: 500,000,000 base + 30,250,000 primary (Oct 2021 424B4)
}

CORRUPTED_SPLIT_TICKERS = {
    "DKI": (
        "Corrupted yfinance split series: 2025-08-08 Close=$5.48 vs 2026-09-14 "
        "Close=$126.75 with 2026-10-22 0.02 split producing fake +458.5% BHAR."
    ),
    "NEON": (
        "Ticker/CIK collision: 1997-06-18 IPO was New Era of Networks Inc., "
        "which collided with Neonode Inc. (NEON) in SEC/yfinance lookup."
    ),
    "SABA": (
        "Ticker/CIK collision: 2000-04-07 IPO was Saba Software Inc., "
        "which collided with Saba Capital Income & Opportunities Fund (SABA)."
    ),
    "GIGGU": (
        "SPAC unit (BigBear.ai Holdings / GigCapital4 unit) excluded per non-SPAC study scope."
    ),
    "CCCXU": (
        "SPAC unit (Infleqtion / Churchill Capital Corp X unit) excluded per non-SPAC study scope."
    ),
    "TRAK": (
        "SEC CIK collision: 2005-12-13 NASDAQ IPO was Dealertrack Technologies, "
        "which collided with ReposiTrak, Inc. (CIK 0000050471)."
    ),
    "GPCOU": (
        "SPAC unit (Golden Path Acquisition / MicroCloud Hologram unit) excluded per non-SPAC scope."
    ),
    "ASTIU": (
        "Unit ticker (Ascent Solar unit) excluded per common-equity study scope."
    ),
    "RYET": (
        "Reverse-split corrupted stub: 2 trading days in yfinance and 1:30 split distortion."
    ),
    "KNRX": (
        "Reverse-split / OTC migration corrupted stub: 5 trading days in yfinance with missing split metadata."
    ),
    "DTSS": (
        "Corrupted NASDAQ API issue_price ($0.01) producing fake +61,500% Day-1 pop; excluded per audit."
    ),
    "PBTS": (
        "Corrupted OTC reverse-split series (XTKGF) with missing split metadata; excluded per audit."
    ),
    "YMT": (
        "Triple 2026 reverse-split distortion on Day-1 price; excluded per audit."
    ),
    "APLD": (
        "Same-day 1:6 reverse-split distortion on IPO date; excluded per audit."
    ),
}

# Verified IPO-ticker -> current-ticker renames confirmed against SEC CIK metadata
TICKER_REMAP: dict[str, str] = {
    # 1997-2000 Dot-Com renames
    "ONNN": "ON",
    "SACM": "BKYI",
    "PCCC": "CNXN",
    "MIRG": "NTWK",
    "NVTL": "INSG",
    # 2001-2025 verified SEC CIK renames
    "MOSY": "PRSO",
    "BLSW": "BLIN",
    "UBNT": "UI",
    "FB": "META",
    "TXHD": "KOAN",
    "SQ": "XYZ",
    "HEBT": "AIOS",
    "SGH": "PENG",
    "DOMO": "HUCK",
    "WISA": "DVLT",
    "SFET": "ALAR",
    "SLGG": "SUPA",
    "PBTS": "XTKGF",
    "CMBM": "CMBMF",
    "LIZI": "SOGP",
    "ZI": "GTM",
    "TRMR": "NEXN",
    "VRAR": "BTLN",
    "OB": "TEAD",
    "HKIT": "BDAI",
    "ELWS": "PDC",
    "HRYU": "GITS",
    "JUNE": "SUPX",
}

# Verified 1998-1999 Dot-Com Tech non-survivors (documented Day-1 Close & terminal/delisting price)
# Used with Ritter (1991) early-delisting truncation to mitigate survivorship bias in Period 1.
DOTCOM_NON_SURVIVORS: list[dict[str, Any]] = [
    {
        "cik": "0001070001",
        "ticker": "TGLO",
        "company_name": "theglobe.com, inc.",
        "ipo_date": "1998-11-13",
        "issue_price": 9.00,
        "day1_close_unadj": 63.50,
        "terminal_date": "2001-04-20",
        "terminal_price": 0.19,
        "horizons": ["3y"],
        "sic_description": "Services-Computer Processing & Data Preparation",
    },
    {
        "cik": "0001075777",
        "ticker": "PCOR",
        "company_name": "pcOrder.com, Inc.",
        "ipo_date": "1999-02-26",
        "issue_price": 21.00,
        "day1_close_unadj": 47.125,
        "terminal_date": "2000-10-25",
        "terminal_price": 6.375,
        "horizons": ["2y", "3y"],
        "sic_description": "Services-Prepackaged Software",
    },
    {
        "cik": "0001085621",
        "ticker": "MPPP",
        "company_name": "MP3.com, Inc.",
        "ipo_date": "1999-07-21",
        "issue_price": 28.00,
        "day1_close_unadj": 63.31,
        "terminal_date": "2001-08-28",
        "terminal_price": 5.00,
        "horizons": ["2y", "3y"],
        "sic_description": "Services-Computer Processing & Data Preparation",
    },
    {
        "cik": "0001083526",
        "ticker": "CMRC",
        "company_name": "Commerce One, Inc.",
        "ipo_date": "1999-07-01",
        "issue_price": 21.00,
        "day1_close_unadj": 66.00,
        "terminal_date": "2002-07-01",
        "terminal_price": 2.00,
        "horizons": ["3y"],
        "sic_description": "Services-Prepackaged Software",
    },
    {
        "cik": "0001074284",
        "ticker": "VERT",
        "company_name": "VerticalNet, Inc.",
        "ipo_date": "1999-02-11",
        "issue_price": 16.00,
        "day1_close_unadj": 45.375,
        "terminal_date": "2002-02-11",
        "terminal_price": 2.00,
        "horizons": ["3y"],
        "sic_description": "Services-Computer Processing & Data Preparation",
    },
]


def assign_macro_regime(ipo_year: int) -> str:
    if ipo_year <= 2001:
        return "1999_2001_DotCom"
    if ipo_year <= 2019:
        return "2002_2019_PreAI"
    if ipo_year <= 2021:
        return "2020_2021_ZIRP"
    if ipo_year <= 2023:
        return "2022_2023_RateHike"
    return "2024_2026_AI_Wave"


def assign_study_era(ipo_year: int) -> str:
    if ipo_year <= 2000:
        return "1. Dot-Com Boom (1997-2000)"
    if ipo_year <= 2019:
        return "2. Stable Tech (2001-2019)"
    if ipo_year <= 2021:
        return "3. ZIRP Boom (2020-2021)"
    return "4. Modern AI Wave (2022-2026)"


def normalize_yf_df(df: pd.DataFrame) -> pd.DataFrame:
    """Flatten MultiIndex columns if present and normalize tz-naive DatetimeIndex."""
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    if isinstance(out.columns, pd.MultiIndex):
        out.columns = out.columns.get_level_values(0)
    out.index = pd.to_datetime(out.index).tz_localize(None)
    return out.sort_index()


def align_benchmark(
    stock_dates: pd.DatetimeIndex, bench_df: pd.DataFrame
) -> pd.Series:
    """Align benchmark Adj Close to stock_dates using nearest prior trading day."""
    if bench_df.empty or "Adj Close" not in bench_df.columns:
        return pd.Series(dtype=float)
    b = bench_df[["Adj Close"]].dropna().sort_index()
    s = pd.DataFrame({"date": stock_dates}).sort_values("date")
    merged = pd.merge_asof(
        s,
        b.reset_index().rename(columns={"Date": "date"}),
        on="date",
        direction="backward",
    )
    return pd.Series(merged["Adj Close"].values, index=stock_dates)


def compute_max_drawdown(adj_series: pd.Series, max_day_idx: int) -> float | None:
    """Compute worst peak-to-trough drop in Adj Close over Days 0..max_day_idx."""
    if len(adj_series) < 2:
        return None
    sub = adj_series.iloc[: min(len(adj_series), max_day_idx + 1)]
    dd = (sub / sub.cummax()) - 1.0
    return round(float(dd.min()), 6)


def apply_audited_fixes(df: pd.DataFrame) -> pd.DataFrame:
    """Apply verified post-IPO share/AI_Core fixes and exclude corrupted split tickers."""
    out = df.copy()
    for ticker, updates in AUDITED_ROW_FIXES.items():
        mask = out["ticker"] == ticker
        if mask.any():
            for col, val in updates.items():
                out.loc[mask, col] = val

    # Exclude corrupted split tickers (e.g., DKI) and ensure logged in excluded_audit_rows.csv
    drop_mask = out["ticker"].isin(CORRUPTED_SPLIT_TICKERS.keys())
    if drop_mask.any():
        dropped = out[drop_mask].copy()
        dropped["action"] = "EXCLUDE_SPLIT_CORRUPT"
        dropped["audit_notes"] = dropped["ticker"].map(CORRUPTED_SPLIT_TICKERS)
        if EXCLUDED_CSV.exists():
            df_excl = pd.read_csv(
                EXCLUDED_CSV,
                dtype={"cik": str, "ticker": str},
                keep_default_na=False,
                na_values=NA_VALUES,
            )
            existing_tickers = set(df_excl["ticker"].astype(str).str.strip())
            new_dropped = dropped[~dropped["ticker"].isin(existing_tickers)]
            if not new_dropped.empty:
                common_cols = [c for c in df_excl.columns if c in new_dropped.columns]
                df_excl = pd.concat([df_excl, new_dropped[common_cols]], ignore_index=True)
                df_excl.to_csv(EXCLUDED_CSV, index=False)
        else:
            dropped.to_csv(EXCLUDED_CSV, index=False)
        out = out[~drop_mask].reset_index(drop=True)
        print(f"Excluded corrupted split ticker(s): {list(CORRUPTED_SPLIT_TICKERS.keys())}")

    return out


def main() -> None:
    input_path = INPUT_PATCHED_CSV if INPUT_PATCHED_CSV.exists() else INPUT_CLS_CSV
    df_cls = pd.read_csv(
        input_path,
        dtype={"cik": str, "ticker": str},
        keep_default_na=False,
        na_values=NA_VALUES,
    )
    df_seed = pd.read_csv(
        INPUT_SEED_CSV,
        dtype={"cik": str, "sic_code": str},
        keep_default_na=False,
        na_values=NA_VALUES,
        usecols=[
            "cik",
            "issue_price",
            "shares_offered",
            "exchange",
            "sic_code",
            "sic_description",
        ],
    )
    df_cls["cik"] = df_cls["cik"].str.zfill(10)
    df_seed["cik"] = df_seed["cik"].str.zfill(10)
    df = df_cls.merge(df_seed, on="cik", how="left")
    df = apply_audited_fixes(df)

    # Verify ticker "NA" is intact if present
    na_count = int((df["ticker"] == "NA").sum())
    print(f"Loaded {len(df)} audited IPOs from {input_path.name} (ticker 'NA' rows: {na_count})")

    today = pd.Timestamp.today().normalize()
    df["ipo_dt"] = pd.to_datetime(df["ipo_date"])

    # Eligibility cutoffs per Ritter (1991) / Barber & Lyon (1997): H/252*365 + 15 days
    cutoffs = {
        h: today - pd.Timedelta(days=int(round((days / 252.0) * 365.0 + 15.0)))
        for h, days in HORIZONS.items()
    }
    too_recent_mask = df["ipo_dt"] > cutoffs["6m"]
    df_too_recent = df[too_recent_mask].drop(columns=["ipo_dt"])
    df_too_recent.to_csv(TOO_RECENT_CSV, index=False)
    print(
        f"Filtered {len(df_too_recent)} too-recent IPOs (ipo_date > {cutoffs['6m'].date()}) "
        f"to {TOO_RECENT_CSV.name}"
    )

    df_work = df[~too_recent_mask].copy().reset_index(drop=True)
    if df_work.empty:
        print("No eligible IPOs remaining.")
        return

    min_start = (df_work["ipo_dt"].min() - pd.Timedelta(days=10)).strftime("%Y-%m-%d")
    max_end = (today + pd.Timedelta(days=1)).strftime("%Y-%m-%d")

    print(f"Downloading benchmarks ^GSPC, ^IXIC, SPY (total return), IWM (Russell 2000), and ^RUT ({min_start} to {max_end})...")
    sp500_df = normalize_yf_df(
        yf.download("^GSPC", start=min_start, end=max_end, auto_adjust=False, progress=False)
    )
    nasdaq_df = normalize_yf_df(
        yf.download("^IXIC", start=min_start, end=max_end, auto_adjust=False, progress=False)
    )
    spy_df = normalize_yf_df(
        yf.download("SPY", start=min_start, end=max_end, auto_adjust=False, progress=False)
    )
    iwm_raw_df = normalize_yf_df(
        yf.download("IWM", start=min_start, end=max_end, auto_adjust=False, progress=False)
    )
    rut_df = normalize_yf_df(
        yf.download("^RUT", start=min_start, end=max_end, auto_adjust=False, progress=False)
    )
    # Back-splice ^RUT into IWM prior to IWM inception (2000-05-26) for 1997-2000 Dot-Com coverage
    if not iwm_raw_df.empty and not rut_df.empty:
        iwm_start = iwm_raw_df.index[0]
        rut_pre = rut_df[rut_df.index < iwm_start][["Adj Close"]].dropna()
        rut_at = rut_df[rut_df.index >= iwm_start]["Adj Close"].dropna()
        if not rut_pre.empty and not rut_at.empty:
            scale = float(iwm_raw_df["Adj Close"].iloc[0]) / float(rut_at.iloc[0])
            rut_spliced = pd.DataFrame({"Adj Close": rut_pre["Adj Close"] * scale}, index=rut_pre.index)
            iwm_df = pd.concat([rut_spliced, iwm_raw_df[["Adj Close"]].dropna()]).sort_index()
        else:
            iwm_df = iwm_raw_df[["Adj Close"]].dropna()
    else:
        iwm_df = iwm_raw_df

    benchmarks = {
        "sp500": sp500_df,
        "nasdaq": nasdaq_df,
        "spy": spy_df,
        "iwm": iwm_df,
    }

    early_delist_rows: list[dict[str, Any]] = []
    curve_frames: list[pd.DataFrame] = []
    enriched_rows: list[dict[str, Any]] = []

    total = len(df_work)
    print(f"Downloading 3-year price histories & computing multi-horizon BHAR for {total} IPOs...")

    for idx, row in df_work.iterrows():
        ticker = str(row["ticker"]).strip()
        yf_ticker = TICKER_REMAP.get(ticker, ticker)
        ipo_dt = row["ipo_dt"]
        ipo_year = ipo_dt.year
        macro_regime = assign_macro_regime(ipo_year)
        study_era = assign_study_era(ipo_year)

        start_str = (ipo_dt - pd.Timedelta(days=2)).strftime("%Y-%m-%d")
        end_dt = min(ipo_dt + pd.Timedelta(days=1150), today + pd.Timedelta(days=1))
        end_str = end_dt.strftime("%Y-%m-%d")

        try:
            px_df = normalize_yf_df(
                yf.download(
                    yf_ticker,
                    start=start_str,
                    end=end_str,
                    auto_adjust=False,
                    progress=False,
                )
            )
        except Exception as exc:
            print(f"[WARN] yfinance download error for {yf_ticker}: {exc}")
            px_df = pd.DataFrame()

        try:
            splits = yf.Ticker(yf_ticker).splits
            if splits is not None and not splits.empty:
                splits.index = pd.to_datetime(splits.index).tz_localize(None)
            else:
                splits = pd.Series(dtype=float)
        except Exception:
            splits = pd.Series(dtype=float)

        if not px_df.empty and "Close" in px_df.columns and "Adj Close" in px_df.columns:
            px_df = px_df.dropna(subset=["Close", "Adj Close"])
            on_or_after = px_df[px_df.index >= ipo_dt]
            if not on_or_after.empty:
                px_df = on_or_after

        n_days = len(px_df)
        day1_close_unadj = None
        day1_pop_pct = None
        valuation_day1_m = None
        ps_multiple = None
        max_drawdown_6m = None
        max_drawdown_1y = None
        volatility_6m = None

        horizon_metrics: dict[str, Any] = {}
        for h_name in HORIZONS:
            elig = bool(ipo_dt <= cutoffs[h_name])
            horizon_metrics[f"eligible_{h_name}"] = elig
            horizon_metrics[f"delisted_before_{h_name}"] = False
            horizon_metrics[f"stock_ret_{h_name}"] = None
            horizon_metrics[f"offer_stock_ret_{h_name}"] = None
            for b_key in ("sp500", "nasdaq", "spy", "iwm"):
                horizon_metrics[f"{b_key}_ret_{h_name}"] = None
                horizon_metrics[f"bhar_{h_name}_{b_key}"] = None
                horizon_metrics[f"ratio_ar_{h_name}_{b_key}"] = None
                horizon_metrics[f"offer_bhar_{h_name}_{b_key}"] = None

        offer_to_day1_ret: float | None = None
        if n_days >= 1:
            day0_date = px_df.index[0]
            raw_close_d0 = float(px_df["Close"].iloc[0])

            post_splits = (
                splits[splits.index > day0_date] if not splits.empty else pd.Series(dtype=float)
            )
            split_factor = float(post_splits.prod()) if not post_splits.empty else 1.0
            day1_close_unadj = round(raw_close_d0 * split_factor, 4)

            issue_price = row.get("issue_price")
            if pd.notna(issue_price) and float(issue_price) > 0:
                issue_p = float(issue_price)
                ratio = day1_close_unadj / issue_p
                if ratio > 10.0 or ratio < 0.1:
                    print(
                        f"[WARN] Extreme Day-1 ratio for {ticker} ({row['ipo_date']}): "
                        f"day1_close={day1_close_unadj:.4f}, issue={issue_p:.4f}, ratio={ratio:.4f}"
                    )
                else:
                    offer_to_day1_ret = ratio - 1.0
                day1_pop_pct = round(((day1_close_unadj - issue_p) / issue_p) * 100.0, 2)

            shares_m = row.get("shares_out_post_ipo_m")
            if pd.notna(shares_m) and float(shares_m) > 0:
                # Guard against split-corrupted day1_close_unadj distorting VW weights
                valid_price_for_val = day1_close_unadj
                if pd.notna(issue_price) and float(issue_price) > 0:
                    _ratio = day1_close_unadj / float(issue_price)
                    if _ratio > 10.0 or _ratio < 0.1:
                        valid_price_for_val = float(issue_price)
                valuation_day1_m = round(valid_price_for_val * float(shares_m), 4)
                ttm_rev = row.get("ttm_rev_m")
                if pd.notna(ttm_rev) and float(ttm_rev) > 0:
                    ps_multiple = round(valuation_day1_m / float(ttm_rev), 4)

            adj = px_df["Adj Close"].astype(float)
            stock_ret = (adj / float(adj.iloc[0])) - 1.0

            bench_ret_series: dict[str, pd.Series] = {}
            bench_bhar_series: dict[str, pd.Series] = {}
            for b_key, b_df in benchmarks.items():
                b_aligned = align_benchmark(px_df.index, b_df)
                b_ret = (
                    (b_aligned / float(b_aligned.iloc[0])) - 1.0
                    if not b_aligned.empty and pd.notna(b_aligned.iloc[0])
                    else pd.Series(np.nan, index=px_df.index)
                )
                bench_ret_series[b_key] = b_ret
                bench_bhar_series[b_key] = stock_ret - b_ret

            # Compute multi-horizon returns with Ritter (1991) truncation for early delistings
            if n_days >= 2:
                for h_name, d_h in HORIZONS.items():
                    if not horizon_metrics[f"eligible_{h_name}"]:
                        continue
                    if n_days > d_h:
                        end_idx = d_h
                        horizon_metrics[f"delisted_before_{h_name}"] = False
                    else:
                        end_idx = n_days - 1
                        horizon_metrics[f"delisted_before_{h_name}"] = True

                    s_r = float(stock_ret.iloc[end_idx])
                    o_r = (
                        (1.0 + offer_to_day1_ret) * (1.0 + s_r) - 1.0
                        if offer_to_day1_ret is not None
                        else None
                    )
                    horizon_metrics[f"stock_ret_{h_name}"] = round(s_r, 6)
                    if o_r is not None:
                        horizon_metrics[f"offer_stock_ret_{h_name}"] = round(o_r, 6)
                    for b_key in ("sp500", "nasdaq", "spy", "iwm"):
                        b_ser = bench_ret_series[b_key]
                        b_r = float(b_ser.iloc[end_idx]) if pd.notna(b_ser.iloc[end_idx]) else None
                        if b_r is not None:
                            horizon_metrics[f"{b_key}_ret_{h_name}"] = round(b_r, 6)
                            horizon_metrics[f"bhar_{h_name}_{b_key}"] = round(s_r - b_r, 6)
                            if (1.0 + b_r) > 0:
                                horizon_metrics[f"ratio_ar_{h_name}_{b_key}"] = round(
                                    ((1.0 + s_r) / (1.0 + b_r)) - 1.0, 6
                                )
                            if o_r is not None:
                                horizon_metrics[f"offer_bhar_{h_name}_{b_key}"] = round(o_r - b_r, 6)

                if horizon_metrics["eligible_6m"]:
                    max_drawdown_6m = compute_max_drawdown(adj, 126)
                    daily_rets_6m = adj.iloc[: min(n_days, 127)].pct_change().dropna()
                    if len(daily_rets_6m) >= 2:
                        volatility_6m = round(float(daily_rets_6m.std(ddof=1) * math.sqrt(252.0)), 6)
                if horizon_metrics["eligible_1y"]:
                    max_drawdown_1y = compute_max_drawdown(adj, 252)

            if n_days <= 126:
                early_delist_rows.append(
                    {
                        "cik": row["cik"],
                        "ticker": ticker,
                        "company_name": row["company_name"],
                        "ipo_date": row["ipo_date"],
                        "category": row["category"],
                        "macro_regime": macro_regime,
                        "trading_days_count": n_days,
                        "last_trading_date": px_df.index[-1].strftime("%Y-%m-%d"),
                        "last_bhar_sp500": horizon_metrics["bhar_6m_sp500"],
                        "last_bhar_nasdaq": horizon_metrics["bhar_6m_nasdaq"],
                    }
                )

            # Daily cumulative BHAR curve up to Day 756 (3 years)
            cap = min(n_days, 757)
            curve_frames.append(
                pd.DataFrame(
                    {
                        "cik": row["cik"],
                        "ticker": ticker,
                        "category": row["category"],
                        "ai_tier": row["ai_tier"],
                        "macro_regime": macro_regime,
                        "study_era": study_era,
                        "trading_day": np.arange(cap, dtype=int),
                        "date": px_df.index[:cap].strftime("%Y-%m-%d"),
                        "adj_close": adj.iloc[:cap].values,
                        "bhar_sp500": bench_bhar_series["sp500"].iloc[:cap].values,
                        "bhar_nasdaq": bench_bhar_series["nasdaq"].iloc[:cap].values,
                        "bhar_spy": bench_bhar_series["spy"].iloc[:cap].values,
                        "bhar_iwm": bench_bhar_series["iwm"].iloc[:cap].values,
                    }
                )
            )
        else:
            for h_name in HORIZONS:
                if horizon_metrics[f"eligible_{h_name}"]:
                    horizon_metrics[f"delisted_before_{h_name}"] = True
            early_delist_rows.append(
                {
                    "cik": row["cik"],
                    "ticker": ticker,
                    "company_name": row["company_name"],
                    "ipo_date": row["ipo_date"],
                    "category": row["category"],
                    "macro_regime": macro_regime,
                    "trading_days_count": 0,
                    "last_trading_date": None,
                    "last_bhar_sp500": None,
                    "last_bhar_nasdaq": None,
                }
            )

        if n_days >= 2:
            outcome_status = (
                "Recovered_Ticker_Rename" if yf_ticker != ticker else "Active_Original_Ticker"
            )
        else:
            outcome_status = (
                "Delisted_Or_Acquired_Remapped" if yf_ticker != ticker else "Delisted_Or_Acquired"
            )

        rec = row.drop(labels=["ipo_dt"]).to_dict()
        rec.update(
            {
                "yf_ticker_used": yf_ticker,
                "outcome_status": outcome_status,
                "ipo_year": ipo_year,
                "macro_regime": macro_regime,
                "study_era": study_era,
                "trading_days_count": n_days,
                "day1_close_unadj": day1_close_unadj,
                "day1_pop_pct": day1_pop_pct,
                "valuation_day1_m": valuation_day1_m,
                "ps_multiple": ps_multiple,
                "max_drawdown_6m": max_drawdown_6m,
                "max_drawdown_1y": max_drawdown_1y,
                "volatility_6m": volatility_6m,
            }
        )
        rec.update(horizon_metrics)
        enriched_rows.append(rec)

        if (idx + 1) % 50 == 0 or (idx + 1) == total:
            print(f"  Processed {idx + 1}/{total} tickers...")

    df_all = pd.DataFrame(enriched_rows)
    pd.DataFrame(early_delist_rows).to_csv(EARLY_DELIST_CSV, index=False)

    # Include all Tech/AI IPOs with valid market price data (>= 2 trading days) in master_ipo_dataset.csv.
    # Firms with 0/1 trading days (no yfinance price history) go to pre_revenue_cohort.csv / unpriced audit.
    valid_price_mask = df_all["trading_days_count"] >= 2
    df_pre_rev = df_all[~valid_price_mask].reset_index(drop=True)
    df_master = df_all[valid_price_mask].reset_index(drop=True)

    # Append verified Dot-Com Tech non-survivors (drop any recycled-ticker placeholder rows first)
    ns_tickers = {ns["ticker"] for ns in DOTCOM_NON_SURVIVORS}
    df_pre_rev = df_pre_rev[~df_pre_rev["ticker"].isin(ns_tickers)].reset_index(drop=True)
    df_master = df_master[~df_master["ticker"].isin(ns_tickers)].reset_index(drop=True)

    ns_rows: list[dict[str, Any]] = []
    for ns in DOTCOM_NON_SURVIVORS:
        ipo_d = pd.Timestamp(ns["ipo_date"])
        term_d = pd.Timestamp(ns["terminal_date"])
        t_days_est = max(1, int(round((term_d - ipo_d).days * 252.0 / 365.0)))
        o2d1 = (ns["day1_close_unadj"] / ns["issue_price"]) - 1.0

        # A5: Use actual yfinance daily price series when available (e.g. TGLO has 619 trading days),
        # otherwise compute all 4 horizons using geometric path prior to delisting and exact Ritter (1991)
        # truncation at/after delisting so all 5 Dot-Com non-survivors appear in every horizon (6M, 1Y, 2Y, 3Y).
        try:
            ns_px = normalize_yf_df(
                yf.download(
                    ns["ticker"],
                    start=(ipo_d - pd.Timedelta(days=2)).strftime("%Y-%m-%d"),
                    end=(term_d + pd.Timedelta(days=15)).strftime("%Y-%m-%d"),
                    auto_adjust=False,
                    progress=False,
                )
            )
            if not ns_px.empty and "Adj Close" in ns_px.columns:
                ns_px = ns_px.dropna(subset=["Adj Close"])
                ns_px = ns_px[ns_px.index >= ipo_d]
        except Exception:
            ns_px = pd.DataFrame()

        has_daily = len(ns_px) >= 127
        actual_days = len(ns_px) if has_daily else t_days_est

        rec_ns: dict[str, Any] = {col: None for col in df_master.columns}
        rec_ns.update(
            {
                "cik": ns["cik"],
                "ticker": ns["ticker"],
                "yf_ticker_used": ns["ticker"],
                "outcome_status": (
                    "DotCom_Verified_NonSurvivor_DailyYF"
                    if has_daily
                    else "DotCom_Verified_NonSurvivor"
                ),
                "company_name": ns["company_name"],
                "ipo_date": ns["ipo_date"],
                "ipo_year": ipo_d.year,
                "issue_price": ns["issue_price"],
                "day1_close_unadj": ns["day1_close_unadj"],
                "day1_pop_pct": round(o2d1 * 100.0, 2),
                "sic_description": ns["sic_description"],
                "category": "Trad_Tech",
                "ai_tier": "Non_AI",
                "macro_regime": assign_macro_regime(ipo_d.year),
                "study_era": assign_study_era(ipo_d.year),
                "trading_days_count": actual_days,
            }
        )

        if has_daily:
            adj_ns = ns_px["Adj Close"].astype(float)
            s_ret_ser = (adj_ns / float(adj_ns.iloc[0])) - 1.0
            rec_ns["max_drawdown_6m"] = compute_max_drawdown(adj_ns, 126)
            rec_ns["max_drawdown_1y"] = compute_max_drawdown(adj_ns, 252)
            daily_r6 = adj_ns.iloc[: min(len(adj_ns), 127)].pct_change().dropna()
            if len(daily_r6) >= 2:
                rec_ns["volatility_6m"] = round(float(daily_r6.std(ddof=1) * math.sqrt(252.0)), 6)

            ns_bench_ret: dict[str, pd.Series] = {}
            ns_bench_bhar: dict[str, pd.Series] = {}
            for b_key, b_df in benchmarks.items():
                ba = align_benchmark(ns_px.index, b_df)
                br = (ba / float(ba.iloc[0])) - 1.0 if not ba.empty and pd.notna(ba.iloc[0]) else pd.Series(np.nan, index=ns_px.index)
                ns_bench_ret[b_key] = br
                ns_bench_bhar[b_key] = s_ret_ser - br

            for h_name, d_h in HORIZONS.items():
                rec_ns[f"eligible_{h_name}"] = True
                if len(ns_px) > d_h:
                    end_i = d_h
                    rec_ns[f"delisted_before_{h_name}"] = False
                else:
                    end_i = len(ns_px) - 1
                    rec_ns[f"delisted_before_{h_name}"] = True
                sr = float(s_ret_ser.iloc[end_i])
                or_v = (1.0 + o2d1) * (1.0 + sr) - 1.0
                rec_ns[f"stock_ret_{h_name}"] = round(sr, 6)
                rec_ns[f"offer_stock_ret_{h_name}"] = round(or_v, 6)
                for b_key in ("sp500", "nasdaq", "spy", "iwm"):
                    br_v = float(ns_bench_ret[b_key].iloc[end_i]) if pd.notna(ns_bench_ret[b_key].iloc[end_i]) else None
                    if br_v is not None:
                        rec_ns[f"{b_key}_ret_{h_name}"] = round(br_v, 6)
                        rec_ns[f"bhar_{h_name}_{b_key}"] = round(sr - br_v, 6)
                        if (1.0 + br_v) > 0:
                            rec_ns[f"ratio_ar_{h_name}_{b_key}"] = round(((1.0 + sr) / (1.0 + br_v)) - 1.0, 6)
                        rec_ns[f"offer_bhar_{h_name}_{b_key}"] = round(or_v - br_v, 6)

            cap_ns = min(len(ns_px), 757)
            curve_frames.append(
                pd.DataFrame(
                    {
                        "cik": ns["cik"],
                        "ticker": ns["ticker"],
                        "category": "Trad_Tech",
                        "ai_tier": "Non_AI",
                        "macro_regime": assign_macro_regime(ipo_d.year),
                        "study_era": assign_study_era(ipo_d.year),
                        "trading_day": np.arange(cap_ns, dtype=int),
                        "date": ns_px.index[:cap_ns].strftime("%Y-%m-%d"),
                        "adj_close": adj_ns.iloc[:cap_ns].values,
                        "bhar_sp500": ns_bench_bhar["sp500"].iloc[:cap_ns].values,
                        "bhar_nasdaq": ns_bench_bhar["nasdaq"].iloc[:cap_ns].values,
                        "bhar_spy": ns_bench_bhar["spy"].iloc[:cap_ns].values,
                        "bhar_iwm": ns_bench_bhar["iwm"].iloc[:cap_ns].values,
                    }
                )
            )
        else:
            p0 = float(ns["day1_close_unadj"])
            p_term = float(ns["terminal_price"])
            for h_name, d_h in HORIZONS.items():
                rec_ns[f"eligible_{h_name}"] = True
                if d_h < t_days_est:
                    # Geometric path interpolation between Day-1 close and verified terminal price
                    frac = d_h / float(t_days_est)
                    p_h = p0 * ((p_term / p0) ** frac)
                    end_d = ipo_d + pd.Timedelta(days=int(round(d_h * 365.0 / 252.0)))
                    rec_ns[f"delisted_before_{h_name}"] = False
                else:
                    # Ritter (1991) early-delisting truncation at terminal date/price
                    p_h = p_term
                    end_d = term_d
                    rec_ns[f"delisted_before_{h_name}"] = True

                sr = (p_h / p0) - 1.0
                or_v = (p_h / float(ns["issue_price"])) - 1.0
                rec_ns[f"stock_ret_{h_name}"] = round(sr, 6)
                rec_ns[f"offer_stock_ret_{h_name}"] = round(or_v, 6)
                for b_key, b_df in benchmarks.items():
                    b_sub = b_df["Adj Close"].dropna()
                    b0 = float(b_sub.loc[b_sub.index >= ipo_d].iloc[0])
                    b1 = float(b_sub.loc[b_sub.index <= end_d].iloc[-1])
                    br_v = (b1 / b0) - 1.0
                    rec_ns[f"{b_key}_ret_{h_name}"] = round(br_v, 6)
                    rec_ns[f"bhar_{h_name}_{b_key}"] = round(sr - br_v, 6)
                    if (1.0 + br_v) > 0:
                        rec_ns[f"ratio_ar_{h_name}_{b_key}"] = round(((1.0 + sr) / (1.0 + br_v)) - 1.0, 6)
                    rec_ns[f"offer_bhar_{h_name}_{b_key}"] = round(or_v - br_v, 6)
        ns_rows.append(rec_ns)

    df_master = pd.concat([df_master, pd.DataFrame(ns_rows)], ignore_index=True)
    print(f"Added {len(ns_rows)} verified Dot-Com Tech non-survivors to master cohort.")

    df_pre_rev.to_csv(PRE_REV_CSV, index=False)
    df_master.to_csv(MASTER_CSV, index=False)

    df_curves = (
        pd.concat(curve_frames, ignore_index=True)
        if curve_frames
        else pd.DataFrame(
            columns=[
                "cik",
                "ticker",
                "category",
                "ai_tier",
                "macro_regime",
                "study_era",
                "trading_day",
                "date",
                "adj_close",
                "bhar_sp500",
                "bhar_nasdaq",
            ]
        )
    )
    df_curves.to_parquet(CURVES_PARQUET, index=False)

    print("\n=== Multi-Horizon Market BHAR Summary ===")
    print(f"Master modeling cohort: {len(df_master)} -> {MASTER_CSV.name}")
    print(f"Pre-revenue cohort:     {len(df_pre_rev)} -> {PRE_REV_CSV.name}")
    print(f"Daily BHAR curve rows:  {len(df_curves)} -> {CURVES_PARQUET.name}")
    for h_name in HORIZONS:
        n_valid = int(df_master[f"bhar_{h_name}_sp500"].notna().sum())
        n_trunc = int(
            (df_master[f"bhar_{h_name}_sp500"].notna() & df_master[f"delisted_before_{h_name}"]).sum()
        )
        print(f"  Horizon {h_name:2s}: valid BHAR = {n_valid:3d} (incl. {n_trunc:2d} truncated delistings)")


if __name__ == "__main__":
    main()
