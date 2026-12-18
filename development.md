# `development.md` — Project Architecture, Pipeline Map & Changelog

> **Purpose:** Read this file FIRST at the start of any session to understand the entire repository layout, data schemas, script dependencies, Python environment, and completed audit fixes without scanning the codebase.

---

## 1. Environment & Quick Commands

- **OS / Shell:** Windows PowerShell 5.1 (`;` separator, no `&&`)
- **Python venv:** `.venv\Scripts\python.exe` (Python 3.14; packages: `pandas`, `numpy`, `scipy`, `matplotlib`, `seaborn`, `yfinance`, `pyarrow`, `requests`, `python-dotenv`, `google-genai`)
- **Critical CSV Rule:** Always pass `dtype={"cik": str, "ticker": str}, keep_default_na=False, na_values=["", "NaN", "nan", "null", "None"]` when reading CSVs so ticker **`"NA"`** (Nano Labs Ltd) is never parsed as `NaN`.

### Fast Re-Run Commands
```powershell
# Re-run statistical tables & investor CSV (~12s, zero network calls)
.venv\Scripts\python.exe src\05_investor_bhar_study.py

# Re-run Fixes 1-4 (era-FE OLS/quantreg, all-era survivorship stress test, AI-washing & founder audits)
.venv\Scripts\python.exe src\05b_fix_items_1_to_4.py

# Re-generate all 10 300-DPI charts (~12s, zero network calls)
.venv\Scripts\python.exe src\06_whitepaper_patterns_and_graphs.py

# Re-download prices & rebuild master_ipo_dataset.csv (~4.5 min, hits yfinance)
.venv\Scripts\python.exe src\04_market_bhar.py
```

---

## 2. Pipeline & File Map

```text
ai_ipo_scaled/
├── src/
│   ├── 00_build_ipo_seed.py              # NASDAQ IPO Calendar (1997-2026) + SEC CIK + Gemini screen
│   │                                     # Also defines export_nasdaq_issuance_counts() -> data/nasdaq_issuance_counts.csv
│   ├── 01_sec_ingest.py                  # Downloads IPO-date SEC 424B4/S-1/F-1 text & AI keyword density
│   ├── 03_llm_classify.py                # Standstill Test classification (AI_Core vs Trad_Tech; ai_tier)
│   ├── 04_market_bhar.py                 # Downloads yfinance prices + 4 benchmarks (^GSPC, ^IXIC, SPY, IWM/^RUT),
│   │                                     # applies AUDITED_ROW_FIXES, TICKER_REMAP (27), CORRUPTED_SPLIT_TICKERS (14),
│   │                                     # DOTCOM_NON_SURVIVORS (5 across all 4 horizons), computes BHAR & ratio_ar
│   ├── 05_investor_bhar_study.py         # Generates outputs/bhar_study_results.md (Tables 1-9) & investor_bhar_output.csv
│   ├── 05b_fix_items_1_to_4.py           # Fixes 1-4: era-FE OLS/quantreg, all-era survivorship stress test,
│   │                                     # AI-washing NaN/2020+ fix, founder era-split & leave-top-k-out
│   └── 06_whitepaper_patterns_and_graphs.py  # Generates 10 publication 300-DPI charts in outputs/graphs/
├── data/
│   ├── raw_ipo_seed.csv                  # Seed Tech/AI IPOs with issue_price, shares_offered, exchange, SIC
│   ├── 01_sec_metadata.csv               # Prospectus snippets & ai_keyword_density
│   ├── 03b_patched_fundamentals.csv      # Audited classifications + XBRL fundamentals (input to 04_)
│   ├── master_ipo_dataset.csv            # ★ MAIN DATASET: N=359 rows × 123 cols (21 AI_Core, 338 Trad_Tech)
│   ├── daily_bhar_curves.parquet         # Daily BHAR trajectories (Days 0-756) for ^GSPC, ^IXIC, SPY, IWM
│   ├── nasdaq_issuance_counts.csv        # Real market-wide monthly NASDAQ IPO counts (1997-01 to 2026-05, 353 rows)
│   ├── data_check_log.md                 # Second-source verification log (ARM, CRDO, CBRS, 2026 IPOs, 424B4 shares)
│   ├── excluded_audit_rows.csv           # 14 excluded SPAC/unit/collision/split-corrupted tickers
│   ├── early_delistings.csv              # Tickers with <=126 trading days
│   ├── pre_revenue_cohort.csv            # 37 unpriced/delisted tickers with <2 yfinance trading days
│   └── too_recent_ipos.csv               # IPOs younger than 6M eligibility cutoff (currently 0)
├── outputs/
│   ├── bhar_study_results.md             # ★ ALL STATISTICAL TABLES (Tables 1, 2, 2B, 2C, 2D, 3, 4, 5, 6, 7, 8, 9)
│   ├── fix_tables_1_to_4.md              # ★ FIXES 1-4 TABLES (era-FE primary inference, survivorship, AI-washing, founder)
│   ├── investor_bhar_output.csv          # Clean company-level export (all 4 benchmarks + ratio_ar + governance cols)
│   └── graphs/                           # 01_ through 10_ + fig_fix1_forest.png + fig_fix34_chart6_corrected.png (300-DPI)
├── cache/
│   ├── sec/nasdaq_ipo/*.json             # 353 cached monthly NASDAQ IPO calendar JSONs (1997-01 to 2026-05)
│   ├── sec/CIK*.json                     # Cached SEC submissions metadata
│   ├── xbrl/CIK*.json                    # Cached SEC XBRL companyfacts
│   └── llm/*.json                        # Cached Gemini classification outputs
├── README.md                             # Executive whitepaper summary & visual gallery
├── Description.md                        # Full technical audit, formulas, case studies & defense guide
├── DataGuide.md                          # Dataset dictionary & manual verification instructions
└── development.md                        # This file
```

---

## 3. Core Dataset Schema (`data/master_ipo_dataset.csv`)

- **Rows:** `N = 359` (`AI_Core = 21`, `Trad_Tech = 338`; `AI_Infrastructure = 10`, `AI_Application = 31`, `Non_AI = 318`).
- **Four Separate Study Eras (`study_era`):**
  1. `1. Dot-Com Boom (1997-2000)` (`n = 44`, all `Trad_Tech`, incl. 5 verified non-survivors across all 4 horizons)
  2. `2. Stable Tech (2001-2019)` (`n = 149`: `1` `AI_Core`, `148` `Trad_Tech`)
  3. `3. ZIRP Boom (2020-2021)` (`n = 80`: `4` `AI_Core`, `76` `Trad_Tech`)
  4. `4. Modern AI Wave (2022-2026)` (`n = 86`: `16` `AI_Core`, `70` `Trad_Tech`)
- **Horizons (`h` in `6m, 1y, 2y, 3y` = Days `126, 252, 504, 756`):**
  - Eligibility & truncation: `eligible_{h}`, `delisted_before_{h}`
  - Raw returns: `stock_ret_{h}`, `offer_stock_ret_{h}`
  - Benchmarks (`b` in `sp500, spy, iwm, nasdaq`): `{b}_ret_{h}`, `bhar_{h}_{b}`, `ratio_ar_{h}_{b}`, `offer_bhar_{h}_{b}`
- **Key Fundamentals / Metadata:** `issue_price`, `day1_close_unadj`, `day1_pop_pct`, `shares_out_post_ipo_m`, `valuation_day1_m`, `ttm_rev_m`, `ps_multiple`, `max_drawdown_6m`, `max_drawdown_1y`, `volatility_6m`, `founder_led`, `ai_keyword_density`, `exchange`, `sic_code`, `outcome_status`.

---

## 4. Key Verified Numbers (Post-Audit Baseline, 2026-12-17)

- **Balanced Panel (`AI_Core` `n = 8`, `Trad_Tech` `n = 289`):**
  - `AI_Core` Median Raw Return: `6M -22.9%` → `1Y -65.2%` → `2Y -88.5%` → `3Y -94.9%`
  - `AI_Core` Median BHAR (S&P 500): `6M -38.2%` → `1Y -66.7%` → `2Y -91.0%` → `3Y -123.4%`
  - `Trad_Tech` Median BHAR (S&P 500): `6M -18.8%` → `1Y -26.9%` → `2Y -27.5%` → `3Y -34.8%`
  - **No 2024–2026 AI IPO has 3Y data yet.**
- **3Y Inference (`AI_Core n = 8` vs `Trad_Tech n = 289`):**
  - S&P 500: Raw MW-U `p = 0.0089` | Holm `p = 0.0358` (2Y Holm `p = 0.1385`) | Same-Year Perm `p = 0.1602` | Matched Pairs `p = 0.1484` | AI LBT Mean `p = 0.5420`
  - SPY TR: Raw MW-U `p = 0.0087` | Holm `p = 0.0348` | Same-Year Perm `p = 0.1490`
  - IWM R2000: Raw MW-U `p = 0.0292` | Holm `p = 0.1169` | Same-Year Perm `p = 0.2813`
- **Patched VW Wealth Relatives (3Y S&P 500):** `AI_Core` = `2.682` (`0.229` without `ARM`); `AI_Infrastructure` (`n = 5`, median `-34.5%`) = `2.472` (`0.892` without `ARM`).
- **Debunked Pooled Artifacts (Null Within Eras):** Entry P/S staircase (`p > 0.16` in every era), NASDAQ IPO wave crowding (`p > 0.07` within eras except ZIRP 1Y), AI-washing (`p = 0.029` positive in 2020–26), Era 4 AI vs `Trad_Tech >= $10` (`p = 0.9427`).

---

## 5. Changelog

### 2026-12-18 — Peer-Review Fixes 1–4 (`src/05b_fix_items_1_to_4.py`)
- **Fix 1 (Primary Era-Adjusted Inference):** Added OLS with era fixed effects (HC3 + year-clustered SEs), size/price controls (`log cap + <$10`), stratified-bootstrap median regression, MDE power analysis, `SPY`/`IWM` robustness, same-vintage `2020–2026` hit rates, scale-matched comparisons, and `outputs/graphs/fig_fix1_forest.png`. Promoted era-adjusted result to primary in `README.md` and `Description.md`.
- **Fix 2 (All-Era Survivorship Audit & Stress Test):** Audited observed delisting flags across all 4 eras (`0/149` Stable Tech, `0/80` ZIRP), ran 300-draw Monte Carlo exit-injection stress tests with tipping points (`2Y: +5%`, `3Y: +25%–+40%`), and added `data/delisting_extra.csv` auto-append hook.
- **Fix 3 (AI-Washing NaN & Era Fix):** Fixed `.fillna(0.0)` bug that coded 5 Era-1 missing prospectuses as zero mentions; restricted Chart 10 Panel A to `2020–2026` (`NaN` excluded), added era-FE OLS regression, and expanded `AI_KEYWORD_RE` in `src/01_sec_ingest.py`.
- **Fix 4 (Founder-Led Era-Split & Leave-Top-k-Out):** Audited `103/359` missing founder flags, split Chart 10 Panel B into Pre-2020 vs. 2020–2026, documented 6M/1Y robustness vs. 2Y/3Y `ARM`/`CRDO` outlier sensitivity (`p = 0.049 → 0.12 → 0.27`), and generated `outputs/graphs/fig_fix34_chart6_corrected.png`.

### 2026-12-17 — P1 & P2 Audit Overhaul
- **Data (`00_`, `04_`, `data/data_check_log.md`):**
  - Added `SPY` Total Return and `IWM` Russell 2000 (back-spliced with `^RUT` pre-May 2000) benchmarks (A4).
  - Added `ratio_ar_{h}_{bench}` = `(1+R)/(1+Rm)-1` across all horizons & benchmarks (A14).
  - Computed all 4 horizons for all 5 Dot-Com non-survivors (`TGLO` via real `yfinance` 623-day series; `PCOR`/`MPPP`/`CMRC`/`VERT` via geometric path + Ritter truncation) (A5).
  - Patched SEC 424B4 all-class share counts for `AI` (`95.848M`), `CRWV` (`464.099M`), `GFS` (`530.250M`) (A15).
  - Added `export_nasdaq_issuance_counts()` in `00_` generating `data/nasdaq_issuance_counts.csv` (A8).
  - Created `data/data_check_log.md` with second-source checks for `ARM`, `CRDO`, `CBRS`, and 2026 IPOs (A16).
- **Statistics (`05_investor_bhar_study.py`):**
  - Added Table 2B (Balanced Panel, A1), Table 2C (Holm-Bonferroni, Within-Year Stratified Permutation, Matched Pairs, Year-Clustered Bootstrap 95% CIs, LOO p-values, A3/A12/A13), Table 2D (8-firm 3Y AI roster + 3-tier `<$300M / $300-500M / >$500M` split, A2), Table 3 3Y Infrastructure 5-firm roster (A10), Table 4B Era 4 `>=$10` & `>=$500M` clean comparison (A9), Table 4C Dot-Com `+10/+20/+30%` delisting sensitivity (A6), Table 6 inconclusive flagging (A11), and Table 9 within-era P/S & NASDAQ crowding audits (A7/A8).
- **Graphs & Docs (`06_`, `README.md`, `Description.md`, `development.md`):**
  - Rebuilt `02_` on the balanced panel, `08_` as Pooled vs. Within-Era P/S, and updated `01_`, `03_`, `04_`, `05_`, `07_` titles/annotations.
  - Updated `README.md` and `Description.md` to implement all Table B wording changes and exact post-audit numbers.
