# Mutual Fund Analysis, Comparison & Overlap Playbook (Mode C)

Use this framework when discovering top Indian mutual funds, comparing Fund X vs. Fund Y, checking portfolio overlap/diversification, or advising **when & how much** to invest. **Always evaluate Direct Plan – Growth** unless the user explicitly asks about an existing Regular Plan holding.

---

## 1. Hybrid Data Gathering

1. **NAV & Quantitative Engine (`scripts/mf_analyzer.py` via `mfapi.in` + `yfinance`):**
   - Computes **1Y, 3Y, 5Y, 10Y CAGR**.
   - Computes **1Y & 3Y Rolling Returns** (Mean, Median, Min/Worst-case, Max, and **% of rolling periods outperforming the benchmark**).
   - Computes **Annualized Volatility (Std Dev)**, **Sharpe Ratio** (vs `6.5%` risk-free rate), **Sortino Ratio**, **Alpha**, **Beta**, **Downside Capture**, and **Max Drawdown**.
2. **Web Verification (Required for Non-NAV Data):**
   Look up latest factsheets / Value Research / Morningstar India / AdvisorKhoj / Groww for:
   - **Direct Plan TER (%)** vs Regular Plan TER (%) *(highlight annual fee drag if switching from Regular → Direct)*.
   - **Exit Load** & **Taxation** (Equity STCG `< 12M`: `20%`, LTCG `> 12M`: `12.5%` above ₹1.25L exemption; verify latest Finance Act rules if changed).
   - **AUM (₹ Cr)**, **Fund Manager Name & Tenure**, **Portfolio Turnover %**, **Portfolio P/E & P/B**.
   - **Top 15–25 Holdings & Sector Weights (%)** to feed into `scripts/mf_analyzer.py overlap`.

---

## 2. 20-Point Mutual Fund Scorecard

1. **Rolling Return Consistency (6 pts):**
   - `3Y Rolling Mean > Category & Benchmark` (`+2.0`)
   - `3Y Rolling Benchmark Beat Rate >= 75%` (`+2.0`; `60–74%` = `+1.0`)
   - `5Y Rolling Consistency & Controlled Worst-Case 3Y Rolling Min` (`+2.0`)
2. **Risk-Adjusted Quality (6 pts):**
   - Positive **Alpha** (`>= +2.0%` = `+2.5`; `0–2%` = `+1.5`)
   - **Sharpe Ratio** above benchmark/peers (`+1.5`) & **Sortino Ratio** strong (`+1.0`)
   - **Downside Capture `< 90%`** or shallow Max Drawdown vs benchmark (`+1.0`)
3. **Cost, Churn & Scale Hygiene (4 pts):**
   - **Direct Expense Ratio (TER):** Active Equity `<= 0.85%` (`+2.0`; `0.86–1.20%` = `+1.0`; `> 1.2%` = `0`); Index Funds `<= 0.25%` (`+2.0`).
   - **AUM & Turnover Fit:** Manager tenure `>= 3 yrs` + Turnover `< 50%` (`+1.0`); AUM not bloated for category (flag **Small-Cap AUM `> ₹25,000–30,000 Cr`** or Mid-Cap `> ₹45,000 Cr` as liquidity drag, `+1.0`).
4. **Diversification & Valuation Fit (4 pts):**
   - **Portfolio Overlap with Existing Holdings:** `< 20%` (`+2.0`), `20–35%` (`+1.0`), `> 40%` (`0` — warn against duplication).
   - **Underlying Portfolio Valuation:** Portfolio `P/E` reasonable vs category/index (`+2.0`).

---

## 3. Portfolio Overlap & Diversification Math

Given Equity Portfolio Weights $w_{X,i}$ (Fund X) and $w_{Y,i}$ (Fund Y):
$$\text{Weighted Overlap \%} = \sum_{i \in X \cap Y} \min\left(w_{X,i},\; w_{Y,i}\right)$$
- **`< 20%` Overlap:** **High Diversification** — Good pairing across styles/caps (e.g., Nifty 50 Index + Active Midcap).
- **`20% – 35%` Overlap:** **Moderate Overlap** — Acceptable only if investment styles differ materially (e.g., Value vs Momentum).
- **`> 40%` Overlap:** **Redundant Duplication** — Do **NOT** add Fund Y; buying two overlapping Flexi-Cap/Large-Cap funds adds double expense ratios without reducing risk. Consolidate into the higher-scoring fund.

*(Always also compare top-3 sector concentration—e.g., if both funds hold ~30% Financials + ~15% IT, flag hidden sector clustering even if individual bank names differ.)*

---

## 4. Portfolio Sizing ("How Much") & Deployment ("When to Add")

### Core-Satellite Allocation
- **Core (`60–70%`):** 1–2 broad low-cost funds (**Nifty 50 / Nifty 500 Index** or **Flexi-Cap / Large & Midcap**).
- **Satellite (`20–30%`):** Max 1–2 **Mid-Cap / Small-Cap / Value / International** funds (only for `7+ year` horizons).
- **Stability / Opportunity Cash (`10%+`):** **Liquid / Arbitrage / Short-Duration Debt** fund (buffer + STP source).
- **Max Fund Count:** Keep total equity funds between **3 and 5**.

### Timing Matrix (SIP vs. STP vs. Lumpsum)
Check current **Nifty 50 P/E (`^NSEI`) & Drawdown from 52-Week High**:
- **Attractive (`Nifty P/E < 20` or Market Correction `>= 10–15%` from Peak):**
  - Keep **Monthly SIP** active + deploy **Lumpsum Top-Ups** in 2–3 tranches.
- **Fairly Valued (`Nifty P/E 20 – 23`):**
  - Stick to disciplined **Monthly SIP** (add `10%` annual step-up). Avoid big one-shot lumpsums.
- **Stretched / Frothy (`Nifty P/E > 23.5` or Midcap/Smallcap euphoria):**
  - **Do NOT deploy Lumpsum directly into equity.** Park lumpsum in a **Liquid or Arbitrage Fund** and initiate a **6-to-12 month Weekly/Monthly STP (Systematic Transfer Plan)** into the target equity fund while keeping regular SIPs running.
