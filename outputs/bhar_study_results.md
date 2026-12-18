# Multi-Horizon US Tech & AI IPO Investor BHAR & Wealth Relative Study (1997–2026)

- **Master Study Cohort:** `N = 359` (`AI_Core = 21`, `Trad_Tech = 338`)
- **Benchmarks:** S&P 500 Price (`^GSPC`), **SPY Total Return**, **IWM Russell 2000 Small-Cap Total Return**, and NASDAQ Composite (`^IXIC`).
- **Return Metrics:** Raw Stock Return (`stock_ret`), Ratio-Based Abnormal Return `(1+R)/(1+Rm)-1` (`ratio_ar`), Buy-and-Hold Abnormal Return (`BHAR = R - Rm`), and Jay Ritter Wealth Relatives (`WR`).
- **Survivorship Protection:** Ritter (1991) / Barber & Lyon (1997) eligibility + early-delisting truncation + 27 recovered ticker renames + 5 verified Dot-Com non-survivors across all 4 horizons.

## Table 1: Entry Price Context (Descriptive Only)
_Note: Median Day-1 P/S Multiple filters strictly to `ttm_rev_m >= 1.0` ($M); P/S sample size `n_ps` is shown in parentheses. Share counts patched from SEC 424B4 for `AI` ($8.86B), `CRWV` ($18.56B), and `GFS` ($24.60B) per Fix A15._

| Grouping | Cohort | N | Median Day-1 Market Cap ($M) | Median Day-1 P/S (`ttm_rev_m >= 1.0`) | Median Day-1 IPO Pop (%) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| Category | `AI_Core` | 21 | 419.4 | 32.74x (n=14) | +2.20% |
| Category | `Trad_Tech` | 338 | 941.2 | 8.46x (n=170) | +19.12% |
| AI Tier | `AI_Infrastructure` | 10 | 5,672.6 | 21.11x (n=10) | +20.59% |
| AI Tier | `AI_Application` | 31 | 419.4 | 12.48x (n=19) | +5.89% |
| AI Tier | `Non_AI` | 318 | 934.2 | 8.27x (n=155) | +19.81% |

## Table 2: Multi-Horizon Investor Performance — Raw Returns, Ratio AR, BHAR & Wealth Relatives (Unbalanced Full Samples)

> **Sample Composition Warning (Fix A1):** Because 2024–2026 IPOs have not yet reached 2Y or 3Y, the rows below represent **different samples at each horizon** (`AI_Core` `N = 21 → 15 → 11 → 8`; no 2024–2026 AI IPO has 3Y data yet). See **Table 2B (Balanced Panel)** for the constant-firm trajectory.

### Benchmark: S&P 500 Price Index (^GSPC)
| Horizon | Cohort | N (Trunc.) | Median Raw Ret | Median Ratio AR | Median BHAR | EW Mean BHAR | VW Mean BHAR | EW WR | VW WR | Overval. (<-10%) | Fair | Underval. (>+10%) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 6M | `AI_Core` | 21 (0) | -24.02% | -30.52% | -33.38% | -18.42% | +25.91% | 0.831 | 1.236 | 71.4% | 4.8% | 23.8% |
| 6M | `Trad_Tech` | 338 (1) | -16.61% | -22.00% | -23.11% | -5.97% | -8.74% | 0.943 | 0.917 | 60.7% | 12.7% | 26.6% |
| 1Y | `AI_Core` | 15 (0) | +0.00% | -14.91% | -17.53% | -18.05% | +61.69% | 0.843 | 1.509 | 53.3% | 13.3% | 33.3% |
| 1Y | `Trad_Tech` | 334 (1) | -22.68% | -28.88% | -29.30% | +0.47% | -8.75% | 1.004 | 0.920 | 62.6% | 6.0% | 31.4% |
| 2Y | `AI_Core` | 11 (0) | -73.33% | -78.40% | -88.11% | -55.81% | +48.94% | 0.535 | 1.351 | 81.8% | 0.0% | 18.2% |
| 2Y | `Trad_Tech` | 306 (1) | -29.81% | -28.53% | -30.12% | +21.28% | +7.05% | 1.185 | 1.061 | 58.5% | 9.2% | 32.4% |
| 3Y | `AI_Core` | 8 (0) | -94.90% | -96.02% | -123.36% | -63.06% | +280.05% | 0.546 | 2.682 | 87.5% | 0.0% | 12.5% |
| 3Y | `Trad_Tech` | 289 (3) | -18.91% | -33.73% | -34.78% | +30.21% | +8.14% | 1.237 | 1.059 | 56.7% | 5.2% | 38.1% |

### Benchmark: SPY S&P 500 Total Return (Dividends Reinvested)
| Horizon | Cohort | N (Trunc.) | Median Raw Ret | Median Ratio AR | Median BHAR | EW Mean BHAR | VW Mean BHAR | EW WR | VW WR | Overval. (<-10%) | Fair | Underval. (>+10%) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 6M | `AI_Core` | 21 (0) | -24.02% | -30.96% | -34.08% | -19.12% | +25.22% | 0.825 | 1.229 | 76.2% | 0.0% | 23.8% |
| 6M | `Trad_Tech` | 338 (1) | -16.61% | -22.62% | -24.34% | -6.80% | -9.61% | 0.936 | 0.910 | 61.2% | 13.6% | 25.1% |
| 1Y | `AI_Core` | 15 (0) | +0.00% | -15.94% | -18.96% | -19.60% | +60.10% | 0.831 | 1.490 | 53.3% | 13.3% | 33.3% |
| 1Y | `Trad_Tech` | 334 (1) | -22.68% | -30.08% | -30.99% | -1.24% | -10.59% | 0.989 | 0.905 | 62.9% | 6.0% | 31.1% |
| 2Y | `AI_Core` | 11 (0) | -73.33% | -78.88% | -90.98% | -59.21% | +45.37% | 0.521 | 1.317 | 81.8% | 0.0% | 18.2% |
| 2Y | `Trad_Tech` | 306 (1) | -29.81% | -30.86% | -33.14% | +17.46% | +3.06% | 1.147 | 1.026 | 59.8% | 9.8% | 30.4% |
| 3Y | `AI_Core` | 8 (0) | -94.90% | -96.19% | -129.23% | -69.28% | +273.75% | 0.523 | 2.584 | 87.5% | 0.0% | 12.5% |
| 3Y | `Trad_Tech` | 289 (3) | -18.91% | -36.15% | -42.20% | +23.74% | +1.13% | 1.177 | 1.008 | 57.8% | 5.9% | 36.3% |

### Benchmark: IWM Russell 2000 Small-Cap Total Return (^RUT Pre-May 2000)
| Horizon | Cohort | N (Trunc.) | Median Raw Ret | Median Ratio AR | Median BHAR | EW Mean BHAR | VW Mean BHAR | EW WR | VW WR | Overval. (<-10%) | Fair | Underval. (>+10%) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 6M | `AI_Core` | 21 (0) | -24.02% | -39.73% | -47.46% | -18.32% | +27.64% | 0.831 | 1.256 | 71.4% | 4.8% | 23.8% |
| 6M | `Trad_Tech` | 338 (1) | -16.61% | -20.32% | -20.54% | -4.91% | -7.51% | 0.953 | 0.928 | 58.9% | 15.7% | 25.4% |
| 1Y | `AI_Core` | 15 (0) | +0.00% | -19.62% | -24.40% | -16.84% | +65.72% | 0.852 | 1.561 | 53.3% | 0.0% | 46.7% |
| 1Y | `Trad_Tech` | 334 (1) | -22.68% | -25.92% | -25.24% | +2.31% | -5.22% | 1.022 | 0.951 | 61.7% | 7.8% | 30.5% |
| 2Y | `AI_Core` | 11 (0) | -73.33% | -77.26% | -69.83% | -48.09% | +57.16% | 0.572 | 1.436 | 81.8% | 0.0% | 18.2% |
| 2Y | `Trad_Tech` | 306 (1) | -29.81% | -26.15% | -27.18% | +26.42% | +15.84% | 1.240 | 1.148 | 58.5% | 8.2% | 33.3% |
| 3Y | `AI_Core` | 8 (0) | -94.90% | -95.07% | -93.07% | -41.33% | +293.98% | 0.648 | 2.927 | 87.5% | 0.0% | 12.5% |
| 3Y | `Trad_Tech` | 289 (3) | -18.91% | -28.76% | -31.82% | +37.24% | +22.47% | 1.309 | 1.183 | 57.1% | 3.5% | 39.4% |

### Benchmark: NASDAQ Composite Price Index (^IXIC)
| Horizon | Cohort | N (Trunc.) | Median Raw Ret | Median Ratio AR | Median BHAR | EW Mean BHAR | VW Mean BHAR | EW WR | VW WR | Overval. (<-10%) | Fair | Underval. (>+10%) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 6M | `AI_Core` | 21 (0) | -24.02% | -30.96% | -34.56% | -18.81% | +26.12% | 0.828 | 1.239 | 76.2% | 0.0% | 23.8% |
| 6M | `Trad_Tech` | 338 (1) | -16.61% | -20.16% | -21.61% | -6.96% | -7.86% | 0.935 | 0.925 | 59.8% | 15.1% | 25.1% |
| 1Y | `AI_Core` | 15 (0) | +0.00% | -19.83% | -24.74% | -19.49% | +59.39% | 0.832 | 1.481 | 53.3% | 13.3% | 33.3% |
| 1Y | `Trad_Tech` | 334 (1) | -22.68% | -26.65% | -26.73% | -1.96% | -7.33% | 0.982 | 0.932 | 62.6% | 6.3% | 31.1% |
| 2Y | `AI_Core` | 11 (0) | -73.33% | -79.48% | -76.00% | -56.29% | +39.14% | 0.533 | 1.262 | 81.8% | 0.0% | 18.2% |
| 2Y | `Trad_Tech` | 306 (1) | -29.81% | -28.68% | -27.91% | +15.13% | +5.89% | 1.125 | 1.050 | 60.5% | 8.2% | 31.4% |
| 3Y | `AI_Core` | 8 (0) | -94.90% | -95.58% | -111.34% | -68.38% | +261.49% | 0.526 | 2.413 | 87.5% | 0.0% | 12.5% |
| 3Y | `Trad_Tech` | 289 (3) | -18.91% | -35.39% | -34.59% | +21.04% | +1.22% | 1.154 | 1.008 | 57.8% | 6.9% | 35.3% |

## Table 2B: Balanced Panel Trajectory — Identical Firms Across All 4 Horizons (Fix A1)

_Restricts strictly to firms with valid data at **all four** horizons (`6M`, `1Y`, `2Y`, `3Y`): **`AI_Core` `n = 8`** and **`Trad_Tech` `n = 289`**. Eliminates horizon-to-horizon cohort composition distortion (no artificial 'relief bounce' or 'Year-2 cliff')._

| Horizon | Cohort (Balanced) | N | Median Raw Return | Median BHAR (S&P 500) | Median BHAR (SPY TR) | Median BHAR (IWM R2000) | EW WR (S&P 500) | % Overval. (S&P 500) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 6M | `AI_Core` | 8 | -22.92% | -38.20% | -39.05% | -52.56% | 0.868 | 75.0% |
| 6M | `Trad_Tech` | 289 | -13.15% | -18.80% | -19.74% | -17.65% | 0.982 | 58.1% |
| 1Y | `AI_Core` | 8 | -65.22% | -66.67% | -68.03% | -66.99% | 0.631 | 75.0% |
| 1Y | `Trad_Tech` | 289 | -20.31% | -26.86% | -28.35% | -22.04% | 0.994 | 61.2% |
| 2Y | `AI_Core` | 8 | -88.51% | -91.02% | -94.07% | -76.54% | 0.394 | 87.5% |
| 2Y | `Trad_Tech` | 289 | -29.01% | -27.51% | -31.80% | -24.78% | 1.218 | 57.8% |
| 3Y | `AI_Core` | 8 | -94.90% | -123.36% | -129.23% | -93.07% | 0.546 | 87.5% |
| 3Y | `Trad_Tech` | 289 | -18.91% | -34.78% | -42.20% | -31.82% | 1.237 | 56.7% |

## Table 2C: Comprehensive Statistical Inference — Era Controls, Multiple-Testing Correction & Year-Clustered Bootstrap (Fixes A3, A12, A13)

### A. Head-to-Head Cohort Tests (`AI_Core` vs. `Trad_Tech`, S&P 500 BHAR) & Holm-Bonferroni Correction
| Horizon | AI / Tech N | Raw MW-U `p` | Holm-Adjusted `p` (4 Horizons) | Same-Year Stratified Perm `p` (Med / Mean) | Matched Pairs (N / Diff / Wilcoxon `p`) | AI LBT Mean `p` (H0=0) | Tech LBT Mean `p` (H0=0) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 6M | 21 / 338 | 0.2237 | **0.4474** | 0.7193 / 0.8284 (n=21) | 19 / +2.51% / 0.9217 | 0.3205 | 0.3680 |
| 1Y | 15 / 334 | 0.7685 | **0.7685** | 0.1122 / 0.9852 (n=15) | 15 / -21.51% / 0.3303 | 0.3405 | 0.8915 |
| 2Y | 11 / 306 | 0.0462 | **0.1385** | 0.4463 / 0.7766 (n=11) | 11 / -56.12% / 0.2061 | 0.0855 | 0.0460 |
| 3Y | 8 / 289 | 0.0089 | **0.0358** | 0.1602 / 0.7916 (n=8) | 8 / -59.24% / 0.1484 | 0.5420 | 0.0070 |

### B. Benchmark Robustness Check: `SPY` (Total Return) & `IWM` (Russell 2000 Small-Cap) Inference
| Benchmark | Horizon | AI Median BHAR | Tech Median BHAR | Raw MW-U `p` | Holm `p` | Same-Year Stratified Perm `p` (Med) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| SPY Total Return | 6M | -34.08% | -24.34% | 0.2270 | 0.4540 | 0.7273 |
| SPY Total Return | 1Y | -18.96% | -30.99% | 0.7705 | 0.7705 | 0.1012 |
| SPY Total Return | 2Y | -90.98% | -33.14% | 0.0496 | 0.1487 | 0.4639 |
| SPY Total Return | 3Y | -129.23% | -42.20% | 0.0087 | 0.0348 | 0.1490 |
| IWM Russell 2000 | 6M | -47.46% | -20.54% | 0.1242 | 0.2483 | 0.8220 |
| IWM Russell 2000 | 1Y | -24.40% | -25.24% | 0.8088 | 0.8088 | 0.4545 |
| IWM Russell 2000 | 2Y | -69.83% | -27.18% | 0.0476 | 0.1429 | 0.5587 |
| IWM Russell 2000 | 3Y | -93.07% | -31.82% | 0.0292 | 0.1169 | 0.2813 |

### C. Year-Clustered Block Bootstrap 95% Confidence Intervals (2,000 Resamples, Fix A13)
_Accounts for cross-sectional correlation among IPOs listing in the same calendar year._
| Horizon | Cohort | N (Years) | Median Raw Return [95% Clustered CI] | Median BHAR (S&P 500) [95% Clustered CI] | Median BHAR (IWM) [95% Clustered CI] |
| :---: | :--- | :---: | :---: | :---: | :---: |
| 6M | `AI_Core` | 21 (8) | -24.02% [-59.04%, -4.72%] | -33.38% [-64.38%, -16.72%] | -47.46% [-61.93%, -15.82%] |
| 6M | `Trad_Tech` | 338 (29) | -16.61% [-30.74%, -3.61%] | -23.11% [-33.95%, -7.95%] | -20.54% [-28.74%, -8.59%] |
| 1Y | `AI_Core` | 15 (7) | +0.00% [-65.30%, +41.61%] | -17.53% [-92.39%, +29.32%] | -24.40% [-82.47%, +24.21%] |
| 1Y | `Trad_Tech` | 334 (28) | -22.68% [-44.22%, +3.01%] | -29.30% [-40.37%, -9.25%] | -25.24% [-36.88%, -7.51%] |
| 2Y | `AI_Core` | 11 (6) | -73.33% [-90.22%, +18.88%] | -88.11% [-102.22%, -36.57%] | -69.83% [-93.91%, -42.26%] |
| 2Y | `Trad_Tech` | 306 (27) | -29.81% [-51.42%, +21.41%] | -30.12% [-54.41%, +0.14%] | -27.18% [-48.44%, +1.00%] |
| 3Y | `AI_Core` | 8 (5) | -94.90% [-96.62%, -46.37%] | -123.36% [-135.17%, -65.67%] | -93.07% [-118.36%, -39.52%] |
| 3Y | `Trad_Tech` | 289 (26) | -18.91% [-48.86%, +53.74%] | -34.78% [-72.30%, +21.95%] | -31.82% [-53.67%, +21.15%] |

### D. Leave-One-Out Mann-Whitney U `p`-Value Sensitivity at 2Y and 3Y (Fix A12)
| Horizon | Dropped `AI_Core` Firm | Remaining AI N | AI Median BHAR (S&P 500) | MW-U `p` (vs. All Tech) |
| :---: | :--- | :---: | :---: | :---: |
| 2Y | `VERI` (2017) | 10 | -91.02% | 0.0487 |
| 2Y | `AMST` (2020) | 10 | -80.06% | 0.0972 |
| 2Y | `AI` (2020) | 10 | -80.06% | 0.0871 |
| 2Y | `AUUD` (2021) | 10 | -91.02% | 0.0611 |
| 2Y | `CYN` (2021) | 10 | -82.97% | 0.0789 |
| 2Y | `KSCP` (2022) | 10 | -80.06% | 0.0944 |
| 2Y | `AIXI` (2023) | 10 | -80.06% | 0.1155 |
| 2Y | `ARM` (2023) | 10 | -91.02% | 0.0146 |
| 2Y | `ALAB` (2024) | 10 | -91.02% | 0.0149 |
| 2Y | `TEM` (2024) | 10 | -91.02% | 0.0312 |
| 2Y | `PONY` (2024) | 10 | -80.06% | 0.0904 |
| 3Y | `VERI` (2017) | 7 | -126.24% | 0.0077 |
| 3Y | `AMST` (2020) | 7 | -120.48% | 0.0259 |
| 3Y | `AI` (2020) | 7 | -126.24% | 0.0146 |
| 3Y | `AUUD` (2021) | 7 | -126.24% | 0.0228 |
| 3Y | `CYN` (2021) | 7 | -120.48% | 0.0269 |
| 3Y | `KSCP` (2022) | 7 | -120.48% | 0.0294 |
| 3Y | `AIXI` (2023) | 7 | -120.48% | 0.0349 |
| 3Y | `ARM` (2023) | 7 | -126.24% | 0.0004 |

## Table 2D: Transparency Roster of the 8 `AI_Core` 3-Year Firms & Three-Tier Size Split (Fix A2)

> **Critical Caveat:** **No 2024–2026 AI IPO has 3-year data yet.** The 3Y `AI_Core` sample (`n = 8`) consists of 6 micro-caps (`<$300M` Day-1 cap) plus **`AI` (C3.ai, `$8.86B`)** and **`ARM` (`$65.19B`)**.

### A. Complete 8-Firm `AI_Core` 3-Year Roster
| Ticker | Company | IPO Date | Offer Price | Day-1 Close | Day-1 Cap ($M) | TTM Rev ($M) | 3Y Raw Return | 3Y BHAR (S&P 500) | 3Y BHAR (IWM) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `VERI` | Veritone, Inc. | 2017-05-12 | $15.00 | $13.07 | 195.1 | 8.91 | -46.37% | -65.67% | -39.52% |
| `AMST` | Amesite Inc. | 2020-09-25 | $5.00 | $5.22 | 106.6 | 0.06 | -95.88% | -126.24% | -121.87% |
| `AI` | C3.ai, Inc. | 2020-12-09 | $42.00 | $92.49 | 8,865.0 | 156.67 | -70.02% | -96.45% | -72.57% |
| `AUUD` | AUDDIA INC. | 2021-02-17 | $4.12 | $3.34 | 37.7 | 0.11 | -93.92% | -120.48% | -86.18% |
| `CYN` | Cyngn Inc. | 2021-10-20 | $7.50 | $7.40 | 195.6 | N/A | -99.51% | -127.32% | -99.96% |
| `KSCP` | Knightscope, Inc. | 2022-01-27 | $10.00 | $5.91 | 140.2 | 3.41 | -96.62% | -135.17% | -118.36% |
| `AIXI` | Xiao-I Corp | 2023-03-09 | $6.80 | $0.83 | 19.9 | 48.19 | -97.58% | -168.55% | -140.06% |
| `ARM` | ARM HOLDINGS PLC /UK | 2023-09-14 | $51.00 | $63.59 | 65,194.6 | 2,679.00 | +407.78% | +335.43% | +347.92% |

### B. `AI_Core` Performance by Three-Tier Day-1 Market Cap (`<$300M`, `$300M–$500M`, `>$500M`)
| Horizon | Size Tier (Day-1 Cap) | N | Median Raw Return | Median BHAR (S&P 500) | Median BHAR (IWM) | EW WR (S&P 500) | % Overval. |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 6M | Under $300M | 9 | -49.24% | -44.70% | -58.47% | 0.806 | 77.8% |
| 6M | $300M–$500M | 2 | -56.83% | -64.43% | -61.15% | 0.401 | 100.0% |
| 6M | Over $500M | 9 | -14.38% | -23.90% | -33.27% | 1.008 | 55.6% |
| 1Y | Under $300M | 7 | -65.13% | -65.79% | -62.04% | 0.545 | 85.7% |
| 1Y | $300M–$500M | 1 | -98.02% | -112.93% | -114.04% | 0.017 | 100.0% |
| 1Y | Over $500M | 7 | +65.04% | +47.33% | +32.24% | 1.242 | 14.3% |
| 2Y | Under $300M | 6 | -91.37% | -95.17% | -81.87% | 0.183 | 100.0% |
| 2Y | $300M–$500M | 0 | N/A | N/A | N/A | N/A | N/A |
| 2Y | Over $500M | 5 | +18.88% | -18.70% | -34.45% | 0.909 | 60.0% |
| 3Y | Under $300M | 6 | -96.25% | -126.78% | -109.16% | 0.086 | 100.0% |
| 3Y | $300M–$500M | 0 | N/A | N/A | N/A | N/A | N/A |
| 3Y | Over $500M | 2 | +168.88% | +119.49% | +137.67% | 1.800 | 50.0% |

## Table 3: The Two-Tier AI Split (`AI_Infrastructure` vs. `AI_Application` vs. `Non_AI`, Fix A10)

_Note: `ai_tier` is tagged independently of `category`; at 3Y, `AI_Infrastructure` has only `n = 5` firms (4 `Trad_Tech` + 1 `AI_Core`), whose median is in line with other tech while `ARM` and `CRDO` drive the EW/VW Wealth Relatives._

### S&P 500 Benchmark
| Horizon | `ai_tier` | N | Median Raw Ret | Median BHAR | EW WR | VW WR | % Overval. (<-10%) | Kruskal-Wallis H (p-value) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 6M | `AI_Infrastructure` | 10 | -0.83% | +4.13% | 1.253 | 1.303 | 50.0% | H=6.83 (p=0.0329) |
| 6M | `AI_Application` | 31 | -26.49% | -30.53% | 0.677 | 0.783 | 83.9% |  |
| 6M | `Non_AI` | 318 | -17.38% | -23.11% | 0.952 | 0.909 | 59.4% |  |
| 1Y | `AI_Infrastructure` | 8 | +34.31% | +42.92% | 1.260 | 1.623 | 25.0% | H=5.04 (p=0.0804) |
| 1Y | `AI_Application` | 27 | -43.45% | -30.81% | 0.670 | 0.749 | 77.8% |  |
| 1Y | `Non_AI` | 314 | -21.59% | -29.81% | 1.018 | 0.911 | 61.8% |  |
| 2Y | `AI_Infrastructure` | 6 | +41.50% | +39.88% | 1.159 | 1.491 | 33.3% | H=4.91 (p=0.0859) |
| 2Y | `AI_Application` | 22 | -66.18% | -70.04% | 0.639 | 0.797 | 77.3% |  |
| 2Y | `Non_AI` | 289 | -30.27% | -30.66% | 1.200 | 1.054 | 58.5% |  |
| 3Y | `AI_Infrastructure` | 5 | +1.23% | -34.50% | 1.923 | 2.472 | 60.0% | H=6.65 (p=0.0360) |
| 3Y | `AI_Application` | 19 | -70.02% | -95.99% | 0.526 | 0.794 | 73.7% |  |
| 3Y | `Non_AI` | 273 | -18.91% | -34.78% | 1.251 | 1.074 | 56.4% |  |

### IWM Russell 2000 Benchmark
| Horizon | `ai_tier` | N | Median Raw Ret | Median BHAR | EW WR | VW WR | % Overval. (<-10%) | Kruskal-Wallis H (p-value) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 6M | `AI_Infrastructure` | 10 | -0.83% | +6.36% | 1.252 | 1.343 | 50.0% | H=5.77 (p=0.0559) |
| 6M | `AI_Application` | 31 | -26.49% | -26.13% | 0.701 | 0.797 | 74.2% |  |
| 6M | `Non_AI` | 318 | -17.38% | -20.93% | 0.959 | 0.914 | 58.5% |  |
| 1Y | `AI_Infrastructure` | 8 | +34.31% | +37.15% | 1.245 | 1.671 | 25.0% | H=4.12 (p=0.1277) |
| 1Y | `AI_Application` | 27 | -43.45% | -24.40% | 0.700 | 0.789 | 74.1% |  |
| 1Y | `Non_AI` | 314 | -21.59% | -25.58% | 1.034 | 0.941 | 61.1% |  |
| 2Y | `AI_Infrastructure` | 6 | +41.50% | +50.74% | 1.277 | 1.639 | 33.3% | H=4.17 (p=0.1241) |
| 2Y | `AI_Application` | 22 | -66.18% | -53.03% | 0.703 | 0.851 | 68.2% |  |
| 2Y | `Non_AI` | 289 | -30.27% | -27.90% | 1.252 | 1.132 | 59.2% |  |
| 3Y | `AI_Infrastructure` | 5 | +1.23% | -20.79% | 2.144 | 2.748 | 60.0% | H=3.71 (p=0.1567) |
| 3Y | `AI_Application` | 19 | -70.02% | -72.57% | 0.647 | 0.989 | 73.7% |  |
| 3Y | `Non_AI` | 273 | -18.91% | -31.82% | 1.314 | 1.185 | 56.8% |  |

### 3-Year `AI_Infrastructure` Roster (`n = 5`; 4 `Trad_Tech`, 1 `AI_Core`)
| Ticker | Company | Category | IPO Date | Day-1 Cap ($M) | 3Y Raw Return | 3Y BHAR (S&P 500) | 3Y BHAR (IWM) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `OSS` | ONE STOP SYSTEMS, INC. | `Trad_Tech` | 2018-02-01 | 62.3 | +1.23% | -34.50% | -40.86% |
| `AIP` | Arteris, Inc. | `Trad_Tech` | 2021-10-27 | 568.8 | -61.10% | -88.82% | -64.25% |
| `GFS` | GLOBALFOUNDRIES Inc. | `Trad_Tech` | 2021-10-28 | 24,603.6 | -21.34% | -45.46% | -20.79% |
| `CRDO` | Credo Technology Group Holding Ltd | `Trad_Tech` | 2022-01-27 | 1,687.0 | +516.39% | +477.84% | +494.65% |
| `ARM` | ARM HOLDINGS PLC /UK | `AI_Core` | 2023-09-14 | 65,194.6 | +407.78% | +335.43% | +347.92% |

## Table 4: Four-Period Structural Breakdown & Era 4 Quality-Matched Comparison (Fixes A5, A6, A9)

_Note: Period 1 (1997–2000) includes all 5 verified Dot-Com Tech non-survivors (`TGLO`, `PCOR`, `MPPP`, `CMRC`, `VERT`) across **all 4 horizons** (`6M`, `1Y`, `2Y`, `3Y`) per Fix A5._

### A. Four Strictly Separate Market Eras (S&P 500 BHAR)
| Period | Horizon | Cohort | N | Median Raw Ret | Median BHAR | EW Mean BHAR | EW WR | % Overval. |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| 1. Dot-Com Boom (1997-2000) | 6M | `Trad_Tech` | 44 | -23.23% | -12.48% | +32.19% | 1.308 | 59.1% |
| 1. Dot-Com Boom (1997-2000) | 1Y | `Trad_Tech` | 44 | -29.99% | -35.43% | +9.07% | 1.085 | 65.9% |
| 1. Dot-Com Boom (1997-2000) | 2Y | `Trad_Tech` | 44 | -56.81% | -48.58% | +105.13% | 2.003 | 68.2% |
| 1. Dot-Com Boom (1997-2000) | 3Y | `Trad_Tech` | 44 | -59.34% | -30.80% | +92.71% | 1.939 | 56.8% |
| 2. Stable Tech (2001-2019) | 6M | `AI_Core` | 1 | +95.87% | +87.77% | +87.77% | 1.812 | 0.0% |
| 2. Stable Tech (2001-2019) | 6M | `Trad_Tech` | 148 | -3.51% | -4.11% | +4.77% | 1.046 | 45.3% |
| 2. Stable Tech (2001-2019) | 1Y | `AI_Core` | 1 | +64.27% | +50.08% | +50.08% | 1.439 | 0.0% |
| 2. Stable Tech (2001-2019) | 1Y | `Trad_Tech` | 148 | +4.51% | -1.66% | +20.96% | 1.195 | 45.3% |
| 2. Stable Tech (2001-2019) | 2Y | `AI_Core` | 1 | -35.20% | -54.44% | -54.44% | 0.543 | 100.0% |
| 2. Stable Tech (2001-2019) | 2Y | `Trad_Tech` | 148 | +38.05% | +12.13% | +57.85% | 1.495 | 35.1% |
| 2. Stable Tech (2001-2019) | 3Y | `AI_Core` | 1 | -46.37% | -65.67% | -65.67% | 0.450 | 100.0% |
| 2. Stable Tech (2001-2019) | 3Y | `Trad_Tech` | 148 | +67.45% | +28.12% | +82.24% | 1.626 | 36.5% |
| 3. ZIRP Boom (2020-2021) | 6M | `AI_Core` | 4 | -22.92% | -40.94% | -42.98% | 0.615 | 100.0% |
| 3. ZIRP Boom (2020-2021) | 6M | `Trad_Tech` | 76 | -27.14% | -33.68% | -19.70% | 0.819 | 73.7% |
| 3. ZIRP Boom (2020-2021) | 1Y | `AI_Core` | 4 | -65.22% | -79.97% | -79.45% | 0.304 | 100.0% |
| 3. ZIRP Boom (2020-2021) | 1Y | `Trad_Tech` | 76 | -47.91% | -45.78% | -34.23% | 0.677 | 84.2% |
| 3. ZIRP Boom (2020-2021) | 2Y | `AI_Core` | 4 | -90.77% | -91.02% | -89.84% | 0.133 | 100.0% |
| 3. ZIRP Boom (2020-2021) | 2Y | `Trad_Tech` | 76 | -64.89% | -69.80% | -59.30% | 0.444 | 88.2% |
| 3. ZIRP Boom (2020-2021) | 3Y | `AI_Core` | 4 | -94.90% | -123.36% | -117.62% | 0.080 | 100.0% |
| 3. ZIRP Boom (2020-2021) | 3Y | `Trad_Tech` | 76 | -60.59% | -88.59% | -77.19% | 0.403 | 88.2% |
| 4. Modern AI Wave (2022-2026) | 6M | `AI_Core` | 16 | -36.63% | -39.04% | -18.92% | 0.825 | 68.8% |
| 4. Modern AI Wave (2022-2026) | 6M | `Trad_Tech` | 70 | -50.62% | -57.70% | -37.77% | 0.648 | 80.0% |
| 4. Modern AI Wave (2022-2026) | 1Y | `AI_Core` | 10 | +18.60% | +6.48% | -0.30% | 0.997 | 40.0% |
| 4. Modern AI Wave (2022-2026) | 1Y | `Trad_Tech` | 66 | -54.22% | -66.55% | -11.22% | 0.903 | 74.2% |
| 4. Modern AI Wave (2022-2026) | 2Y | `AI_Core` | 6 | -27.23% | -57.75% | -33.35% | 0.746 | 66.7% |
| 4. Modern AI Wave (2022-2026) | 2Y | `Trad_Tech` | 38 | -61.54% | -98.21% | -57.07% | 0.581 | 78.9% |
| 4. Modern AI Wave (2022-2026) | 3Y | `AI_Core` | 3 | -96.62% | -135.17% | +10.57% | 1.066 | 66.7% |
| 4. Modern AI Wave (2022-2026) | 3Y | `Trad_Tech` | 21 | -79.61% | -127.76% | -78.78% | 0.496 | 85.7% |

### B. Era 4 (`2022–2026`) Quality-Matched Comparison (Fix A9)
_In Era 4, **`72.7%`** of priced `Trad_Tech` IPOs debuted below `$10`. Below compares `AI_Core` against all Era 4 `Trad_Tech`, Era 4 `Trad_Tech` priced `>= $10`, and Era 4 `Trad_Tech` with `issue_price >= $10` AND `Day-1 Cap >= $500M`._
| Horizon | Comparison | `AI_Core` (N / Median BHAR) | `Trad_Tech` Filter (N / Median BHAR) | MW-U `p` |
| :---: | :--- | :---: | :---: | :---: |
| 6M | All Era 4 `AI_Core` vs. All Era 4 `Trad_Tech` | 16 / -39.04% | 70 / -57.70% | 0.1961 |
| 6M | All Era 4 `AI_Core` vs. Era 4 `Trad_Tech` (`Offer >= $10`) | 16 / -39.04% | 18 / -13.94% | 0.7431 |
| 6M | All Era 4 `AI_Core` vs. Era 4 `Trad_Tech` (`Offer >= $10 & Cap >= $500M`) | 16 / -39.04% | 15 / -9.92% | 0.2436 |
| 6M | Scaled Era 4 `AI_Core` vs. Scaled Era 4 `Trad_Tech` (`Offer >= $10 & Cap >= $500M`) | 7 / -9.54% | 15 / -9.92% | 0.6298 |
| 1Y | All Era 4 `AI_Core` vs. All Era 4 `Trad_Tech` | 10 / +6.48% | 66 / -66.55% | 0.0955 |
| 1Y | All Era 4 `AI_Core` vs. Era 4 `Trad_Tech` (`Offer >= $10`) | 10 / +6.48% | 18 / -16.96% | 0.9427 |
| 1Y | All Era 4 `AI_Core` vs. Era 4 `Trad_Tech` (`Offer >= $10 & Cap >= $500M`) | 10 / +6.48% | 15 / +12.35% | 0.5603 |
| 1Y | Scaled Era 4 `AI_Core` vs. Scaled Era 4 `Trad_Tech` (`Offer >= $10 & Cap >= $500M`) | 6 / +54.45% | 15 / +12.35% | 0.3809 |
| 2Y | All Era 4 `AI_Core` vs. All Era 4 `Trad_Tech` | 6 / -57.75% | 38 / -98.21% | 0.4117 |
| 2Y | All Era 4 `AI_Core` vs. Era 4 `Trad_Tech` (`Offer >= $10`) | 6 / -57.75% | 11 / -43.16% | 0.9612 |
| 2Y | All Era 4 `AI_Core` vs. Era 4 `Trad_Tech` (`Offer >= $10 & Cap >= $500M`) | 6 / -57.75% | 8 / +0.92% | 0.4136 |
| 2Y | Scaled Era 4 `AI_Core` vs. Scaled Era 4 `Trad_Tech` (`Offer >= $10 & Cap >= $500M`) | 4 / +24.56% | 8 / +0.92% | 0.9333 |

### C. Period 1 (`1997–2000`) Dot-Com Survivorship Sensitivity Test (Fix A6)
_Because free Yahoo Finance data omits delisted 1997–2000 Dot-Com failures (current Period 1 delisting share is `5/44 = 11.4%`), we simulate adding `+10%`, `+20%`, and `+30%` additional delisted failures (assumed `-95%` raw return, i.e., `-77.99%` 3Y BHAR vs. S&P 500)._
| Scenario | Added Failures | Period 1 N | Period 1 3Y Median BHAR | All `Trad_Tech` 3Y Median BHAR | Full-Sample 3Y MW-U `p` (`AI` vs `Tech`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Baseline (5 verified non-survivors) | +0 | 44 | -30.80% | -34.78% | 0.0089 |
| +10% additional Dot-Com failures | +4 | 48 | -46.72% | -38.52% | 0.0109 |
| +20% additional Dot-Com failures | +9 | 53 | -50.45% | -42.14% | 0.0109 |
| +30% additional Dot-Com failures | +13 | 57 | -57.70% | -45.21% | 0.0110 |

## Table 5: Primary-Market (Offer Price) vs. Secondary-Market (Day-1 Close) BHAR (S&P 500)

_Compares total IPO valuation accuracy from `issue_price` (Offer-to-Horizon) against public retail outcomes from `Day-1 Close` on the exact same matched sample (`0.1 <= Day1/Offer <= 10.0`)._

| Horizon | Cohort | N | Offer Median BHAR | Day-1 Median BHAR | Retail Pop Penalty | Offer EW WR | Day-1 EW WR | Offer % Overval. | Day-1 % Overval. |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 6M | `AI_Core` | 18 | +3.17% | -31.57% | -34.74% | 1.233 | 0.940 | 44.4% | 66.7% |
| 6M | `Trad_Tech` | 334 | -2.16% | -22.51% | -20.35% | 1.292 | 0.953 | 45.2% | 60.2% |
| 1Y | `AI_Core` | 14 | -16.73% | -6.56% | +10.17% | 1.030 | 0.902 | 50.0% | 50.0% |
| 1Y | `Trad_Tech` | 332 | -11.22% | -28.76% | -17.54% | 1.327 | 1.009 | 50.9% | 62.3% |
| 2Y | `AI_Core` | 11 | -78.11% | -88.11% | -10.01% | 0.684 | 0.535 | 72.7% | 81.8% |
| 2Y | `Trad_Tech` | 305 | -10.05% | -29.86% | -19.81% | 1.588 | 1.189 | 50.2% | 58.4% |
| 3Y | `AI_Core` | 8 | -123.85% | -123.36% | +0.49% | 0.681 | 0.546 | 87.5% | 87.5% |
| 3Y | `Trad_Tech` | 289 | -18.40% | -34.78% | -16.38% | 1.633 | 1.237 | 51.2% | 56.7% |

## Table 6: The Hype Reversal Test — Day-1 IPO Pop vs. Post-IPO BHAR (Fix A11)

> **Statistical Note (Fix A11):** None of the `AI_Core` Spearman correlations are statistically significant (`p > 0.05`), and the 3Y Hot vs. Cold `AI_Core` split (`n = 2` vs. `6`, `p = 0.14`) is **inconclusive** due to tiny group size.

### A. Spearman Rank Correlation (`day1_pop_pct` vs. Day-1-Close BHAR, S&P 500)
| Horizon | Cohort | N | Spearman rho | p-value | Interpretation |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 6M | `AI_Core` | 18 | +0.131 | 0.6042 | Positive / No Reversal (n.s.) |
| 6M | `Trad_Tech` | 334 | +0.036 | 0.5147 | Positive / No Reversal (n.s.) |
| 6M | `All_Combined` | 352 | +0.032 | 0.5515 | Positive / No Reversal (n.s.) |
| 1Y | `AI_Core` | 14 | +0.279 | 0.3338 | Positive / No Reversal (n.s.) |
| 1Y | `Trad_Tech` | 332 | +0.047 | 0.3929 | Positive / No Reversal (n.s.) |
| 1Y | `All_Combined` | 346 | +0.055 | 0.3057 | Positive / No Reversal (n.s.) |
| 2Y | `AI_Core` | 11 | +0.545 | 0.0827 | Positive / No Reversal (n.s.) |
| 2Y | `Trad_Tech` | 305 | +0.057 | 0.3206 | Positive / No Reversal (n.s.) |
| 2Y | `All_Combined` | 316 | +0.089 | 0.1139 | Positive / No Reversal (n.s.) |
| 3Y | `AI_Core` | 8 | +0.690 | 0.0580 | Positive / No Reversal (n.s.) |
| 3Y | `Trad_Tech` | 289 | +0.034 | 0.5639 | Positive / No Reversal (n.s.) |
| 3Y | `All_Combined` | 297 | +0.068 | 0.2423 | Positive / No Reversal (n.s.) |

### B. Hot IPOs (`Day-1 Pop >= +20%`) vs. Muted/Cold IPOs (`Day-1 Pop < +20%`) — S&P 500 Day-1 BHAR
| Horizon | Cohort | Hot IPOs (N / Median BHAR / % Overval.) | Muted/Cold IPOs (N / Median BHAR / % Overval.) | MW-U `p` | Verdict |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 6M | `AI_Core` | 6 / -32.41% / 83.3% | 12 / -26.76% / 58.3% | 0.6820 | Not significant |
| 6M | `Trad_Tech` | 164 / -16.00% / 56.1% | 170 / -28.20% / 64.1% | 0.1690 | Not significant |
| 1Y | `AI_Core` | 4 / +27.94% / 25.0% | 10 / -37.78% / 60.0% | 0.4535 | Inconclusive (tiny n) |
| 1Y | `Trad_Tech` | 164 / -26.28% / 60.4% | 168 / -31.21% / 64.3% | 0.1848 | Not significant |
| 2Y | `AI_Core` | 3 / +67.82% / 33.3% | 8 / -92.45% / 100.0% | 0.1333 | Inconclusive (tiny n) |
| 2Y | `Trad_Tech` | 157 / -25.99% / 57.3% | 148 / -37.39% / 59.5% | 0.2426 | Not significant |
| 3Y | `AI_Core` | 2 / +119.49% / 50.0% | 6 / -126.78% / 100.0% | 0.1429 | Inconclusive (tiny n) |
| 3Y | `Trad_Tech` | 154 / -38.05% / 56.5% | 135 / -32.26% / 57.0% | 0.5654 | Not significant |

## Table 7: Ticker-Rename Recovery & Delisting Audit

| Outcome Status | Count | Share (%) |
| :--- | :---: | :---: |
| `Active_Original_Ticker` | 327 | 91.1% |
| `Recovered_Ticker_Rename` | 27 | 7.5% |
| `DotCom_Verified_NonSurvivor` | 4 | 1.1% |
| `DotCom_Verified_NonSurvivor_DailyYF` | 1 | 0.3% |

**Recovered Renamed Tickers (27):** `SACM->BKYI`, `PCCC->CNXN`, `MIRG->NTWK`, `ONNN->ON`, `NVTL->INSG`, `MOSY->PRSO`, `BLSW->BLIN`, `UBNT->UI`, `FB->META`, `TXHD->KOAN`, `SQ->XYZ`, `HEBT->AIOS`, `SGH->PENG`, `DOMO->HUCK`, `WISA->DVLT`, `SFET->ALAR`, `SLGG->SUPA`, `CMBM->CMBMF`, `LIZI->SOGP`, `ZI->GTM`, `TRMR->NEXN`, `VRAR->BTLN`, `OB->TEAD`, `HKIT->BDAI`, `ELWS->PDC`, `HRYU->GITS`, `JUNE->SUPX`

## Table 8: Outlier Sensitivity Analysis (5% Winsorized Means & Leave-One-Out, S&P 500)

### A. 5% Two-Sided Winsorized Mean BHAR vs. Raw EW Mean BHAR
| Horizon | Cohort | N | Raw EW Mean | 5% Winsorized Mean | Median BHAR |
| :---: | :--- | :---: | :---: | :---: | :---: |
| 6M | `AI_Core` | 21 | -18.42% | -22.69% | -33.38% |
| 6M | `Trad_Tech` | 338 | -5.97% | -14.82% | -23.11% |
| 1Y | `AI_Core` | 15 | -18.05% | -18.18% | -17.53% |
| 1Y | `Trad_Tech` | 334 | +0.47% | -10.68% | -29.30% |
| 2Y | `AI_Core` | 11 | -55.81% | -55.23% | -88.11% |
| 2Y | `Trad_Tech` | 306 | +21.28% | +3.59% | -30.12% |
| 3Y | `AI_Core` | 8 | -63.06% | -79.14% | -123.36% |
| 3Y | `Trad_Tech` | 289 | +30.21% | +15.65% | -34.78% |

### B. Leave-One-Out Sensitivity on Top Influential Winners (3Y & 1Y)
| Test Case | N (Before -> After) | Metric | Before | After Leaving Out |
| :--- | :---: | :--- | :---: | :---: |
| AI_Core 3Y without `ARM` | 8 -> 7 | VW Mean BHAR | +280.05% | -97.60% |
| AI_Core 3Y without `ARM` (WR) | 8 -> 7 | VW Wealth Rel. | 2.682 | 0.229 |
| AI_Infrastructure 3Y without `CRDO` | 5 -> 4 | EW Wealth Rel. | 1.923 | 1.298 |
| AI_Infrastructure 3Y without `ARM` | 5 -> 4 | VW Wealth Rel. | 2.472 | 0.892 |
| Trad_Tech 1Y without `MGRT` | 334 -> 333 | EW Mean BHAR | +0.47% | -5.79% |
| Trad_Tech 2Y without `VRSN` | 306 -> 305 | EW Mean BHAR | +21.28% | +13.52% |

## Table 9: Within-Era Confounder Audits — Entry P/S Multiples (Fix A7) & Real NASDAQ IPO Wave Crowding (Fix A8)

### A. Entry Price-to-Sales Multiple (`ttm_rev_m >= 1.0`) vs. Post-IPO BHAR — Pooled vs. Within Each Era (Fix A7)
_Note: Period 1 (Dot-Com, 1997–2000) has **no XBRL P/S data** (`n = 0`). Pooling eras conflates lower-multiple Stable Tech (2001–2019) with higher-multiple ZIRP (2020–2021)._

| Scope | Horizon | N | Spearman `rho` (`P/S` vs BHAR) | `p`-value | `<5x` Med BHAR (n) | `5x–15x` Med BHAR (n) | `15x–30x` Med BHAR (n) | `>30x` Med BHAR (n) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Pooled (2001–2026) | 1Y | 179 | -0.117 | 0.1195 | +5.48% (58) | -21.82% (71) | -32.56% (26) | -36.78% (24) |
| Pooled (2001–2026) | 3Y | 145 | -0.171 | 0.0394 | +17.42% (43) | -45.46% (57) | -67.07% (24) | -84.02% (21) |
| 2. Stable Tech (2001-2019) | 1Y | 79 | -0.034 | 0.7672 | +24.88% (33) | +5.92% (29) | +20.33% (11) | +33.05% (6) |
| 2. Stable Tech (2001-2019) | 3Y | 79 | +0.007 | 0.9538 | +24.58% (33) | +44.91% (29) | +25.72% (11) | +42.20% (6) |
| 3. ZIRP Boom (2020-2021) | 1Y | 51 | -0.200 | 0.1602 | -28.58% (7) | -39.02% (22) | -58.06% (10) | -41.34% (12) |
| 3. ZIRP Boom (2020-2021) | 3Y | 51 | -0.050 | 0.7268 | -76.64% (7) | -79.68% (22) | -94.94% (10) | -87.16% (12) |
| 4. Modern AI Wave (2022-2026) | 1Y | 49 | +0.010 | 0.9478 | -59.54% (18) | -67.75% (20) | -25.63% (5) | -30.69% (6) |
| 4. Modern AI Wave (2022-2026) | 3Y | 15 | +0.336 | 0.2212 | -127.76% (3) | -136.28% (6) | +335.43% (3) | -120.05% (3) |

### B. Real Market-Wide NASDAQ IPO Issuance Volume vs. Post-IPO BHAR — Pooled vs. Within Each Era (Fix A8)
_Uses real market-wide annual operating-company IPO counts from the NASDAQ IPO Calendar (`1997–2026`, all sectors, not sample counts). Tested via Spearman rank correlation both pooled and strictly inside each era._

| Scope | Horizon | N | Annual Operating IPO Range | Spearman `rho` (`n_operating_ipos` vs BHAR) | `p`-value | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Pooled (1997–2026) | 1Y | 349 | 74–742 | -0.200 | 0.0002 | Negative crowding (sig.) |
| Pooled (1997–2026) | 3Y | 297 | 74–742 | -0.252 | <0.0001 | Negative crowding (sig.) |
| 1. Dot-Com Boom (1997-2000) | 1Y | 44 | 396–571 | -0.055 | 0.7239 | Null / not significant |
| 1. Dot-Com Boom (1997-2000) | 3Y | 44 | 396–571 | -0.268 | 0.0789 | Null / not significant |
| 2. Stable Tech (2001-2019) | 1Y | 149 | 74–306 | -0.056 | 0.5014 | Null / not significant |
| 2. Stable Tech (2001-2019) | 3Y | 149 | 74–306 | -0.055 | 0.5054 | Null / not significant |
| 3. ZIRP Boom (2020-2021) | 1Y | 80 | 402–742 | -0.284 | 0.0107 | Negative crowding (sig.) |
| 3. ZIRP Boom (2020-2021) | 3Y | 80 | 402–742 | -0.065 | 0.5657 | Null / not significant |
| 4. Modern AI Wave (2022-2026) | 1Y | 76 | 143–275 | -0.037 | 0.7526 | Null / not significant |
