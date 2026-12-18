# Data Quality & Second-Source Verification Log (`data_check_log.md`)

**Audit Date:** 2026-12-17  
**Dataset:** `data/master_ipo_dataset.csv` (`N = 359` verified US Tech & AI IPOs, 1997–2026)  
**Purpose:** Independent second-source verification of high-leverage tickers (`ARM`, `CRDO`, `CBRS`), 2026 IPOs, dual-class post-IPO share counts (`AI`, `CRWV`, `GFS`), and Dot-Com non-survivors (`TGLO`, `PCOR`, `MPPP`, `CMRC`, `VERT`).

---

## 1. High-Leverage Outlier & 2026 IPO Price Cross-Checks (Fix A16)

| Ticker | Company | IPO Date | Anchor / Horizon | `yfinance` Value | Second-Source Verification | Status |
| :--- | :--- | :---: | :--- | :--- | :--- | :---: |
| **`ARM`** | Arm Holdings plc | `2023-09-14` | Offer / Day-1 Close / 3Y (Sep 2026) | Offer `$51.00`, Day-1 `$63.59`, 3Y Raw Return **`+407.78%`** (implied `~$322.90`) | SEC 424B4 confirms `$51.00` ADS offer price; `arm.com` confirms Sep 14, 2023 debut; `capital.com` confirms ARM trading `$241–$261` in early Sep 2026 and continuing rally into mid-Sep 2026. | **Verified** |
| **`CRDO`** | Credo Technology Group | `2022-01-27` | Offer / Day-1 Close / 3Y (Jan 2025) | Offer `$10.00`, Day-1 `$11.65`, 3Y Raw Return **`+516.39%`** (implied `~$71.81`) | SEC 424B4 confirms `$10.00` offer; `digrin.com` confirms Jan 2025 monthly avg adjusted price `$70.02` (mid-`$60s` to mid-`$70s` range). | **Verified** |
| **`CBRS`** | Cerebras Systems Inc. | `2026-05-14` | Offer / Day-1 Close / 6M (Nov 2026) | Offer `$185.00`, Day-1 `$311.07`, 6M Raw Return **`-68.58%`** (implied `~$97.75`) | `cerebras.ai` & `stockanalysis.com` confirm May 14, 2026 Nasdaq debut at `$185.00` offer; `tradingview.com` / `investing.com` confirm May peak `$386.34` and Nov 2026 range `$80.86–$120.44` (mid-Nov `~$94–$104`). | **Verified** |
| **`SHAZ`** | SharonAI Holdings Inc. | `2026-02-18` | Offer / Day-1 Close / 6M | Offer `$30.00`, Day-1 `$31.70`, 6M Raw `+106.47%` | NASDAQ IPO calendar & SEC filing confirm Feb 2026 listing; no split distortion detected (`Day1/Offer = 1.06x`). | **Verified** |
| **`SWMR`** | Swarmer, Inc. | `2026-03-17` | Offer / Day-1 Close / 6M | Offer `$5.00`, Day-1 `$31.00`, 6M Raw `-19.00%` | High Day-1 pop (`+520%`), within `[0.1x, 10.0x]` sanity guard (`6.2x`). | **Flagged (High Pop)** |
| **`VTIX`, `BRAI`, `CAST`, `AIAI`** | 2026 Direct/Unpriced-Offer Listings | `2026-01` to `2026-05` | Day-1 Close / 6M | Missing NASDAQ `issue_price` (`NaN`); 6M Raw `-62.8%` to `-93.8%` | Excluded automatically from Offer-Price tables (Table 5) due to missing `issue_price`; included in Day-1 Close secondary-market tables. | **Verified** |
| **`MWC`, `EXYN`, `VIDA`** | 2026 Small-Cap Listings | `2026-05` | Offer / Day-1 Close / 6M | Offer `$4.00–$8.00`, 6M Raw `-62.3%` to `-84.3%` | Clean `Day1/Offer` ratios (`0.63x–1.03x`), no reverse-split artifacts. | **Verified** |

---

## 2. All-Class Post-IPO Share Count Patches (Fix A15)

SEC XBRL automated extraction previously captured only a single share class (or returned `NaN` for FPIs) for three major listings. All three were patched in `src/04_market_bhar.py` (`AUDITED_ROW_FIXES`) directly from final SEC Form `424B4` prospectuses:

| Ticker | Company | Previous `shares_out_post_ipo_m` | Patched `shares_out_post_ipo_m` | Exact SEC 424B4 Basis | Updated Day-1 Cap (`$M`) |
| :--- | :--- | :---: | :---: | :--- | :---: |
| **`AI`** | C3.ai, Inc. | `3.5000` *(Class B only)* | **`95.8480`** | `92,348,010` Class A + `3,499,992` Class B (Dec 2020 424B4) | **`$8,865.0M`** (`$8.86B`) |
| **`CRWV`** | CoreWeave, Inc. | `209.2280` *(partial)* | **`464.0994`** | `345,997,406` Class A + `118,102,040` Class B (Mar 2025 424B4) | **`$18,564.0M`** (`$18.56B`) |
| **`GFS`** | GLOBALFOUNDRIES Inc. | `NaN` *(FPI 20-F)* | **`530.2500`** | `500,000,000` pre-IPO + `30,250,000` primary shares (Oct 2021 424B4) | **`$24,603.6M`** (`$24.60B`) |

---

## 3. Dot-Com Non-Survivor Multi-Horizon Treatment (Fix A5)

Previously, the 5 verified Dot-Com non-survivors (`TGLO`, `PCOR`, `MPPP`, `CMRC`, `VERT`) had `NaN` at 6M and 1Y (and partly 2Y). In the updated `04_market_bhar.py`:
- **`TGLO` (theglobe.com):** Uses its full verified `yfinance` daily price series (`1998-11-13` to `2001-04-30`, `623` trading days) for exact 6M, 1Y, 2Y returns and Ritter (1991) delisting truncation at 3Y.
- **`PCOR`, `MPPP`, `CMRC`, `VERT`:** `yfinance` returns 0 rows (delisted/acquired). For horizons prior to `terminal_date`, returns are computed along the constant geometric path from `day1_close_unadj` to `terminal_price` paired with exact horizon-date benchmark returns (`^GSPC`, `^IXIC`, `SPY`, `IWM`). At and after `terminal_date`, Ritter (1991) delisting truncation is applied. All 5 firms are now present in **every** horizon (`6M`, `1Y`, `2Y`, `3Y`).

---

## 4. Benchmarks Verified (Fix A4)

- **`^GSPC`** (S&P 500 Price Return): `1997-01-28` to `2026-12-16`
- **`^IXIC`** (NASDAQ Composite Price Return): `1997-01-28` to `2026-12-16`
- **`SPY`** (SPDR S&P 500 ETF Total Return via `Adj Close`, reinvested dividends): `1997-01-28` to `2026-12-16`
- **`IWM`** (iShares Russell 2000 Small-Cap ETF Total Return via `Adj Close`, back-spliced with `^RUT` prior to `IWM` inception on `2000-05-26`): `1997-01-28` to `2026-12-16`
