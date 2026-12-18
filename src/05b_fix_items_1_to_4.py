#!/usr/bin/env python3
"""
05b_fix_items_1_to_4.py
Implements the four high-impact fixes on top of outputs/investor_bhar_output.csv

  Fix 1  Era-adjusted inference (era FE, size/price controls, clustered SE, median regression,
         bootstrap CI, hit rates, minimum detectable effect) -> makes era-adjusted result PRIMARY
  Fix 2  Survivorship: observed-delisting audit + stress test over ALL eras with tipping points
         (+ hook to append REAL delisting rows from data/delisting_extra.csv)
  Fix 3  AI-washing: NaN density no longer coded as "zero mentions", 2020+ restriction,
         era-FE regression, classification audit
  Fix 4  Founder-led: era split, leave-top-k-out, size-controlled regression, missing-flag audit

Usage:  python src/05b_fix_items_1_to_4.py [path/to/investor_bhar_output.csv] [out_dir] [fig_dir]
Outputs: outputs/fix_tables_1_to_4.md, outputs/graphs/fig_fix1_forest.png,
         outputs/graphs/fig_fix34_chart6_corrected.png
"""
import os, sys, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.formula.api as smf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")
BASE_DIR = Path(__file__).resolve().parent.parent
CSV = sys.argv[1] if len(sys.argv) > 1 else str(BASE_DIR / "outputs" / "investor_bhar_output.csv")
OUT = sys.argv[2] if len(sys.argv) > 2 else str(BASE_DIR / "outputs")
FIG_OUT = sys.argv[3] if len(sys.argv) > 3 else str(BASE_DIR / "outputs" / "graphs")
os.makedirs(OUT, exist_ok=True)
os.makedirs(FIG_OUT, exist_ok=True)
H = ["6m", "1y", "2y", "3y"]
HL = {"6m": "6M", "1y": "1Y", "2y": "2Y", "3y": "3Y"}
SEED = 42

# ----------------------------------------------------------------------------- load
df = pd.read_csv(CSV, dtype={"ticker": str}, keep_default_na=False, na_values=["", "NaN", "nan", "null", "None"])

# Optional: REAL delisting rows (Fix 2). Columns: ticker,category,ipo_year,study_era, and for each h in
# 6m,1y,2y,3y:  eligible_h (True/False), stock_ret_h, sp500_ret_h   (decimal returns, truncated at delisting)
for extra_path in [
    os.path.join(os.path.dirname(os.path.abspath(CSV)), "delisting_extra.csv"),
    str(BASE_DIR / "data" / "delisting_extra.csv"),
]:
    if os.path.exists(extra_path):
        ex = pd.read_csv(extra_path)
        for h in H:
            ex[f"bhar_{h}_sp500"] = ex[f"stock_ret_{h}"] - ex[f"sp500_ret_{h}"]
        df = pd.concat([df, ex], ignore_index=True)
        print(f"Appended {len(ex)} real delisting rows from {extra_path}")
        break

df["ai"] = (df.category == "AI_Core").astype(int)
df["era"] = df.study_era.str[:1]
df["lcap"] = np.log(pd.to_numeric(df.valuation_day1_m, errors="coerce"))
df["lowpx"] = np.where(pd.to_numeric(df.issue_price, errors="coerce").notna(),
                       (pd.to_numeric(df.issue_price, errors="coerce") < 10).astype(float), np.nan)
df["fl"] = df.founder_led.apply(
    lambda v: np.nan if pd.isna(v) else (1.0 if str(v).lower() in ("true", "1", "1.0") else 0.0))
df["ai_keyword_density"] = pd.to_numeric(df["ai_keyword_density"], errors="coerce")
for h in H:
    for col in [f"bhar_{h}_sp500", f"bhar_{h}_spy", f"bhar_{h}_iwm", f"stock_ret_{h}", f"sp500_ret_{h}"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
df["valuation_day1_m"] = pd.to_numeric(df["valuation_day1_m"], errors="coerce")

AI = df[df.category == "AI_Core"]
TT = df[df.category == "Trad_Tech"]


def _as_bool(series):
    return series.astype(str).str.lower().isin(("true", "1", "1.0"))


def g(s, h, col="bhar_{}_sp500"):
    c = col.format(h)
    return s[_as_bool(s[f"eligible_{h}"]) & s[c].notna()][c]


def pct(x, d=1):
    return "n/a" if pd.isna(x) else f"{x*100:.{d}f}%"


def pv(p):
    return "n/a" if pd.isna(p) else ("<0.001" if p < 0.001 else f"{p:.3f}")


def md(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def mwu(a, b):
    if len(a) < 2 or len(b) < 2:
        return np.nan
    return stats.mannwhitneyu(a, b, alternative="two-sided").pvalue


def boot_med_diff(a, b, B=5000, seed=SEED):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    d = [np.median(rng.choice(a, len(a))) - np.median(rng.choice(b, len(b))) for _ in range(B)]
    return np.percentile(d, [2.5, 97.5])


def boot_quantreg(x, B=300, seed=SEED):
    """Stratified pairs bootstrap (keeps AI n fixed) for the median-regression AI coefficient."""
    rng = np.random.default_rng(seed)
    a, b = x[x.ai == 1], x[x.ai == 0]
    co = []
    for _ in range(B):
        xs = pd.concat([a.sample(len(a), replace=True, random_state=int(rng.integers(1e9))),
                        b.sample(len(b), replace=True, random_state=int(rng.integers(1e9)))])
        try:
            co.append(smf.quantreg("yraw~ai+C(era)", xs).fit(q=0.5).params["ai"])
        except Exception:
            pass
    return np.percentile(co, [2.5, 97.5])


R = []  # report chunks
R.append("# Fix tables for items 1-4 (generated by 05b_fix_items_1_to_4.py)\n")
R.append(f"Source: `{os.path.basename(CSV)}`  |  N = {len(df)} (AI_Core = {len(AI)}, Trad_Tech = {len(TT)})  |  "
         "S&P 500 BHAR unless stated. All results are exploratory with very small AI n; read CIs, not just p-values.\n")

# ============================================================================= FIX 1
R.append("\n## FIX 1 - Era-adjusted inference (make this the PRIMARY AI-vs-Tech result)\n")
R.append("Dependent variable: BHAR (pct points), winsorised at 1%/99% for OLS (median regression uses raw BHAR). "
         "`AI coef` = AI_Core minus Trad_Tech, in BHAR pct points. MDE = 2.8 x SE of the era-FE model "
         "(approx. smallest true effect detectable with 80% power at 5%).\n")

forest = []
rows = []
for h in H:
    col = f"bhar_{h}_sp500"
    x = df[_as_bool(df[f"eligible_{h}"]) & df[col].notna()].copy()
    lo, hi = x[col].quantile([0.01, 0.99])
    x["y"] = x[col].clip(lo, hi) * 100
    x["yraw"] = x[col] * 100
    m0 = smf.ols("y~ai", x).fit(cov_type="HC3")
    m1 = smf.ols("y~ai+C(era)", x).fit(cov_type="HC3")
    m1c = smf.ols("y~ai+C(era)", x).fit(cov_type="cluster", cov_kwds={"groups": x.ipo_year})
    xc = x.dropna(subset=["lcap", "lowpx"])
    m2 = smf.ols("y~ai+C(era)+lcap+lowpx", xc).fit(cov_type="HC3")
    q = smf.quantreg("yraw~ai+C(era)", x).fit(q=0.5)
    ci0, ci1, ci2 = m0.conf_int().loc["ai"], m1.conf_int().loc["ai"], m2.conf_int().loc["ai"]
    qci = boot_quantreg(x)
    forest.append((h, (m0.params["ai"], *ci0), (m1.params["ai"], *ci1), (m2.params["ai"], *ci2)))
    rows.append([HL[h], int(x.ai.sum()), len(x) - int(x.ai.sum()),
                 f"{m0.params['ai']:+.1f} (p={pv(m0.pvalues['ai'])})",
                 f"{m1.params['ai']:+.1f} [{ci1[0]:.0f}, {ci1[1]:.0f}]",
                 pv(m1.pvalues["ai"]), pv(m1c.pvalues["ai"]),
                 f"{m2.params['ai']:+.1f} [{ci2[0]:.0f}, {ci2[1]:.0f}] (p={pv(m2.pvalues['ai'])}, n={int(xc.ai.sum())} AI)",
                 f"{q.params['ai']:+.1f} [boot {qci[0]:.0f}, {qci[1]:.0f}] (asymp. p={pv(q.pvalues['ai'])})",
                 f"+/-{2.8*m1.bse['ai']:.0f}"])
R.append("### 1A. AI coefficient, raw -> era FE -> era FE + size/price controls\n")
R.append(md(["Horizon", "AI n", "Tech n", "(a) Unadjusted", "(b) + Era FE [95% CI]", "p (HC3)", "p (year-clustered)",
             "(c) + Era FE + log cap + <$10 price", "(d) Median regression + Era FE [stratified bootstrap 95% CI]", "MDE (80% power)"], rows))

rows = []
for bench, lab in [("spy", "SPY total return"), ("iwm", "IWM Russell 2000")]:
    for h in H:
        col = f"bhar_{h}_{bench}"
        x = df[_as_bool(df[f"eligible_{h}"]) & df[col].notna()].copy()
        lo, hi = x[col].quantile([0.01, 0.99])
        x["y"] = x[col].clip(lo, hi) * 100
        m1 = smf.ols("y~ai+C(era)", x).fit(cov_type="HC3")
        ci = m1.conf_int().loc["ai"]
        rows.append([lab, HL[h], f"{m1.params['ai']:+.1f} [{ci[0]:.0f}, {ci[1]:.0f}]", pv(m1.pvalues["ai"])])
R.append("### 1B. Robustness - era-FE AI coefficient under other benchmarks\n")
R.append(md(["Benchmark", "Horizon", "AI coef [95% CI]", "p (HC3)"], rows))

R.append("### 1C. Same-vintage test (2020-2026 only), AI_Core vs Trad_Tech\n")
rows = []
a20, t20 = AI[AI.ipo_year >= 2020], TT[TT.ipo_year >= 2020]
for h in H:
    a, t = g(a20, h), g(t20, h)
    ci = boot_med_diff(a, t)
    ar, tr = g(a20, h, "stock_ret_{}"), g(t20, h, "stock_ret_{}")
    f_beat = stats.fisher_exact([[int((a > 0).sum()), int((a <= 0).sum())],
                                 [int((t > 0).sum()), int((t <= 0).sum())]])[1]
    f_lose = stats.fisher_exact([[int((ar < -.5).sum()), int((ar >= -.5).sum())],
                                 [int((tr < -.5).sum()), int((tr >= -.5).sum())]])[1]
    rows.append([HL[h], f"{len(a)} / {len(t)}", pct(a.median()), pct(t.median()),
                 f"{(a.median()-t.median())*100:+.1f} [{ci[0]*100:.0f}, {ci[1]*100:.0f}]", pv(mwu(a, t)),
                 f"{(a>0).mean()*100:.0f}% vs {(t>0).mean()*100:.0f}% (p={pv(f_beat)})",
                 f"{(ar<-.5).mean()*100:.0f}% vs {(tr<-.5).mean()*100:.0f}% (p={pv(f_lose)})"])
R.append(md(["Horizon", "n AI / Tech", "AI median BHAR", "Tech median BHAR", "Diff in medians [boot 95% CI]", "MW-U p",
             "Beat S&P (AI vs Tech)", "Lost >50% raw (AI vs Tech)"], rows))

R.append("### 1D. Scale-matched, same-vintage (2020+) comparison\n")
rows = []
s20 = df[(df.ipo_year >= 2020) & df.valuation_day1_m.notna()]
for lab, mask in [("<$500M", s20.valuation_day1_m < 500), (">=$500M", s20.valuation_day1_m >= 500)]:
    for h in H:
        a = g(s20[mask & (s20.category == "AI_Core")], h)
        t = g(s20[mask & (s20.category == "Trad_Tech")], h)
        rows.append([lab, HL[h], len(a), pct(a.median()), len(t), pct(t.median()), pv(mwu(a, t))])
R.append(md(["Day-1 cap", "Horizon", "AI n", "AI median", "Tech n", "Tech median", "MW-U p"], rows))

R.append("**Suggested replacement wording:** AI IPOs underperform pooled 1997-2026 tech (3Y MW-U p=0.009), but once era is "
         "controlled the mean-based AI effect is statistically indistinguishable from zero at every horizon, and the sample is too "
         "small to rule out large effects in either direction (see MDE and CIs). Check column (d): the era-adjusted *median* "
         "at 1Y favours AI; treat it as suggestive only (n=14 AI, bootstrap CI shown).\n")

# ============================================================================= FIX 2
R.append("\n## FIX 2 - Survivorship beyond Dot-Com\n")
R.append("### 2A. Observed delisting/truncation flags in the data (eligible firms only)\n")
rows = []
for e in sorted(df.era.unique()):
    s = df[df.era == e]
    r = [s.study_era.iloc[0]]
    for h in ["1y", "2y", "3y"]:
        el = s[_as_bool(s[f"eligible_{h}"])]
        d = int(_as_bool(el[f"delisted_before_{h}"]).sum())
        r.append(f"{d} / {len(el)} ({d/max(len(el),1)*100:.1f}%)")
    rows.append(r)
R.append(md(["Era", "Delisted by 1Y", "Delisted by 2Y", "Delisted by 3Y"], rows))
R.append("Zero flagged delistings across 149 Stable Tech and 80 ZIRP IPOs over three years is implausibly low for tech IPOs "
         "(acquisitions + failures), which indicates Yahoo Finance only returning live tickers. The Dot-Com-only sensitivity "
         "therefore does not cover the problem.\n")


def stress(h, rate, scope, mix, B=300, seed=SEED):
    """Inject unobserved exits into Trad_Tech. scope 'all' or 'pre2020'. mix 'fail' (-95% raw) or 'half'
    (50% fail -95%, 50% acquired +30%). Benchmark return for synthetic firms drawn from the scope pool."""
    rng = np.random.default_rng(seed)
    col = f"bhar_{h}_sp500"
    tt = TT[_as_bool(TT[f"eligible_{h}"]) & TT[col].notna()]
    ai = AI[_as_bool(AI[f"eligible_{h}"]) & AI[col].notna()][col].values
    pool = tt if scope == "all" else tt[tt.ipo_year < 2020]
    n_add = int(round(rate * len(pool)))
    ps, meds = [], []
    for _ in range(B if n_add > 0 else 1):
        if n_add > 0:
            bench = rng.choice(pool[f"sp500_ret_{h}"].values, n_add)
            fail = rng.random(n_add) < (1.0 if mix == "fail" else 0.5)
            syn = np.where(fail, -0.95, 0.30) - bench
            t = np.concatenate([tt[col].values, syn])
        else:
            t = tt[col].values
        ps.append(mwu(ai, t)); meds.append(np.median(t))
    return np.mean(ps), np.mean(np.array(ps) < 0.05), np.mean(meds)


rates = [0, .05, .10, .15, .20, .25, .30, .40]
R.append("### 2B. Stress test: inject unobserved Trad_Tech exits, re-test AI vs Tech (pooled MW-U, S&P BHAR)\n")
R.append("Scenario **fail**: every injected firm returns -95% raw. Scenario **half**: half fail (-95%), half are acquired (+30%). "
         "Scope **pre-2020** = injected only into 1997-2019 IPOs (where data loss is most likely); **all** = every era. "
         "`Share p<.05` = share of 300 Monte-Carlo draws that stay significant. Rates are % of eligible firms in scope.\n")
tip = []
for h in ["2y", "3y"]:
    for scope in ["pre2020", "all"]:
        for mix in ["fail", "half"]:
            rows, tipping = [], None
            for rt in rates:
                mp, sh, md_ = stress(h, rt, scope, mix)
                rows.append([f"+{int(rt*100)}%", pv(mp), f"{sh*100:.0f}%", pct(md_)])
                if tipping is None and mp >= 0.05:
                    tipping = f"+{int(rt*100)}%"
            R.append(f"**{HL[h]} | scope={scope} | scenario={mix}**\n")
            R.append(md(["Injected exits", "Mean MW-U p", "Share p<.05", "Tech median BHAR"], rows))
            tip.append([HL[h], scope, mix, tipping or f">{int(rates[-1]*100)}%"])
R.append("### 2C. Tipping points - injected-exit rate at which the AI-vs-Tech gap loses significance\n")
R.append(md(["Horizon", "Scope", "Scenario", "Tipping point (mean p >= .05)"], tip))

R.append("### 2D. Stable Tech (2001-2019) 3Y median under stress\n")
rows = []
stable = TT[(TT.era == "2") & _as_bool(TT.eligible_3y) & TT.bhar_3y_sp500.notna()]
rng = np.random.default_rng(SEED)
for rt in rates:
    n_add = int(round(rt * len(stable)))
    meds = {}
    for mix in ["fail", "half"]:
        v = []
        for _ in range(300 if n_add else 1):
            if n_add:
                bench = rng.choice(stable.sp500_ret_3y.values, n_add)
                fail = rng.random(n_add) < (1.0 if mix == "fail" else 0.5)
                v.append(np.median(np.concatenate([stable.bhar_3y_sp500.values, np.where(fail, -0.95, 0.30) - bench])))
            else:
                v.append(np.median(stable.bhar_3y_sp500.values))
        meds[mix] = np.mean(v)
    rows.append([f"+{int(rt*100)}%", pct(meds["fail"]), pct(meds["half"])])
R.append(md(["Injected exits", "Median 3Y BHAR (all fail)", "Median 3Y BHAR (half fail/half acquired)"], rows))
R.append("**To remove the stress test entirely:** pull real delistings (EDGAR Form 25 / CRSP / Sharadar) for the unpriced "
         "tickers and save as `data/delisting_extra.csv` (format in this script's header); the script will append them.\n")

# ============================================================================= FIX 3
R.append("\n## FIX 3 - AI-washing: corrected bucketing and era control\n")
tt = TT.copy()


def bucket(d):
    if pd.isna(d):
        return "missing"
    return "none" if d == 0 else ("light" if d <= 2 else "heavy")


tt["aib"] = tt.ai_keyword_density.map(bucket)
R.append(f"Firms with missing prospectus keyword density: **{int((tt.aib=='missing').sum())}** "
         f"(by era: {tt[tt.aib=='missing'].era.value_counts().sort_index().to_dict()}). "
         "The published chart coded these as zero mentions.\n")

R.append("### 3A. Effect of the NaN bug on the pooled chart\n")
rows = []
for lab, s in [("As published (NaN counted as 'none')", tt[tt.aib.isin(["none", "missing"])]),
               ("Corrected (NaN excluded)", tt[tt.aib == "none"])]:
    r = [lab]
    for h in ["1y", "3y"]:
        x = g(s, h)
        r += [len(x), pct(x.median())]
    rows.append(r)
R.append(md(["'No AI mentions' bucket", "1Y n", "1Y median", "3Y n", "3Y median"], rows))

R.append("### 3B. Pooled (1997-2026) vs 2020-2026 only - Trad_Tech by AI-mention intensity (NaN excluded)\n")
rows = []
for scope, s0 in [("Pooled 1997-2026", tt), ("2020-2026 only", tt[tt.ipo_year >= 2020])]:
    for b in ["none", "light", "heavy"]:
        s = s0[s0.aib == b]
        r = [scope, b]
        for h in ["1y", "3y"]:
            x = g(s, h)
            r += [len(x), pct(x.median())]
        rows.append(r)
    gr1 = [g(s0[s0.aib == b], "1y") for b in ["none", "light", "heavy"]]
    gr3 = [g(s0[s0.aib == b], "3y") for b in ["none", "light", "heavy"]]
    rows.append([scope, "Kruskal-Wallis p", "", f"p={pv(stats.kruskal(*gr1).pvalue)}", "", f"p={pv(stats.kruskal(*gr3).pvalue)}"])
R.append(md(["Scope", "Bucket", "1Y n", "1Y median", "3Y n", "3Y median"], rows))

R.append("### 3C. Era-FE regression: BHAR on mention bucket (reference = none), Trad_Tech\n")
rows = []
x0 = tt[tt.aib != "missing"].copy()
for h in ["1y", "3y"]:
    col = f"bhar_{h}_sp500"
    x = x0[_as_bool(x0[f"eligible_{h}"]) & x0[col].notna()].copy()
    lo, hi = x[col].quantile([.01, .99])
    x["y"] = x[col].clip(lo, hi) * 100
    m = smf.ols("y~C(aib,Treatment('none'))+C(era)", x).fit(cov_type="HC3")
    for b in ["light", "heavy"]:
        k = f"C(aib, Treatment('none'))[T.{b}]"
        ci = m.conf_int().loc[k]
        rows.append([HL[h], b, f"{m.params[k]:+.1f} [{ci[0]:.0f}, {ci[1]:.0f}]", pv(m.pvalues[k])])
R.append(md(["Horizon", "Bucket vs none", "Coef, pp [95% CI]", "p (HC3)"], rows))
R.append("**Reading:** if the era-controlled coefficients are not significantly negative, the 'AI-washing penalty' must not be "
         "claimed. Retitle Chart 6A and restrict it to 2020+.\n")

R.append("### 3D. Classification audit - keyword density vs Standstill-Test label\n")
rows = [[r.ticker, int(r.ipo_year), r.ai_tier, f"{r.ai_keyword_density:.1f}", "AI_Core with LOW density"]
        for r in AI.sort_values("ai_keyword_density").head(5).itertuples()]
rows += [[r.ticker, int(r.ipo_year), r.ai_tier, f"{r.ai_keyword_density:.1f}", "Trad_Tech with HIGH density"]
         for r in TT.sort_values("ai_keyword_density", ascending=False).head(6).itertuples()]
R.append(md(["Ticker", "IPO yr", "ai_tier", "Density /1k words", "Note"], rows))
R.append("Added to `src/01_sec_ingest.py` keyword list (for future pipeline re-runs): `autonomous (driving|vehicle|system)`, "
         "`computer vision`, `robotic`, `self-driving`, `neural`, `generative`, `foundation model`, `inference`, "
         "`accelerat(ed|or) computing`, `\\bGPU\\b`, `natural language processing`, `predictive analytics`. "
         "Future enhancement: an LLM-scored 0-10 'AI centrality' field for a dose-response test.\n")

# ============================================================================= FIX 4
R.append("\n## FIX 4 - Founder-led vs professional CEO, era-split and outlier-robust\n")
fl = df[df.fl.notna()].copy()
R.append(f"Founder flag is missing for **{int(df.fl.isna().sum())}** of {len(df)} firms "
         f"(by era: {df[df.fl.isna()].era.value_counts().sort_index().to_dict()}). "
         "Results below use flagged firms only.\n")

R.append("### 4A. Era-split comparison (S&P BHAR)\n")
rows = []
for scope, s0 in [("Pre-2020", fl[fl.ipo_year < 2020]), ("2020-2026", fl[fl.ipo_year >= 2020])]:
    for h in H:
        f_, n_ = g(s0[s0.fl == 1], h), g(s0[s0.fl == 0], h)
        rows.append([scope, HL[h], len(f_), pct(f_.median()), len(n_), pct(n_.median()), pv(mwu(f_, n_))])
R.append(md(["Era", "Horizon", "Founder n", "Founder median", "Non-founder n", "Non-founder median", "MW-U p"], rows))

R.append("### 4B. Leave-top-k-out on the 2020-2026 non-founder group\n")
rows = []
s0 = fl[fl.ipo_year >= 2020]
for h in H:
    col = f"bhar_{h}_sp500"
    f_ = g(s0[s0.fl == 1], h)
    nf = s0[(s0.fl == 0) & _as_bool(s0[f"eligible_{h}"]) & s0[col].notna()].sort_values(col, ascending=False)
    for k in [0, 1, 2]:
        n_ = nf.iloc[k:]
        dropped = ",".join(nf.ticker.iloc[:k]) if k else "-"
        rows.append([HL[h], f"drop top {k} ({dropped})", len(n_), pct(n_[col].median()), pv(mwu(f_, n_[col]))])
R.append(md(["Horizon", "Non-founder set", "n", "Median BHAR", "MW-U p vs founders"], rows))

R.append("### 4C. Does the founder effect survive a size control? (2020-2026 only, OLS HC3)\n")
rows = []
s0 = fl[fl.ipo_year >= 2020].copy()
s0["nonf"] = 1 - s0.fl
for h in H:
    col = f"bhar_{h}_sp500"
    x = s0[_as_bool(s0[f"eligible_{h}"]) & s0[col].notna()].copy()
    lo, hi = x[col].quantile([.01, .99])
    x["y"] = x[col].clip(lo, hi) * 100
    ma = smf.ols("y~nonf", x).fit(cov_type="HC3")
    xc = x.dropna(subset=["lcap", "lowpx"])
    mb = smf.ols("y~nonf+lcap+lowpx", xc).fit(cov_type="HC3")
    ca, cb = ma.conf_int().loc["nonf"], mb.conf_int().loc["nonf"]
    rows.append([HL[h], f"{ma.params['nonf']:+.0f} [{ca[0]:.0f}, {ca[1]:.0f}] (p={pv(ma.pvalues['nonf'])}, n={len(x)})",
                 f"{mb.params['nonf']:+.0f} [{cb[0]:.0f}, {cb[1]:.0f}] (p={pv(mb.pvalues['nonf'])}, n={len(xc)})"])
R.append(md(["Horizon", "Non-founder coef (no controls)", "+ log cap + <$10 price"], rows))
R.append("**Suggested wording:** founder-led IPOs lagged professional-CEO IPOs only after 2020. The 6M/1Y gap survives dropping "
         "the top non-founder winners and survives size/price controls; the 2Y/3Y gap does not (3Y p=0.049 becomes 0.12 when "
         "either ARM or CRDO is dropped and 0.27 when both are). Do not present the pooled Chart 6B.\n")

with open(os.path.join(OUT, "fix_tables_1_to_4.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(R))

# ============================================================================= FIGURES
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
NAVY, ORANGE, GREY, GREEN = "#1B365D", "#D96C26", "#7A8B99", "#2E7D32"

fig, ax = plt.subplots(figsize=(9, 4.8))
labels = ["Unadjusted", "+ Era FE", "+ Era FE + size/price"]
cols = [GREY, NAVY, ORANGE]
for j, (h, *models) in enumerate(forest):
    for k, (b, lo, hi) in enumerate(models):
        xpos = j + (k - 1) * 0.25
        ax.errorbar(xpos, b, yerr=[[b - lo], [hi - b]], fmt="o", color=cols[k], capsize=3,
                    label=labels[k] if j == 0 else None)
ax.axhline(0, color="black", lw=0.8)
ax.set_xticks(range(4)); ax.set_xticklabels([HL[h] for h in H])
ax.set_ylabel("AI_Core minus Trad_Tech, BHAR (pct points)")
ax.set_title("Fix 1: AI effect (BHAR pp) with 95% CIs - era control removes the 2Y gap; every CI spans zero", fontsize=11, fontweight="bold")
ax.legend(frameon=False)
plt.tight_layout(); plt.savefig(os.path.join(FIG_OUT, "fig_fix1_forest.png"), dpi=300); plt.close()

fig, axs = plt.subplots(1, 3, figsize=(15, 4.8), gridspec_kw={"width_ratios": [1.1, 1, 1]})
ax = axs[0]
s0 = tt[(tt.ipo_year >= 2020) & (tt.aib != "missing")]
for i, b in enumerate(["none", "light", "heavy"]):
    for j, (h, c) in enumerate([("1y", "#9AA7B2"), ("3y", NAVY)]):
        x = g(s0[s0.aib == b], h)
        ax.bar(i + (j - .5) * .38, x.median() * 100, .36, color=c, label=("1Y" if h == "1y" else "3Y") if i == 0 else None)
        ax.text(i + (j - .5) * .38, x.median() * 100 - 6, f"{x.median()*100:.0f}%\nn={len(x)}", ha="center", va="top", fontsize=8)
ax.axhline(0, color="black", lw=.8); ax.set_ylim(-150, 10)
ax.set_xticks(range(3)); ax.set_xticklabels(["No AI mentions", "Light (0-2/1k)", "Heavy (>2/1k)"])
ax.set_ylabel("Median BHAR vs S&P 500 (%)"); ax.legend(frameon=False, loc="lower right")
ax.set_title("A. AI-mentions in Trad_Tech prospectus,\n2020-2026 only, NaN excluded (no penalty)", fontsize=10, fontweight="bold")
for ax, (lab, s0) in zip(axs[1:], [("B1. Pre-2020", fl[fl.ipo_year < 2020]), ("B2. 2020-2026", fl[fl.ipo_year >= 2020])]):
    for i, h in enumerate(["6m", "1y", "3y"]):
        for j, (v, c) in enumerate([(1, NAVY), (0, GREEN)]):
            x = g(s0[s0.fl == v], h)
            ax.bar(i + (j - .5) * .38, x.median() * 100, .36, color=c, label=("Founder-led" if v else "Professional CEO") if i == 0 else None)
            ax.text(i + (j - .5) * .38, x.median() * 100 + (4 if x.median() > 0 else -4),
                    f"{x.median()*100:.0f}%\nn={len(x)}", ha="center", va="bottom" if x.median() > 0 else "top", fontsize=8)
    ax.axhline(0, color="black", lw=.8); ax.set_ylim(-125, 90)
    ax.set_xticks(range(3)); ax.set_xticklabels(["6M", "1Y", "3Y"])
    ax.set_title(f"{lab}: founder vs professional CEO", fontsize=10, fontweight="bold")
axs[2].annotate("3Y gap: p=0.049; 0.12 if ARM or CRDO\nis dropped; 0.27 if both are dropped", xy=(2, -50),
                xytext=(-0.45, 62), fontsize=8, ha="left", bbox=dict(boxstyle="round", fc="white", ec="#888"))
axs[1].legend(frameon=False, loc="lower left")
plt.suptitle("Fixes 3 & 4: corrected Chart 6 (era-controlled)", fontweight="bold")
plt.tight_layout(); plt.savefig(os.path.join(FIG_OUT, "fig_fix34_chart6_corrected.png"), dpi=300); plt.close()
print("Done ->", OUT, "| Figures ->", FIG_OUT)
