# Are AI IPOs Overvalued Compared to Traditional Tech Companies?

**A 30-Year Multi-Horizon Investor Outcome & Pattern Study (1997–2026, `N = 359` Verified US Tech & AI IPOs)**

---

## Executive Verdict

**Micro-cap and sub-`\$10` IPOs—including many AI ones—lose most of their value. Large AI infrastructure IPOs behave differently. Once market era is controlled, the mean AI-vs-Tech gap is statistically indistinguishable from zero.**

Across `N = 359` audited US Technology and AI IPOs (`21` `AI_Core`, `338` `Trad_Tech`) from **1997 to 2026**, AI IPOs underperform pooled 1997–2026 Traditional Tech (`3Y` raw MW-U `p = 0.0089`, `n = 8` `AI_Core` with 3Y data: 6 micro-caps under `\$300M` plus `AI` and `ARM`; **no 2024–2026 AI IPO has 3Y data yet**, median raw 3Y return `-94.9%`, median S&P 500 BHAR `-123.4%`).

However, **era-adjusted inference (Fix 1 — our PRIMARY AI-vs-Tech test) shows that the pooled 30-year headline gap is driven by era mix and micro-cap composition**:
1. **Primary Era-Adjusted Result (Fix 1):** Once IPO era fixed effects are controlled, the mean-based `AI_Core` minus `Trad_Tech` BHAR coefficient is **statistically indistinguishable from zero at every horizon** (`6M: +18.4 pp [-15, 52], p = 0.282`; `1Y: +13.9 pp [-25, 53], p = 0.481`; `2Y: -10.4 pp [-61, 40], p = 0.689`; `3Y: -8.3 pp [-134, 118], p = 0.897`), holding across `SPY` Total Return, `IWM` Russell 2000, year-clustered SEs, and size/price controls (`log cap + <$10`). With small AI `n` (`21 → 8`), minimum detectable effects are wide (`±48` to `±180 pp`), so the sample cannot rule out large effects in either direction. The era-adjusted *median* regression at 1Y (`+48.3 pp`, bootstrap 95% CI `[-25, 106]`) favours AI suggestively only (`n = 14`).
2. **Survivorship Stress Test Beyond Dot-Com (Fix 2):** Observed delisting flags are `0 / 149` in Stable Tech (`2001–2019`) and `0 / 80` in ZIRP (`2020–2021`), indicating Yahoo Finance returns mostly live tickers. Injecting unobserved `Trad_Tech` exits shows the pooled 2Y AI-vs-Tech gap loses significance at just **`+5%`** injected exits across every scope/scenario, while the pooled 3Y gap loses significance at **`+25%`** (all-era fail) to **`+40%`** (pre-2020 fail).
3. **Picks & Shovels vs. Wrappers:** **AI Infrastructure** IPOs (`ARM`, `CRDO`, `ALAB`, `CRWV`) **beat the market at 6M–2Y** (`+4.1%` at 6M, `+42.9%` at 1Y, `+39.9%` at 2Y), while at **3Y (`n = 5`, 4 of which are `Trad_Tech`)** the median (`-34.5%`) is in line with other tech (`-34.8%`) and `ARM`/`CRDO` drive the `2.47` VW / `1.92` EW Wealth Relatives. **AI Application** software IPOs suffer an `83.9%` 6-month overvaluation rate and `-96.0%` 3Y median BHAR.
4. **Single-Stock Concentration & Size Stratification:** Removing just **one company (`ARM`)** collapses the 3-year Value-Weighted Wealth Relative of `AI_Core` from **`2.68`** down to **`0.23`**. Sub-`\$300M` `AI_Core` IPOs collapse (`-96.3%` median raw 3Y return, `100%` overvalued, `n = 6`), whereas scaled `>\$500M` `AI_Core` IPOs deliver `+65.0%` median raw 1Y return (`+47.3%` BHAR, `n = 7`, beating same-vintage `>=$500M` `Trad_Tech` `-34.5%`, `p = 0.038`).

---

## Methodology & Data Hygiene

This study implements an **Investor-Outcome Event Study** modeled on **Ritter (1991)** and **Barber & Lyon (1997)**:

- **Zero Look-Ahead Classification ("The Standstill Test"):** Every company is classified strictly from its IPO-date SEC prospectus (`Form 424B4` / `S-1` / `F-1`). A company is labeled **`AI_Core`** only if removing AI/ML at the time of IPO would halt its core product and revenue (preventing hindsight bias such as calling 1999 gaming-GPU maker NVIDIA an AI IPO).
- **Four Benchmarks & Three Return Measures:** We track **Raw Stock Return**, **Ratio-Based Abnormal Return** `(1 + R) / (1 + Rm) - 1`, **BHAR** (`R - Rm`), and **Jay Ritter Wealth Relatives** (`WR`) across **6M (Day 126)**, **1Y (Day 252)**, **2Y (Day 504)**, and **3Y (Day 756)** from both **Day-1 Close** and **IPO Offer Price**, benchmarked against **`^GSPC` (S&P 500)**, **`SPY` (S&P 500 Total Return)**, **`IWM` (Russell 2000 Small-Cap Total Return, back-spliced with `^RUT` pre-May 2000)**, and **`^IXIC` (NASDAQ Composite)**.
- **Strict Survivorship & Data Hygiene:**
  - **27 Ticker Renames Recovered** via SEC CIK verification (e.g., `FB -> META`, `SQ -> XYZ`, `UBNT -> UI`, `ZI -> GTM`, `SGH -> PENG`, `ONNN -> ON`).
  - **5 Verified Dot-Com Tech Non-Survivors Included Across ALL 4 Horizons** (`TGLO` via actual `yfinance` daily series; `PCOR`, `MPPP`, `CMRC`, `VERT` via geometric path + Ritter truncation), plus a **`+10% / +20% / +30%` Dot-Com delisting sensitivity test** (Period 1 3Y median shifts from `-30.8%` to `-57.7%`; full-sample 3Y MW-U `p` moves from `0.0089` to `0.0110`).
  - **All-Class SEC 424B4 Share-Count Patches & Second-Source Price Log:** Verified all-class shares patched for `AI` (`95.85M`, `\$8.86B` cap), `CRWV` (`464.10M`, `\$18.56B` cap), and `GFS` (`530.25M`, `\$24.60B` cap). Second-source price checks for `ARM`, `CRDO`, and 2026 IPOs (`CBRS`, etc.) are logged in [`data/data_check_log.md`](data/data_check_log.md).
  - **14 Confirmed Corrupted / Non-Operating Tickers Removed** (`DKI`, `NEON`, `SABA`, `GIGGU`, `CCCXU`, `TRAK`, `GPCOU`, `ASTIU`, `RYET`, `KNRX`, `DTSS`, `PBTS`, `YMT`, `APLD`).
  - **Rigorous Statistical Inference:** **Balanced Panel**, **Mann–Whitney U** with **Holm–Bonferroni correction**, **Within-Year Stratified Permutation (5,000 shuffles)**, **Same-Year/Price-Tier/Cap Matched Pairs (Wilcoxon)**, **Lyon–Barber–Tsai (1999)** bootstrapped skewness-adjusted t-tests, **Year-Clustered Block Bootstrap 95% CIs (2,000 resamples)**, and **Leave-One-Out p-value tables**.

---

## Ten Data-Backed Findings & Visual Gallery

All 10 publication-ready 300-DPI graphs are stored in [`outputs/graphs/`](outputs/graphs/). Full statistical tables are in [`outputs/bhar_study_results.md`](outputs/bhar_study_results.md) and company-level data in [`outputs/investor_bhar_output.csv`](outputs/investor_bhar_output.csv).

---

### Finding 1: Primary Era-Adjusted Inference vs. Unadjusted Full-Sample Outcomes (Fix 1)
![Fix 1 Era-Adjusted Forest Plot](outputs/graphs/fig_fix1_forest.png)
![01 Core Verdict](outputs/graphs/01_core_verdict_bhar_and_wealth.png)

**Primary AI-vs-Tech Regression (`AI_Core` minus `Trad_Tech`, S&P 500 BHAR in percentage points, 1%/99% winsorised OLS):**

| Horizon | AI `n` / Tech `n` | (a) Unadjusted | (b) + Era FE `[95% CI]` | `p` (HC3 / Year-Clust.) | (c) + Era FE + Size/Price | (d) Median Reg + Era FE `[Boot 95% CI]` | MDE (80% Power) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **6M** | `21 / 338` | `-8.3 (p=0.624)` | **`+18.4 [-15, 52]`** | `0.282 / 0.067` | `+23.4 [-9, 55] (p=0.153)` | `+11.9 [-16, 37]` | `±48 pp` |
| **1Y** | `15 / 334` | `-10.4 (p=0.596)` | **`+13.9 [-25, 53]`** | `0.481 / 0.431` | `+9.8 [-19, 39] (p=0.509)` | `+48.3 [-25, 106]` | `±55 pp` |
| **2Y** | `11 / 306` | `-70.1 (p=0.004)` | **`-10.4 [-61, 40]`** | `0.689 / 0.539` | `-28.0 [-81, 25] (p=0.302)` | `-10.5 [-35, 72]` | `±73 pp` |
| **3Y** | `8 / 289` | `-89.9 (p=0.152)` | **`-8.3 [-134, 118]`** | `0.897 / 0.872` | `+0.6 [-117, 119] (p=0.992)` | `-32.3 [-47, -2]` | `±180 pp` |

_Full tables including `SPY` TR / `IWM` robustness, same-vintage `2020–2026` hit rates, scale-matched tests, and all-era survivorship stress tests (Fix 2) are in [`outputs/fix_tables_1_to_4.md`](outputs/fix_tables_1_to_4.md). Note: Unadjusted rows below use **different samples at each horizon** (`AI_Core` `N = 21 → 15 → 11 → 8`; no 2024–2026 AI IPO has 3Y data yet). See Finding 2 for the constant-firm Balanced Panel._

| Horizon | `AI_Core` (N / Med Raw / Med BHAR S&P / Med BHAR IWM / EW WR) | `Trad_Tech` (N / Med Raw / Med BHAR S&P / Med BHAR IWM / EW WR) | Raw MW-U `p` | Holm `p` | Same-Year Perm `p` | Matched Pairs `p` |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **6M** | `21` / `-24.0%` / `-33.4%` / `-47.5%` / `\$0.83` | `338` / `-16.6%` / `-23.1%` / `-20.5%` / `\$0.94` | `0.2237` | `0.4474` | `0.7193` | `0.9217` |
| **1Y** | `15` / `+0.0%` / `-17.5%` / `-24.4%` / `\$0.84` | `334` / `-22.7%` / `-29.3%` / `-25.2%` / `\$1.00` | `0.7685` | `0.7685` | `0.1122` | `0.3303` |
| **2Y** | `11` / `-73.3%` / `-88.1%` / `-69.8%` / `\$0.54` | `306` / `-29.8%` / `-30.1%` / `-27.2%` / `\$1.19` | `0.0462` | `0.1385` | `0.4463` | `0.2061` |
| **3Y** | `8` / **`-94.9%`** / **`-123.4%`** / **`-93.1%`** / `\$0.55` | `289` / `-18.9%` / `-34.8%` / `-31.8%` / `\$1.24` | `0.0089` | **`0.0358`** | **`0.1602`** | **`0.1484`** |

- **Complete 8-Firm `AI_Core` 3-Year Roster (No 2024–2026 AI IPO Has 3Y Data Yet):**

| Ticker | Company | IPO Date | Offer Price | Day-1 Cap (`\$M`) | TTM Rev (`\$M`) | 3Y Raw Ret | 3Y BHAR (S&P 500) | 3Y BHAR (IWM) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `VERI` | Veritone, Inc. | `2017-05-12` | `\$15.00` | `195.1` | `8.91` | `-46.4%` | `-65.7%` | `-39.5%` |
| `AMST` | Amesite Inc. | `2020-09-25` | `\$5.00` | `106.6` | `0.06` | `-95.9%` | `-126.2%` | `-121.9%` |
| `AI` | C3.ai, Inc. | `2020-12-09` | `\$42.00` | `8,865.0` | `156.67` | `-70.0%` | `-96.5%` | `-72.6%` |
| `AUUD` | AUDDIA INC. | `2021-02-17` | `\$4.12` | `37.7` | `0.11` | `-93.9%` | `-120.5%` | `-86.2%` |
| `CYN` | Cyngn Inc. | `2021-10-20` | `\$7.50` | `195.6` | `N/A` | `-99.5%` | `-127.3%` | `-100.0%` |
| `KSCP` | Knightscope, Inc. | `2022-01-27` | `\$10.00` | `140.2` | `3.41` | `-96.6%` | `-135.2%` | `-118.4%` |
| `AIXI` | Xiao-I Corp | `2023-03-09` | `\$6.80` | `19.9` | `48.19` | `-97.6%` | `-168.6%` | `-140.1%` |
| `ARM` | ARM HOLDINGS PLC /UK | `2023-09-14` | `\$51.00` | `65,194.6` | `2,679.00` | `+407.8%` | `+335.4%` | `+347.9%` |

---

### Finding 2: Balanced-Panel Trajectory — The Same 8 Firms Fall Steadily Over 3 Years
![02 Post-IPO Trajectory](outputs/graphs/02_post_ipo_trajectory_and_lockup.png)

- **Balanced Panel (Identical Firms Across All 4 Horizons: `AI_Core` `n = 8`, `Trad_Tech` `n = 289`):**
  - `AI_Core` Median Raw Return: `-22.9%` (6M) → `-65.2%` (1Y) → `-88.5%` (2Y) → **`-94.9%`** (3Y).
  - `AI_Core` Median BHAR (S&P 500): `-38.2%` (6M) → `-66.7%` (1Y) → `-91.0%` (2Y) → **`-123.4%`** (3Y).
  - `Trad_Tech` Median BHAR (S&P 500): `-18.8%` (6M) → `-26.9%` (1Y) → `-27.5%` (2Y) → `-34.8%` (3Y).
- **What it means:** Tracking the exact same 8 `AI_Core` firms removes the cohort-mix distortion of the unbalanced full sample. There is no "relief bounce" at Year 1 and no sudden Year-2 cliff—these 8 firms decline steadily across all 3 years, while the `2024–2026` AI wave has no 3Y data yet.

---

### Finding 3: Four Strictly Separate Market Eras & Era 4 Quality-Matched Check
![03 Four Eras Comparison](outputs/graphs/03_four_eras_comparison.png)

1. **Period 1 — Dot-Com Boom (`1997–2000`, `n = 44` across all horizons):** Includes all 5 verified non-survivors at every horizon (`6M` `-12.5%`, `1Y` `-35.4%`, `2Y` `-48.6%`, `3Y` `-30.8%`, `EW WR = 1.94`). Simulating `+10% / +20% / +30%` additional unrecorded failures shifts Period 1's 3Y median to `-46.7% / -50.5% / -57.7%`.
2. **Period 2 — Stable Traditional Tech (`2001–2019`, `n = 148`):** Healthy secular baseline (`3Y` median `+28.1%`, raw `+67.5%`, `EW WR = 1.63`).
3. **Period 3 — ZIRP Boom (`2020–2021`, `n = 4` AI, `76` Tech):** Broad collapse across both groups (`AI_Core` `-123.4%` at 3Y, `100%` overvalued; `Trad_Tech` `-88.6%` at 3Y).
4. **Period 4 — Modern AI Wave (`2022–2026`):** `72.7%` of priced Era 4 `Trad_Tech` IPOs debuted below `\$10`. Modern `AI_Core` IPOs (`+6.5%` 1Y median, `n = 10`) **did better than micro-cap `Trad_Tech`** (`-66.6%` all Era 4, `n = 66`, `p = 0.0955`), **but NOT better than Era 4 `Trad_Tech` priced at `\$10` or more** (`-17.0%`, `n = 18`, **`p = 0.9427`**) or `>=\$10` & `>=\$500M` cap (`+12.4%`, `n = 15`, `p = 0.5603`).

---

### Finding 4: Two-Tier AI Split — Infrastructure Beats the Market at 6M–2Y, In Line at 3Y
![04 Infrastructure vs Application](outputs/graphs/04_infrastructure_vs_application.png)

- **AI Infrastructure (`6M n = 10`, `1Y n = 8`, `2Y n = 6`):** Beat the market at **6M (`+4.1%`)**, **1Y (`+42.9%`, `25.0%` overvalued)**, and **2Y (`+39.9%`)**.
- **At 3Y (`n = 5`; 4 `Trad_Tech` + 1 `AI_Core`):** The median is **`-34.5%`** (raw `+1.2%`), **in line with `Non_AI` tech (`-34.8%`)**. The 5 firms are `OSS` (`-34.5%`), `AIP` (`-88.8%`), `GFS` (`-45.5%`), `CRDO` (`+477.8%`), and `ARM` (`+335.4%`); `ARM` and `CRDO` drive the `2.47` VW / `1.92` EW Wealth Relatives (removing `ARM` drops VW WR to `0.89`).
- **AI Application (`6M n = 31`, `1Y n = 27`, `2Y n = 22`, `3Y n = 19`):** Suffers an `83.9%` 6M overvaluation rate and sinks to `-96.0%` 3Y median BHAR (`EW WR = 0.53`).

---

### Finding 5: Offer Price vs. Day-1 Close & Hot vs. Cold IPOs (Inconclusive in AI)
![05 Offer vs Day-1 and Hype Signal](outputs/graphs/05_offer_vs_day1_and_hype_signal.png)

- **Primary vs. Secondary Overvaluation:** In `Trad_Tech`, Offer-Price buyers beat the market across every horizon (`3Y Offer EW WR = 1.63`), while retail pays a `16%–20%` Day-1 pop penalty. In `AI_Core`, even Offer-Price buyers suffer `-123.9%` median 3Y BHAR (`87.5%` overvalued, `Offer EW WR = 0.68`).
- **Hot vs. Cold AI IPOs (Inconclusive):** None of the `AI_Core` Spearman rank correlations between Day-1 pop and BHAR are statistically significant (`6M p = 0.60`, `1Y p = 0.33`, `2Y p = 0.08`, `3Y p = 0.06`), and the Hot (`>= +20%`) vs. Cold (`< +20%`) AI split at 3Y (`n = 2` vs. `6`, `p = 0.14`) is **inconclusive** because the groups are too small.

---

### Finding 6: Payoff Asymmetry & The Single-Stock `ARM` Effect
![06 Payoff Asymmetry and ARM Effect](outputs/graphs/06_payoff_asymmetry_and_arm_effect.png)

- **Extreme Tail Risk:** By Year 3, **`75.0%`** of `AI_Core` IPOs (`6` of `8`) lose **more than 50%** of their value and **`62.5%`** lose **more than 75%** (vs. `37.7%` and `23.5%` in Traditional Tech).
- **Leave-One-Out (`ARM`):** Removing **`ARM`** from 3Y `AI_Core` collapses Value-Weighted Mean BHAR from **`+280.1%` to `-97.6%`** and VW Wealth Relative from **`\$2.68` to `\$0.23`**.
- **5% Winsorized Robustness:** Capping the top/bottom 5% outliers leaves 3Y `AI_Core` at **`-79.1%`** vs. **`+15.7%`** for Traditional Tech.

---

### Finding 7: Three-Tier Size Stratification (`<$300M`, `$300M–$500M`, `>$500M`)
![07 Size Matters](outputs/graphs/07_size_matters_market_cap_split.png)

| Horizon | `AI_Core` Under `\$300M` (N / Med Raw / Med BHAR S&P) | `AI_Core` `\$300M–\$500M` (N / Med Raw / Med BHAR S&P) | `AI_Core` Over `\$500M` (N / Med Raw / Med BHAR S&P) |
| :---: | :---: | :---: | :---: |
| **6M** | `9` / `-49.2%` / `-44.7%` | `2` / `-56.8%` / `-64.4%` | `9` / `-14.4%` / `-23.9%` |
| **1Y** | `7` / `-65.1%` / `-65.8%` | `1` / `-98.0%` / `-112.9%` | `7` / **`+65.0%`** / **`+47.3%`** |
| **2Y** | `6` / `-91.4%` / `-95.2%` | `0` / `N/A` | `5` / `+18.9%` / `-18.7%` |
| **3Y** | `6` / **`-96.3%`** / **`-126.8%`** | `0` / `N/A` | `2` / `+168.9%` / `+119.5%` (`AI`, `ARM`) |

- Sub-`\$300M` AI micro-caps implode monotonically (`100%` overvalued at 2Y and 3Y), whereas scaled `>\$500M` AI listings hold up substantially better at 1Y (`+47.3%` BHAR, only `14.3%` overvalued).

---

### Finding 8: Entry Price-to-Sales Audit — Within Eras, Entry P/S Does Not Predict Returns
![08 Valuation Multiple vs Returns](outputs/graphs/08_valuation_multiple_vs_returns.png)

- While the **pooled 2001–2026** sample shows an apparent P/S staircase (`<5x` `+17.4%` → `>30x` `-84.0%`, `rho = -0.171`, `p = 0.039`; note Dot-Com `1997–2000` has **no XBRL P/S data**), re-running **strictly inside each era** proves the staircase is an **era-mix artifact**:
  - **Stable Tech (`2001–2019`, `n = 79`):** 1Y `rho = -0.034` (`p = 0.77`), 3Y `rho = +0.007` (`p = 0.95`).
  - **ZIRP Boom (`2020–2021`, `n = 51`):** 1Y `rho = -0.200` (`p = 0.16`), 3Y `rho = -0.050` (`p = 0.73`).
  - **Modern AI Wave (`2022–2026`, `n = 49`):** 1Y `rho = +0.010` (`p = 0.95`), 3Y `rho = +0.336` (`p = 0.22`).
- **Verdict:** **Within eras, entry P/S does not predict post-IPO returns.**

---

### Finding 9: The Emotional Ride — Nearly 2x Volatility & `-81%` First-Year Drawdowns
![09 Investor Pain](outputs/graphs/09_investor_pain_drawdown_and_volatility.png)

- **Peak-to-Trough Drawdowns:** The median `AI_Core` IPO suffers a **`-69.0%`** drawdown in its first 6 months and **`-80.7%`** in its first 12 months (vs. `-47.1%` and `-61.3%` for Traditional Tech).
- **Volatility:** Median 6-month annualized volatility for `AI_Core` is **`138.0%`** — nearly **double** Traditional Tech (`75.5%`).

---

### Finding 10: Era-Controlled Prospectus Signals — Leadership Maturity & Vintage Audits (Fixes 3 & 4)
![10 Prospectus Signals](outputs/graphs/10_prospectus_signals_ai_washing_and_governance.png)

- **Founder-Led vs. Non-Founder CEO (Fix 4 — Era-Split & Outlier-Robust):** Founder flag is missing for `103` of `359` firms. **Pre-2020**, there is zero difference (`p = 0.57–0.90`). **Post-2020 (`2020–2026`)**, founder-led IPOs lagged professional-CEO IPOs at **6M (`-47.2%` vs. `+16.1%`, `p < 0.001`)** and **1Y (`-56.9%` vs. `+23.6%`, `p < 0.001`)**, surviving both leave-top-2-out (`p = 0.004` at 1Y) and size/price OLS controls (`+31 pp p = 0.018` at 6M; `+48 pp p = 0.003` at 1Y). However, the **2Y/3Y gap does NOT survive**: 3Y `p = 0.049` becomes `p = 0.118` when either `ARM` or `CRDO` is dropped and `p = 0.265` when both are dropped (and `p = 0.162` with size/price controls).
- **Three Pooled Artifacts Debunked by Within-Era Controls:**
  1. **AI-Washing (Fix 3, Panel A):** Five Era-1 firms had `NaN` keyword density previously coded as zero (excluding `NaN` shifts pooled 3Y "none" median from `-28.3%` to `-21.3%`). Restricted to `2020–2026` (`NaN` excluded), heavy AI mentions correlate with *less negative* returns (`1Y` `-26.1%` vs. `-59.1%`, Kruskal–Wallis `p = 0.001`; `3Y` `-65.9%` vs. `-104.8%`, `p = 0.027`), and era-FE OLS coefficients are non-negative (`1Y` heavy `+20.0 pp p = 0.115`; `3Y` heavy `+6.1 pp p = 0.816`). **No AI-washing penalty exists.**
  2. **Entry P/S Staircase (Finding 8):** Disappears inside every era (`p > 0.16` everywhere).
  3. **IPO Wave Crowding (Real NASDAQ Calendar Counts):** Using real market-wide annual operating IPO counts (`1997–2026`), crowding holds only across eras (`p < 0.0001` pooled) and is **null within eras** (Dot-Com `p = 0.72`/`0.08`, Stable Tech `p = 0.50`/`0.51`, ZIRP 3Y `p = 0.57`, Modern AI `p = 0.75`).

---

## Repository Structure & Reproduction

See [`development.md`](development.md) for a concise architecture map of scripts, data files, and caches, [`Description.md`](Description.md) for the complete technical audit and peer-review defense guide, and [`outputs/fix_tables_1_to_4.md`](outputs/fix_tables_1_to_4.md) for the era-adjusted inference, survivorship stress-test, AI-washing, and founder-led audit tables.

### Quick Re-Run (Analysis, Fixes 1–4 & Graphs)
```powershell
.venv\Scripts\python.exe src\05_investor_bhar_study.py
.venv\Scripts\python.exe src\05b_fix_items_1_to_4.py
.venv\Scripts\python.exe src\06_whitepaper_patterns_and_graphs.py
```
