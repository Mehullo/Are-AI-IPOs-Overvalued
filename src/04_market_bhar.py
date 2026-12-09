"""Download market prices, compute split-safe IPO valuation and BHAR, and export cohorts.

Reads data/03_classified_fundamentals.csv (merged with issue_price, exchange,
sic_code, sic_description from data/raw_ipo_seed.csv), filters out IPOs within
190 calendar days of today, downloads daily prices via yfinance (auto_adjust=False)
plus ^GSPC and ^IXIC benchmarks, computes Day-1 pop, Day-1 valuation, P/S multiple,
BHAR (1m/3m/6m vs S&P 500, 6m vs NASDAQ), max_drawdown_6m, volatility_6m,
tracks early delistings (<127 trading days), separates pre-revenue firms, and
exports data/master_ipo_dataset.csv and data/daily_bhar_curves.parquet.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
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

TOO_RECENT_CSV = DATA_DIR / "too_recent_ipos.csv"
EARLY_DELIST_CSV = DATA_DIR / "early_delistings.csv"
PRE_REV_CSV = DATA_DIR / "pre_revenue_cohort.csv"
MASTER_CSV = DATA_DIR / "master_ipo_dataset.csv"
CURVES_PARQUET = DATA_DIR / "daily_bhar_curves.parquet"

RECENT_CUTOFF_DAYS = 190
MIN_TRADING_DAYS_6M = 127  # Day 0 .. Day 126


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


def normalize_yf_df(df: pd.DataFrame) -> pd.DataFrame:
    """Flatten MultiIndex columns if present and normalize tz-naive DatetimeIndex."""
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    if isinstance(out.columns, pd.MultiIndex):
        out.columns = out.columns.get_level_values(0)
    out.index = pd.to_datetime(out.index).tz_localize(None)
    out = out.sort_index()
    return out


def align_benchmark(
    stock_dates: pd.DatetimeIndex, bench_df: pd.DataFrame
) -> pd.Series:
    """Align benchmark Adj Close to stock_dates using nearest prior trading day."""
    if bench_df.empty or "Adj Close" not in bench_df.columns:
        return pd.Series(dtype=float)
    b = bench_df[["Adj Close"]].dropna().sort_index()
    s = pd.DataFrame({"date": stock_dates}).sort_values("date")
    merged = pd.merge_asof(
        s, b.reset_index().rename(columns={"Date": "date"}), on="date", direction="backward"
    )
    return pd.Series(merged["Adj Close"].values, index=stock_dates)


def main() -> None:
    input_path = INPUT_PATCHED_CSV if INPUT_PATCHED_CSV.exists() else INPUT_CLS_CSV
    df_cls = pd.read_csv(
        input_path,
        dtype={"cik": str, "ticker": str},
        keep_default_na=False,
        na_values=[""],
    )
    df_seed = pd.read_csv(
        INPUT_SEED_CSV,
        dtype={"cik": str, "sic_code": str},
        keep_default_na=False,
        na_values=[""],
        usecols=["cik", "issue_price", "shares_offered", "exchange", "sic_code", "sic_description"],
    )
    df_cls["cik"] = df_cls["cik"].str.zfill(10)
    df_seed["cik"] = df_seed["cik"].str.zfill(10)
    df = df_cls.merge(df_seed, on="cik", how="left")

    today = pd.Timestamp.today().normalize()
    cutoff_date = today - pd.Timedelta(days=RECENT_CUTOFF_DAYS)
    df["ipo_dt"] = pd.to_datetime(df["ipo_date"])

    too_recent_mask = df["ipo_dt"] > cutoff_date
    df_too_recent = df[too_recent_mask].drop(columns=["ipo_dt"])
    df_too_recent.to_csv(TOO_RECENT_CSV, index=False)
    print(
        f"Filtered {len(df_too_recent)} too-recent IPOs (ipo_date > {cutoff_date.date()}) "
        f"to {TOO_RECENT_CSV}"
    )

    df_work = df[~too_recent_mask].copy().reset_index(drop=True)
    if df_work.empty:
        print("No IPOs remaining after recency filter.")
        return

    min_start = (df_work["ipo_dt"].min() - pd.Timedelta(days=10)).strftime("%Y-%m-%d")
    max_end = min(
        today + pd.Timedelta(days=1),
        df_work["ipo_dt"].max() + pd.Timedelta(days=405),
    ).strftime("%Y-%m-%d")

    print(f"Downloading benchmarks ^GSPC and ^IXIC ({min_start} to {max_end})...")
    sp500_df = normalize_yf_df(
        yf.download("^GSPC", start=min_start, end=max_end, auto_adjust=False, progress=False)
    )
    nasdaq_df = normalize_yf_df(
        yf.download("^IXIC", start=min_start, end=max_end, auto_adjust=False, progress=False)
    )

    early_delist_rows: list[dict[str, Any]] = []
    curve_frames: list[pd.DataFrame] = []
    enriched_rows: list[dict[str, Any]] = []

    total = len(df_work)
    print(f"Processing market prices & BHAR for {total} IPOs...")

    for idx, row in df_work.iterrows():
        ticker = str(row["ticker"]).strip()
        ipo_dt = row["ipo_dt"]
        ipo_year = ipo_dt.year
        macro_regime = assign_macro_regime(ipo_year)

        start_str = (ipo_dt - pd.Timedelta(days=2)).strftime("%Y-%m-%d")
        end_str = (ipo_dt + pd.Timedelta(days=400)).strftime("%Y-%m-%d")

        try:
            px_df = normalize_yf_df(
                yf.download(
                    ticker,
                    start=start_str,
                    end=end_str,
                    auto_adjust=False,
                    progress=False,
                )
            )
        except Exception as exc:
            print(f"[WARN] yfinance download error for {ticker}: {exc}")
            px_df = pd.DataFrame()

        try:
            splits = yf.Ticker(ticker).splits
            if splits is not None and not splits.empty:
                splits.index = pd.to_datetime(splits.index).tz_localize(None)
            else:
                splits = pd.Series(dtype=float)
        except Exception:
            splits = pd.Series(dtype=float)

        # Anchor Day 0 on first trading day >= ipo_dt (or first available in window)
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
        bhar_1m_sp500 = None
        bhar_3m_sp500 = None
        bhar_6m_sp500 = None
        bhar_6m_nasdaq = None
        max_drawdown_6m = None
        volatility_6m = None
        delisted_early = n_days < MIN_TRADING_DAYS_6M

        if n_days >= 1:
            day0_date = px_df.index[0]
            raw_close_d0 = float(px_df["Close"].iloc[0])

            # Undo post-IPO splits on Close if splits occurred after Day 0
            post_splits = splits[splits.index > day0_date] if not splits.empty else pd.Series(dtype=float)
            split_factor = float(post_splits.prod()) if not post_splits.empty else 1.0
            day1_close_unadj = round(raw_close_d0 * split_factor, 4)

            issue_price = row.get("issue_price")
            if pd.notna(issue_price) and float(issue_price) > 0:
                issue_p = float(issue_price)
                ratio = day1_close_unadj / issue_p
                if ratio > 10.0 or ratio < 0.1:
                    print(
                        f"[WARN] Extreme Day-1 price ratio for {ticker} ({row['ipo_date']}): "
                        f"day1_close={day1_close_unadj:.4f}, issue_price={issue_p:.4f}, "
                        f"ratio={ratio:.4f}, splits_count={len(splits)}"
                    )
                day1_pop_pct = round(((day1_close_unadj - issue_p) / issue_p) * 100.0, 2)

            shares_m = row.get("shares_out_post_ipo_m")
            if pd.notna(shares_m) and float(shares_m) > 0:
                valuation_day1_m = round(day1_close_unadj * float(shares_m), 4)
                ttm_rev = row.get("ttm_rev_m")
                if pd.notna(ttm_rev) and float(ttm_rev) > 0:
                    ps_multiple = round(valuation_day1_m / float(ttm_rev), 4)

            adj = px_df["Adj Close"].astype(float)
            stock_ret = (adj / float(adj.iloc[0])) - 1.0

            sp_aligned = align_benchmark(px_df.index, sp500_df)
            ix_aligned = align_benchmark(px_df.index, nasdaq_df)

            bhar_sp = (
                stock_ret - ((sp_aligned / float(sp_aligned.iloc[0])) - 1.0)
                if not sp_aligned.empty and pd.notna(sp_aligned.iloc[0])
                else pd.Series(np.nan, index=px_df.index)
            )
            bhar_ix = (
                stock_ret - ((ix_aligned / float(ix_aligned.iloc[0])) - 1.0)
                if not ix_aligned.empty and pd.notna(ix_aligned.iloc[0])
                else pd.Series(np.nan, index=px_df.index)
            )

            if n_days > 21 and pd.notna(bhar_sp.iloc[21]):
                bhar_1m_sp500 = round(float(bhar_sp.iloc[21]), 6)
            if n_days > 63 and pd.notna(bhar_sp.iloc[63]):
                bhar_3m_sp500 = round(float(bhar_sp.iloc[63]), 6)
            if n_days > 126:
                if pd.notna(bhar_sp.iloc[126]):
                    bhar_6m_sp500 = round(float(bhar_sp.iloc[126]), 6)
                if pd.notna(bhar_ix.iloc[126]):
                    bhar_6m_nasdaq = round(float(bhar_ix.iloc[126]), 6)

                adj_6m = adj.iloc[:127]
                dd_6m = (adj_6m / adj_6m.cummax()) - 1.0
                max_drawdown_6m = round(float(dd_6m.min()), 6)
                daily_rets = adj_6m.pct_change().dropna()
                if len(daily_rets) >= 2:
                    volatility_6m = round(float(daily_rets.std(ddof=1) * math.sqrt(252.0)), 6)

            if delisted_early:
                last_sp = float(bhar_sp.iloc[-1]) if pd.notna(bhar_sp.iloc[-1]) else None
                last_ix = float(bhar_ix.iloc[-1]) if pd.notna(bhar_ix.iloc[-1]) else None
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
                        "last_bhar_sp500": round(last_sp, 6) if last_sp is not None else None,
                        "last_bhar_nasdaq": round(last_ix, 6) if last_ix is not None else None,
                    }
                )

            # Store daily BHAR curve (up to 252 trading days)
            cap = min(n_days, 253)
            curve_frames.append(
                pd.DataFrame(
                    {
                        "cik": row["cik"],
                        "ticker": ticker,
                        "category": row["category"],
                        "ai_tier": row["ai_tier"],
                        "macro_regime": macro_regime,
                        "trading_day": np.arange(cap, dtype=int),
                        "date": px_df.index[:cap].strftime("%Y-%m-%d"),
                        "adj_close": adj.iloc[:cap].values,
                        "bhar_sp500": bhar_sp.iloc[:cap].values,
                        "bhar_nasdaq": bhar_ix.iloc[:cap].values,
                    }
                )
            )
        else:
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

        rec = row.drop(labels=["ipo_dt"]).to_dict()
        rec.update(
            {
                "ipo_year": ipo_year,
                "macro_regime": macro_regime,
                "trading_days_count": n_days,
                "delisted_early": delisted_early,
                "day1_close_unadj": day1_close_unadj,
                "day1_pop_pct": day1_pop_pct,
                "valuation_day1_m": valuation_day1_m,
                "ps_multiple": ps_multiple,
                "bhar_1m_sp500": bhar_1m_sp500,
                "bhar_3m_sp500": bhar_3m_sp500,
                "bhar_6m_sp500": bhar_6m_sp500,
                "bhar_6m_nasdaq": bhar_6m_nasdaq,
                "max_drawdown_6m": max_drawdown_6m,
                "volatility_6m": volatility_6m,
            }
        )
        enriched_rows.append(rec)

        if (idx + 1) % 50 == 0 or (idx + 1) == total:
            print(f"  Processed {idx + 1}/{total} tickers...")

    df_all = pd.DataFrame(enriched_rows)
    df_early = pd.DataFrame(early_delist_rows)
    df_early.to_csv(EARLY_DELIST_CSV, index=False)

    pre_rev_mask = df_all["ttm_rev_m"].isna() | (df_all["ttm_rev_m"] <= 0)
    df_pre_rev = df_all[pre_rev_mask].reset_index(drop=True)
    df_master = df_all[~pre_rev_mask].reset_index(drop=True)

    df_pre_rev.to_csv(PRE_REV_CSV, index=False)
    df_master.to_csv(MASTER_CSV, index=False)

    if curve_frames:
        df_curves = pd.concat(curve_frames, ignore_index=True)
    else:
        df_curves = pd.DataFrame(
            columns=[
                "cik",
                "ticker",
                "category",
                "ai_tier",
                "macro_regime",
                "trading_day",
                "date",
                "adj_close",
                "bhar_sp500",
                "bhar_nasdaq",
            ]
        )
    df_curves.to_parquet(CURVES_PARQUET, index=False)

    print("\n=== Market BHAR Pipeline Summary ===")
    print(f"Total processed (age >= {RECENT_CUTOFF_DAYS}d): {len(df_all)}")
    print(f"Early delistings / <127 days:     {len(df_early)} -> {EARLY_DELIST_CSV}")
    print(f"Pre-revenue / NaN rev cohort:     {len(df_pre_rev)} -> {PRE_REV_CSV}")
    print(f"Clean modeling cohort (master):   {len(df_master)} -> {MASTER_CSV}")
    print(f"Master with valid 6m BHAR:        {df_master['bhar_6m_sp500'].notna().sum()}")
    print(f"Daily BHAR curve rows:            {len(df_curves)} -> {CURVES_PARQUET}")


if __name__ == "__main__":
    main()
