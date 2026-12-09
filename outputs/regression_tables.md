# Scaled US Tech & AI IPO Econometric Results

- **Master Modeling Cohort:** `N = 262` (`AI_Core = 18`, `Trad_Tech = 244`)

## Model 1A: Valuation Regression (`ln_ps`)
Sample size: `N = 133` (`AI_Core = 14`, `Trad_Tech = 119`; excluded `5` micro-revenue firms with `ttm_rev_m < 1.0`)

| Term | Pooled OLS (HC3) | Median QR (q=0.50) | Huber RLM |
| :--- | :---: | :---: | :---: |
| `Intercept` | +2.7286*** (0.443) | +2.4218*** (0.442) | +2.6338*** (0.347) |
| `C(macro_regime)[T.2020_2021_ZIRP]` | +0.6183*** (0.218) | +0.8452*** (0.267) | +0.7112*** (0.209) |
| `C(macro_regime)[T.2022_2023_RateHike]` | -0.0799 (0.622) | +0.6171 (0.463) | +0.2134 (0.363) |
| `C(macro_regime)[T.2024_2026_AI_Wave]` | -0.0509 (0.286) | -0.3646 (0.306) | -0.2088 (0.240) |
| `ai_dummy` | +0.8675 (0.654) | +1.2466*** (0.386) | +1.1630*** (0.303) |
| `yoy_growth_w` | +0.0004 (0.002) | +0.0003 (0.001) | +0.0005 (0.001) |
| `gross_margin_w` | +0.0134*** (0.004) | +0.0191*** (0.005) | +0.0163*** (0.004) |
| `ln_rev` | -0.3056*** (0.071) | -0.2917*** (0.074) | -0.3181*** (0.058) |
| `is_profitable` | -0.4318* (0.227) | -0.6283*** (0.239) | -0.5234*** (0.187) |

- **OLS R-squared / Adj. R-squared:** `0.2756` / `0.2289`
- **Breusch-Pagan Heteroskedasticity:** LM = `29.892` (p = `0.0002`), F = `4.494` (p = `0.0001`)
- **Jarque-Bera Normality:** JB = `14.396` (p = `7.4821e-04`), skew = `-0.423`, kurt = `4.372`

### Model 1A Quantile Sweep (`ai_dummy` Coefficient)
| Quantile (`tau`) | Coef | SE | p-value | 95% CI | Implied Premium (%) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 0.15 | +0.0400 | 0.3769 | 0.9156 | [-0.7059, +0.7859] | +4.08% |
| 0.25 | +0.0667 | 0.4127 | 0.8718 | [-0.7500, +0.8835] | +6.90% |
| 0.50 | +1.2466*** | 0.3865 | 0.0016 | [+0.4817, +2.0116] | +247.86% |
| 0.75 | +1.9558*** | 0.4228 | 0.0000 | [+1.1189, +2.7927] | +606.96% |
| 0.85 | +2.0035*** | 0.3585 | 0.0000 | [+1.2940, +2.7130] | +641.48% |

## Model 1B: True Excess Narrative Premium (Out-of-Sample `AI_Core` Residuals)
- **Trad_Tech Training N:** `119` | **AI_Core OOS N:** `14`
- **AI_Core Mean Excess ln(P/S):** `+0.9689`
- **AI_Core Median Excess ln(P/S):** `+1.3941` (`+303.12%` implied P/S premium)
- **Share of AI_Core with Positive Excess Premium:** `64.3%`
- **Mann-Whitney U (AI_Core vs. Trad_Tech residuals):** U = `1158.0`, p = `0.0174`
- **Wilcoxon Signed-Rank (AI_Core excess != 0):** W = `29.0`, p = `0.1531`

## Model 2: 6-Month BHAR Event Study
### Benchmark: S&P 500 (`bhar_6m_sp500`)
| Category | N | Mean BHAR | Median BHAR | Std | Overvalued (< -10%) | Fairly Valued [-10%, +10%] | Undervalued (> +10%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `AI_Core` | 18 | -8.18% | -31.57% | 74.80% | 66.7% | 5.6% | 27.8% |
| `Trad_Tech` | 216 | -9.29% | -23.74% | 89.59% | 59.3% | 13.4% | 27.3% |
- **Mann-Whitney U (AI_Core vs. Trad_Tech):** U = `1888.0`, p = `0.8406`
- **Kruskal-Wallis across `ai_tier`:** H = `4.676`, p = `0.0965`
- **Lyon, Barber, and Tsai (1999) Bootstrapped Skewness-Adjusted t-test:**
  | Group | N | Mean BHAR | Skewness | `t_sa` | Bootstrapped p |
  | :--- | :---: | :---: | :---: | :---: | :---: |
  | `AI_Core` | 18 | -8.18% | +1.125 | -0.401 | 0.6830 |
  | `Trad_Tech` | 216 | -9.29% | +5.722 | -1.157 | 0.2750 |
  | `All_Combined` | 234 | -9.20% | +5.550 | -1.225 | 0.2554 |

### Benchmark: NASDAQ (`bhar_6m_nasdaq`)
| Category | N | Mean BHAR | Median BHAR | Std | Overvalued (< -10%) | Fairly Valued [-10%, +10%] | Undervalued (> +10%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `AI_Core` | 18 | -9.26% | -32.52% | 72.83% | 72.2% | 0.0% | 27.8% |
| `Trad_Tech` | 216 | -9.97% | -22.12% | 89.01% | 60.2% | 15.3% | 24.5% |
- **Mann-Whitney U (AI_Core vs. Trad_Tech):** U = `1864.0`, p = `0.7733`
- **Kruskal-Wallis across `ai_tier`:** H = `4.771`, p = `0.0920`
- **Lyon, Barber, and Tsai (1999) Bootstrapped Skewness-Adjusted t-test:**
  | Group | N | Mean BHAR | Skewness | `t_sa` | Bootstrapped p |
  | :--- | :---: | :---: | :---: | :---: | :---: |
  | `AI_Core` | 18 | -9.26% | +1.043 | -0.475 | 0.6402 |
  | `Trad_Tech` | 216 | -9.97% | +5.819 | -1.223 | 0.2504 |
  | `All_Combined` | 234 | -9.92% | +5.654 | -1.299 | 0.2258 |

### `ai_tier` Breakdown (Model 2 Sample)
| `ai_tier` | N | Median P/S | Median Day-1 Pop | Median 6M S&P 500 BHAR | Median 6M NASDAQ BHAR | % Overvalued (< -10%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `AI_Infrastructure` | 10 | 24.34x | +20.59% | +4.13% | +7.73% | 50.0% |
| `AI_Application` | 26 | 24.31x | +7.39% | -30.45% | -26.22% | 80.8% |
| `Non_AI` | 198 | 9.09x | +20.00% | -24.02% | -23.12% | 57.6% |

## Model 2B: Day-1 Pop Interaction (`bhar_6m_w ~ day1_pop_w * ai_dummy + C(macro_regime)`)
Sample size: `N = 229` (dropped `1` singleton macro_regime row(s))

| Term | Pooled OLS (HC3) | Median QR (q=0.50) |
| :--- | :---: | :---: |
| `Intercept` | +0.13677** (0.0566) | +0.02841 (0.0559) |
| `C(macro_regime)[T.2020_2021_ZIRP]` | -0.28671*** (0.0895) | -0.32567*** (0.0819) |
| `C(macro_regime)[T.2022_2023_RateHike]` | -0.52743*** (0.1285) | -0.47226*** (0.1335) |
| `C(macro_regime)[T.2024_2026_AI_Wave]` | -0.48150*** (0.1129) | -0.50016*** (0.0934) |
| `day1_pop_w` | -0.00171*** (0.0005) | -0.00099 (0.0007) |
| `ai_dummy` | +0.28945 (0.2100) | +0.08266 (0.1419) |
| `day1_pop_w:ai_dummy` | +0.00087 (0.0013) | +0.00118 (0.0014) |

- **OLS R-squared / Adj. R-squared:** `0.1339` / `0.1105`
