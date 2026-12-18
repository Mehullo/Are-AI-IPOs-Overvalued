# DataGuide.md — Dataset Distribution, File Inventory, Usage & Manual Verification Guide

This guide explains **how the dataset is structured and distributed**, **what every file in the repository contains**, **how to open and use each file**, and **how to manually verify any individual IPO** from primary sources (SEC EDGAR, NASDAQ, and Yahoo Finance).

---

## 1. Dataset Distribution Overview (`N = 359` Verified IPOs, 1997–2026)

### A. Funnel from Raw Seed to Final Study Cohort
1. **`457`** unique Tech/AI IPOs in `data/raw_ipo_seed.csv` (1997–2026, screened from NASDAQ IPO Calendar + SEC EDGAR).
2. **`-50`** removed during the manual SPAC / non-tech / ticker-collision audit (`data/manual_audit_patch.csv` → `407` rows in `data/03b_patched_fundamentals.csv`).
3. **`-14`** additional confirmed bugs/units/reverse-split stubs excluded in `src/04_market_bhar.py` (`DKI`, `NEON`, `SABA`, `GIGGU`, `CCCXU`, `TRAK`, `GPCOU`, `ASTIU`, `RYET`, `KNRX`, `DTSS`, `PBTS`, `YMT`, `APLD`; all 64 total exclusions are logged in `data/excluded_audit_rows.csv`).
4. **`-37`** unpriced/delisted tickers with `0` trading days in Yahoo Finance (isolated in `data/pre_revenue_cohort.csv` / `data/early_delistings.csv`).
5. **`+5`** verified Dot-Com Tech non-survivors added with Ritter (1991) early-delisting truncation (`TGLO`, `PCOR`, `MPPP`, `CMRC`, `VERT`).
6. **`= 359`** final verified US Tech & AI IPOs in **`data/master_ipo_dataset.csv`** and **`outputs/investor_bhar_output.csv`**.

### B. Distribution by Market Era × Category (`N = 359`)
| Study Era | `AI_Core` | `Trad_Tech` | Total |
| :--- | :---: | :---: | :---: |
| **1. Dot-Com Boom (1997–2000)** | 0 | 44 | **44** |
| **2. Stable Tech (2001–2019)** | 1 | 148 | **149** |
| **3. ZIRP Boom (2020–2021)** | 4 | 76 | **80** |
| **4. Modern AI Wave (2022–2026)** | 16 | 70 | **86** |
| **Total** | **21** | **338** | **359** |

### C. Distribution by Category × Value-Chain Tier (`ai_tier`)
| Category | `AI_Infrastructure` | `AI_Application` | `Non_AI` | Total |
| :--- | :---: | :---: | :---: | :---: |
| **`AI_Core`** (Passed Standstill Test) | 6 | 15 | 0 | **21** |
| **`Trad_Tech`** (Failed Standstill Test) | 4 | 16 | 318 | **338** |
| **Total** | **10** | **31** | **318** | **359** |

### D. Distribution by Outcome Status & Horizon Coverage
- **Outcome Status:** `327` `Active_Original_Ticker` (91.1%) | `27` `Recovered_Ticker_Rename` (7.5%) | `5` `DotCom_Verified_NonSurvivor` (1.4%).
- **Valid Day-1-Close BHAR Counts:** `6M = 354` | `1Y = 344` | `2Y = 314` | `3Y = 297`.
- **Valid Offer-Price BHAR Counts:** `6M = 347` | `1Y = 341` | `2Y = 313` | `3Y = 297`.
*(Note: The 5 Dot-Com non-survivors only populate the 2Y/3Y horizons where their documented terminal delisting/acquisition occurred, which is why `6M = 354` instead of `359`.)*

---

## 2. Complete File Inventory: What Each File Contains & How to Use It

### A. Ready-to-Use Output Files (`outputs/`) — *Start Here*
| File | Size / Rows | What It Contains | How to Use It |
| :--- | :---: | :--- | :--- |
| **`outputs/investor_bhar_output.csv`** | 175 KB / `359` rows, `59` cols | **Cleanest company-level spreadsheet.** Identifiers, `yf_ticker_used`, `outcome_status`, `study_era`, `category`, `ai_tier`, entry price/pop/cap/P/S, drawdowns, and all 6M–3Y returns & BHARs (both Day-1 Close & Offer Price, vs. S&P 500 & NASDAQ). | Open directly in **Excel / Google Sheets** to filter by `category`, `study_era`, or `ticker`, or load into Python for custom charts. |
| **`outputs/bhar_study_results.md`** | 16.5 KB | **All 8 statistical tables** (Entry Context, Multi-Horizon BHAR & Wealth Relatives, Mann–Whitney U, LBT Skewness-Adjusted t-tests, Two-Tier Split, 4-Era Breakdown, Offer vs. Day-1, Hype Reversal, Hygiene Audit, Winsorized & Leave-One-Out Sensitivity). | Copy tables directly into your whitepaper or cross-check any summary statistic. |
| **`outputs/graphs/01_...png` – `10_...png`** | 10 PNGs (300 DPI) | All 10 publication-ready, labeled descriptive whitepaper charts. | Drop directly into Word, LaTeX, Google Docs, or slide decks. |

### B. Core Data Files (`data/`)
| File | Size / Rows | What It Contains | How to Use It |
| :--- | :---: | :--- | :--- |
| **`data/master_ipo_dataset.csv`** | 281 KB / `359` rows, `83` cols | **Full master modeling table.** Everything in `investor_bhar_output.csv` PLUS extra research columns: `yoy_growth_pct`, `gross_margin_pct`, `operating_margin_pct`, `founder_led`, `customer_conc_flag`, `top_customer_pct`, `ai_keyword_density`, `volatility_6m`, `sic_code`, `sic_description`, `exchange`, `confidence`, and `rationale`. | Primary input to `src/05_investor_bhar_study.py` and `src/06_whitepaper_patterns_and_graphs.py`. Use this when running new statistical cuts (e.g., by SIC, founder-led, or growth). |
| **`data/daily_bhar_curves.parquet`** | 5.8 MB / `248,129` rows, `11` cols | **Daily time-series panel (Days 0 to 756)** for every priced IPO: `cik`, `ticker`, `category`, `ai_tier`, `study_era`, `trading_day`, `date`, `adj_close`, `bhar_sp500`, `bhar_nasdaq`. | Load in Python (`pd.read_parquet`) to plot custom day-by-day trajectories or inspect specific event windows (e.g., lock-up Days 110–145). |
| **`data/01_sec_metadata.csv`** | 4.8 MB / `457` rows, `12` cols | Exact SEC filing provenance (`prospectus_form`, `prospectus_filing_date`, `accession_number`, `primary_document`) plus the extracted `prospectus_summary`, `customer_conc_snippet`, `leadership_snippet`, and `ai_keyword_density`. | Look up any company's exact SEC filing accession number and read the exact prospectus text used to classify it. |
| **`data/raw_ipo_seed.csv`** | 55 KB / `457` rows, `9` cols | Raw NASDAQ IPO Calendar seed (`cik`, `ticker`, `company_name`, `ipo_date`, `issue_price`, `shares_offered`, `exchange`, `sic_code`, `sic_description`). | Audit original IPO dates, offer prices, and exchanges from NASDAQ. |
| **`data/03b_patched_fundamentals.csv`** | 109 KB / `407` rows, `25` cols | Audited classifications & fundamentals after manual SPAC/non-tech cleanup. Direct input to `src/04_market_bhar.py`. | Edit here if you ever want to manually reclassify a company and re-run `04_market_bhar.py`. |
| **`data/excluded_audit_rows.csv`** | 23 KB / `64` rows, `27` cols | Complete audit log of every excluded company (SPACs, non-techs, ticker collisions, corrupted reverse-splits) with `action` and `audit_notes`. | Cite when a reviewer asks *"Which companies did you remove and why?"* |
| **`data/pre_revenue_cohort.csv`** & **`data/early_delistings.csv`** | 18 KB / `37` rows & 3 KB / `39` rows | Unpriced/delisted tickers (`trading_days_count == 0` in `yfinance`, mostly recycled 1997–2017 tickers or delistings like `DV`). | Audit trail of companies without Yahoo Finance history. |
| **`data/02_fundamentals.csv`**, **`data/03_classified_fundamentals.csv`**, **`data/manual_audit_patch.csv`**, **`data/too_recent_ipos.csv`** | Intermediate audit files | Historical intermediate snapshots from earlier ingestion/patching steps (`too_recent_ipos.csv` currently has `0` rows). | Reference-only audit trail; not needed for day-to-day analysis. |

### C. Local Raw Cache (`cache/`)
- `cache/sec/nasdaq_ipo/YYYY-MM.json` — Raw monthly NASDAQ IPO Calendar API JSONs (`1997-01` to `2026-05`).
- `cache/sec/CIK{cik}.json` — Official SEC EDGAR company submissions JSONs.
- `cache/sec/filings/` — Cached raw HTML IPO prospectuses (`424B4` / `S-1` / `F-1`).
- `cache/llm/` — Cached deterministic Gemini classification JSONs (`{ticker}.json`).

### D. Important Technical Tip When Loading CSVs in Python
Always pass `keep_default_na=False` so ticker **`"NA"`** (Nano Labs Ltd) is never misread as `NaN`:
```python
import pandas as pd
NA_VALUES = ["", "NaN", "nan", "null", "None"]
df = pd.read_csv(
    "data/master_ipo_dataset.csv",
    dtype={"cik": str, "ticker": str},
    keep_default_na=False,
    na_values=NA_VALUES,
)
```

---

## 3. How to Manually Verify Any Particular IPO (Step-by-Step)

Suppose a reviewer—or you—wants to spot-check **any** company (for example, `ARM`, `TEM`, `AI`, or `FB -> META`). Follow these 5 exact steps to verify every single number from scratch in under 5 minutes.

### Step 1: Pull the Company's Row & Provenance Locally
Run this one-line PowerShell command (replace `ARM` with any ticker):
```powershell
.venv\Scripts\python.exe -c "import pandas as pd; df=pd.read_csv('data/master_ipo_dataset.csv', dtype={'cik':str,'ticker':str}, keep_default_na=False); print(df[df['ticker']=='ARM'].T.dropna())"
```
Write down:
- `cik` (10-digit SEC Central Index Key)
- `ticker` and `yf_ticker_used` (if renamed, e.g. `FB -> META`)
- `ipo_date`, `issue_price`, `day1_close_unadj`, `day1_pop_pct`
- `category`, `ai_tier`, `rationale`
- `stock_ret_1y`, `sp500_ret_1y`, `bhar_1y_sp500`, `offer_bhar_1y_sp500`

### Step 2: Verify the IPO Prospectus & Standstill Test on SEC EDGAR
1. Find the company's exact `accession_number` and `primary_document` in `data/01_sec_metadata.csv`:
   ```powershell
   .venv\Scripts\python.exe -c "import pandas as pd; m=pd.read_csv('data/01_sec_metadata.csv', dtype={'cik':str,'ticker':str}, keep_default_na=False); print(m[m['ticker']=='ARM'][['cik','ipo_date','prospectus_form','prospectus_filing_date','accession_number','primary_document']].to_string(index=False))"
   ```
2. Open the official SEC EDGAR URL in your browser:
   - `https://www.sec.gov/Archives/edgar/data/{cik_without_leading_zeros}/{accession_without_dashes}/{primary_document}`
   - Or go to `https://www.sec.gov/edgar/browse/?CIK={cik}` and open the `424B4` / `S-1` filed on `prospectus_filing_date`.
3. **Check:**
   - Does the cover page confirm the exact `issue_price` and `ipo_date`?
   - Read *Prospectus Summary*: would removing AI/ML at that IPO date halt the company's core product/revenue? That verifies `category` (`AI_Core` vs. `Trad_Tech`) and `ai_tier`.

### Step 3: Verify Daily Prices & Benchmark Alignment on Yahoo Finance
1. Go to `https://finance.yahoo.com/quote/{yf_ticker_used}/history/` (use `yf_ticker_used` if renamed, e.g. `META` for `FB`).
2. Set the date range from `ipo_date` to `ipo_date + 3.1 years` and check **Historical Prices** (`Adj Close` column, which adjusts for splits and dividends).
3. Find the exact trading days used in our study directly in `data/daily_bhar_curves.parquet`:
   ```powershell
   .venv\Scripts\python.exe -c "import pandas as pd; c=pd.read_parquet('data/daily_bhar_curves.parquet'); print(c[(c['ticker']=='ARM') & (c['trading_day'].isin([0,126,252,504,756]))][['trading_day','date','adj_close','bhar_sp500','bhar_nasdaq']].to_string(index=False))"
   ```
4. Check `^GSPC` (S&P 500) and `^IXIC` (NASDAQ Composite) on Yahoo Finance for those exact same two dates (`Day 0 date` and `Day H date`, where `H = 126, 252, 504, or 756`).

### Step 4: Hand-Calculate Every Metric & Confirm Exact Match
Using the Yahoo Finance `Adj Close` values from Step 3:

1. **Stock Return (Day-1 Close to Horizon $H$):**
   $$\text{Stock Return}_H = \frac{\text{AdjClose}_{\text{Day } H}}{\text{AdjClose}_{\text{Day } 0}} - 1$$
2. **S&P 500 Return (Exact Same Dates):**
   $$\text{S\&P 500 Return}_H = \frac{\text{GSPC}_{\text{Day } H}}{\text{GSPC}_{\text{Day } 0}} - 1$$
3. **Day-1-Close BHAR:**
   $$\text{BHAR}_H = \text{Stock Return}_H - \text{S\&P 500 Return}_H$$
4. **Day-1 IPO Pop (%):**
   $$\text{Day-1 Pop} = \frac{\text{Day1CloseUnadj} - \text{IssuePrice}}{\text{IssuePrice}} \times 100\%$$
   *(Note: `Day1CloseUnadj` is Yahoo's raw Day-0 `Close` multiplied by all post-IPO stock splits so it is on the same share basis as the original `IssuePrice`.)*
5. **Offer-to-Horizon BHAR:**
   $$\text{Offer Return}_H = \left(1 + \frac{\text{Day-1 Pop}}{100}\right)\left(1 + \text{Stock Return}_H\right) - 1$$
   $$\text{Offer BHAR}_H = \text{Offer Return}_H - \text{S\&P 500 Return}_H$$
6. **Max Drawdown (6M or 1Y):**
   - Take the daily `adj_close` column from Day `0` to Day `126` (or `252`), compute the running peak `cummax`, and find the minimum value of `(adj_close / cummax) - 1`.

### Step 5: Automated Independent Spot-Check Script (Optional)
To independently re-download a single ticker live from Yahoo Finance and compare it side-by-side against our saved `master_ipo_dataset.csv` (example: `ARM`), run:
```powershell
.venv\Scripts\python.exe -c "
import yfinance as yf, pandas as pd
t = 'ARM'
row = pd.read_csv('data/master_ipo_dataset.csv', dtype={'ticker':str}, keep_default_na=False).query('ticker == @t').iloc[0]
yf_sym, ipo = row['yf_ticker_used'], row['ipo_date']
px = yf.download(yf_sym, start=ipo, period='4y', auto_adjust=False, progress=False)['Adj Close'].squeeze().dropna()
sp = yf.download('^GSPC', start=ipo, period='4y', auto_adjust=False, progress=False)['Adj Close'].squeeze().dropna()
d0, d1y = px.index[0], px.index[252]
live_s = float(px.iloc[252]/px.iloc[0] - 1)
live_m = float(sp.loc[:d1y].iloc[-1]/sp.loc[:d0].iloc[-1] - 1)
print(f'{t} ({yf_sym}) 1Y Check | Live BHAR: {live_s - live_m:+.6f} | Dataset BHAR: {float(row[\"bhar_1y_sp500\"]):+.6f}')
"
```
If the difference is `0.0000` (within rounding or minor dividend-reinvestment updates since the last download), the record is 100% verified.
