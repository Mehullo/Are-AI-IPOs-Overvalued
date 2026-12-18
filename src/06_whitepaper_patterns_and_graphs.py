"""Deep Pattern Analysis & Descriptive Whitepaper Graphs Generator.

Reads data/master_ipo_dataset.csv and data/daily_bhar_curves.parquet (N=359
verified US Tech & AI IPOs, 1997-2026) and generates 10 simple, executive-ready,
300-DPI descriptive graphs saved in outputs/graphs/.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
GRAPHS_DIR = BASE_DIR / "outputs" / "graphs"

MASTER_CSV = DATA_DIR / "master_ipo_dataset.csv"
CURVES_PARQUET = DATA_DIR / "daily_bhar_curves.parquet"
NA_VALUES = ["", "NaN", "nan", "null", "None"]

# Clean, executive whitepaper palette
C_AI = "#1B365D"       # Deep Navy (AI_Core / AI_Infrastructure)
C_APP = "#D96B27"      # Burnt Orange (AI_Application / Hot / Warning)
C_TRAD = "#7A8B99"     # Slate Gray (Trad_Tech / Non_AI)
C_RED = "#C0392B"      # Crimson (Overvalued / Loss / Parity line)
C_GREEN = "#2E7D32"    # Forest Green (Undervalued / Winner / Positive)
C_LIGHT = "#BDC3C7"    # Light Gray (Neutral)

RNG = np.random.default_rng(42)

sns.set_theme(style="whitegrid", context="talk", font_scale=0.82)
plt.rcParams.update({
    "axes.edgecolor": "#CCCCCC",
    "axes.linewidth": 0.9,
    "grid.alpha": 0.4,
    "grid.linestyle": "--",
    "font.family": "sans-serif",
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    df = pd.read_csv(
        MASTER_CSV,
        dtype={"cik": str, "ticker": str},
        keep_default_na=False,
        na_values=NA_VALUES,
    )
    curves = pd.read_parquet(CURVES_PARQUET)
    return df, curves


def wealth_rel(s_ret: pd.Series, b_ret: pd.Series, weights: pd.Series | None = None) -> float:
    if weights is None:
        m = s_ret.notna() & b_ret.notna()
        if not m.any():
            return np.nan
        sm, bm = float(s_ret[m].mean()), float(b_ret[m].mean())
    else:
        m = s_ret.notna() & b_ret.notna() & weights.notna() & (weights > 0)
        if not m.any():
            return np.nan
        sm = float(np.average(s_ret[m], weights=weights[m]))
        bm = float(np.average(b_ret[m], weights=weights[m]))
    return (1.0 + sm) / (1.0 + bm) if (1.0 + bm) > 0 else np.nan


def label_bars(ax, bars, fmt="{:+.1f}%", pad=1.8, fontsize=9, fontweight="bold"):
    for b in bars:
        v = b.get_height()
        if not np.isfinite(v) or not b.get_visible():
            continue
        va = "bottom" if v >= 0 else "top"
        off = pad if v >= 0 else -pad
        ax.text(
            b.get_x() + b.get_width() / 2.0,
            v + off,
            fmt.format(v),
            ha="center",
            va=va,
            fontsize=fontsize,
            fontweight=fontweight,
            color="#222222",
        )


def save_fig(fig: plt.Figure, filename: str) -> None:
    GRAPHS_DIR.mkdir(parents=True, exist_ok=True)
    out = GRAPHS_DIR / filename
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {out.relative_to(BASE_DIR)}")


def graph_01_core_verdict(df: pd.DataFrame) -> None:
    """01: Core Verdict - Median BHAR & Ending Investor Wealth ($1.00 in S&P 500)."""
    horizons = [("6m", "6 Months"), ("1y", "1 Year"), ("2y", "2 Years"), ("3y", "3 Years")]
    x = np.arange(len(horizons))
    w = 0.36

    ai_med, tr_med, ai_wr, tr_wr, xlabels = [], [], [], [], []
    for hk, hlbl in horizons:
        sa = df[df["category"] == "AI_Core"].dropna(subset=[f"bhar_{hk}_sp500"])
        st = df[df["category"] == "Trad_Tech"].dropna(subset=[f"bhar_{hk}_sp500"])
        ai_med.append(sa[f"bhar_{hk}_sp500"].median() * 100)
        tr_med.append(st[f"bhar_{hk}_sp500"].median() * 100)
        ai_wr.append(wealth_rel(sa[f"stock_ret_{hk}"], sa[f"sp500_ret_{hk}"]))
        tr_wr.append(wealth_rel(st[f"stock_ret_{hk}"], st[f"sp500_ret_{hk}"]))
        xlabels.append(f"{hlbl}\n(AI n={len(sa)}, Tech n={len(st)})")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.6), dpi=300)

    b1 = ax1.bar(x - w / 2, ai_med, w, color=C_AI, label="AI-Core IPOs")
    b2 = ax1.bar(x + w / 2, tr_med, w, color=C_TRAD, label="Traditional Tech IPOs")
    ax1.axhline(0, color="#222222", linewidth=1.0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(xlabels, fontsize=9)
    ax1.set_ylabel("Median Return vs. S&P 500 (%)")
    ax1.set_ylim(-148, 15)
    ax1.set_title("A. Typical Stock Performance vs. S&P 500 (Median BHAR)", fontweight="bold", pad=10)
    ax1.legend(frameon=True, loc="lower left")
    label_bars(ax1, b1, "{:+.1f}%", pad=2.5)
    label_bars(ax1, b2, "{:+.1f}%", pad=2.5)
    ax1.text(
        1.5, -142,
        "3Y Raw Return: AI -94.9% vs Tech -18.9% | MW-U p=0.0089, Holm p=0.0358, Same-Year Perm p=0.160 (n.s.)",
        ha="center", fontsize=7.8, style="italic", color=C_RED,
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#FDEDEC", edgecolor=C_RED),
    )

    b3 = ax2.bar(x - w / 2, ai_wr, w, color=C_AI, label="AI-Core IPOs")
    b4 = ax2.bar(x + w / 2, tr_wr, w, color=C_TRAD, label="Traditional Tech IPOs")
    ax2.axhline(1.0, color=C_RED, linestyle="--", linewidth=1.6, label="S&P 500 Parity ($1.00)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(xlabels, fontsize=9)
    ax2.set_ylabel("Ending Wealth per $1.00 in S&P 500 (USD)")
    ax2.set_ylim(0, 1.45)
    ax2.set_title("B. What $1.00 Invested Equally Becomes (Wealth Relative)", fontweight="bold", pad=10)
    ax2.legend(frameon=True, loc="upper left")
    label_bars(ax2, b3, "${:.2f}", pad=0.03)
    label_bars(ax2, b4, "${:.2f}", pad=0.03)

    fig.suptitle(
        "Full-Sample Multi-Horizon Outcomes (Unbalanced Samples — Different Firms at Each Horizon)",
        fontsize=13.5, fontweight="bold", y=1.02,
    )
    fig.tight_layout()
    save_fig(fig, "01_core_verdict_bhar_and_wealth.png")


def graph_02_trajectory_and_lockup(df: pd.DataFrame, curves: pd.DataFrame) -> None:
    """02: Balanced-Panel 3-Year Trajectory (Identical Firms Across All 4 Horizons, Fix A1)."""
    # Restrict strictly to balanced panel (firms with all 4 horizons: 6M, 1Y, 2Y, 3Y)
    bal_df = df.dropna(subset=["bhar_6m_sp500", "bhar_1y_sp500", "bhar_2y_sp500", "bhar_3y_sp500"])
    bal_tickers = set(bal_df["ticker"])
    c_sub = curves[(curves["ticker"].isin(bal_tickers)) & (curves["trading_day"] <= 756)].copy()

    fig, ax = plt.subplots(figsize=(11.5, 5.6), dpi=300)
    for cat, color, lbl in [("Trad_Tech", C_TRAD, "Traditional Tech (Balanced Panel)"), ("AI_Core", C_AI, "AI-Core (Balanced Panel)")]:
        sub = c_sub[c_sub["category"] == cat]
        pivot = sub.pivot_table(index="ticker", columns="trading_day", values="bhar_sp500")
        days = pivot.columns.values
        meds = pivot.median(axis=0).values * 100.0
        lo, hi = np.zeros(len(days)), np.zeros(len(days))
        for j, d in enumerate(days):
            vals = pivot[d].dropna().values
            if len(vals) >= 4:
                boots = np.median(RNG.choice(vals, size=(300, len(vals)), replace=True), axis=1) * 100.0
                lo[j], hi[j] = np.percentile(boots, [10, 90])
            else:
                lo[j], hi[j] = meds[j], meds[j]
        ax.plot(days, meds, color=color, linewidth=2.5, label=f"{lbl} (n={len(pivot)})")
        ax.fill_between(days, lo, hi, color=color, alpha=0.14)

    ax.axhline(0, color="#222222", linewidth=1.0)
    for d_mark, txt in [
        (126, "6M Lock-Up\n(Day 126)"),
        (252, "Year 1\n(Day 252)"),
        (504, "Year 2\n(Day 504)"),
        (756, "Year 3\n(Day 756)"),
    ]:
        ax.axvline(d_mark, color="#666666", linestyle=":", linewidth=1.3)
        ax.text(d_mark + 7, 38, txt, fontsize=8.8, color="#333333", va="top", fontweight="bold")

    ax.set_xlim(0, 770)
    ax.set_ylim(-140, 48)
    ax.set_xlabel("Trading Days After IPO")
    ax.set_ylabel("Median Cumulative Return vs. S&P 500 (%)")
    ax.set_title(
        "Balanced-Panel 3-Year Trajectory: Identical Firms Across All Horizons (No 2024–26 AI IPOs Have 3Y Data)",
        fontsize=12.0, fontweight="bold", pad=12,
    )
    ax.text(
        385, -133,
        "Balanced Panel AI_Core (n=8): 6M -38.2% -> 1Y -66.7% -> 2Y -91.0% -> 3Y -123.4% (steady decline; no relief bounce)",
        ha="center", fontsize=8.5, style="italic", color=C_AI,
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#EBF5FB", edgecolor=C_AI),
    )
    ax.legend(frameon=True, loc="lower left")
    fig.tight_layout()
    save_fig(fig, "02_post_ipo_trajectory_and_lockup.png")


def graph_03_four_eras(df: pd.DataFrame) -> None:
    """03: Four Strictly Separate Market Eras (Dot-Com, Stable Tech, ZIRP, Modern AI)."""
    eras = [
        ("1. Dot-Com Boom (1997-2000)", "1. Dot-Com\n(1997-2000)"),
        ("2. Stable Tech (2001-2019)", "2. Stable Tech\n(2001-2019)"),
        ("3. ZIRP Boom (2020-2021)", "3. ZIRP Boom\n(2020-2021)"),
        ("4. Modern AI Wave (2022-2026)", "4. Modern AI\n(2022-2026)"),
    ]
    x = np.arange(len(eras))
    w = 0.36
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.6), dpi=300)

    for ax, hk, title in [
        (ax1, "1y", "A. 1-Year Median BHAR by Era (S&P 500)"),
        (ax2, "3y", "B. 3-Year Median BHAR by Era (S&P 500)"),
    ]:
        ai_v, tr_v, xlabs = [], [], []
        for era_key, era_lbl in eras:
            se = df[df["study_era"] == era_key]
            sa = se[se["category"] == "AI_Core"][f"bhar_{hk}_sp500"].dropna()
            st = se[se["category"] == "Trad_Tech"][f"bhar_{hk}_sp500"].dropna()
            ai_v.append(sa.median() * 100 if len(sa) else np.nan)
            tr_v.append(st.median() * 100 if len(st) else np.nan)
            xlabs.append(f"{era_lbl}\n(AI n={len(sa)}, Tech n={len(st)})")

        b_ai = ax.bar(x - w / 2, [v if np.isfinite(v) else 0 for v in ai_v], w, color=C_AI, label="AI-Core IPOs")
        b_tr = ax.bar(x + w / 2, [v if np.isfinite(v) else 0 for v in tr_v], w, color=C_TRAD, label="Traditional Tech IPOs")
        for bar, raw in zip(b_ai, ai_v):
            if not np.isfinite(raw):
                bar.set_visible(False)
        for bar, raw in zip(b_tr, tr_v):
            if not np.isfinite(raw):
                bar.set_visible(False)
        ax.axhline(0, color="#222222", linewidth=1.0)
        ax.set_xticks(x)
        ax.set_xticklabels(xlabs, fontsize=8.5)
        ax.set_ylabel("Median BHAR vs. S&P 500 (%)")
        ax.set_ylim(-155, 70)
        ax.set_title(title, fontweight="bold", pad=10)
        ax.legend(
            handles=[
                Patch(facecolor=C_AI, label="AI-Core IPOs"),
                Patch(facecolor=C_TRAD, label="Traditional Tech IPOs"),
            ],
            frameon=True,
            loc="lower left",
        )
        label_bars(ax, b_ai, "{:+.1f}%", pad=3.0, fontsize=8.5)
        label_bars(ax, b_tr, "{:+.1f}%", pad=3.0, fontsize=8.5)

    # Fix A9: Annotate Era 4 >=$10 Trad Tech comparison on Panel A
    era4 = df[df["study_era"] == "4. Modern AI Wave (2022-2026)"]
    tt4_ge10 = era4[(era4["category"] == "Trad_Tech") & (era4["issue_price"] >= 10.0)]["bhar_1y_sp500"].dropna()
    tt4_q = era4[(era4["category"] == "Trad_Tech") & (era4["issue_price"] >= 10.0) & (era4["valuation_day1_m"] >= 500.0)]["bhar_1y_sp500"].dropna()
    ax1.text(
        1.9, -145,
        f"Era 4 Clean Check (1Y): Trad Tech >=$10 ({tt4_ge10.median()*100:+.1f}%, n={len(tt4_ge10)}, p=0.94 vs AI) | >=$10 & >=$500M ({tt4_q.median()*100:+.1f}%, n={len(tt4_q)})",
        ha="center", fontsize=7.6, style="italic", color=C_AI,
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#EBF5FB", edgecolor=C_AI),
    )

    fig.suptitle("Four Strictly Separate Market Eras (72.7% of Era 4 Trad Tech Are Sub-$10 Micro-Caps)",
                 fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_fig(fig, "03_four_eras_comparison.png")


def graph_04_infrastructure_vs_application(df: pd.DataFrame) -> None:
    """04: The Two-Tier AI Divide (Infrastructure vs. Application vs. Non-AI)."""
    tiers = ["AI_Infrastructure", "AI_Application", "Non_AI"]
    t_labels = ["AI Infrastructure\n(Chips / Cloud / Compute)", "AI Application\n(AI-First Software)", "Non-AI Tech\n(Traditional Tech)"]
    colors = [C_AI, C_APP, C_TRAD]
    x = np.arange(len(tiers))
    w = 0.36

    m6, m1, ov6, ov1, xlabs = [], [], [], [], []
    for t, tlbl in zip(tiers, t_labels):
        s6 = df[df["ai_tier"] == t]["bhar_6m_sp500"].dropna()
        s1 = df[df["ai_tier"] == t]["bhar_1y_sp500"].dropna()
        m6.append(s6.median() * 100)
        m1.append(s1.median() * 100)
        ov6.append((s6 < -0.10).mean() * 100)
        ov1.append((s1 < -0.10).mean() * 100)
        xlabs.append(f"{tlbl}\n(6M n={len(s6)}, 1Y n={len(s1)})")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.5), dpi=300)

    b1 = ax1.bar(x - w / 2, m6, w, color=colors, alpha=0.95, label="6 Months")
    b2 = ax1.bar(x + w / 2, m1, w, color=colors, alpha=0.55, hatch="//", edgecolor="#222222", label="1 Year")
    ax1.axhline(0, color="#222222", linewidth=1.0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(xlabs, fontsize=8.8)
    ax1.set_ylabel("Median BHAR vs. S&P 500 (%)")
    ax1.set_ylim(-48, 58)
    ax1.set_title("A. Median Return vs. S&P 500 by AI Value-Chain Tier", fontweight="bold", pad=10)
    ax1.legend(frameon=True)
    label_bars(ax1, b1, "{:+.1f}%", pad=2.0)
    label_bars(ax1, b2, "{:+.1f}%", pad=2.0)

    b3 = ax2.bar(x - w / 2, ov6, w, color=colors, alpha=0.95, label="6 Months")
    b4 = ax2.bar(x + w / 2, ov1, w, color=colors, alpha=0.55, hatch="//", edgecolor="#222222", label="1 Year")
    ax2.axhline(50, color=C_RED, linestyle="--", linewidth=1.3, label="50% Coin-Flip Line")
    ax2.set_xticks(x)
    ax2.set_xticklabels(xlabs, fontsize=8.8)
    ax2.set_ylabel("Share Overvalued (BHAR < -10%) (%)")
    ax2.set_ylim(0, 102)
    ax2.set_title("B. Share of IPOs Trailing S&P 500 by >10%", fontweight="bold", pad=10)
    ax2.legend(frameon=True, loc="upper right")
    label_bars(ax2, b3, "{:.1f}%", pad=1.8)
    label_bars(ax2, b4, "{:.1f}%", pad=1.8)

    fig.suptitle("Two-Tier AI Split at 6M & 1Y (Note: At 3Y, Infra n=5 Median Is -34.5%, In Line with Non-AI)",
                 fontsize=13.0, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_fig(fig, "04_infrastructure_vs_application.png")


def graph_05_offer_vs_day1_and_hype(df: pd.DataFrame) -> None:
    """05: Primary (Offer) vs. Secondary (Day-1) BHAR & Hot vs. Cold AI Signal."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.5), dpi=300)

    horizons = [("6m", "6M"), ("1y", "1Y"), ("2y", "2Y"), ("3y", "3Y")]
    x = np.arange(len(horizons))
    w = 0.20
    ai_off, ai_d1, tr_off, tr_d1 = [], [], [], []
    for hk, _ in horizons:
        sa = df[df["category"] == "AI_Core"].dropna(subset=[f"offer_bhar_{hk}_sp500", f"bhar_{hk}_sp500"])
        st = df[df["category"] == "Trad_Tech"].dropna(subset=[f"offer_bhar_{hk}_sp500", f"bhar_{hk}_sp500"])
        ai_off.append(sa[f"offer_bhar_{hk}_sp500"].median() * 100)
        ai_d1.append(sa[f"bhar_{hk}_sp500"].median() * 100)
        tr_off.append(st[f"offer_bhar_{hk}_sp500"].median() * 100)
        tr_d1.append(st[f"bhar_{hk}_sp500"].median() * 100)

    ax1.bar(x - 1.5 * w, ai_off, w, color=C_AI, alpha=0.50, hatch="//", edgecolor="#222222", label="AI-Core (From Offer Price)")
    ax1.bar(x - 0.5 * w, ai_d1, w, color=C_AI, label="AI-Core (From Day-1 Close)")
    ax1.bar(x + 0.5 * w, tr_off, w, color=C_TRAD, alpha=0.50, hatch="//", edgecolor="#222222", label="Trad Tech (From Offer Price)")
    ax1.bar(x + 1.5 * w, tr_d1, w, color=C_TRAD, label="Trad Tech (From Day-1 Close)")
    ax1.axhline(0, color="#222222", linewidth=1.0)
    ax1.set_xticks(x)
    ax1.set_xticklabels([h[1] for h in horizons])
    ax1.set_ylabel("Median BHAR vs. S&P 500 (%)")
    ax1.set_ylim(-140, 25)
    ax1.set_title("A. Institutional Offer Price vs. Retail Day-1 Close", fontweight="bold", pad=10)
    ax1.legend(frameon=True, fontsize=8.5, loc="lower left")

    clean = df[df["day1_pop_pct"].notna() & (df["day1_pop_pct"] >= -90) & (df["day1_pop_pct"] <= 900)]
    specs = [("AI_Core", "6m", "AI\n6M"), ("AI_Core", "1y", "AI\n1Y"), ("AI_Core", "2y", "AI\n2Y"),
             ("Trad_Tech", "1y", "Tech\n1Y"), ("Trad_Tech", "3y", "Tech\n3Y")]
    hot_v, cold_v, xlabs = [], [], []
    for cat, hk, lbl in specs:
        sub = clean[clean["category"] == cat].dropna(subset=[f"bhar_{hk}_sp500"])
        h_s = sub[sub["day1_pop_pct"] >= 20.0][f"bhar_{hk}_sp500"]
        c_s = sub[sub["day1_pop_pct"] < 20.0][f"bhar_{hk}_sp500"]
        hot_v.append(h_s.median() * 100 if len(h_s) else np.nan)
        cold_v.append(c_s.median() * 100 if len(c_s) else np.nan)
        xlabs.append(f"{lbl}\n({len(h_s)}/{len(c_s)})")

    xr = np.arange(len(specs))
    wr = 0.36
    bh = ax2.bar(xr - wr / 2, hot_v, wr, color=C_APP, label="Hot IPOs (Day-1 Pop >= +20%)")
    bc = ax2.bar(xr + wr / 2, cold_v, wr, color=C_AI, label="Muted/Cold IPOs (Day-1 Pop < +20%)")
    ax2.axhline(0, color="#222222", linewidth=1.0)
    ax2.set_xticks(xr)
    ax2.set_xticklabels(xlabs, fontsize=8.8)
    ax2.set_ylabel("Median Day-1-Close BHAR vs. S&P 500 (%)")
    ax2.set_ylim(-115, 90)
    ax2.set_title("B. Hot vs. Cold IPOs (AI Subgroups Inconclusive: Tiny n, All p > 0.05)", fontweight="bold", pad=10)
    ax2.legend(frameon=True, fontsize=8.5, loc="upper right")
    label_bars(ax2, bh, "{:+.1f}%", pad=2.5, fontsize=8.5)
    label_bars(ax2, bc, "{:+.1f}%", pad=2.5, fontsize=8.5)

    fig.suptitle("Offer-Price vs. Day-1 Close BHAR & Hype Reversal Test (Hot vs. Cold AI Inconclusive)",
                 fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_fig(fig, "05_offer_vs_day1_and_hype_signal.png")


def graph_06_payoff_asymmetry_and_arm(df: pd.DataFrame) -> None:
    """06: Power-Law Payoff Asymmetry (Loss vs. 2x Winners) & ARM Leave-One-Out."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.5), dpi=300)

    # Panel A: Year-3 Payoff Buckets (Raw Stock Return)
    sa = df[df["category"] == "AI_Core"]["stock_ret_3y"].dropna()
    st = df[df["category"] == "Trad_Tech"]["stock_ret_3y"].dropna()
    metrics = [
        ("Lost >50%\n(Severe Loss)", (sa <= -0.50).mean() * 100, (st <= -0.50).mean() * 100),
        ("Lost >75%\n(Near Wipeout)", (sa <= -0.75).mean() * 100, (st <= -0.75).mean() * 100),
        ("Gained >=100%\n(2x+ Winner)", (sa >= 1.00).mean() * 100, (st >= 1.00).mean() * 100),
    ]
    xm = np.arange(len(metrics))
    w = 0.36
    b1 = ax1.bar(xm - w / 2, [m[1] for m in metrics], w, color=C_AI, label=f"AI-Core (3Y n={len(sa)})")
    b2 = ax1.bar(xm + w / 2, [m[2] for m in metrics], w, color=C_TRAD, label=f"Traditional Tech (3Y n={len(st)})")
    ax1.set_xticks(xm)
    ax1.set_xticklabels([m[0] for m in metrics], fontsize=9.5)
    ax1.set_ylabel("Share of IPOs (%)")
    ax1.set_ylim(0, 92)
    ax1.set_title("A. Year-3 Tail Risk vs. Multi-Bagger Odds", fontweight="bold", pad=10)
    ax1.legend(frameon=True)
    label_bars(ax1, b1, "{:.1f}%", pad=1.8)
    label_bars(ax1, b2, "{:.1f}%", pad=1.8)

    # Panel B: Leave-One-Out ARM Effect on 3Y Value-Weighted Wealth Relative
    ai3 = df[df["category"] == "AI_Core"].dropna(subset=["bhar_3y_sp500"])
    ai3_no_arm = ai3[ai3["ticker"] != "ARM"]
    tr3 = df[df["category"] == "Trad_Tech"].dropna(subset=["bhar_3y_sp500"])

    wr_labels = [
        "AI-Core VW\n(With ARM)",
        "AI-Core VW\n(Without ARM)",
        "AI-Core EW\n(All Equal)",
        "Trad Tech EW\n(All Equal)",
    ]
    wr_vals = [
        wealth_rel(ai3["stock_ret_3y"], ai3["sp500_ret_3y"], ai3["valuation_day1_m"]),
        wealth_rel(ai3_no_arm["stock_ret_3y"], ai3_no_arm["sp500_ret_3y"], ai3_no_arm["valuation_day1_m"]),
        wealth_rel(ai3["stock_ret_3y"], ai3["sp500_ret_3y"]),
        wealth_rel(tr3["stock_ret_3y"], tr3["sp500_ret_3y"]),
    ]
    wr_colors = [C_GREEN, C_RED, C_AI, C_TRAD]
    xw = np.arange(len(wr_labels))
    bw = ax2.bar(xw, wr_vals, width=0.55, color=wr_colors)
    ax2.axhline(1.0, color="#222222", linestyle="--", linewidth=1.4, label="S&P 500 Parity ($1.00)")
    ax2.set_xticks(xw)
    ax2.set_xticklabels(wr_labels, fontsize=9)
    ax2.set_ylabel("3-Year Ending Wealth per $1.00 in S&P 500 (USD)")
    ax2.set_ylim(0, 3.35)
    ax2.set_title("B. Winner-Take-All: The Single-Stock ARM Effect (3Y)", fontweight="bold", pad=10)
    ax2.legend(frameon=True, loc="upper right")
    label_bars(ax2, bw, "${:.2f}", pad=0.07)

    fig.suptitle("The Lottery-Ticket Profile: 75% of AI IPOs Lose Half Their Value While One Giant Dominates",
                 fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_fig(fig, "06_payoff_asymmetry_and_arm_effect.png")


def graph_07_size_matters(df: pd.DataFrame) -> None:
    """07: Market-Cap Stratification (<$500M vs. >=$500M) in AI vs. Traditional Tech."""
    sub_df = df.dropna(subset=["valuation_day1_m"]).copy()
    sub_df["size_grp"] = np.where(sub_df["valuation_day1_m"] >= 500, "Large (>=$500M)", "Small (<$500M)")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.5), dpi=300)
    horizons = [("6m", "6M"), ("1y", "1Y"), ("2y", "2Y"), ("3y", "3Y")]
    x = np.arange(len(horizons))
    w = 0.36

    for ax, cat, title in [
        (ax1, "AI_Core", "A. AI-Core IPOs: Small (<$500M) vs. Scaled (>=$500M)"),
        (ax2, "Trad_Tech", "B. Traditional Tech: Small (<$500M) vs. Scaled (>=$500M)"),
    ]:
        sm_v, lg_v, xlabs = [], [], []
        for hk, hlbl in horizons:
            s_sm = sub_df[(sub_df["category"] == cat) & (sub_df["size_grp"] == "Small (<$500M)")][f"bhar_{hk}_sp500"].dropna()
            s_lg = sub_df[(sub_df["category"] == cat) & (sub_df["size_grp"] == "Large (>=$500M)")][f"bhar_{hk}_sp500"].dropna()
            sm_v.append(s_sm.median() * 100 if len(s_sm) else np.nan)
            lg_v.append(s_lg.median() * 100 if len(s_lg) else np.nan)
            xlabs.append(f"{hlbl}\n(S={len(s_sm)}, L={len(s_lg)})")

        b_sm = ax.bar(x - w / 2, sm_v, w, color=C_APP, label="Small-Cap (<$500M Day-1 Cap)")
        b_lg = ax.bar(x + w / 2, lg_v, w, color=C_AI if cat == "AI_Core" else C_TRAD, label="Scaled (>=$500M Day-1 Cap)")
        ax.axhline(0, color="#222222", linewidth=1.0)
        ax.set_xticks(x)
        ax.set_xticklabels(xlabs, fontsize=9)
        ax.set_ylabel("Median BHAR vs. S&P 500 (%)")
        ax.set_title(title, fontweight="bold", pad=10)
        ax.legend(frameon=True, loc="upper left" if cat == "AI_Core" else "lower left")
        if cat == "AI_Core":
            ax.set_ylim(-155, 165)
            label_bars(ax, b_sm, "{:+.1f}%", pad=5.0, fontsize=8.5)
            label_bars(ax, b_lg, "{:+.1f}%", pad=5.0, fontsize=8.5)
        else:
            ax.set_ylim(-75, 15)
            label_bars(ax, b_sm, "{:+.1f}%", pad=2.0, fontsize=8.5)
            label_bars(ax, b_lg, "{:+.1f}%", pad=2.0, fontsize=8.5)

    fig.suptitle("Size Stratification: Sub-$500M AI Micro-Caps Collapse While Scaled AI (>=$500M) Holds Up Better",
                 fontsize=13.0, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_fig(fig, "07_size_matters_market_cap_split.png")


def graph_08_valuation_multiple_vs_returns(df: pd.DataFrame) -> None:
    """08: Entry P/S Multiple — Pooled Illusion vs. Within-Era Reality (Fix A7)."""
    ps_df = df[(df["ttm_rev_m"] >= 1.0) & df["ps_multiple"].notna()].copy()
    ps_df["ps_bucket"] = pd.cut(
        ps_df["ps_multiple"],
        bins=[0, 5, 15, 30, 1e9],
        labels=["<5x", "5x–15x", "15x–30x", ">30x"],
    )
    buckets = ["<5x", "5x–15x", "15x–30x", ">30x"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 5.5), dpi=300)

    # Panel A: Pooled (2001-2026) — explicitly flagged as era-confounded
    m1, m3, xlabs = [], [], []
    for bk in buckets:
        sub = ps_df[ps_df["ps_bucket"] == bk]
        s1 = sub["bhar_1y_sp500"].dropna()
        s3 = sub["bhar_3y_sp500"].dropna()
        m1.append(s1.median() * 100)
        m3.append(s3.median() * 100)
        xlabs.append(f"{bk}\n(1Y n={len(s1)}, 3Y n={len(s3)})")

    x = np.arange(len(buckets))
    w = 0.36
    b1 = ax1.bar(x - w / 2, m1, w, color=C_TRAD, label="1Y Median BHAR")
    b3 = ax1.bar(x + w / 2, m3, w, color=C_AI, label="3Y Median BHAR")
    ax1.axhline(0, color="#222222", linewidth=1.0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(xlabs, fontsize=8.8)
    ax1.set_ylabel("Median BHAR vs. S&P 500 (%)")
    ax1.set_ylim(-105, 38)
    ax1.set_title("A. Pooled 2001–2026 (Confounded by Era Mix; No Dot-Com P/S)", fontweight="bold", pad=10, fontsize=10.5)
    ax1.legend(frameon=True, loc="upper right")
    label_bars(ax1, b1, "{:+.1f}%", pad=2.2, fontsize=8.2)
    label_bars(ax1, b3, "{:+.1f}%", pad=2.2, fontsize=8.2)

    # Panel B: Within-Era 3Y BHAR (Stable Tech vs ZIRP Boom) — flat inside eras!
    era_specs = [
        ("2. Stable Tech (2001-2019)", "Stable Tech 3Y (rho=+0.01, p=0.95)", C_GREEN),
        ("3. ZIRP Boom (2020-2021)", "ZIRP Boom 3Y (rho=-0.05, p=0.73)", C_APP),
    ]
    for idx_e, (ekey, elbl, ecol) in enumerate(era_specs):
        sub_e = ps_df[ps_df["study_era"] == ekey]
        vals_e = []
        for bk in buckets:
            sv = sub_e[sub_e["ps_bucket"] == bk]["bhar_3y_sp500"].dropna()
            vals_e.append(sv.median() * 100 if len(sv) else np.nan)
        offset = -w / 2 if idx_e == 0 else w / 2
        bars_e = ax2.bar(x + offset, vals_e, w, color=ecol, label=elbl)
        label_bars(ax2, bars_e, "{:+.1f}%", pad=2.5, fontsize=8.2)

    ax2.axhline(0, color="#222222", linewidth=1.0)
    ax2.set_xticks(x)
    ax2.set_xticklabels(buckets, fontsize=9.5)
    ax2.set_ylabel("3-Year Median BHAR vs. S&P 500 (%)")
    ax2.set_ylim(-115, 65)
    ax2.set_title("B. Within-Era Reality: Entry P/S Does NOT Predict 3Y Returns", fontweight="bold", pad=10, fontsize=10.5)
    ax2.legend(frameon=True, loc="lower left", fontsize=8.5)
    ax2.text(
        1.5, 54,
        "Modern AI Wave (2022–26) 1Y: rho=+0.01, p=0.95 (also null within era)",
        ha="center", fontsize=8.2, style="italic", color=C_AI,
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#EBF5FB", edgecolor=C_AI),
    )

    fig.suptitle("Entry Price-to-Sales Audit: Pooled Staircase Disappears Inside Every Era",
                 fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_fig(fig, "08_valuation_multiple_vs_returns.png")


def graph_09_investor_pain(df: pd.DataFrame) -> None:
    """09: Peak-to-Trough Max Drawdown (6M & 12M) & 6-Month Annualized Volatility."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.4), dpi=300)

    groups = [
        ("AI_Core", "AI-Core\n(All)", C_AI),
        ("AI_Infrastructure", "AI\nInfra", "#2E5A88"),
        ("AI_Application", "AI\nApps", C_APP),
        ("Trad_Tech", "Traditional\nTech", C_TRAD),
    ]
    dd6, dd12, vols, labels, colors = [], [], [], [], []
    for key, lbl, col in groups:
        sub = df[df["category"] == key] if key in ("AI_Core", "Trad_Tech") else df[df["ai_tier"] == key]
        dd6.append(sub["max_drawdown_6m"].dropna().median() * 100)
        dd12.append(sub["max_drawdown_1y"].dropna().median() * 100)
        vols.append(sub["volatility_6m"].dropna().median() * 100)
        labels.append(lbl)
        colors.append(col)

    x = np.arange(len(groups))
    w = 0.36
    b1 = ax1.bar(x - w / 2, dd6, w, color=colors, alpha=0.65, label="First 6 Months")
    b2 = ax1.bar(x + w / 2, dd12, w, color=colors, alpha=1.0, edgecolor="#222222", label="First 12 Months")
    ax1.axhline(0, color="#222222", linewidth=1.0)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9.5)
    ax1.set_ylabel("Median Peak-to-Trough Drawdown (%)")
    ax1.set_ylim(-95, 5)
    ax1.set_title("A. Emotional Pain: Worst Peak-to-Trough Drop", fontweight="bold", pad=10)
    ax1.legend(frameon=True, loc="lower right")
    label_bars(ax1, b1, "{:.1f}%", pad=2.0)
    label_bars(ax1, b2, "{:.1f}%", pad=2.0)

    bv = ax2.bar(x, vols, width=0.55, color=colors)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9.5)
    ax2.set_ylabel("Median 6-Month Annualized Volatility (%)")
    ax2.set_ylim(0, 160)
    ax2.set_title("B. Post-IPO Price Swings (Annualized Volatility)", fontweight="bold", pad=10)
    label_bars(ax2, bv, "{:.1f}%", pad=2.5)

    fig.suptitle("The Investor Ride: AI IPOs Have Nearly 2x the Volatility and -81% Median First-Year Drawdowns",
                 fontsize=13.5, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_fig(fig, "09_investor_pain_drawdown_and_volatility.png")


def graph_10_prospectus_signals(df: pd.DataFrame) -> None:
    """10: Era-Controlled Prospectus Signals — AI Mentions (2020+, NaN excluded) & Founder vs. Non-Founder CEO."""
    fig, axs = plt.subplots(1, 3, figsize=(15.5, 5.2), dpi=300, gridspec_kw={"width_ratios": [1.15, 1, 1]})

    # Panel A: AI Mentions in Traditional Tech (2020-2026 ONLY, NaN excluded — Fix 3)
    ax1 = axs[0]
    tt = df[(df["category"] == "Trad_Tech") & (df["ipo_year"] >= 2020)].copy()
    tt["ai_kw"] = pd.to_numeric(tt["ai_keyword_density"], errors="coerce")
    tt = tt[tt["ai_kw"].notna()]  # Fix 3: never code missing density as zero
    wash_groups = [
        ("No AI\n(0 / 1k)", tt[tt["ai_kw"] == 0], C_TRAD),
        ("Light\n(0–2 / 1k)", tt[(tt["ai_kw"] > 0) & (tt["ai_kw"] <= 2)], C_APP),
        ("Heavy\n(>2 / 1k)", tt[tt["ai_kw"] > 2], C_AI),
    ]
    w1, w3, wlabs, wcols = [], [], [], []
    for lbl, sub, col in wash_groups:
        s1 = sub[sub["eligible_1y"].astype(str).str.lower().isin(("true", "1", "1.0"))]["bhar_1y_sp500"].dropna()
        s3 = sub[sub["eligible_3y"].astype(str).str.lower().isin(("true", "1", "1.0"))]["bhar_3y_sp500"].dropna()
        w1.append(s1.median() * 100)
        w3.append(s3.median() * 100)
        wlabs.append(f"{lbl}\n(1Y n={len(s1)}, 3Y n={len(s3)})")
        wcols.append(col)

    xw = np.arange(len(wash_groups))
    w = 0.36
    b1 = ax1.bar(xw - w / 2, w1, w, color="#9AA7B2", edgecolor="#222222", linewidth=0.5, label="1Y Median BHAR")
    b3 = ax1.bar(xw + w / 2, w3, w, color=C_AI, edgecolor="#222222", linewidth=0.5, label="3Y Median BHAR")
    ax1.axhline(0, color="#222222", linewidth=1.0)
    ax1.set_xticks(xw)
    ax1.set_xticklabels(wlabs, fontsize=8.5)
    ax1.set_ylabel("Median BHAR vs. S&P 500 (%)")
    ax1.set_ylim(-135, 12)
    ax1.set_title("A. AI Mentions in Trad_Tech (2020–2026 Only,\nNaN Excluded — No 'AI-Washing' Penalty)", fontweight="bold", fontsize=10, pad=10)
    ax1.legend(frameon=True, loc="lower right", fontsize=8.5)
    label_bars(ax1, b1, "{:+.0f}%", pad=2.5)
    label_bars(ax1, b3, "{:+.0f}%", pad=2.5)

    # Panels B1 & B2: Founder-Led vs. Professional CEO, Split Pre-2020 vs. 2020-2026 (Fix 4)
    horizons = [("6m", "6M"), ("1y", "1Y"), ("3y", "3Y")]
    for ax, (title_lbl, sub_df) in zip(
        axs[1:],
        [("B1. Pre-2020 (1997–2019):\nNo Significant Difference", df[df["ipo_year"] < 2020]),
         ("B2. Post-2020 (2020–2026):\n6M/1Y Robust; 3Y Outlier-Sensitive", df[df["ipo_year"] >= 2020])],
    ):
        f_true, f_false, flabs = [], [], []
        for hk, hlbl in horizons:
            elig = sub_df[f"eligible_{hk}"].astype(str).str.lower().isin(("true", "1", "1.0"))
            st = sub_df[elig & (sub_df["founder_led"].astype(str) == "True")][f"bhar_{hk}_sp500"].dropna()
            sf = sub_df[elig & (sub_df["founder_led"].astype(str) == "False")][f"bhar_{hk}_sp500"].dropna()
            f_true.append(st.median() * 100)
            f_false.append(sf.median() * 100)
            flabs.append(f"{hlbl}\n(F={len(st)}, P={len(sf)})")

        xf = np.arange(len(horizons))
        bf1 = ax.bar(xf - w / 2, f_true, w, color=C_AI, label="Founder-Led CEO")
        bf2 = ax.bar(xf + w / 2, f_false, w, color=C_GREEN, label="Professional CEO")
        ax.axhline(0, color="#222222", linewidth=1.0)
        ax.set_xticks(xf)
        ax.set_xticklabels(flabs, fontsize=8.5)
        ax.set_ylim(-125, 78)
        ax.set_title(title_lbl, fontweight="bold", fontsize=10, pad=10)
        label_bars(ax, bf1, "{:+.0f}%", pad=2.5)
        label_bars(ax, bf2, "{:+.0f}%", pad=2.5)

    axs[1].legend(frameon=True, loc="lower left", fontsize=8.5)
    axs[2].annotate(
        "3Y gap: p = 0.049\nDrops to p = 0.12 w/o ARM or CRDO\nand p = 0.27 w/o both",
        xy=(2, -45), xytext=(-0.42, 46), fontsize=8, ha="left",
        bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#888888", alpha=0.95),
    )

    fig.suptitle("Era-Controlled Prospectus Signals: AI Mentions & Leadership Maturity (Fixes 3 & 4)",
                 fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    save_fig(fig, "10_prospectus_signals_ai_washing_and_governance.png")


def main() -> None:
    df, curves = load_data()
    print(f"Generating 10 descriptive whitepaper graphs from N={len(df)} verified IPOs...")
    graph_01_core_verdict(df)
    graph_02_trajectory_and_lockup(df, curves)
    graph_03_four_eras(df)
    graph_04_infrastructure_vs_application(df)
    graph_05_offer_vs_day1_and_hype(df)
    graph_06_payoff_asymmetry_and_arm(df)
    graph_07_size_matters(df)
    graph_08_valuation_multiple_vs_returns(df)
    graph_09_investor_pain(df)
    graph_10_prospectus_signals(df)
    print("All 10 graphs saved to outputs/graphs/ successfully.")


if __name__ == "__main__":
    main()
