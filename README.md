# Indian Stock Market (`indian-stock-market`)

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Tests](https://github.com/Aryan-lakhotia99/indian-stock-market/actions/workflows/tests.yml/badge.svg)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Zero API Keys](https://img.shields.io/badge/API%20Keys-None%20Required-brightgreen)

**AI Agent Skill for Indian Stock Market (NSE/BSE) Fundamental Analysis, 20-Point Stock Scorecard, Broad-NSE Intraday Candlestick Scanner & Indian Mutual Fund Overlap Analyzer.**

A unified, zero-API-key **Agent Skill** ([SKILL.md](./SKILL.md) + Python `scripts/` + `references/`) for **Indian Equities (NSE/BSE)** and **Indian Mutual Funds (AMFI / `mfapi.in`)**.

Built for AI coding and research agents (**Antigravity**, **Claude Code**, **Cursor**, **Gemini CLI**), this repository packages **four complete workflows into one unified skill**—requiring no web app, no backend server, and no paid market-data subscriptions.

---

## Table of Contents

- [Repository Structure](#repository-structure)
- [Mode A1 & A2: Long-Term Equity Discovery & Single-Stock Audit](#mode-a1--a2-long-term-equity-discovery--single-stock-audit)
- [Mode B: Fast Intraday Scanner & Trade Decision Helper](#mode-b-fast-intraday-scanner--trade-decision-helper)
- [Mode C: Mutual Fund Analyzer, Comparison & Overlap Advisor](#mode-c-mutual-fund-analyzer-comparison--overlap-advisor)
- [Installation](#installation)
- [Example Prompts for AI Agents](#example-prompts-for-ai-agents)
- [Direct CLI Reference](#direct-cli-reference)
- [Running Tests](#running-tests)
- [Important Disclaimers](#important-disclaimers)

---

## Repository Structure

```text
indian-stock-market/
├── SKILL.md                          # Unified Agent Skill router (Modes A1, A2, B, C)
├── README.md                         # Complete documentation & CLI guide
├── LICENSE                           # MIT License
├── requirements.txt                  # yfinance, pandas, numpy, requests
├── .gitignore                        # Excludes caches, .env, temporary outputs
├── .github/workflows/tests.yml       # Automated CI unit tests
├── references/
│   ├── fundamental-scorecard.md      # 20-pt Stock Scorecard, sector floors, moat & valuation rules
│   ├── intraday-playbook.md          # Anchored VWAP, 15m ORB, RVOL, candlestick & risk rules
│   └── mutual-fund-playbook.md       # 20-pt MF Scorecard, overlap thresholds & SIP/STP matrix
├── scripts/
│   ├── common.py                     # Dynamic NSE constituent loader, RSI/ATR/CAGR & candlestick engine
│   ├── fundamental_scan.py           # Mode A1 universe scanner + Mode A2 single-stock audit
│   ├── intraday_scan.py              # Mode B broad-NSE 5m/15m scanner + single-stock intraday check
│   └── mf_analyzer.py                # Mode C mfapi.in NAV/rolling/risk analyzer + overlap engine
└── tests/
    └── test_skill_math.py            # Automated unit tests for scoring, candles, VWAP & MF overlap
```

---

## Mode A1 & A2: Long-Term Equity Discovery & Single-Stock Audit

Designed for both **autonomous market discovery** (*"Find top NSE stocks to buy"* without naming any ticker) and **single-stock deep audits** (*"Should I buy POLYCAB? Lumpsum or SIP?"*).

### 1. Autonomous Discovery Gates (Mode A1)
Dynamically fetches liquid NSE constituents (`nifty50`, `nifty100`, `nifty200`, or `nifty500`, with a built-in liquid fallback) and filters for quality compounders:
- **5Y Sales Growth:** `> 10%` and **5Y Profit Growth:** `> 15%`
- **ROE & ROCE:** `> 15%`
- **Debt-to-Equity:** `< 0.5` *(relaxed for Banks / NBFCs)*
- **Ownership Hygiene:** **Promoter Holding `> 40%`**, **Public Holding `< 50%`**, and **zero / minimal promoter pledging**

### 2. 20-Point Master Scorecard
Every shortlisted or audited stock is scored strictly out of **20 points** across two stages (full rubric in [references/fundamental-scorecard.md](./references/fundamental-scorecard.md)):

- **Stage 1: Quick Gatekeeping (10 Points)** — *Drops stocks scoring `< 6.5` (`< 5.5` for Banks/NBFCs)*:
  1. **Sales Growth (1Y vs. 5Y)** (`1 pt`)
  2. **Profit Growth (1Y vs. 5Y)** (`1 pt`)
  3. **OPM % vs. Industry Floor** *(IT 22%, Pharma 25%, FMCG/Paints 18%, Auto/Metals 8%, Cap Goods 10%, Retail 5%, AMC 40%)* (`1 pt`)
  4. **ROE %** (`> 20%` & improving) (`1 pt`)
  5. **ROCE %** (`> 15%`, improving, and `ROCE >= ROE`) (`1 pt`)
  6. **Debt-to-Equity** (`< 0.5` = `1 pt`, `0.5–1.25` = `0.5 pt`)
  7. **Current Ratio** (`> 2.0` = `1 pt`, `1.0–2.0` = `0.5 pt`)
  8. **Interest Coverage** (`> 10x` = `1 pt`, `5–10x` = `0.5 pt`, `3–5x` = `0.25 pt`)
  9. **Relative P/E** (`Stock P/E / Industry P/E <= 2.0` = `1 pt`)
  10. **ROA %** *(IT 20%, FMCG 15%, Mfg/Pharma/Auto 8%, Cap-Intensive 5%, Banks/NBFCs 0.8%)* (`1 pt`)

- **Stage 2: Deep Trend Analysis (10 Points):**
  - **Quarterly Trend (2 pts):** 2-year YoY Sales growth + OPM stability/expansion
  - **Annual P&L (3 pts):** Multi-year Sales, OPM %, and Net Profit & Net Margin % trends
  - **Balance Sheet (1 pt):** Reserves increasing while Borrowings decrease or stay flat
  - **Cash Flow (1 pt):** Operating Cash Flow (PFO) & OCF-to-Sales % consistently rising
  - **Efficiency Ratios (2 pts):** Debtor Days decreasing/stable and **strictly `<= 120` days** + ROCE trend rising/maintained
  - **Shareholding Pattern (1 pt):** Promoters & FII/DII stable/increasing, Public decreasing and **strictly `< 50%`**

### 3. Moat, Valuation & Institutional ("Big-Player") Targets
- **Economic Moat:** Verifies durable Brand, Network Effect, Cost Advantage, Switching Cost, or Regulatory/Patent barriers.
- **Valuation Math:**
  - `Fair Price = Current EPS × Industry P/E` *(flags `Stock P/E > 2 × Industry P/E` as expensive)*
  - `3-Year Target = Current EPS × (1 + (2/3 × 5Y Profit Growth))^3 × Industry P/E`
  - `PEG Ratio = P/E / 5Y Earnings Growth %` (`< 1.0` Undervalued, `1.0–1.5` Fair, `> 2.0` Overvalued) + `P/B` for BFSI
  - **Margin of Safety:** Flags stocks trading **`>= 20%` below Fair Price** as High-Priority Value Buys.
- **Big-Player / Institutional Brokerage Targets (Strict Grounding Rule):**
  - Automatically pulls **Yahoo Finance Street Consensus** (`Mean`, `Median`, `Low–High` range, `#Analysts`, and rating).
  - Queries live web sources for named brokerage reports (**JP Morgan, Morgan Stanley, Goldman Sachs, Jefferies, Citi, Nomura, CLSA, HSBC, Motilal Oswal, Kotak Institutional, ICICI Direct**).
  - **Strict Rule:** A specific bank/brokerage target is displayed **only** when directly verified in live search results—explicitly attributing **Firm Name + Rating + Target Price (₹) + Date/Quarter** (never fabricated or extrapolated).
- **Entry Timing & Portfolio Construction:**
  - **Daily (`1d`) & Weekly (`1wk`) Candlestick Confirmation:** Checks RSI(14), 20/50-DMA, and reversal/continuation patterns across the last 4 bars.
  - **Buy Plan:** Recommends **Lumpsum** only when `Score >= 16/20`, `MoS >= +20%`, `PEG < 1.2`, and technicals confirm support; otherwise **Staggered Tranches / SIP** or **Wait for Base**.
  - **Portfolio Guardrails:** Core (`70–80%`), Satellite (`20–30%`), **max `20%` in any single sector**, plus explicit Exit Triggers.

---

## Mode B: Fast Intraday Scanner & Trade Decision Helper

Designed so users can **scan all moving NSE stocks in seconds** or ask *"Should I buy `<STOCK>` intraday today?"* and receive exact trade levels to execute manually on their broker terminal.

### 1. Broad NSE Coverage (Not Restricted to Nifty 50)
- **Default Universe (`nifty500`):** Scans all **500 Nifty 500 NSE stocks** across Large, Mid, and Small Caps in batch-parallel chunks (~20 seconds) and displays **all** qualifying setups (`--top 0` default), **not** limited to Nifty 50.
- **Full Market Mode (`all_nse`):** Fetches NSE's official `EQUITY_L.csv` (`2,400+` equities), automatically filtering strictly to **`SERIES == "EQ"`** (excluding `BE`/`BZ` Trade-to-Trade stocks where intraday `MIS` is barred).
- **Intraday Tradability Filter ("Good for Intraday"):** Excludes penny stocks (`LTP < ₹50`) and thin illiquid tickers (`session turnover < ₹2.0 Cr`), eliminating wide-spread wick traps.

### 2. The 4-Confluence Intraday Strategy
Full specification in [references/intraday-playbook.md](./references/intraday-playbook.md). Setups require alignment on **completed** `5m` / `15m` candles:
1. **Anchored Intraday VWAP (Resets `09:15 IST`):** Longs only above/reclaiming VWAP; Shorts only below/rejecting VWAP.
2. **15-Minute Opening Range Breakout (ORB):** Marks `09:15–09:30 IST` High/Low plus Previous Day High/Low (`PDH`/`PDL`) and `20-EMA`.
3. **Relative Volume (`RVOL`) & ATR Velocity:** Filters out low-volume fakeouts (`RVOL >= 1.2x`, breakouts `>= 1.5x`) and checks `^NSEI` (Nifty 50) intraday regime alignment.
4. **Completed Candlestick Triggers:**
   - *Bullish (Longs):* **Bullish Engulfing** (`Green Body >= 2 × Red Body`), **Bullish Marubozu**, **Hammer**, **Inverted Hammer**, **Dragonfly Doji**, **Morning Star**, **Three White Soldiers**, **Bullish Abandoned Baby**.
   - *Bearish (Shorts):* **Bearish Engulfing**, **Bearish Marubozu**, **Shooting Star**, **Evening Star**, **Bearish Doji Star**, **Three Black Crows**, **Bearish Abandoned Baby**.

### 3. Trade Levels & Position Sizing Helper
For every setup (and single-stock check), outputs:
- **Decision:** `TAKE TRADE (LONG)` / `TAKE TRADE (SHORT)` / `AVOID / WAIT FOR SETUP`
- **Trigger Entry Price:** Signal bar High `+ 0.05%` (Long) or Low `- 0.05%` (Short)
- **Strict Stop-Loss:** Pattern Low `- 0.15 × ATR` (Long) or Pattern High `+ 0.15 × ATR` (Short)
- **Targets:** **Target 1 (`1:2 R:R`)** and **Target 2 (`1:3 R:R`)**
- **Share Quantity (`1%` Max Risk Rule, capped at `5x` MIS margin):**
  $$\text{Qty} = \min\left(\left\lfloor \frac{\text{Capital} \times \text{Risk\%}}{|\text{Entry} - \text{Stop Loss}|} \right\rfloor,\; \left\lfloor \frac{\text{Capital} \times 5}{\text{Entry}} \right\rfloor\right)$$
- **Time Discipline:** Prioritizes `09:30–11:30 IST` and `13:30–15:00 IST`, warns against `12:00–13:15 IST` lunch chop, and reminds to square off by `15:10–15:15 IST`.

---

## Mode C: Mutual Fund Analyzer, Comparison & Overlap Advisor

Designed to evaluate Indian Mutual Funds (**Direct Plan – Growth** default), compare **Fund X vs. Fund Y**, check whether a new fund actually **diversifies or duplicates** an existing portfolio, and plan **how much & when** to invest.

### 1. Quantitative NAV, Rolling Return & Risk Engine (`mfapi.in` + `yfinance`)
- Pulls full daily historical NAVs from `https://api.mfapi.in/mf` with zero API keys and benchmarks against `^NSEI` (or chosen index):
  - **Trailing CAGRs:** `1Y`, `3Y`, `5Y`, `10Y`
  - **Calendar-Aligned Rolling Returns (`1Y` & `3Y`):** Mean, Min (worst-case), Max, and **% of rolling periods outperforming the benchmark**
  - **Risk-Adjusted Ratios:** **Annualized Volatility**, **Sharpe Ratio** (vs `6.5%` risk-free rate), **Sortino Ratio**, **Alpha**, **Beta**, **Downside Capture Ratio**, and **Maximum Drawdown**

### 2. 20-Point Mutual Fund Scorecard & Web Factsheet Checks
Full rubric in [references/mutual-fund-playbook.md](./references/mutual-fund-playbook.md):
- **Rolling Return Consistency (`6 pts`):** Outperforming category/benchmark `>= 75%` of 3Y windows + resilient downside floor
- **Risk-Adjusted Quality (`6 pts`):** Alpha, Sharpe, Sortino, Downside Capture `< 90%`, controlled Max DD
- **Cost, Churn & Scale (`4 pts`):** **Direct Plan TER (%)** vs Regular fee drag, Portfolio Turnover %, Manager tenure `>= 3 yrs`, and **AUM capacity check** (flags bloated Small/Mid-Cap AUMs)
- **Diversification & Valuation Fit (`4 pts`):** Portfolio Overlap % and underlying **Portfolio P/E & P/B**

### 3. Weighted Portfolio Overlap & Diversification Calculator
Computes exact stock-level duplication between two or more funds (normalizing company name variations like `HDFC Bank Ltd.` vs `HDFCBANK`):
$$\text{Weighted Overlap \%} = \sum_{i \in X \cap Y} \min\left(w_{X,i},\; w_{Y,i}\right)$$
- **`< 20%` Overlap:** **High Diversification** *(Complementary pairing)*
- **`20% – 35%` Overlap:** **Moderate Overlap** *(Acceptable if styles differ)*
- **`> 40%` Overlap:** **Redundant Duplication** *(Advises against adding Fund Y; consolidate instead)*

### 4. Allocation Sizing & Deployment Timing (`SIP` vs. `STP` vs. `Lumpsum`)
- **Core-Satellite Allocation:** Core (`60–70%` Index / Flexi-Cap), Satellite (`20–30%` Mid / Small Cap), Liquid/Debt (`10%+`), capping total equity funds at **3–5 funds**.
- **Market Timing Matrix:** Uses live `^NSEI` 52W-high drawdown, 200-DMA distance, and Nifty P/E:
  - *Cheap (`Nifty P/E < 20` or correction `>= 10–15%`):* Monthly **SIP + Lumpsum Top-Ups** in tranches
  - *Fair (`Nifty P/E 20–23`):* Disciplined **Monthly SIP** (`10%` annual step-up)
  - *Stretched (`Nifty P/E > 23.5`):* **No direct Lumpsum** — park in a Liquid/Arbitrage fund and run a **6–12 month STP** alongside regular SIPs.

---

## Installation

### 1. Install as an Agent Skill (One-Line)
```bash
npx skills add Aryan-lakhotia99/indian-stock-market
```
Or clone manually into your agent's skills directory:
- **Workspace-local (Antigravity / Open Skill Spec):** `.agents/skills/indian-stock-market/`
- **Global (Antigravity / Gemini):** `~/.gemini/config/skills/indian-stock-market/`
- **Claude Code / Cursor:** `.claude/skills/indian-stock-market/` or your project's configured skills root.

### 2. Install Python Dependencies
```bash
git clone https://github.com/Aryan-lakhotia99/indian-stock-market.git
cd indian-stock-market
pip install -r requirements.txt
```

---

## Example Prompts for AI Agents

- **Mode A1 (Discovery):** *"Find the top fundamentally strong long-term NSE stocks to buy right now with margin of safety and big bank targets."*
- **Mode A2 (Single-Stock Audit):** *"Should I buy POLYCAB or LUPIN? Give me the 20-point score, pros and cons, any JP Morgan/Morgan Stanley targets, and whether to buy lumpsum or SIP."*
- **Mode B (Intraday Scan):** *"Scan all NSE stocks (not just Nifty 50) for intraday candlestick setups right now and give me entry, stop-loss, target, and quantity for ₹1 lakh capital."*
- **Mode B (Single-Stock Check):** *"Should I take an intraday trade in SBIN right now?"*
- **Mode C (Mutual Fund & Overlap):** *"Compare Parag Parikh Flexi Cap vs HDFC Flexi Cap Direct Growth. Check their portfolio overlap, expense ratio, rolling returns, and tell me how and when to invest."*

---

## Direct CLI Reference

### Fundamental Analysis (`scripts/fundamental_scan.py`)
```bash
# Autonomous discovery across Nifty 200 (or nifty50 / nifty100 / nifty500)
python scripts/fundamental_scan.py --universe nifty200 --top 12

# Single-stock deep audit (with optional Screener.in overrides & JSON output)
python scripts/fundamental_scan.py --ticker LUPIN --industry-pe 32.0 --sales-5y 13 --pat-5y 37
python scripts/fundamental_scan.py --ticker POLYCAB --json
```

### Intraday Scanner (`scripts/intraday_scan.py`)
```bash
# Default: scan all 500 Nifty 500 stocks and display ALL qualifying intraday setups
python scripts/intraday_scan.py --interval 5m --capital 100000 --risk-pct 1.0

# Cross-check 15m timeframe alignment on qualifying setups
python scripts/intraday_scan.py --universe nifty500 --interval 5m --also-15m

# Full NSE EQ-series scan (2,400+ stocks, excluding BE/BZ T2T series)
python scripts/intraday_scan.py --universe all_nse --interval 5m --min-price 50 --min-turnover 2.0

# Evaluate a single stock intraday on both 5m and 15m
python scripts/intraday_scan.py --ticker SBIN --capital 100000 --risk-pct 1.0
```

### Mutual Fund Analyzer & Overlap (`scripts/mf_analyzer.py`)
```bash
# Search scheme codes (Direct Plan - Growth prioritized)
python scripts/mf_analyzer.py search "Parag Parikh Flexi Cap" --direct-only

# Analyze & compare 1-5 funds vs Nifty 50 (^NSEI)
python scripts/mf_analyzer.py analyze --codes 122639 118989 --benchmark ^NSEI --rf 6.5

# Calculate weighted portfolio overlap (%) via JSON string, file, or stdin
python scripts/mf_analyzer.py overlap --file holdings.json
echo '{"Fund A": {"HDFC Bank": 8.1, "Coal India": 5.8}, "Fund B": {"HDFCBANK": 9.2, "Coal India": 3.5}}' | python scripts/mf_analyzer.py overlap --stdin
```

---

## Running Tests

Runs cleanly using Python's built-in `unittest` module (no external test runner required):
```bash
python -m unittest discover -s tests -v
```

---

## Important Disclaimers

- **Educational & Research Tool Only:** This skill is not SEBI-registered investment advice. Always do your own due diligence or consult a SEBI-registered advisor before investing.
- **Intraday Data Latency:** Public `yfinance` intraday candles (`5m` / `15m`) typically lag **15–30 minutes** during active NSE market hours (`09:15–15:30 IST`). Always verify the live spot price (LTP) on your broker terminal before placing trigger orders.
- **Institutional Target Attribution:** Named brokerage/bank targets (e.g., JP Morgan, Morgan Stanley) are displayed **only** when explicitly observed in live search output with firm name, rating, target price, and date.
