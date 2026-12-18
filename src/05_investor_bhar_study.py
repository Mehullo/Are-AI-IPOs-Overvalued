"""Multi-Horizon Investor BHAR & Wealth Relative Event Study (6M, 1Y, 2Y, 3Y).

Reads data/master_ipo_dataset.csv, data/daily_bhar_curves.parquet, and
data/nasdaq_issuance_counts.csv.

Implements all P1 & P2 methodological rigor upgrades:
- A1: Balanced panel (firms with all 4 horizons) vs. full unbalanced sample
- A2: 8-firm 3Y AI_Core roster + 3-tier AI size split (<$300M, $300-$500M, >$500M)
- A3: Within-year stratified permutation test + same-year/price-tier/cap matched pairs
- A4: 4 benchmarks (S&P 500 ^GSPC, SPY Total Return, IWM Russell 2000, NASDAQ ^IXIC)
- A6: Dot-Com (1997-2000) +10% / +20% / +30% additional delisting sensitivity test
- A7: Within-era Entry P/S staircase & Spearman check (noting Dot-Com lacks P/S data)
- A8: Real NASDAQ calendar IPO issuance crowding test within each era
- A9: Era 4 (2022-2026) clean comparison vs. Trad_Tech >=$10 and >=$500M cap
- A10: Honest 3Y AI_Infrastructure breakdown listing all 5 firms
- A11: Honest inconclusive labeling for Hot vs. Cold AI at 3Y & n.s. Spearman
- A12: Unified inference table (MW-U, Holm-Bonferroni, Stratified Perm, Matched Pairs,
       LBT skewness-adjusted t-test) + Leave-One-Out p-value table at 2Y & 3Y
- A13: Year-clustered block bootstrap 95% confidence intervals
- A14: Median Raw Return & Ratio-Based Abnormal Return (1+R)/(1+Rm)-1 alongside BHAR

Exports:
- outputs/bhar_study_results.md
- outputs/investor_bhar_output.csv
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

MASTER_CSV = DATA_DIR / "master_ipo_dataset.csv"
CURVES_PARQUET = DATA_DIR / "daily_bhar_curves.parquet"
ISSUANCE_CSV = DATA_DIR / "nasdaq_issuance_counts.csv"
RESULTS_MD = OUTPUT_DIR / "bhar_study_results.md"
INVESTOR_CSV = OUTPUT_DIR / "investor_bhar_output.csv"

NA_VALUES = ["", "NaN", "nan", "null", "None"]
HORIZONS = [("6m", "6M", 126), ("1y", "1Y", 252), ("2y", "2Y", 504), ("3y", "3Y", 756)]
BENCHMARKS = [
    ("sp500", "S&P 500 Price Index (^GSPC)"),
    ("spy", "SPY S&P 500 Total Return (Dividends Reinvested)"),
    ("iwm", "IWM Russell 2000 Small-Cap Total Return (^RUT Pre-May 2000)"),
    ("nasdaq", "NASDAQ Composite Price Index (^IXIC)"),
]
TIERS = ["AI_Infrastructure", "AI_Application", "Non_AI"]
ERAS = [
    "1. Dot-Com Boom (1997-2000)",
    "2. Stable Tech (2001-2019)",
    "3. ZIRP Boom (2020-2021)",
    "4. Modern AI Wave (2022-2026)",
]

RNG = np.random.default_rng(42)


def load_study_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(
        MASTER_CSV,
        dtype={"cik": str, "ticker": str, "sic_code": str},
        keep_default_na=False,
        na_values=NA_VALUES,
    )
    curves = pd.read_parquet(CURVES_PARQUET)
    iss = pd.read_csv(ISSUANCE_CSV) if ISSUANCE_CSV.exists() else pd.DataFrame()
    return df, curves, iss


def fmt_pct(val: float | None, signed: bool = True) -> str:
    if val is None or not np.isfinite(val):
        return "N/A"
    return f"{val * 100:+.2f}%" if signed else f"{val * 100:.1f}%"


def fmt_num(val: float | None, suffix: str = "", dec: int = 2) -> str:
    if val is None or not np.isfinite(val):
        return "N/A"
    return f"{val:,.{dec}f}{suffix}"


def fmt_p(val: float | None) -> str:
    if val is None or not np.isfinite(val):
        return "N/A"
    if val < 0.0001:
        return "<0.0001"
    return f"{val:.4f}"


def compute_vw_mean(values: pd.Series, weights: pd.Series) -> float:
    mask = values.notna() & weights.notna() & (weights > 0)
    if not mask.any():
        return np.nan
    return float(np.average(values[mask], weights=weights[mask]))


def compute_wealth_relative(
    stock_ret: pd.Series, bench_ret: pd.Series, weights: pd.Series | None = None
) -> float:
    if weights is None:
        mask = stock_ret.notna() & bench_ret.notna()
        if not mask.any():
            return np.nan
        s_mean = float(stock_ret[mask].mean())
        b_mean = float(bench_ret[mask].mean())
    else:
        mask = stock_ret.notna() & bench_ret.notna() & weights.notna() & (weights > 0)
        if not mask.any():
            return np.nan
        s_mean = float(np.average(stock_ret[mask], weights=weights[mask]))
        b_mean = float(np.average(bench_ret[mask], weights=weights[mask]))
    denom = 1.0 + b_mean
    if denom <= 0:
        return np.nan
    return float((1.0 + s_mean) / denom)


def holm_bonferroni(pvals: list[float]) -> list[float]:
    """Apply Holm-Bonferroni step-down multiple-testing correction."""
    m = len(pvals)
    indexed = sorted(enumerate(pvals), key=lambda x: (1.0 if not np.isfinite(x[1]) else x[1]))
    adj = [np.nan] * m
    running_max = 0.0
    for rank, (orig_i, p) in enumerate(indexed):
        if not np.isfinite(p):
            adj[orig_i] = np.nan
            continue
        val = min(1.0, p * (m - rank))
        running_max = max(running_max, val)
        adj[orig_i] = running_max
    return adj


def lbt_skewness_adjusted_t(
    x: np.ndarray, n_boot: int = 2000, rng: np.random.Generator = RNG
) -> dict[str, float]:
    """Lyon, Barber, & Tsai (1999) bootstrapped skewness-adjusted t-test (H0: mean = 0)."""
    arr = np.asarray(x, dtype=float)
    arr = arr[np.isfinite(arr)]
    n = len(arr)
    if n < 5:
        return {
            "n": n,
            "mean": float(np.mean(arr)) if n > 0 else np.nan,
            "skew": np.nan,
            "t_sa": np.nan,
            "p_boot": np.nan,
        }

    mean_x = float(np.mean(arr))
    std_x = float(np.std(arr, ddof=1))
    if std_x == 0.0:
        return {"n": n, "mean": mean_x, "skew": 0.0, "t_sa": np.nan, "p_boot": np.nan}

    s_stat = mean_x / std_x
    gamma = float(np.mean(((arr - mean_x) / std_x) ** 3))
    t_sa = np.sqrt(n) * (s_stat + (1.0 / 3.0) * gamma * (s_stat ** 2) + gamma / (6.0 * n))

    centered = arr - mean_x
    boot = rng.choice(centered, size=(n_boot, n), replace=True)
    b_mean = np.mean(boot, axis=1)
    b_std = np.std(boot, axis=1, ddof=1)
    valid = b_std > 0
    b_s = np.zeros(n_boot)
    b_g = np.zeros(n_boot)
    b_s[valid] = b_mean[valid] / b_std[valid]
    b_g[valid] = np.mean(((boot[valid] - b_mean[valid, None]) / b_std[valid, None]) ** 3, axis=1)
    t_boot = np.sqrt(n) * (b_s + (1.0 / 3.0) * b_g * (b_s ** 2) + b_g / (6.0 * n))
    p_boot = float(np.mean(np.abs(t_boot[valid]) >= abs(t_sa)))
    return {"n": n, "mean": mean_x, "skew": gamma, "t_sa": float(t_sa), "p_boot": p_boot}


def year_clustered_bootstrap_ci(
    sub: pd.DataFrame, col: str, stat_fn=np.median, n_boot: int = 2000, rng: np.random.Generator = RNG
) -> tuple[float, float, int]:
    """A13: Year-clustered block bootstrap 95% CI accounting for shared annual market shocks."""
    v = sub.dropna(subset=[col, "ipo_year"])
    if len(v) < 3:
        return np.nan, np.nan, 0
    clusters = [grp[col].to_numpy(dtype=float) for _, grp in v.groupby("ipo_year")]
    n_c = len(clusters)
    if n_c < 2:
        return np.nan, np.nan, n_c
    boots = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        idx = rng.integers(0, n_c, size=n_c)
        sample = np.concatenate([clusters[i] for i in idx])
        boots[b] = float(stat_fn(sample))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return float(lo), float(hi), n_c


def stratified_year_permutation_test(
    df: pd.DataFrame, col: str, n_perm: int = 5000, rng: np.random.Generator = RNG
) -> dict[str, Any]:
    """A3: Within-year stratified permutation test shuffling AI_Core label inside each IPO year."""
    v = df.dropna(subset=[col, "ipo_year"]).copy()
    v["is_ai"] = (v["category"] == "AI_Core").astype(int)
    # Keep only years that contain BOTH AI_Core and Trad_Tech
    strata: list[tuple[np.ndarray, int]] = []
    n_ai_used = 0
    n_tt_used = 0
    years_used: list[int] = []
    for yr, grp in v.groupby("ipo_year"):
        k_ai = int(grp["is_ai"].sum())
        k_tt = len(grp) - k_ai
        if k_ai > 0 and k_tt > 0:
            vals = grp[col].to_numpy(dtype=float)
            # Sort so first k_ai are actual AI values for observed stat
            ai_v = grp.loc[grp["is_ai"] == 1, col].to_numpy(dtype=float)
            tt_v = grp.loc[grp["is_ai"] == 0, col].to_numpy(dtype=float)
            strata.append((np.concatenate([ai_v, tt_v]), k_ai))
            n_ai_used += k_ai
            n_tt_used += k_tt
            years_used.append(int(yr))

    if n_ai_used < 2 or n_tt_used < 2:
        return {
            "n_ai": n_ai_used,
            "n_tt": n_tt_used,
            "years": years_used,
            "obs_diff_med": np.nan,
            "p_med": np.nan,
            "p_mean": np.nan,
        }

    obs_ai = np.concatenate([arr[:k] for arr, k in strata])
    obs_tt = np.concatenate([arr[k:] for arr, k in strata])
    obs_diff_med = float(np.median(obs_ai) - np.median(obs_tt))
    obs_diff_mean = float(np.mean(obs_ai) - np.mean(obs_tt))

    ge_med = 0
    ge_mean = 0
    for _ in range(n_perm):
        p_ai_list = []
        p_tt_list = []
        for arr, k in strata:
            perm = rng.permutation(arr)
            p_ai_list.append(perm[:k])
            p_tt_list.append(perm[k:])
        p_ai = np.concatenate(p_ai_list)
        p_tt = np.concatenate(p_tt_list)
        if abs(float(np.median(p_ai) - np.median(p_tt))) >= abs(obs_diff_med) - 1e-12:
            ge_med += 1
        if abs(float(np.mean(p_ai) - np.mean(p_tt))) >= abs(obs_diff_mean) - 1e-12:
            ge_mean += 1

    return {
        "n_ai": n_ai_used,
        "n_tt": n_tt_used,
        "years": sorted(years_used),
        "obs_ai_med": float(np.median(obs_ai)),
        "obs_tt_med": float(np.median(obs_tt)),
        "obs_diff_med": obs_diff_med,
        "p_med": (ge_med + 1) / (n_perm + 1),
        "p_mean": (ge_mean + 1) / (n_perm + 1),
    }


def matched_pairs_test(df: pd.DataFrame, col: str) -> dict[str, Any]:
    """A3: 1-to-1 greedy matched pairs (same IPO year, same price tier <$10 vs >=$10, closest log cap)."""
    v = df.dropna(subset=[col, "ipo_year"]).copy()
    ai_df = v[v["category"] == "AI_Core"].copy()
    tt_df = v[v["category"] == "Trad_Tech"].copy()

    used_tt: set[int] = set()
    pairs: list[dict[str, Any]] = []

    for _, a in ai_df.iterrows():
        yr = a["ipo_year"]
        a_price = a.get("issue_price")
        a_tier = (
            "ge10" if (pd.notna(a_price) and float(a_price) >= 10.0)
            else ("lt10" if pd.notna(a_price) else None)
        )
        a_cap = a.get("valuation_day1_m")
        a_log_cap = np.log(float(a_cap)) if (pd.notna(a_cap) and float(a_cap) > 0) else None

        cand = tt_df[(tt_df["ipo_year"] == yr) & (~tt_df.index.isin(used_tt))].copy()
        if cand.empty:
            continue

        # Prefer same price tier if available
        if a_tier is not None:
            if a_tier == "ge10":
                same_tier = cand[cand["issue_price"].notna() & (cand["issue_price"] >= 10.0)]
            else:
                same_tier = cand[cand["issue_price"].notna() & (cand["issue_price"] < 10.0)]
            if not same_tier.empty:
                cand = same_tier

        # Pick closest log Day-1 market cap
        if a_log_cap is not None and cand["valuation_day1_m"].notna().any():
            cand_cap = cand[cand["valuation_day1_m"].notna() & (cand["valuation_day1_m"] > 0)].copy()
            cand_cap["dist"] = np.abs(np.log(cand_cap["valuation_day1_m"].astype(float)) - a_log_cap)
            best_idx = cand_cap["dist"].idxmin()
        else:
            best_idx = cand.index[0]

        m = tt_df.loc[best_idx]
        used_tt.add(int(best_idx))
        pairs.append(
            {
                "year": int(yr),
                "ai_ticker": a["ticker"],
                "tt_ticker": m["ticker"],
                "ai_val": float(a[col]),
                "tt_val": float(m[col]),
                "diff": float(a[col] - m[col]),
            }
        )

    n_pairs = len(pairs)
    if n_pairs < 3:
        return {"n_pairs": n_pairs, "med_ai": np.nan, "med_tt": np.nan, "med_diff": np.nan, "p_wilcoxon": np.nan, "pairs": pairs}

    diffs = np.array([p["diff"] for p in pairs], dtype=float)
    ai_vals = np.array([p["ai_val"] for p in pairs], dtype=float)
    tt_vals = np.array([p["tt_val"] for p in pairs], dtype=float)
    try:
        _, p_w = stats.wilcoxon(diffs, alternative="two-sided")
        p_w = float(p_w)
    except Exception:
        p_w = np.nan

    return {
        "n_pairs": n_pairs,
        "med_ai": float(np.median(ai_vals)),
        "med_tt": float(np.median(tt_vals)),
        "med_diff": float(np.median(diffs)),
        "p_wilcoxon": p_w,
        "pairs": pairs,
    }


def summarize_horizon_group(
    sub: pd.DataFrame, h_key: str, bench: str
) -> dict[str, Any]:
    """Compute all multi-horizon metrics including Raw Return & Ratio AR (A14)."""
    bhar_col = f"bhar_{h_key}_{bench}"
    sret_col = f"stock_ret_{h_key}"
    bret_col = f"{bench}_ret_{h_key}"
    ratio_col = f"ratio_ar_{h_key}_{bench}"
    delist_col = f"delisted_before_{h_key}"

    valid = sub.dropna(subset=[bhar_col, sret_col, bret_col]).copy()
    n = len(valid)
    n_trunc = int(valid[delist_col].astype(bool).sum()) if n > 0 else 0
    if n == 0:
        return {
            "n": 0, "n_trunc": 0, "med_raw": np.nan, "med_ratio_ar": np.nan,
            "median": np.nan, "ew_mean": np.nan, "vw_mean": np.nan,
            "wr_ew": np.nan, "wr_vw": np.nan, "over_pct": np.nan, "fair_pct": np.nan,
            "under_pct": np.nan, "med_dd": np.nan,
        }

    vals = valid[bhar_col]
    w = valid["valuation_day1_m"]
    med_dd = np.nan
    if h_key == "6m" and "max_drawdown_6m" in valid.columns:
        med_dd = float(valid["max_drawdown_6m"].median())
    elif h_key == "1y" and "max_drawdown_1y" in valid.columns:
        med_dd = float(valid["max_drawdown_1y"].median())

    med_ratio = float(valid[ratio_col].median()) if ratio_col in valid.columns and valid[ratio_col].notna().any() else np.nan

    return {
        "n": n,
        "n_trunc": n_trunc,
        "med_raw": float(valid[sret_col].median()),
        "med_ratio_ar": med_ratio,
        "median": float(vals.median()),
        "ew_mean": float(vals.mean()),
        "vw_mean": compute_vw_mean(vals, w),
        "wr_ew": compute_wealth_relative(valid[sret_col], valid[bret_col]),
        "wr_vw": compute_wealth_relative(valid[sret_col], valid[bret_col], weights=w),
        "over_pct": float((vals < -0.10).mean()),
        "fair_pct": float(((vals >= -0.10) & (vals <= 0.10)).mean()),
        "under_pct": float((vals > 0.10).mean()),
        "med_dd": med_dd,
    }


def build_table1_entry_context(df: pd.DataFrame) -> list[str]:
    lines = [
        "## Table 1: Entry Price Context (Descriptive Only)",
        "_Note: Median Day-1 P/S Multiple filters strictly to `ttm_rev_m >= 1.0` ($M); P/S sample size `n_ps` is shown in parentheses. Share counts patched from SEC 424B4 for `AI` ($8.86B), `CRWV` ($18.56B), and `GFS` ($24.60B) per Fix A15._\n",
        "| Grouping | Cohort | N | Median Day-1 Market Cap ($M) | Median Day-1 P/S (`ttm_rev_m >= 1.0`) | Median Day-1 IPO Pop (%) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    groups = [
        ("Category", "AI_Core", df[df["category"] == "AI_Core"]),
        ("Category", "Trad_Tech", df[df["category"] == "Trad_Tech"]),
        ("AI Tier", "AI_Infrastructure", df[df["ai_tier"] == "AI_Infrastructure"]),
        ("AI Tier", "AI_Application", df[df["ai_tier"] == "AI_Application"]),
        ("AI Tier", "Non_AI", df[df["ai_tier"] == "Non_AI"]),
    ]
    for grp_lbl, name, sub in groups:
        mcap = sub["valuation_day1_m"].median() if sub["valuation_day1_m"].notna().any() else np.nan
        ps_sub = sub[(sub["ttm_rev_m"] >= 1.0) & sub["ps_multiple"].notna()]
        med_ps = ps_sub["ps_multiple"].median() if not ps_sub.empty else np.nan
        ps_str = f"{med_ps:.2f}x (n={len(ps_sub)})" if np.isfinite(med_ps) else "N/A (n=0)"
        pop = sub["day1_pop_pct"].median() if sub["day1_pop_pct"].notna().any() else np.nan
        pop_str = f"{pop:+.2f}%" if np.isfinite(pop) else "N/A"
        lines.append(
            f"| {grp_lbl} | `{name}` | {len(sub)} | {fmt_num(mcap, '', 1)} | {ps_str} | {pop_str} |"
        )
    lines.append("")
    return lines


def build_table2_multihorizon(
    df: pd.DataFrame,
) -> tuple[list[str], dict[str, dict[str, dict[str, Any]]]]:
    lines = [
        "## Table 2: Multi-Horizon Investor Performance — Raw Returns, Ratio AR, BHAR & Wealth Relatives (Unbalanced Full Samples)\n",
        "> **Sample Composition Warning (Fix A1):** Because 2024–2026 IPOs have not yet reached 2Y or 3Y, the rows below represent **different samples at each horizon** (`AI_Core` `N = 21 → 15 → 11 → 8`; no 2024–2026 AI IPO has 3Y data yet). See **Table 2B (Balanced Panel)** for the constant-firm trajectory.\n",
    ]
    store: dict[str, dict[str, dict[str, Any]]] = {b[0]: {} for b in BENCHMARKS}

    for bench, bench_label in BENCHMARKS:
        lines.append(f"### Benchmark: {bench_label}")
        lines.append(
            "| Horizon | Cohort | N (Trunc.) | Median Raw Ret | Median Ratio AR | Median BHAR | EW Mean BHAR | VW Mean BHAR | "
            "EW WR | VW WR | Overval. (<-10%) | Fair | Underval. (>+10%) |"
        )
        lines.append("| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")

        for h_key, h_lbl, _ in HORIZONS:
            store[bench][h_key] = {}
            for cat in ["AI_Core", "Trad_Tech"]:
                sub = df[df["category"] == cat]
                m = summarize_horizon_group(sub, h_key, bench)
                store[bench][h_key][cat] = m
                lines.append(
                    f"| {h_lbl} | `{cat}` | {m['n']} ({m['n_trunc']}) | {fmt_pct(m['med_raw'])} | "
                    f"{fmt_pct(m['med_ratio_ar'])} | {fmt_pct(m['median'])} | "
                    f"{fmt_pct(m['ew_mean'])} | {fmt_pct(m['vw_mean'])} | {fmt_num(m['wr_ew'], '', 3)} | "
                    f"{fmt_num(m['wr_vw'], '', 3)} | {fmt_pct(m['over_pct'], False)} | "
                    f"{fmt_pct(m['fair_pct'], False)} | {fmt_pct(m['under_pct'], False)} |"
                )
        lines.append("")

    return lines, store


def build_table2b_balanced_panel(df: pd.DataFrame) -> list[str]:
    """A1: Balanced panel using strictly firms that have all 4 horizons (6M, 1Y, 2Y, 3Y)."""
    req_cols = [f"bhar_{h}_sp500" for h, _, _ in HORIZONS]
    bal = df.dropna(subset=req_cols).copy()
    n_ai = int((bal["category"] == "AI_Core").sum())
    n_tt = int((bal["category"] == "Trad_Tech").sum())

    lines = [
        "## Table 2B: Balanced Panel Trajectory — Identical Firms Across All 4 Horizons (Fix A1)\n",
        f"_Restricts strictly to firms with valid data at **all four** horizons (`6M`, `1Y`, `2Y`, `3Y`): **`AI_Core` `n = {n_ai}`** and **`Trad_Tech` `n = {n_tt}`**. Eliminates horizon-to-horizon cohort composition distortion (no artificial 'relief bounce' or 'Year-2 cliff')._\n",
        "| Horizon | Cohort (Balanced) | N | Median Raw Return | Median BHAR (S&P 500) | Median BHAR (SPY TR) | Median BHAR (IWM R2000) | EW WR (S&P 500) | % Overval. (S&P 500) |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for h_key, h_lbl, _ in HORIZONS:
        for cat in ["AI_Core", "Trad_Tech"]:
            sub = bal[bal["category"] == cat]
            m_sp = summarize_horizon_group(sub, h_key, "sp500")
            m_spy = summarize_horizon_group(sub, h_key, "spy")
            m_iwm = summarize_horizon_group(sub, h_key, "iwm")
            lines.append(
                f"| {h_lbl} | `{cat}` | {m_sp['n']} | {fmt_pct(m_sp['med_raw'])} | {fmt_pct(m_sp['median'])} | "
                f"{fmt_pct(m_spy['median'])} | {fmt_pct(m_iwm['median'])} | {fmt_num(m_sp['wr_ew'], '', 3)} | {fmt_pct(m_sp['over_pct'], False)} |"
            )
    lines.append("")
    return lines


def build_table2c_inference_and_controls(df: pd.DataFrame) -> list[str]:
    """A3, A12, A13: Unified Inference Table (MW-U, Holm, Stratified Perm, Matched Pairs, LBT, Year-Clustered Bootstrap, LOO p-values)."""
    lines = [
        "## Table 2C: Comprehensive Statistical Inference — Era Controls, Multiple-Testing Correction & Year-Clustered Bootstrap (Fixes A3, A12, A13)\n",
        "### A. Head-to-Head Cohort Tests (`AI_Core` vs. `Trad_Tech`, S&P 500 BHAR) & Holm-Bonferroni Correction",
        "| Horizon | AI / Tech N | Raw MW-U `p` | Holm-Adjusted `p` (4 Horizons) | Same-Year Stratified Perm `p` (Med / Mean) | Matched Pairs (N / Diff / Wilcoxon `p`) | AI LBT Mean `p` (H0=0) | Tech LBT Mean `p` (H0=0) |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]

    raw_ps = []
    horizon_stats = []
    for h_key, h_lbl, _ in HORIZONS:
        bcol = f"bhar_{h_key}_sp500"
        ai_v = df.loc[df["category"] == "AI_Core", bcol].dropna().to_numpy(dtype=float)
        tt_v = df.loc[df["category"] == "Trad_Tech", bcol].dropna().to_numpy(dtype=float)
        _, p_u = stats.mannwhitneyu(ai_v, tt_v, alternative="two-sided")
        raw_ps.append(float(p_u))
        perm = stratified_year_permutation_test(df, bcol, n_perm=5000)
        mp = matched_pairs_test(df, bcol)
        lbt_ai = lbt_skewness_adjusted_t(ai_v, n_boot=2000)
        lbt_tt = lbt_skewness_adjusted_t(tt_v, n_boot=2000)
        horizon_stats.append((h_key, h_lbl, len(ai_v), len(tt_v), float(p_u), perm, mp, lbt_ai, lbt_tt))

    holm_ps = holm_bonferroni(raw_ps)
    for (h_key, h_lbl, n_ai, n_tt, p_u, perm, mp, lbt_ai, lbt_tt), p_holm in zip(horizon_stats, holm_ps):
        perm_str = f"{fmt_p(perm['p_med'])} / {fmt_p(perm['p_mean'])} (n={perm['n_ai']})"
        mp_str = f"{mp['n_pairs']} / {fmt_pct(mp['med_diff'])} / {fmt_p(mp['p_wilcoxon'])}"
        lines.append(
            f"| {h_lbl} | {n_ai} / {n_tt} | {fmt_p(p_u)} | **{fmt_p(p_holm)}** | {perm_str} | {mp_str} | {fmt_p(lbt_ai['p_boot'])} | {fmt_p(lbt_tt['p_boot'])} |"
        )

    # Also show IWM & SPY Mann-Whitney + Holm + Stratified Perm summary
    lines.append("\n### B. Benchmark Robustness Check: `SPY` (Total Return) & `IWM` (Russell 2000 Small-Cap) Inference")
    lines.append("| Benchmark | Horizon | AI Median BHAR | Tech Median BHAR | Raw MW-U `p` | Holm `p` | Same-Year Stratified Perm `p` (Med) |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    for b_key, b_lbl in [("spy", "SPY Total Return"), ("iwm", "IWM Russell 2000")]:
        b_raw_ps = []
        b_rows = []
        for h_key, h_lbl, _ in HORIZONS:
            col = f"bhar_{h_key}_{b_key}"
            ai_v = df.loc[df["category"] == "AI_Core", col].dropna().to_numpy(dtype=float)
            tt_v = df.loc[df["category"] == "Trad_Tech", col].dropna().to_numpy(dtype=float)
            _, pu = stats.mannwhitneyu(ai_v, tt_v, alternative="two-sided")
            perm = stratified_year_permutation_test(df, col, n_perm=5000)
            b_raw_ps.append(float(pu))
            b_rows.append((h_lbl, float(np.median(ai_v)), float(np.median(tt_v)), float(pu), perm["p_med"]))
        b_holm = holm_bonferroni(b_raw_ps)
        for (h_lbl, m_ai, m_tt, pu, p_perm), ph in zip(b_rows, b_holm):
            lines.append(f"| {b_lbl} | {h_lbl} | {fmt_pct(m_ai)} | {fmt_pct(m_tt)} | {fmt_p(pu)} | {fmt_p(ph)} | {fmt_p(p_perm)} |")

    # Year-clustered bootstrap 95% CIs (A13)
    lines.append("\n### C. Year-Clustered Block Bootstrap 95% Confidence Intervals (2,000 Resamples, Fix A13)")
    lines.append("_Accounts for cross-sectional correlation among IPOs listing in the same calendar year._")
    lines.append("| Horizon | Cohort | N (Years) | Median Raw Return [95% Clustered CI] | Median BHAR (S&P 500) [95% Clustered CI] | Median BHAR (IWM) [95% Clustered CI] |")
    lines.append("| :---: | :--- | :---: | :---: | :---: | :---: |")
    for h_key, h_lbl, _ in HORIZONS:
        for cat in ["AI_Core", "Trad_Tech"]:
            sub = df[df["category"] == cat]
            lo_r, hi_r, nc = year_clustered_bootstrap_ci(sub, f"stock_ret_{h_key}", np.median)
            lo_sp, hi_sp, _ = year_clustered_bootstrap_ci(sub, f"bhar_{h_key}_sp500", np.median)
            lo_iw, hi_iw, _ = year_clustered_bootstrap_ci(sub, f"bhar_{h_key}_iwm", np.median)
            n_val = int(sub[f"bhar_{h_key}_sp500"].notna().sum())
            med_r = float(sub[f"stock_ret_{h_key}"].dropna().median())
            med_sp = float(sub[f"bhar_{h_key}_sp500"].dropna().median())
            med_iw = float(sub[f"bhar_{h_key}_iwm"].dropna().median())
            lines.append(
                f"| {h_lbl} | `{cat}` | {n_val} ({nc}) | {fmt_pct(med_r)} [{fmt_pct(lo_r)}, {fmt_pct(hi_r)}] | "
                f"{fmt_pct(med_sp)} [{fmt_pct(lo_sp)}, {fmt_pct(hi_sp)}] | {fmt_pct(med_iw)} [{fmt_pct(lo_iw)}, {fmt_pct(hi_iw)}] |"
            )

    # Leave-One-Out p-value table at 2Y and 3Y (A12)
    lines.append("\n### D. Leave-One-Out Mann-Whitney U `p`-Value Sensitivity at 2Y and 3Y (Fix A12)")
    lines.append("| Horizon | Dropped `AI_Core` Firm | Remaining AI N | AI Median BHAR (S&P 500) | MW-U `p` (vs. All Tech) |")
    lines.append("| :---: | :--- | :---: | :---: | :---: |")
    for h_key, h_lbl in [("2y", "2Y"), ("3y", "3Y")]:
        bcol = f"bhar_{h_key}_sp500"
        ai_sub = df[df["category"] == "AI_Core"].dropna(subset=[bcol]).sort_values("ipo_date")
        tt_vals = df.loc[df["category"] == "Trad_Tech", bcol].dropna().to_numpy(dtype=float)
        for _, r in ai_sub.iterrows():
            rem = ai_sub[ai_sub["ticker"] != r["ticker"]][bcol].to_numpy(dtype=float)
            _, pu = stats.mannwhitneyu(rem, tt_vals, alternative="two-sided")
            lines.append(
                f"| {h_lbl} | `{r['ticker']}` ({r['ipo_date'][:4]}) | {len(rem)} | {fmt_pct(float(np.median(rem)))} | {fmt_p(float(pu))} |"
            )

    lines.append("")
    return lines


def build_table2d_3y_ai_roster_and_size_split(df: pd.DataFrame) -> list[str]:
    """A2: Explicit roster of all 8 3Y AI_Core firms + 3-tier size split (<$300M, $300-$500M, >$500M)."""
    ai3 = df[(df["category"] == "AI_Core") & df["bhar_3y_sp500"].notna()].sort_values("ipo_date")
    lines = [
        "## Table 2D: Transparency Roster of the 8 `AI_Core` 3-Year Firms & Three-Tier Size Split (Fix A2)\n",
        "> **Critical Caveat:** **No 2024–2026 AI IPO has 3-year data yet.** The 3Y `AI_Core` sample (`n = 8`) consists of 6 micro-caps (`<$300M` Day-1 cap) plus **`AI` (C3.ai, `$8.86B`)** and **`ARM` (`$65.19B`)**.\n",
        "### A. Complete 8-Firm `AI_Core` 3-Year Roster",
        "| Ticker | Company | IPO Date | Offer Price | Day-1 Close | Day-1 Cap ($M) | TTM Rev ($M) | 3Y Raw Return | 3Y BHAR (S&P 500) | 3Y BHAR (IWM) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for _, r in ai3.iterrows():
        lines.append(
            f"| `{r['ticker']}` | {r['company_name']} | {r['ipo_date']} | "
            f"${fmt_num(r['issue_price'], '', 2)} | ${fmt_num(r['day1_close_unadj'], '', 2)} | "
            f"{fmt_num(r['valuation_day1_m'], '', 1)} | {fmt_num(r['ttm_rev_m'], '', 2)} | "
            f"{fmt_pct(r['stock_ret_3y'])} | {fmt_pct(r['bhar_3y_sp500'])} | {fmt_pct(r['bhar_3y_iwm'])} |"
        )

    lines.append("\n### B. `AI_Core` Performance by Three-Tier Day-1 Market Cap (`<$300M`, `$300M–$500M`, `>$500M`)")
    lines.append("| Horizon | Size Tier (Day-1 Cap) | N | Median Raw Return | Median BHAR (S&P 500) | Median BHAR (IWM) | EW WR (S&P 500) | % Overval. |")
    lines.append("| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    ai_cap = df[(df["category"] == "AI_Core") & df["valuation_day1_m"].notna()].copy()
    tiers_cap = [
        ("Under $300M", ai_cap[ai_cap["valuation_day1_m"] < 300.0]),
        ("$300M–$500M", ai_cap[(ai_cap["valuation_day1_m"] >= 300.0) & (ai_cap["valuation_day1_m"] <= 500.0)]),
        ("Over $500M", ai_cap[ai_cap["valuation_day1_m"] > 500.0]),
    ]
    for h_key, h_lbl, _ in HORIZONS:
        for t_lbl, sub in tiers_cap:
            m_sp = summarize_horizon_group(sub, h_key, "sp500")
            m_iw = summarize_horizon_group(sub, h_key, "iwm")
            if m_sp["n"] == 0:
                lines.append(f"| {h_lbl} | {t_lbl} | 0 | N/A | N/A | N/A | N/A | N/A |")
            else:
                lines.append(
                    f"| {h_lbl} | {t_lbl} | {m_sp['n']} | {fmt_pct(m_sp['med_raw'])} | "
                    f"{fmt_pct(m_sp['median'])} | {fmt_pct(m_iw['median'])} | "
                    f"{fmt_num(m_sp['wr_ew'], '', 3)} | {fmt_pct(m_sp['over_pct'], False)} |"
                )
    lines.append("")
    return lines


def build_table3_two_tier(
    df: pd.DataFrame,
) -> tuple[list[str], dict[str, dict[str, dict[str, Any]]]]:
    lines = [
        "## Table 3: The Two-Tier AI Split (`AI_Infrastructure` vs. `AI_Application` vs. `Non_AI`, Fix A10)\n",
        "_Note: `ai_tier` is tagged independently of `category`; at 3Y, `AI_Infrastructure` has only `n = 5` firms (4 `Trad_Tech` + 1 `AI_Core`), whose median is in line with other tech while `ARM` and `CRDO` drive the EW/VW Wealth Relatives._\n",
    ]
    tier_store: dict[str, dict[str, dict[str, Any]]] = {"sp500": {}, "iwm": {}, "nasdaq": {}}

    for bench, bench_label in [("sp500", "S&P 500 Benchmark"), ("iwm", "IWM Russell 2000 Benchmark")]:
        lines.append(f"### {bench_label}")
        lines.append(
            "| Horizon | `ai_tier` | N | Median Raw Ret | Median BHAR | EW WR | VW WR | % Overval. (<-10%) | Kruskal-Wallis H (p-value) |"
        )
        lines.append("| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")

        for h_key, h_lbl, _ in HORIZONS:
            tier_store[bench][h_key] = {}
            bhar_col = f"bhar_{h_key}_{bench}"
            kw_groups = [
                df.loc[df["ai_tier"] == t, bhar_col].dropna().values
                for t in TIERS
                if df.loc[df["ai_tier"] == t, bhar_col].dropna().shape[0] > 0
            ]
            if len(kw_groups) >= 2:
                kw_h, kw_p = stats.kruskal(*kw_groups)
                kw_str = f"H={kw_h:.2f} (p={kw_p:.4f})"
            else:
                kw_str = "N/A"

            for idx_t, t in enumerate(TIERS):
                m = summarize_horizon_group(df[df["ai_tier"] == t], h_key, bench)
                tier_store[bench][h_key][t] = m
                lines.append(
                    f"| {h_lbl} | `{t}` | {m['n']} | {fmt_pct(m['med_raw'])} | {fmt_pct(m['median'])} | "
                    f"{fmt_num(m['wr_ew'], '', 3)} | {fmt_num(m['wr_vw'], '', 3)} | "
                    f"{fmt_pct(m['over_pct'], False)} | {kw_str if idx_t == 0 else ''} |"
                )
        lines.append("")

    # Explicit 5-firm 3Y AI_Infrastructure roster (Fix A10)
    infra3 = df[(df["ai_tier"] == "AI_Infrastructure") & df["bhar_3y_sp500"].notna()].sort_values("ipo_date")
    lines.append("### 3-Year `AI_Infrastructure` Roster (`n = 5`; 4 `Trad_Tech`, 1 `AI_Core`)")
    lines.append("| Ticker | Company | Category | IPO Date | Day-1 Cap ($M) | 3Y Raw Return | 3Y BHAR (S&P 500) | 3Y BHAR (IWM) |")
    lines.append("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    for _, r in infra3.iterrows():
        lines.append(
            f"| `{r['ticker']}` | {r['company_name']} | `{r['category']}` | {r['ipo_date']} | "
            f"{fmt_num(r['valuation_day1_m'], '', 1)} | {fmt_pct(r['stock_ret_3y'])} | "
            f"{fmt_pct(r['bhar_3y_sp500'])} | {fmt_pct(r['bhar_3y_iwm'])} |"
        )
    lines.append("")
    return lines, tier_store


def build_table4_eras_and_era4_clean(df: pd.DataFrame) -> list[str]:
    """Table 4 + Fix A9 (Era 4 clean comparison against >=$10 and >=$500M Trad_Tech) + Fix A6 (Dot-Com sensitivity)."""
    lines = [
        "## Table 4: Four-Period Structural Breakdown & Era 4 Quality-Matched Comparison (Fixes A5, A6, A9)\n",
        "_Note: Period 1 (1997–2000) includes all 5 verified Dot-Com Tech non-survivors (`TGLO`, `PCOR`, `MPPP`, `CMRC`, `VERT`) across **all 4 horizons** (`6M`, `1Y`, `2Y`, `3Y`) per Fix A5._\n",
        "### A. Four Strictly Separate Market Eras (S&P 500 BHAR)",
        "| Period | Horizon | Cohort | N | Median Raw Ret | Median BHAR | EW Mean BHAR | EW WR | % Overval. |",
        "| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for era in ERAS:
        sub_era = df[df["study_era"] == era]
        for h_key, h_lbl in [("6m", "6M"), ("1y", "1Y"), ("2y", "2Y"), ("3y", "3Y")]:
            for cat in ["AI_Core", "Trad_Tech"]:
                m = summarize_horizon_group(sub_era[sub_era["category"] == cat], h_key, "sp500")
                if m["n"] == 0:
                    continue
                lines.append(
                    f"| {era} | {h_lbl} | `{cat}` | {m['n']} | {fmt_pct(m['med_raw'])} | {fmt_pct(m['median'])} | "
                    f"{fmt_pct(m['ew_mean'])} | {fmt_num(m['wr_ew'], '', 3)} | {fmt_pct(m['over_pct'], False)} |"
                )

    # Fix A9: Era 4 (2022-2026) clean comparison
    era4 = df[df["study_era"] == "4. Modern AI Wave (2022-2026)"].copy()
    tt4 = era4[era4["category"] == "Trad_Tech"]
    pct_sub10 = float((tt4["issue_price"].dropna() < 10.0).mean()) if tt4["issue_price"].notna().any() else np.nan
    lines.append(f"\n### B. Era 4 (`2022–2026`) Quality-Matched Comparison (Fix A9)")
    lines.append(
        f"_In Era 4, **`{fmt_pct(pct_sub10, False)}`** of priced `Trad_Tech` IPOs debuted below `$10`. Below compares `AI_Core` against all Era 4 `Trad_Tech`, Era 4 `Trad_Tech` priced `>= $10`, and Era 4 `Trad_Tech` with `issue_price >= $10` AND `Day-1 Cap >= $500M`._"
    )
    lines.append("| Horizon | Comparison | `AI_Core` (N / Median BHAR) | `Trad_Tech` Filter (N / Median BHAR) | MW-U `p` |")
    lines.append("| :---: | :--- | :---: | :---: | :---: |")
    for h_key, h_lbl in [("6m", "6M"), ("1y", "1Y"), ("2y", "2Y")]:
        bcol = f"bhar_{h_key}_sp500"
        ai_all = era4[era4["category"] == "AI_Core"][bcol].dropna()
        ai_q = era4[(era4["category"] == "AI_Core") & (era4["issue_price"] >= 10.0) & (era4["valuation_day1_m"] >= 500.0)][bcol].dropna()

        tt_all = tt4[bcol].dropna()
        tt_ge10 = tt4[tt4["issue_price"] >= 10.0][bcol].dropna()
        tt_q = tt4[(tt4["issue_price"] >= 10.0) & (tt4["valuation_day1_m"] >= 500.0)][bcol].dropna()

        for lbl, a_ser, t_ser in [
            ("All Era 4 `AI_Core` vs. All Era 4 `Trad_Tech`", ai_all, tt_all),
            ("All Era 4 `AI_Core` vs. Era 4 `Trad_Tech` (`Offer >= $10`)", ai_all, tt_ge10),
            ("All Era 4 `AI_Core` vs. Era 4 `Trad_Tech` (`Offer >= $10 & Cap >= $500M`)", ai_all, tt_q),
            ("Scaled Era 4 `AI_Core` vs. Scaled Era 4 `Trad_Tech` (`Offer >= $10 & Cap >= $500M`)", ai_q, tt_q),
        ]:
            if len(a_ser) >= 2 and len(t_ser) >= 2:
                _, pu = stats.mannwhitneyu(a_ser.values, t_ser.values, alternative="two-sided")
                p_s = fmt_p(float(pu))
            else:
                p_s = "N/A"
            a_s = f"{len(a_ser)} / {fmt_pct(float(a_ser.median()))}" if len(a_ser) else "0 / N/A"
            t_s = f"{len(t_ser)} / {fmt_pct(float(t_ser.median()))}" if len(t_ser) else "0 / N/A"
            lines.append(f"| {h_lbl} | {lbl} | {a_s} | {t_s} | {p_s} |")

    # Fix A6: Dot-Com survivorship sensitivity test (+10%, +20%, +30% additional failures)
    p1 = df[df["study_era"] == "1. Dot-Com Boom (1997-2000)"].dropna(subset=["bhar_3y_sp500"]).copy()
    n_p1 = len(p1)
    med_sp_p1 = float(p1["sp500_ret_3y"].median())
    fail_bhar = -0.95 - med_sp_p1  # Assume -95% raw terminal loss vs Period 1 median 3Y S&P 500 return
    ai3_vals = df.loc[df["category"] == "AI_Core", "bhar_3y_sp500"].dropna().to_numpy(dtype=float)
    tt3_base = df.loc[df["category"] == "Trad_Tech", "bhar_3y_sp500"].dropna().to_numpy(dtype=float)

    lines.append("\n### C. Period 1 (`1997–2000`) Dot-Com Survivorship Sensitivity Test (Fix A6)")
    lines.append(
        f"_Because free Yahoo Finance data omits delisted 1997–2000 Dot-Com failures (current Period 1 delisting share is `5/{n_p1} = {5/n_p1*100:.1f}%`), we simulate adding `+10%`, `+20%`, and `+30%` additional delisted failures (assumed `-95%` raw return, i.e., `{fmt_pct(fail_bhar)}` 3Y BHAR vs. S&P 500)._"
    )
    lines.append("| Scenario | Added Failures | Period 1 N | Period 1 3Y Median BHAR | All `Trad_Tech` 3Y Median BHAR | Full-Sample 3Y MW-U `p` (`AI` vs `Tech`) |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: |")
    for pct_add in [0.0, 0.10, 0.20, 0.30]:
        k_add = int(round(n_p1 * pct_add))
        p1_sim = np.concatenate([p1["bhar_3y_sp500"].to_numpy(dtype=float), np.full(k_add, fail_bhar)])
        tt_sim = np.concatenate([tt3_base, np.full(k_add, fail_bhar)])
        _, pu = stats.mannwhitneyu(ai3_vals, tt_sim, alternative="two-sided")
        lbl = "Baseline (5 verified non-survivors)" if pct_add == 0 else f"+{int(pct_add*100)}% additional Dot-Com failures"
        lines.append(
            f"| {lbl} | +{k_add} | {len(p1_sim)} | {fmt_pct(float(np.median(p1_sim)))} | "
            f"{fmt_pct(float(np.median(tt_sim)))} | {fmt_p(float(pu))} |"
        )

    lines.append("")
    return lines


def build_table5_offer_vs_day1(df: pd.DataFrame) -> list[str]:
    lines = [
        "## Table 5: Primary-Market (Offer Price) vs. Secondary-Market (Day-1 Close) BHAR (S&P 500)\n",
        "_Compares total IPO valuation accuracy from `issue_price` (Offer-to-Horizon) against public retail outcomes from `Day-1 Close` on the exact same matched sample (`0.1 <= Day1/Offer <= 10.0`)._\n",
        "| Horizon | Cohort | N | Offer Median BHAR | Day-1 Median BHAR | Retail Pop Penalty | Offer EW WR | Day-1 EW WR | Offer % Overval. | Day-1 % Overval. |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for h_key, h_lbl, _ in HORIZONS:
        o_bhar = f"offer_bhar_{h_key}_sp500"
        d_bhar = f"bhar_{h_key}_sp500"
        o_ret = f"offer_stock_ret_{h_key}"
        d_ret = f"stock_ret_{h_key}"
        b_ret = f"sp500_ret_{h_key}"
        if o_bhar not in df.columns:
            continue
        for cat in ["AI_Core", "Trad_Tech"]:
            sub = df[df["category"] == cat].dropna(subset=[o_bhar, d_bhar, o_ret, d_ret, b_ret])
            n = len(sub)
            if n == 0:
                continue
            med_o = float(sub[o_bhar].median())
            med_d = float(sub[d_bhar].median())
            pen = med_d - med_o
            wr_o = compute_wealth_relative(sub[o_ret], sub[b_ret])
            wr_d = compute_wealth_relative(sub[d_ret], sub[b_ret])
            ov_o = float((sub[o_bhar] < -0.10).mean())
            ov_d = float((sub[d_bhar] < -0.10).mean())
            lines.append(
                f"| {h_lbl} | `{cat}` | {n} | {fmt_pct(med_o)} | {fmt_pct(med_d)} | "
                f"{fmt_pct(pen)} | {fmt_num(wr_o, '', 3)} | {fmt_num(wr_d, '', 3)} | "
                f"{fmt_pct(ov_o, False)} | {fmt_pct(ov_d, False)} |"
            )
    lines.append("")
    return lines


def build_table6_hype_reversal(df: pd.DataFrame) -> list[str]:
    """Table 6 + Fix A11 (explicitly flag inconclusive small-n Hot vs Cold AI & n.s. Spearman)."""
    lines = [
        "## Table 6: The Hype Reversal Test — Day-1 IPO Pop vs. Post-IPO BHAR (Fix A11)\n",
        "> **Statistical Note (Fix A11):** None of the `AI_Core` Spearman correlations are statistically significant (`p > 0.05`), and the 3Y Hot vs. Cold `AI_Core` split (`n = 2` vs. `6`, `p = 0.14`) is **inconclusive** due to tiny group size.\n",
        "### A. Spearman Rank Correlation (`day1_pop_pct` vs. Day-1-Close BHAR, S&P 500)",
        "| Horizon | Cohort | N | Spearman rho | p-value | Interpretation |",
        "| :---: | :--- | :---: | :---: | :---: | :--- |",
    ]
    clean = df[df["day1_pop_pct"].notna() & (df["day1_pop_pct"] >= -90.0) & (df["day1_pop_pct"] <= 900.0)].copy()

    for h_key, h_lbl, _ in HORIZONS:
        bcol = f"bhar_{h_key}_sp500"
        for grp_lbl, sub_g in [
            ("AI_Core", clean[clean["category"] == "AI_Core"]),
            ("Trad_Tech", clean[clean["category"] == "Trad_Tech"]),
            ("All_Combined", clean),
        ]:
            v = sub_g.dropna(subset=["day1_pop_pct", bcol])
            if len(v) < 5:
                continue
            rho, pval = stats.spearmanr(v["day1_pop_pct"], v[bcol])
            interp = (
                "Significant Reversal" if (rho < 0 and pval < 0.05)
                else ("Negative Drift (n.s.)" if rho < 0 else "Positive / No Reversal (n.s.)")
            )
            lines.append(
                f"| {h_lbl} | `{grp_lbl}` | {len(v)} | {rho:+.3f} | {pval:.4f} | {interp} |"
            )

    lines.append("\n### B. Hot IPOs (`Day-1 Pop >= +20%`) vs. Muted/Cold IPOs (`Day-1 Pop < +20%`) — S&P 500 Day-1 BHAR")
    lines.append("| Horizon | Cohort | Hot IPOs (N / Median BHAR / % Overval.) | Muted/Cold IPOs (N / Median BHAR / % Overval.) | MW-U `p` | Verdict |")
    lines.append("| :---: | :--- | :---: | :---: | :---: | :--- |")
    for h_key, h_lbl, _ in HORIZONS:
        bcol = f"bhar_{h_key}_sp500"
        for grp_lbl, sub_g in [
            ("AI_Core", clean[clean["category"] == "AI_Core"]),
            ("Trad_Tech", clean[clean["category"] == "Trad_Tech"]),
        ]:
            v = sub_g.dropna(subset=["day1_pop_pct", bcol])
            hot = v[v["day1_pop_pct"] >= 20.0][bcol]
            cold = v[v["day1_pop_pct"] < 20.0][bcol]
            if len(hot) == 0 or len(cold) == 0:
                continue
            hot_str = f"{len(hot)} / {fmt_pct(float(hot.median()))} / {fmt_pct(float((hot < -0.10).mean()), False)}"
            cold_str = f"{len(cold)} / {fmt_pct(float(cold.median()))} / {fmt_pct(float((cold < -0.10).mean()), False)}"
            if len(hot) >= 2 and len(cold) >= 2:
                _, p_u = stats.mannwhitneyu(hot.values, cold.values, alternative="two-sided")
                p_str = f"{p_u:.4f}"
                if min(len(hot), len(cold)) < 5:
                    verdict = "Inconclusive (tiny n)"
                elif p_u < 0.05:
                    verdict = "Significant"
                else:
                    verdict = "Not significant"
            else:
                p_str = "N/A"
                verdict = "Insufficient n"
            lines.append(f"| {h_lbl} | `{grp_lbl}` | {hot_str} | {cold_str} | {p_str} | {verdict} |")
    lines.append("")
    return lines


def build_table7_hygiene_audit(df: pd.DataFrame) -> list[str]:
    if "outcome_status" not in df.columns:
        return []
    lines = [
        "## Table 7: Ticker-Rename Recovery & Delisting Audit\n",
        "| Outcome Status | Count | Share (%) |",
        "| :--- | :---: | :---: |",
    ]
    vc = df["outcome_status"].value_counts(dropna=False)
    tot = len(df)
    for k, v in vc.items():
        lines.append(f"| `{k}` | {int(v)} | {v / tot * 100:.1f}% |")
    rec = df[df["outcome_status"] == "Recovered_Ticker_Rename"]
    if not rec.empty:
        pairs = [f"`{r['ticker']}->{r['yf_ticker_used']}`" for _, r in rec.iterrows()]
        lines.append(f"\n**Recovered Renamed Tickers ({len(rec)}):** " + ", ".join(pairs))
    lines.append("")
    return lines


def build_table8_outlier_sensitivity(df: pd.DataFrame) -> list[str]:
    lines = [
        "## Table 8: Outlier Sensitivity Analysis (5% Winsorized Means & Leave-One-Out, S&P 500)\n",
        "### A. 5% Two-Sided Winsorized Mean BHAR vs. Raw EW Mean BHAR",
        "| Horizon | Cohort | N | Raw EW Mean | 5% Winsorized Mean | Median BHAR |",
        "| :---: | :--- | :---: | :---: | :---: | :---: |",
    ]
    for h_key, h_lbl, _ in HORIZONS:
        bcol = f"bhar_{h_key}_sp500"
        for cat in ["AI_Core", "Trad_Tech"]:
            vals = df.loc[df["category"] == cat, bcol].dropna().to_numpy(dtype=float)
            if len(vals) < 5:
                continue
            lo, hi = np.percentile(vals, [5.0, 95.0])
            w_mean = float(np.mean(np.clip(vals, lo, hi)))
            lines.append(
                f"| {h_lbl} | `{cat}` | {len(vals)} | {fmt_pct(float(np.mean(vals)))} | "
                f"{fmt_pct(w_mean)} | {fmt_pct(float(np.median(vals)))} |"
            )

    lines.append("\n### B. Leave-One-Out Sensitivity on Top Influential Winners (3Y & 1Y)")
    lines.append("| Test Case | N (Before -> After) | Metric | Before | After Leaving Out |")
    lines.append("| :--- | :---: | :--- | :---: | :---: |")

    checks = [
        ("AI_Core 3Y without `ARM`", df[df["category"] == "AI_Core"], "3y", "ARM", "vw_mean", "VW Mean BHAR"),
        ("AI_Core 3Y without `ARM` (WR)", df[df["category"] == "AI_Core"], "3y", "ARM", "wr_vw", "VW Wealth Rel."),
        ("AI_Infrastructure 3Y without `CRDO`", df[df["ai_tier"] == "AI_Infrastructure"], "3y", "CRDO", "wr_ew", "EW Wealth Rel."),
        ("AI_Infrastructure 3Y without `ARM`", df[df["ai_tier"] == "AI_Infrastructure"], "3y", "ARM", "wr_vw", "VW Wealth Rel."),
        ("Trad_Tech 1Y without `MGRT`", df[df["category"] == "Trad_Tech"], "1y", "MGRT", "ew_mean", "EW Mean BHAR"),
        ("Trad_Tech 2Y without `VRSN`", df[df["category"] == "Trad_Tech"], "2y", "VRSN", "ew_mean", "EW Mean BHAR"),
    ]
    for label, sub_df, h_key, drop_t, m_key, m_lbl in checks:
        bcol = f"bhar_{h_key}_sp500"
        v_before = sub_df.dropna(subset=[bcol])
        v_after = v_before[v_before["ticker"] != drop_t]
        if len(v_before) == len(v_after) or len(v_after) == 0:
            continue
        m_b = summarize_horizon_group(v_before, h_key, "sp500")
        m_a = summarize_horizon_group(v_after, h_key, "sp500")
        fmt_fn = fmt_pct if "mean" in m_key else (lambda x: fmt_num(x, "", 3))
        lines.append(
            f"| {label} | {len(v_before)} -> {len(v_after)} | {m_lbl} | {fmt_fn(m_b[m_key])} | {fmt_fn(m_a[m_key])} |"
        )
    lines.append("")
    return lines


def build_table9_within_era_ps_and_crowding(df: pd.DataFrame, iss: pd.DataFrame) -> list[str]:
    """Fixes A7 & A8: Within-era P/S multiple check & real NASDAQ calendar IPO wave crowding test."""
    lines = [
        "## Table 9: Within-Era Confounder Audits — Entry P/S Multiples (Fix A7) & Real NASDAQ IPO Wave Crowding (Fix A8)\n",
        "### A. Entry Price-to-Sales Multiple (`ttm_rev_m >= 1.0`) vs. Post-IPO BHAR — Pooled vs. Within Each Era (Fix A7)",
        "_Note: Period 1 (Dot-Com, 1997–2000) has **no XBRL P/S data** (`n = 0`). Pooling eras conflates lower-multiple Stable Tech (2001–2019) with higher-multiple ZIRP (2020–2021)._\n",
        "| Scope | Horizon | N | Spearman `rho` (`P/S` vs BHAR) | `p`-value | `<5x` Med BHAR (n) | `5x–15x` Med BHAR (n) | `15x–30x` Med BHAR (n) | `>30x` Med BHAR (n) |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    ps_df = df[(df["ttm_rev_m"] >= 1.0) & df["ps_multiple"].notna()].copy()
    ps_df["ps_bin"] = pd.cut(ps_df["ps_multiple"], bins=[0, 5, 15, 30, 1e9], labels=["<5x", "5-15x", "15-30x", ">30x"])

    scopes = [("Pooled (2001–2026)", ps_df)] + [
        (era, ps_df[ps_df["study_era"] == era]) for era in ERAS[1:]
    ]
    for sc_lbl, sc_sub in scopes:
        for h_key, h_lbl in [("1y", "1Y"), ("3y", "3Y")]:
            bcol = f"bhar_{h_key}_sp500"
            v = sc_sub.dropna(subset=["ps_multiple", bcol])
            if len(v) < 6:
                continue
            rho, pval = stats.spearmanr(v["ps_multiple"], v[bcol])
            bin_cells = []
            for b in ["<5x", "5-15x", "15-30x", ">30x"]:
                bv = v[v["ps_bin"] == b][bcol]
                bin_cells.append(f"{fmt_pct(float(bv.median()))} ({len(bv)})" if len(bv) > 0 else "N/A (0)")
            lines.append(
                f"| {sc_lbl} | {h_lbl} | {len(v)} | {rho:+.3f} | {fmt_p(float(pval))} | " + " | ".join(bin_cells) + " |"
            )

    # Fix A8: Real NASDAQ calendar issuance volume test within each era
    lines.append("\n### B. Real Market-Wide NASDAQ IPO Issuance Volume vs. Post-IPO BHAR — Pooled vs. Within Each Era (Fix A8)")
    if iss.empty:
        lines.append("_NASDAQ issuance counts file (`data/nasdaq_issuance_counts.csv`) not found._\n")
        return lines

    annual_iss = iss.groupby("ipo_year", as_index=False)[["n_all_ipos", "n_operating_ipos"]].sum()
    df_m = df.merge(annual_iss, on="ipo_year", how="left")
    lines.append(
        "_Uses real market-wide annual operating-company IPO counts from the NASDAQ IPO Calendar (`1997–2026`, all sectors, not sample counts). Tested via Spearman rank correlation both pooled and strictly inside each era._\n"
    )
    lines.append("| Scope | Horizon | N | Annual Operating IPO Range | Spearman `rho` (`n_operating_ipos` vs BHAR) | `p`-value | Verdict |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :--- |")

    crowd_scopes = [("Pooled (1997–2026)", df_m)] + [(era, df_m[df_m["study_era"] == era]) for era in ERAS]
    for sc_lbl, sc_sub in crowd_scopes:
        for h_key, h_lbl in [("1y", "1Y"), ("3y", "3Y")]:
            bcol = f"bhar_{h_key}_sp500"
            v = sc_sub.dropna(subset=["n_operating_ipos", bcol])
            if len(v) < 8 or v["n_operating_ipos"].nunique() < 2:
                continue
            rho, pval = stats.spearmanr(v["n_operating_ipos"], v[bcol])
            rng_str = f"{int(v['n_operating_ipos'].min())}–{int(v['n_operating_ipos'].max())}"
            if pval < 0.05 and rho < 0:
                verdict = "Negative crowding (sig.)"
            elif pval < 0.05 and rho > 0:
                verdict = "Reverses (positive, sig.)"
            else:
                verdict = "Null / not significant"
            lines.append(
                f"| {sc_lbl} | {h_lbl} | {len(v)} | {rng_str} | {rho:+.3f} | {fmt_p(float(pval))} | {verdict} |"
            )

    lines.append("")
    return lines


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df, curves, iss = load_study_data()

    # Export clean investor study CSV with all benchmarks, ratio AR, and audit columns
    export_cols = [
        "cik", "ticker", "yf_ticker_used", "outcome_status", "company_name", "ipo_date", "ipo_year", "study_era",
        "category", "ai_tier", "exchange", "sic_code", "sic_description", "founder_led", "ai_keyword_density",
        "ttm_rev_m", "valuation_day1_m", "ps_multiple",
        "issue_price", "day1_close_unadj", "day1_pop_pct", "trading_days_count",
        "max_drawdown_6m", "max_drawdown_1y", "volatility_6m",
    ]
    for h_key, _, _ in HORIZONS:
        export_cols.extend([
            f"eligible_{h_key}", f"delisted_before_{h_key}",
            f"stock_ret_{h_key}", f"offer_stock_ret_{h_key}",
            f"sp500_ret_{h_key}", f"spy_ret_{h_key}", f"iwm_ret_{h_key}", f"nasdaq_ret_{h_key}",
            f"bhar_{h_key}_sp500", f"bhar_{h_key}_spy", f"bhar_{h_key}_iwm", f"bhar_{h_key}_nasdaq",
            f"ratio_ar_{h_key}_sp500", f"ratio_ar_{h_key}_spy", f"ratio_ar_{h_key}_iwm", f"ratio_ar_{h_key}_nasdaq",
            f"offer_bhar_{h_key}_sp500", f"offer_bhar_{h_key}_spy", f"offer_bhar_{h_key}_iwm", f"offer_bhar_{h_key}_nasdaq",
        ])
    df[[c for c in export_cols if c in df.columns]].to_csv(INVESTOR_CSV, index=False)

    lines: list[str] = [
        "# Multi-Horizon US Tech & AI IPO Investor BHAR & Wealth Relative Study (1997–2026)\n",
        f"- **Master Study Cohort:** `N = {len(df)}` (`AI_Core = {(df['category'] == 'AI_Core').sum()}`, `Trad_Tech = {(df['category'] == 'Trad_Tech').sum()}`)",
        "- **Benchmarks:** S&P 500 Price (`^GSPC`), **SPY Total Return**, **IWM Russell 2000 Small-Cap Total Return**, and NASDAQ Composite (`^IXIC`).",
        "- **Return Metrics:** Raw Stock Return (`stock_ret`), Ratio-Based Abnormal Return `(1+R)/(1+Rm)-1` (`ratio_ar`), Buy-and-Hold Abnormal Return (`BHAR = R - Rm`), and Jay Ritter Wealth Relatives (`WR`).",
        "- **Survivorship Protection:** Ritter (1991) / Barber & Lyon (1997) eligibility + early-delisting truncation + 27 recovered ticker renames + 5 verified Dot-Com non-survivors across all 4 horizons.\n",
    ]
    lines.extend(build_table1_entry_context(df))
    t2_lines, _ = build_table2_multihorizon(df)
    lines.extend(t2_lines)
    lines.extend(build_table2b_balanced_panel(df))
    lines.extend(build_table2c_inference_and_controls(df))
    lines.extend(build_table2d_3y_ai_roster_and_size_split(df))
    t3_lines, _ = build_table3_two_tier(df)
    lines.extend(t3_lines)
    lines.extend(build_table4_eras_and_era4_clean(df))
    lines.extend(build_table5_offer_vs_day1(df))
    lines.extend(build_table6_hype_reversal(df))
    lines.extend(build_table7_hygiene_audit(df))
    lines.extend(build_table8_outlier_sensitivity(df))
    lines.extend(build_table9_within_era_ps_and_crowding(df, iss))

    md_text = "\n".join(lines)
    RESULTS_MD.write_text(md_text, encoding="utf-8")
    print(f"Saved upgraded statistical tables to {RESULTS_MD.name} and {INVESTOR_CSV.name} (N={len(df)}).")


if __name__ == "__main__":
    main()
