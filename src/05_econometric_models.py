"""Upgraded multi-estimator econometric pipeline for US Tech & AI IPOs.

Reads data/master_ipo_dataset.csv and data/daily_bhar_curves.parquet, runs:
- Model 1A: Pooled OLS (HC3), Median Quantile Regression (q=0.50), Huber RLM,
  Breusch-Pagan & Jarque-Bera diagnostics, and Quantile Sweep (0.15..0.85).
- Model 1B: True Excess Narrative Premium (Median Quantile Regression trained on
  Trad_Tech, out-of-sample residuals on AI_Core).
- Model 2: BHAR Event Study (medians, means, Overvalued/Fairly Valued/Undervalued
  shares, Mann-Whitney U, Kruskal-Wallis across ai_tier, and Lyon-Barber-Tsai
  1999 bootstrapped skewness-adjusted t-test on bhar_6m_sp500 & bhar_6m_nasdaq).
- Model 2B: OLS (HC3) & Median Quantile Regression on bhar_6m_w ~ day1_pop_w *
  ai_dummy + C(macro_regime).
- Generates 4 publication figures in outputs/ and writes outputs/regression_tables.md.
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.stattools import jarque_bera

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

MASTER_CSV = DATA_DIR / "master_ipo_dataset.csv"
CURVES_PARQUET = DATA_DIR / "daily_bhar_curves.parquet"
TABLES_MD = OUTPUT_DIR / "regression_tables.md"

NA_VALUES = ["", "NaN", "nan", "null", "None"]
QUANTILES = [0.15, 0.25, 0.50, 0.75, 0.85]
RNG = np.random.default_rng(42)

sns.set_theme(style="whitegrid", context="notebook")


def winsorize_series(s: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    """Winsorize a numeric Series at [lower, upper] quantiles while preserving NaNs."""
    valid = s.dropna()
    if valid.empty:
        return s.copy()
    lo, hi = valid.quantile([lower, upper])
    return s.clip(lower=lo, upper=hi)


def load_master_dataset() -> pd.DataFrame:
    """Load master_ipo_dataset.csv, normalize column names, and construct model vars."""
    df = pd.read_csv(
        MASTER_CSV,
        dtype={"cik": str, "ticker": str},
        keep_default_na=False,
        na_values=NA_VALUES,
    )
    # Cleanly map any minor column-name aliases if present
    alias_map = {
        "bhar_6m": "bhar_6m_sp500",
        "day1_pop": "day1_pop_pct",
        "yoy_growth": "yoy_growth_pct",
        "gross_margin": "gross_margin_pct",
    }
    for src_col, dst_col in alias_map.items():
        if dst_col not in df.columns and src_col in df.columns:
            df[dst_col] = df[src_col]

    numeric_cols = [
        "ttm_rev_m",
        "prior_fy_rev_m",
        "yoy_growth_pct",
        "gross_margin_pct",
        "rd_intensity_pct",
        "is_profitable",
        "ps_multiple",
        "day1_pop_pct",
        "bhar_1m_sp500",
        "bhar_3m_sp500",
        "bhar_6m_sp500",
        "bhar_6m_nasdaq",
        "max_drawdown_6m",
        "volatility_6m",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df["ai_dummy"] = (df["category"].astype(str).str.strip() == "AI_Core").astype(int)
    df["ln_rev"] = np.where(df["ttm_rev_m"] > 0, np.log(df["ttm_rev_m"]), np.nan)
    df["ln_ps"] = np.where(df["ps_multiple"] > 0, np.log(df["ps_multiple"]), np.nan)

    df["yoy_growth_w"] = winsorize_series(df["yoy_growth_pct"])
    df["gross_margin_w"] = winsorize_series(df["gross_margin_pct"])
    df["bhar_6m_w"] = winsorize_series(df["bhar_6m_sp500"])
    df["day1_pop_w"] = winsorize_series(df["day1_pop_pct"])

    return df


def format_p_stars(p: float) -> str:
    if np.isnan(p):
        return ""
    if p < 0.01:
        return "***"
    if p < 0.05:
        return "**"
    if p < 0.10:
        return "*"
    return ""


def lbt_skewness_adjusted_t(
    x: np.ndarray, n_boot: int = 5000, rng: np.random.Generator = RNG
) -> dict[str, float]:
    """Lyon, Barber, and Tsai (1999) bootstrapped skewness-adjusted t-test."""
    arr = np.asarray(x, dtype=float)
    arr = arr[np.isfinite(arr)]
    n = len(arr)
    if n < 5:
        return {"n": n, "mean": np.nan, "skew": np.nan, "t_sa": np.nan, "p_boot": np.nan}

    mean_x = float(np.mean(arr))
    std_x = float(np.std(arr, ddof=1))
    if std_x == 0.0:
        return {"n": n, "mean": mean_x, "skew": 0.0, "t_sa": np.nan, "p_boot": np.nan}

    s_stat = mean_x / std_x
    gamma = float(np.mean(((arr - mean_x) / std_x) ** 3))
    t_sa = np.sqrt(n) * (s_stat + (1.0 / 3.0) * gamma * (s_stat ** 2) + gamma / (6.0 * n))

    # Mean-centered bootstrap under H0: E[X] = 0
    centered = arr - mean_x
    boot_samples = rng.choice(centered, size=(n_boot, n), replace=True)
    b_mean = np.mean(boot_samples, axis=1)
    b_std = np.std(boot_samples, axis=1, ddof=1)
    valid = b_std > 0
    b_s = np.zeros(n_boot)
    b_g = np.zeros(n_boot)
    b_s[valid] = b_mean[valid] / b_std[valid]
    b_g[valid] = np.mean(((boot_samples[valid] - b_mean[valid, None]) / b_std[valid, None]) ** 3, axis=1)
    t_boot = np.sqrt(n) * (b_s + (1.0 / 3.0) * b_g * (b_s ** 2) + b_g / (6.0 * n))
    p_boot = float(np.mean(np.abs(t_boot[valid]) >= abs(t_sa)))

    return {"n": n, "mean": mean_x, "skew": gamma, "t_sa": float(t_sa), "p_boot": p_boot}


def run_model_1a(df: pd.DataFrame) -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame]:
    """Fit Model 1A (OLS HC3, QuantReg q=0.50, Huber RLM) + diagnostics + Quantile Sweep."""
    req = [
        "ln_ps",
        "ai_dummy",
        "yoy_growth_w",
        "gross_margin_w",
        "ln_rev",
        "is_profitable",
        "macro_regime",
    ]
    df_m1_pre = df.dropna(subset=req).copy()
    micro_mask = df_m1_pre["ttm_rev_m"] < 1.0
    excluded_micro_rev = int(micro_mask.sum())
    df_m1 = df_m1_pre[~micro_mask].copy()
    formula = (
        "ln_ps ~ ai_dummy + yoy_growth_w + gross_margin_w "
        "+ ln_rev + is_profitable + C(macro_regime)"
    )

    ols_fit = smf.ols(formula, data=df_m1).fit(cov_type="HC3")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        qr50_fit = smf.quantreg(formula, data=df_m1).fit(q=0.50, max_iter=5000)
        rlm_fit = smf.rlm(formula, data=df_m1, M=sm.robust.norms.HuberT()).fit()

    bp_lm, bp_lm_p, bp_f, bp_f_p = het_breuschpagan(ols_fit.resid, ols_fit.model.exog)
    jb_stat, jb_p, jb_skew, jb_kurt = jarque_bera(ols_fit.resid)

    sweep_rows: list[dict[str, Any]] = []
    for tau in QUANTILES:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            qfit = smf.quantreg(formula, data=df_m1).fit(q=tau, max_iter=5000)
        beta = float(qfit.params["ai_dummy"])
        se = float(qfit.bse["ai_dummy"])
        pval = float(qfit.pvalues["ai_dummy"])
        ci_low, ci_high = qfit.conf_int().loc["ai_dummy"].tolist()
        sweep_rows.append(
            {
                "tau": tau,
                "coef": beta,
                "se": se,
                "p_value": pval,
                "ci_low": float(ci_low),
                "ci_high": float(ci_high),
                "implied_pct": (np.exp(beta) - 1.0) * 100.0,
            }
        )

    res = {
        "df_m1": df_m1,
        "excluded_micro_rev": excluded_micro_rev,
        "ols": ols_fit,
        "qr50": qr50_fit,
        "rlm": rlm_fit,
        "bp": {"lm": float(bp_lm), "lm_p": float(bp_lm_p), "f": float(bp_f), "f_p": float(bp_f_p)},
        "jb": {"stat": float(jb_stat), "p": float(jb_p), "skew": float(jb_skew), "kurt": float(jb_kurt)},
    }
    return res, pd.DataFrame(sweep_rows), df_m1


def run_model_1b(df_m1: pd.DataFrame) -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame]:
    """Fit Median Quantile Regression on Trad_Tech only and predict out-of-sample for AI_Core."""
    df_trad = df_m1[df_m1["ai_dummy"] == 0].copy()
    df_ai = df_m1[df_m1["ai_dummy"] == 1].copy()

    formula_base = (
        "ln_ps ~ yoy_growth_w + gross_margin_w + ln_rev + is_profitable + C(macro_regime)"
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        qr_trad = smf.quantreg(formula_base, data=df_trad).fit(q=0.50, max_iter=5000)

    df_trad["pred_ln_ps"] = qr_trad.predict(df_trad)
    df_trad["excess_ln_ps"] = df_trad["ln_ps"] - df_trad["pred_ln_ps"]

    df_ai["pred_ln_ps"] = qr_trad.predict(df_ai)
    df_ai["excess_ln_ps"] = df_ai["ln_ps"] - df_ai["pred_ln_ps"]
    df_ai["excess_mult_pct"] = (np.exp(df_ai["excess_ln_ps"]) - 1.0) * 100.0

    ex_ai = df_ai["excess_ln_ps"].dropna().values
    ex_trad = df_trad["excess_ln_ps"].dropna().values

    mw_stat, mw_p = stats.mannwhitneyu(ex_ai, ex_trad, alternative="two-sided")
    w_stat, w_p = stats.wilcoxon(ex_ai) if len(ex_ai) >= 5 else (np.nan, np.nan)

    summary = {
        "n_trad": len(df_trad),
        "n_ai": len(df_ai),
        "ai_mean_excess_ln": float(np.mean(ex_ai)),
        "ai_median_excess_ln": float(np.median(ex_ai)),
        "ai_median_excess_pct": float((np.exp(np.median(ex_ai)) - 1.0) * 100.0),
        "ai_pct_positive": float(np.mean(ex_ai > 0) * 100.0),
        "mw_u": float(mw_stat),
        "mw_p": float(mw_p),
        "wilcoxon_stat": float(w_stat),
        "wilcoxon_p": float(w_p),
    }
    return summary, df_ai, df_trad


def run_model_2(df: pd.DataFrame) -> dict[str, Any]:
    """Model 2 BHAR Event Study across bhar_6m_sp500 and bhar_6m_nasdaq."""
    results: dict[str, Any] = {}
    for bench_col in ["bhar_6m_sp500", "bhar_6m_nasdaq"]:
        sub = df.dropna(subset=[bench_col]).copy()
        grp_rows: list[dict[str, Any]] = []
        lbt_rows: list[dict[str, Any]] = []
        for cat in ["AI_Core", "Trad_Tech"]:
            vals = sub.loc[sub["category"] == cat, bench_col].values
            over_pct = float(np.mean(vals < -0.10) * 100.0)
            fair_pct = float(np.mean((vals >= -0.10) & (vals <= 0.10)) * 100.0)
            under_pct = float(np.mean(vals > 0.10) * 100.0)
            grp_rows.append(
                {
                    "category": cat,
                    "n": len(vals),
                    "mean": float(np.mean(vals)),
                    "median": float(np.median(vals)),
                    "std": float(np.std(vals, ddof=1)),
                    "overvalued_lt_neg10_pct": over_pct,
                    "fairly_valued_pct": fair_pct,
                    "undervalued_gt_pos10_pct": under_pct,
                }
            )
            lbt = lbt_skewness_adjusted_t(vals)
            lbt["group"] = cat
            lbt_rows.append(lbt)

        lbt_all = lbt_skewness_adjusted_t(sub[bench_col].values)
        lbt_all["group"] = "All_Combined"
        lbt_rows.append(lbt_all)

        ai_vals = sub.loc[sub["category"] == "AI_Core", bench_col].values
        tr_vals = sub.loc[sub["category"] == "Trad_Tech", bench_col].values
        mw_u, mw_p = stats.mannwhitneyu(ai_vals, tr_vals, alternative="two-sided")

        tier_groups = [
            sub.loc[sub["ai_tier"] == t, bench_col].values
            for t in ["AI_Infrastructure", "AI_Application", "Non_AI"]
            if (sub["ai_tier"] == t).sum() > 0
        ]
        kw_h, kw_p = stats.kruskal(*tier_groups)

        tier_rows: list[dict[str, Any]] = []
        for tier in ["AI_Infrastructure", "AI_Application", "Non_AI"]:
            t_sub = df[df["ai_tier"] == tier]
            t_bhar = t_sub.dropna(subset=["bhar_6m_sp500", "bhar_6m_nasdaq"])
            tier_rows.append(
                {
                    "ai_tier": tier,
                    "n": len(t_bhar),
                    "median_ps": float(t_bhar["ps_multiple"].median()) if t_bhar["ps_multiple"].notna().any() else np.nan,
                    "median_day1_pop_pct": float(t_bhar["day1_pop_pct"].median()) if t_bhar["day1_pop_pct"].notna().any() else np.nan,
                    "median_bhar_sp500": float(t_bhar["bhar_6m_sp500"].median()) if not t_bhar.empty else np.nan,
                    "median_bhar_nasdaq": float(t_bhar["bhar_6m_nasdaq"].median()) if not t_bhar.empty else np.nan,
                    "overvalued_pct": float((t_bhar["bhar_6m_sp500"] < -0.10).mean() * 100.0) if not t_bhar.empty else np.nan,
                }
            )
        tier_summary = pd.DataFrame(tier_rows)

        results[bench_col] = {
            "group_df": pd.DataFrame(grp_rows),
            "lbt_df": pd.DataFrame(lbt_rows),
            "mw_u": float(mw_u),
            "mw_p": float(mw_p),
            "kw_h": float(kw_h),
            "kw_p": float(kw_p),
            "tier_summary": tier_summary,
        }
    results["model2_tickers"] = sorted(df.dropna(subset=["bhar_6m_sp500"])["ticker"].unique().tolist())
    return results


def run_model_2b(df: pd.DataFrame) -> dict[str, Any]:
    """Model 2B: bhar_6m_w ~ day1_pop_w * ai_dummy + C(macro_regime) via OLS (HC3) & QuantReg."""
    df_m2b = df.dropna(subset=["bhar_6m_w", "day1_pop_w", "ai_dummy", "macro_regime"]).copy()
    # Drop singleton macro_regime levels (n < 2) to prevent HC3 division by zero (h_ii = 1)
    regime_counts = df_m2b["macro_regime"].value_counts()
    valid_regimes = regime_counts[regime_counts >= 2].index
    dropped_singletons = len(df_m2b) - int(df_m2b["macro_regime"].isin(valid_regimes).sum())
    df_m2b = df_m2b[df_m2b["macro_regime"].isin(valid_regimes)].copy()

    formula = "bhar_6m_w ~ day1_pop_w * ai_dummy + C(macro_regime)"
    ols_fit = smf.ols(formula, data=df_m2b).fit(cov_type="HC3")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        qr50_fit = smf.quantreg(formula, data=df_m2b).fit(q=0.50, max_iter=5000)

    return {
        "df_m2b": df_m2b,
        "dropped_singletons": dropped_singletons,
        "ols": ols_fit,
        "qr50": qr50_fit,
    }


def make_figures(
    m1_res: dict[str, Any],
    sweep_df: pd.DataFrame,
    df_ai_ex: pd.DataFrame,
    df_trad_ex: pd.DataFrame,
    m2_res: dict[str, Any],
    m2b_res: dict[str, Any],
) -> None:
    """Generate the 4 publication-quality figures in outputs/."""
    # Fig 1: Narrative Premium Distribution (Model 1B out-of-sample AI_Core vs Trad_Tech)
    fig, ax = plt.subplots(figsize=(8.5, 5.2), dpi=160)
    sns.kdeplot(
        df_trad_ex["excess_ln_ps"],
        ax=ax,
        label=f"Trad_Tech In-Sample (n={len(df_trad_ex)})",
        color="#4C72B0",
        fill=True,
        alpha=0.25,
        linewidth=2,
    )
    sns.kdeplot(
        df_ai_ex["excess_ln_ps"],
        ax=ax,
        label=f"AI_Core Out-of-Sample (n={len(df_ai_ex)})",
        color="#DD8452",
        fill=True,
        alpha=0.35,
        linewidth=2.2,
    )
    ax.axvline(0.0, color="black", linestyle="--", linewidth=1, label="Fair Value (0)")
    ax.axvline(
        df_ai_ex["excess_ln_ps"].median(),
        color="#C44E52",
        linestyle=":",
        linewidth=1.8,
        label=f"AI_Core Median ({df_ai_ex['excess_ln_ps'].median():+.3f})",
    )
    ax.set_title("Model 1B: Excess ln(P/S) Narrative Residuals (AI_Core vs. Trad_Tech)")
    ax.set_xlabel("Excess ln(P/S) = Actual - Trad_Tech Quantile Prediction")
    ax.set_ylabel("Density")
    ax.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "fig1_narrative_premium_dist.png")
    plt.close(fig)

    # Fig 2: Quantile Sweep of ai_dummy on ln(P/S)
    fig, ax = plt.subplots(figsize=(8.5, 5.2), dpi=160)
    ax.plot(
        sweep_df["tau"],
        sweep_df["coef"],
        marker="o",
        color="#DD8452",
        linewidth=2.2,
        label="Quantile Regression ai_dummy Coef",
    )
    ax.fill_between(
        sweep_df["tau"],
        sweep_df["ci_low"],
        sweep_df["ci_high"],
        color="#DD8452",
        alpha=0.2,
        label="95% CI",
    )
    ols_beta = float(m1_res["ols"].params["ai_dummy"])
    ax.axhline(ols_beta, color="#4C72B0", linestyle="--", linewidth=1.6, label=f"Pooled OLS HC3 ({ols_beta:+.3f})")
    ax.axhline(0.0, color="black", linestyle=":", linewidth=1)
    ax.set_title("Model 1A: Quantile Sweep of AI Narrative Premium on ln(P/S)")
    ax.set_xlabel("Valuation Quantile (tau)")
    ax.set_ylabel("ai_dummy Coefficient (log P/S points)")
    ax.set_xticks(QUANTILES)
    ax.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "fig2_quantile_ai_premium.png")
    plt.close(fig)

    # Fig 3: Daily BHAR Lockup Trajectory (Median BHAR + 95% Bootstrap CI, Model 2 N=235)
    df_curves = pd.read_parquet(CURVES_PARQUET)
    model2_tickers = set(m2_res["model2_tickers"])
    df_curves = df_curves[
        (df_curves["trading_day"] <= 180) & (df_curves["ticker"].isin(model2_tickers))
    ].copy()
    fig, ax = plt.subplots(figsize=(9.0, 5.4), dpi=160)
    palette = {"AI_Core": "#DD8452", "Trad_Tech": "#4C72B0"}

    for cat in ["Trad_Tech", "AI_Core"]:
        sub = df_curves[df_curves["category"] == cat]
        pivot = sub.pivot_table(index="ticker", columns="trading_day", values="bhar_sp500")
        days = pivot.columns.values
        medians = pivot.median(axis=0).values
        ci_lo = np.zeros(len(days))
        ci_hi = np.zeros(len(days))
        for j, d in enumerate(days):
            col_vals = pivot[d].dropna().values
            if len(col_vals) >= 3:
                boots = np.median(
                    RNG.choice(col_vals, size=(500, len(col_vals)), replace=True), axis=1
                )
                ci_lo[j], ci_hi[j] = np.percentile(boots, [2.5, 97.5])
            else:
                ci_lo[j], ci_hi[j] = medians[j], medians[j]
        ax.plot(days, medians * 100.0, color=palette[cat], linewidth=2.2, label=f"{cat} Median BHAR (n={len(pivot)})")
        ax.fill_between(days, ci_lo * 100.0, ci_hi * 100.0, color=palette[cat], alpha=0.18)

    ax.axhline(0.0, color="black", linestyle="--", linewidth=1)
    ax.axvline(126, color="#55A868", linestyle=":", linewidth=1.6, label="6-Month / ~180d Lockup Window (Day 126)")
    ax.set_title("Post-IPO Median BHAR vs. S&P 500 (95% Bootstrap CI Bands, Model 2 Sample)")
    ax.set_xlabel("Trading Days Post-IPO")
    ax.set_ylabel("Median BHAR vs. S&P 500 (%)")
    ax.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "fig3_bhar_lockup_trajectory.png")
    plt.close(fig)

    # Fig 4: Day-1 Pop vs. 6M BHAR with Robust Regression Lines
    df_m2b = m2b_res["df_m2b"]
    fig, ax = plt.subplots(figsize=(8.8, 5.4), dpi=160)
    for cat, color, marker in [("Trad_Tech", "#4C72B0", "o"), ("AI_Core", "#DD8452", "D")]:
        sub = df_m2b[df_m2b["category"] == cat]
        ax.scatter(
            sub["day1_pop_w"],
            sub["bhar_6m_w"] * 100.0,
            color=color,
            alpha=0.55,
            s=36 if cat == "Trad_Tech" else 55,
            marker=marker,
            label=f"{cat} (n={len(sub)})",
        )
        if len(sub) >= 4:
            x_grid = np.linspace(sub["day1_pop_w"].min(), sub["day1_pop_w"].max(), 100)
            rlm_line = smf.rlm("bhar_6m_w ~ day1_pop_w", data=sub).fit()
            y_pred = rlm_line.predict(pd.DataFrame({"day1_pop_w": x_grid})) * 100.0
            ax.plot(x_grid, y_pred, color=color, linewidth=2.0, linestyle="-")

    ax.axhline(0.0, color="black", linestyle="--", linewidth=1)
    ax.axvline(0.0, color="black", linestyle="--", linewidth=1)
    ax.set_title("Model 2B: Day-1 IPO Pop vs. 6-Month BHAR (Huber Robust Fits)")
    ax.set_xlabel("Winsorized Day-1 Pop (%)")
    ax.set_ylabel("Winsorized 6-Month BHAR vs. S&P 500 (%)")
    ax.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "fig4_day1_pop_vs_bhar.png")
    plt.close(fig)


def build_regression_markdown(
    df: pd.DataFrame,
    m1_res: dict[str, Any],
    sweep_df: pd.DataFrame,
    m1b_sum: dict[str, Any],
    m2_res: dict[str, Any],
    m2b_res: dict[str, Any],
) -> str:
    lines: list[str] = [
        "# Scaled US Tech & AI IPO Econometric Results\n",
        f"- **Master Modeling Cohort:** `N = {len(df)}` (`AI_Core = {(df['ai_dummy'] == 1).sum()}`, `Trad_Tech = {(df['ai_dummy'] == 0).sum()}`)",
        "",
        "## Model 1A: Valuation Regression (`ln_ps`)",
        f"Sample size: `N = {len(m1_res['df_m1'])}` (`AI_Core = {(m1_res['df_m1']['ai_dummy'] == 1).sum()}`, `Trad_Tech = {(m1_res['df_m1']['ai_dummy'] == 0).sum()}`; excluded `{m1_res['excluded_micro_rev']}` micro-revenue firms with `ttm_rev_m < 1.0`)\n",
        "| Term | Pooled OLS (HC3) | Median QR (q=0.50) | Huber RLM |",
        "| :--- | :---: | :---: | :---: |",
    ]
    terms = list(m1_res["ols"].params.index)
    for t in terms:
        c_ols = m1_res["ols"].params[t]
        p_ols = m1_res["ols"].pvalues[t]
        c_qr = m1_res["qr50"].params[t]
        p_qr = m1_res["qr50"].pvalues[t]
        c_rlm = m1_res["rlm"].params[t]
        p_rlm = m1_res["rlm"].pvalues[t]
        lines.append(
            f"| `{t}` | {c_ols:+.4f}{format_p_stars(p_ols)} ({m1_res['ols'].bse[t]:.3f}) "
            f"| {c_qr:+.4f}{format_p_stars(p_qr)} ({m1_res['qr50'].bse[t]:.3f}) "
            f"| {c_rlm:+.4f}{format_p_stars(p_rlm)} ({m1_res['rlm'].bse[t]:.3f}) |"
        )
    lines.append(f"\n- **OLS R-squared / Adj. R-squared:** `{m1_res['ols'].rsquared:.4f}` / `{m1_res['ols'].rsquared_adj:.4f}`")
    lines.append(
        f"- **Breusch-Pagan Heteroskedasticity:** LM = `{m1_res['bp']['lm']:.3f}` (p = `{m1_res['bp']['lm_p']:.4f}`), "
        f"F = `{m1_res['bp']['f']:.3f}` (p = `{m1_res['bp']['f_p']:.4f}`)"
    )
    lines.append(
        f"- **Jarque-Bera Normality:** JB = `{m1_res['jb']['stat']:.3f}` (p = `{m1_res['jb']['p']:.4e}`), "
        f"skew = `{m1_res['jb']['skew']:.3f}`, kurt = `{m1_res['jb']['kurt']:.3f}`\n"
    )

    lines.append("### Model 1A Quantile Sweep (`ai_dummy` Coefficient)")
    lines.append("| Quantile (`tau`) | Coef | SE | p-value | 95% CI | Implied Premium (%) |")
    lines.append("| :---: | :---: | :---: | :---: | :---: | :---: |")
    for _, r in sweep_df.iterrows():
        lines.append(
            f"| {r['tau']:.2f} | {r['coef']:+.4f}{format_p_stars(r['p_value'])} | {r['se']:.4f} | "
            f"{r['p_value']:.4f} | [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}] | {r['implied_pct']:+.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Model 1B: True Excess Narrative Premium (Out-of-Sample `AI_Core` Residuals)",
            f"- **Trad_Tech Training N:** `{m1b_sum['n_trad']}` | **AI_Core OOS N:** `{m1b_sum['n_ai']}`",
            f"- **AI_Core Mean Excess ln(P/S):** `{m1b_sum['ai_mean_excess_ln']:+.4f}`",
            f"- **AI_Core Median Excess ln(P/S):** `{m1b_sum['ai_median_excess_ln']:+.4f}` (`{m1b_sum['ai_median_excess_pct']:+.2f}%` implied P/S premium)",
            f"- **Share of AI_Core with Positive Excess Premium:** `{m1b_sum['ai_pct_positive']:.1f}%`",
            f"- **Mann-Whitney U (AI_Core vs. Trad_Tech residuals):** U = `{m1b_sum['mw_u']:.1f}`, p = `{m1b_sum['mw_p']:.4f}`",
            f"- **Wilcoxon Signed-Rank (AI_Core excess != 0):** W = `{m1b_sum['wilcoxon_stat']:.1f}`, p = `{m1b_sum['wilcoxon_p']:.4f}`\n",
        ]
    )

    lines.append("## Model 2: 6-Month BHAR Event Study")
    for bench_col, label in [("bhar_6m_sp500", "S&P 500 (`bhar_6m_sp500`)"), ("bhar_6m_nasdaq", "NASDAQ (`bhar_6m_nasdaq`)")]:
        b = m2_res[bench_col]
        lines.append(f"### Benchmark: {label}")
        lines.append("| Category | N | Mean BHAR | Median BHAR | Std | Overvalued (< -10%) | Fairly Valued [-10%, +10%] | Undervalued (> +10%) |")
        lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        for _, r in b["group_df"].iterrows():
            lines.append(
                f"| `{r['category']}` | {int(r['n'])} | {r['mean']*100:+.2f}% | {r['median']*100:+.2f}% | {r['std']*100:.2f}% | "
                f"{r['overvalued_lt_neg10_pct']:.1f}% | {r['fairly_valued_pct']:.1f}% | {r['undervalued_gt_pos10_pct']:.1f}% |"
            )
        lines.append(f"- **Mann-Whitney U (AI_Core vs. Trad_Tech):** U = `{b['mw_u']:.1f}`, p = `{b['mw_p']:.4f}`")
        lines.append(f"- **Kruskal-Wallis across `ai_tier`:** H = `{b['kw_h']:.3f}`, p = `{b['kw_p']:.4f}`")
        lines.append("- **Lyon, Barber, and Tsai (1999) Bootstrapped Skewness-Adjusted t-test:**")
        lines.append("  | Group | N | Mean BHAR | Skewness | `t_sa` | Bootstrapped p |")
        lines.append("  | :--- | :---: | :---: | :---: | :---: | :---: |")
        for _, r in b["lbt_df"].iterrows():
            lines.append(
                f"  | `{r['group']}` | {int(r['n'])} | {r['mean']*100:+.2f}% | {r['skew']:+.3f} | {r['t_sa']:+.3f} | {r['p_boot']:.4f} |"
            )
        lines.append("")

    lines.append("### `ai_tier` Breakdown (Model 2 Sample)")
    lines.append("| `ai_tier` | N | Median P/S | Median Day-1 Pop | Median 6M S&P 500 BHAR | Median 6M NASDAQ BHAR | % Overvalued (< -10%) |")
    lines.append("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    for _, r in m2_res["bhar_6m_sp500"]["tier_summary"].iterrows():
        ps_str = f"{r['median_ps']:.2f}x" if pd.notna(r["median_ps"]) else "N/A"
        pop_str = f"{r['median_day1_pop_pct']:+.2f}%" if pd.notna(r["median_day1_pop_pct"]) else "N/A"
        sp_str = f"{r['median_bhar_sp500']*100:+.2f}%" if pd.notna(r["median_bhar_sp500"]) else "N/A"
        ix_str = f"{r['median_bhar_nasdaq']*100:+.2f}%" if pd.notna(r["median_bhar_nasdaq"]) else "N/A"
        ov_str = f"{r['overvalued_pct']:.1f}%" if pd.notna(r["overvalued_pct"]) else "N/A"
        lines.append(
            f"| `{r['ai_tier']}` | {int(r['n'])} | {ps_str} | {pop_str} | {sp_str} | {ix_str} | {ov_str} |"
        )
    lines.append("")

    lines.append("## Model 2B: Day-1 Pop Interaction (`bhar_6m_w ~ day1_pop_w * ai_dummy + C(macro_regime)`)")
    lines.append(
        f"Sample size: `N = {len(m2b_res['df_m2b'])}` "
        f"(dropped `{m2b_res['dropped_singletons']}` singleton macro_regime row(s))\n"
    )
    lines.append("| Term | Pooled OLS (HC3) | Median QR (q=0.50) |")
    lines.append("| :--- | :---: | :---: |")
    for t in m2b_res["ols"].params.index:
        c_o = m2b_res["ols"].params[t]
        p_o = m2b_res["ols"].pvalues[t]
        c_q = m2b_res["qr50"].params[t]
        p_q = m2b_res["qr50"].pvalues[t]
        lines.append(
            f"| `{t}` | {c_o:+.5f}{format_p_stars(p_o)} ({m2b_res['ols'].bse[t]:.4f}) "
            f"| {c_q:+.5f}{format_p_stars(p_q)} ({m2b_res['qr50'].bse[t]:.4f}) |"
        )
    lines.append(f"\n- **OLS R-squared / Adj. R-squared:** `{m2b_res['ols'].rsquared:.4f}` / `{m2b_res['ols'].rsquared_adj:.4f}`")

    return "\n".join(lines) + "\n"


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = load_master_dataset()

    m1_res, sweep_df, df_m1 = run_model_1a(df)
    m1b_sum, df_ai_ex, df_trad_ex = run_model_1b(df_m1)
    m2_res = run_model_2(df)
    m2b_res = run_model_2b(df)

    make_figures(m1_res, sweep_df, df_ai_ex, df_trad_ex, m2_res, m2b_res)
    md_text = build_regression_markdown(df, m1_res, sweep_df, m1b_sum, m2_res, m2b_res)
    TABLES_MD.write_text(md_text, encoding="utf-8")

    print(md_text)


if __name__ == "__main__":
    main()
