# Indian Stock Market

![Indian Stock Market Skill Banner](./assets/banner.png)

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue?style=flat-square" alt="Python 3.10+" />
  <img src="https://github.com/Aryan-lakhotia99/indian-stock-market/actions/workflows/tests.yml/badge.svg" alt="Tests" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg?style=flat-square" alt="MIT License" />
  <img src="https://img.shields.io/badge/API%20Keys-Zero%20Required-brightgreen?style=flat-square" alt="Zero API Keys" />
  <img src="https://img.shields.io/badge/Coverage-NSE%20%7C%20BSE%20%7C%20AMFI-orange?style=flat-square" alt="NSE BSE AMFI" />
</p>

**AI Agent Skill for Indian Stock Market (NSE/BSE) Fundamental Analysis, 20-Point Stock Scorecard, Broad-NSE Intraday Candlestick Scanner, Institutional Brokerage Targets & Indian Mutual Fund Overlap Analyzer.**

Built for **Antigravity**, **Claude Code**, **Cursor**, and **Gemini CLI**, this repository packages **four institutional-grade financial workflows into one unified skill** ([SKILL.md](./SKILL.md) + Python `scripts/` + `references/`)—requiring **zero paid APIs**, **no web backend**, and **no broker credentials**.

---

## Table of Contents

- [How It Works (Architecture)](#how-it-works-architecture)
- [See It In Action (Real Output Previews)](#see-it-in-action-real-output-previews)
- [Beginner 2-Minute Setup (Copy-Paste Prompts)](#beginner-2-minute-setup-copy-paste-prompts)
- [Mode A1 & A2: Fundamental Discovery & Stock Audit](#mode-a1--a2-fundamental-discovery--stock-audit)
- [Mode B: Broad-NSE Intraday Scanner & Trade Helper](#mode-b-broad-nse-intraday-scanner--trade-helper)
- [Mode C: Mutual Fund Analyzer, Rolling Alpha & Overlap](#mode-c-mutual-fund-analyzer-rolling-alpha--overlap)
- [Direct CLI Reference & `--out` Export](#direct-cli-reference----out-export)
- [FAQ (Frequently Asked Questions)](#faq-frequently-asked-questions)
- [Running Tests & Disclaimers](#running-tests--disclaimers)

---

## How It Works (Architecture)

```mermaid
flowchart TD
    U["User Prompt (Stock / Market Scan / Intraday / Mutual Fund)"] --> R["SKILL.md Mode Router"]
    R -->|"No ticker given"| A1["Mode A1: Nifty 200/500 Discovery"]
    R -->|"Named stock audit"| A2["Mode A2: Single-Stock 20-Pt Audit"]
    R -->|"Intraday / 5m / 15m"| B["Mode B: Nifty 500 / All-NSE EQ Scanner"]
    R -->|"MF compare / overlap"| C["Mode C: AMFI NAV & Overlap Engine"]

    A1 & A2 --> S1["scripts/fundamental_scan.py + Screener & Big-Bank Web Check"]
    B --> S2["scripts/intraday_scan.py (VWAP + 15m ORB + RVOL + Candlesticks)"]
    C --> S3["scripts/mf_analyzer.py (mfapi.in Rolling CAGR/Alpha + Overlap %)"]

    S1 --> O1["Score /20, Pros & Cons, Fair Price, Verified Brokerage Targets, SIP/Lumpsum Plan"]
    S2 --> O2["GO/AVOID, Trigger Entry, Stop-Loss, 1:2 & 1:3 Targets, Share Qty (1% Risk)"]
    S3 --> O3["Direct TER, Rolling Beat %, Overlap Verdict, Core-Satellite SIP/STP Timing"]
```

---

## See It In Action (Real Output Previews)

All previews below are real outputs generated on **2026-12-04** using the bundled scripts (full exported sample files live in [`examples/`](./examples)):

### 1. Mode A2 — Fundamental Audit & Big-Bank Target Verification (`LUPIN.NS`)
> Sample generated in [examples/sample_fundamental_audit.md](./examples/sample_fundamental_audit.md)

| Stock | Score /20 | CMP | Fair Price (32x Ind P/E) | Margin of Safety | PEG | 3Y Target | Street Consensus (Yahoo) | Daily / Weekly Signal | Verdict |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **Lupin (`LUPIN.NS`)** | **17.75–18.5 / 20** *(S1: 9.25, S2: 8.5–9.25)* | ₹2,087 | ₹3,595.8 | **+42.0%** | **0.50** | ₹6,967 | Mean ₹2,286.9 (37 analysts) | **1W:** Bullish breakout; **1D:** Pullback above 20/50-DMA | **BUY (Tranched Accumulate)** |

- **Pros:** EBIT margin expanded from `5.88%` (FY23) → `26.50%` (FY26); ROE `23.76%`; ROCE `28.33%`; D/E `0.29`; OCF surged to `₹7,334.5 Cr` (`26.7%` of revenue).
- **Cons:** H2 FY27 U.S. revenue moderation expected from *Tolvaptan* & *Mirabegron* generic erosion before FY28 complex launches; ongoing USFDA compliance watch.
- **Big-Player Targets:** Displays named bank targets (e.g., JP Morgan, Morgan Stanley, Jefferies, Motilal Oswal) **only** when explicitly verified in live search results—never fabricated.

### 2. Mode B — Broad-NSE Intraday Setup Scanner (`Nifty 500` / `All-NSE EQ`, Not Just Nifty 50)
> Sample generated in [examples/sample_intraday_scan.md](./examples/sample_intraday_scan.md) (`197 / 200` liquid evaluated, showing **all** qualifying non-Nifty 50 & Nifty 50 setups)

| Ticker | Bias | Confluence Setup | LTP (₹) | Entry (₹) | Stop-Loss (₹) | Target 1 (1:2) | RVOL | Turnover (₹ Cr) | Qty (1% Risk) |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **PATANJALI.NS** | SHORT | ORB Breakdown + Bearish Engulfing | 393.00 | 397.95 | 401.40 | 391.05 | 9.20x | 123.6 | 289 |
| **OFSS.NS** | SHORT | ORB Breakdown + Bearish Marubozu | 9,453.00 | 9,395.30 | 9,441.68 | 9,302.54 | 6.50x | 73.5 | 21 |
| **ICICIBANK.NS** | LONG | ORB Breakout + Three White Soldiers | 1,663.00 | 1,664.83 | 1,660.61 | 1,673.27 | 4.82x | 1,688.3 | 236 |
| **AXISBANK.NS** | LONG | ORB Breakout + Morning Star | 1,443.00 | 1,450.22 | 1,444.37 | 1,461.92 | 3.93x | 1,856.7 | 170 |
| **PREMIERENE.NS** | SHORT | ORB Breakdown + Bearish Engulfing | 815.00 | 812.74 | 815.07 | 808.08 | 4.29x | 48.1 | 429 |

### 3. Mode C — Mutual Fund Rolling Returns, Risk Ratios & Overlap (`mfapi.in`)
> Sample generated in [examples/sample_mf_comparison.md](./examples/sample_mf_comparison.md) (Benchmark `^NSEI`: `25,698.9`, `-2.56%` off 52W High)

| Direct Plan – Growth Fund | 5Y CAGR | 3Y Rolling Mean | 3Y Benchmark Beat % | Alpha | Beta | Sharpe / Sortino | Down Capture | Max DD |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Parag Parikh Flexi Cap (`122639`)** | `12.54%` | `18.99%` *(Min +0.74%)* | **97.9%** | **+4.85%** | `0.65` | `0.59 / 0.58` | **60.4%** | `-31.2%` |
| **HDFC Mid Cap (`118989`)** | `18.85%` | `21.07%` *(Min -8.36%)* | **81.2%** | **+6.66%** | `0.89` | `0.51 / 0.46` | `80.8%` | `-39.5%` |

---

## Beginner 2-Minute Setup (Copy-Paste Prompts)

### Step 1: Install in 1 Command
```bash
npx skills add Aryan-lakhotia99/indian-stock-market
```
Or clone manually and install Python dependencies (`yfinance`, `pandas`, `numpy`, `requests`):
```bash
git clone https://github.com/Aryan-lakhotia99/indian-stock-market.git
cd indian-stock-market
pip install -r requirements.txt
```
Copy this folder to your agent's skill directory:
- **Antigravity (Workspace / Global):** `.agents/skills/indian-stock-market/` or `~/.gemini/config/skills/indian-stock-market/`
- **Claude Code / Cursor / Gemini CLI:** `.claude/skills/indian-stock-market/` (or `.cursor/rules/` / project skills folder)

> **Using ChatGPT or Claude Web without terminal tools?** Paste [SKILL.md](./SKILL.md) + [references/fundamental-scorecard.md](./references/fundamental-scorecard.md) into Custom Instructions or a Project, then ask any prompt below.

### Step 2: Copy-Paste Prompt Cheat Sheet

| What You Want | Copy & Paste This Prompt |
| :--- | :--- |
| **Find Best Long-Term Stocks** | *"Find the top 5 fundamentally strong NSE stocks for long-term wealth right now, with 20-point scores, margin of safety, big-bank brokerage targets, and entry timing."* |
| **Check a Specific Stock** | *"Analyze POLYCAB (or TATAELXSI / HDFCBANK). Give me its score out of 20, pros & cons, fair price, any JP Morgan/Morgan Stanley targets, and whether to buy lumpsum or SIP."* |
| **Scan All Intraday Setups** | *"Scan all NSE stocks (not just Nifty 50) on 5m/15m right now and show every good intraday setup with Entry, Stop-Loss, Targets, and share quantity for ₹1,00,000 capital."* |
| **Check One Intraday Trade** | *"Should I take an intraday trade on SBIN today? Give me VWAP, ORB range, Entry, SL, Target, and quantity."* |
| **Compare Mutual Funds & Overlap** | *"Compare Parag Parikh Flexi Cap vs HDFC Flexi Cap Direct Growth. Check Direct expense ratio, 3Y rolling returns, portfolio overlap %, and tell me when & how much to invest via SIP/STP."* |

---

## Repository Structure

```text
indian-stock-market/
├── SKILL.md                          # Unified Agent Skill router (Modes A1, A2, B, C)
├── README.md                         # Full documentation, previews, Mermaid & FAQ
├── LICENSE                           # MIT License
├── requirements.txt                  # yfinance, pandas, numpy, requests
├── .gitignore                        # Excludes caches, .env, local exports
├── .github/workflows/tests.yml       # Automated GitHub Actions unit tests
├── assets/
│   └── banner.png                    # 1280x640 social preview & README banner
├── examples/
│   ├── sample_fundamental_audit.md   # Real Mode A2 output sample (LUPIN.NS)
│   ├── sample_intraday_scan.md       # Real Mode B output sample (nifty200)
│   └── sample_mf_comparison.md       # Real Mode C output sample (PPFAS vs HDFC Mid)
├── references/
│   ├── fundamental-scorecard.md      # 20-pt Stock Scorecard, sector floors & moat rules
│   ├── intraday-playbook.md          # VWAP, 15m ORB, RVOL, candlestick & 1% risk sizing
│   └── mutual-fund-playbook.md       # 20-pt MF Scorecard, overlap thresholds & SIP/STP rules
├── scripts/
│   ├── common.py                     # NSE constituents (nifty50..all_nse EQ), indicators & --out exporter
│   ├── fundamental_scan.py           # Mode A1 universe discovery + Mode A2 single-stock audit
│   ├── intraday_scan.py              # Mode B broad-NSE 5m/15m scanner + single-stock decision helper
│   └── mf_analyzer.py                # Mode C mfapi.in rolling return/risk analyzer + overlap math
└── tests/
    └── test_skill_math.py            # Automated unittest suite
```

---

## Mode A1 & A2: Fundamental Discovery & Stock Audit

Full rubric: [references/fundamental-scorecard.md](./references/fundamental-scorecard.md)

1. **Autonomous Discovery Gates (Mode A1):** Filters NSE stocks for `5Y Sales > 10%`, `5Y Profit > 15%`, `ROE > 15%`, `ROCE > 15%`, `D/E < 0.5` *(ex-BFSI)*, `Promoter > 40%`, `Public < 50%`, and zero/minimal pledging.
2. **20-Point Master Scorecard:**
   - **Stage 1 (10 pts — Gate `< 6.5`, or `< 5.5` for Banks/NBFCs):** Sales Growth, Profit Growth, OPM % vs. Industry Floor, ROE %, ROCE %, Debt-to-Equity, Current Ratio, Interest Coverage, Relative P/E, ROA %.
   - **Stage 2 (10 pts):** 2Y Quarterly Sales & OPM trend (`2 pts`), Annual P&L (`3 pts`), Balance Sheet Reserves vs. Borrowings (`1 pt`), Operating Cash Flow trend (`1 pt`), Debtor Days `<= 120` & ROCE trend (`2 pts`), Shareholding trend (`1 pt`).
3. **Moat, Valuation & Institutional Targets:**
   - `Fair Price = Current EPS × Industry P/E` *(flags `Stock P/E > 2 × Industry P/E`)*
   - `3Y Target = Current EPS × (1 + 2/3 × 5Y Profit Growth)^3 × Industry P/E`
   - `PEG Ratio` + `P/B` (BFSI) + `Margin of Safety` (`>= 20%` flagged as High-Priority Value Buy)
   - **Big-Player Brokerage Targets:** Pulls Yahoo Street consensus (`mean`, `low–high`, `#analysts`) and queries live reports (**JP Morgan, Morgan Stanley, Goldman Sachs, Jefferies, Citi, Nomura, CLSA, Motilal Oswal, Kotak**) — **only displaying named firm targets when verified in live search results**.
4. **Daily/Weekly Candlesticks & Portfolio Rules:** Recommends **Lumpsum** vs. **Tranched SIP**, caps single-sector weight at **`<= 20%`** (Core `70–80%`, Satellite `20–30%`), and lists concrete Exit Triggers.

---

## Mode B: Broad-NSE Intraday Scanner & Trade Helper

Full rubric: [references/intraday-playbook.md](./references/intraday-playbook.md)

- **Broad Universe:** Defaults to **`nifty500`** (`500` Large/Mid/Small Cap NSE stocks) with **`--universe all_nse`** scanning **`2,400+` `EQ`-series NSE stocks** (automatically excluding `BE`/`BZ` trade-to-trade stocks). Uses `--top 0` by default to show **all** qualifying intraday setups.
- **Tradability Guardrails:** Filters out penny stocks (`LTP < ₹50`) and thin tickers (`session turnover < ₹2.0 Cr`).
- **4-Confluence Strategy (Completed Candles Only):**
  1. **Anchored Intraday VWAP** (`09:15 IST` daily reset)
  2. **15-Minute ORB** (`09:15–09:30 IST` High/Low) + `PDH/PDL` + `20-EMA`
  3. **RVOL (`>= 1.2x` / breakouts `>= 1.5x`)** + ATR expansion + Nifty 50 (`^NSEI`) regime
  4. **Candlestick Patterns:** Bullish/Bearish Engulfing, Marubozu, Hammer, Inverted Hammer, Shooting Star, Dragonfly Doji, Morning/Evening Star, Three White Soldiers/Black Crows, Abandoned Baby
- **Actionable Levels:** Trigger Entry, Stop-Loss (`0.15 × ATR` buffer), **Target 1 (`1:2 R:R`)**, **Target 2 (`1:3 R:R`)**, and `1%` risk share quantity (capped at `5x` MIS exposure).

---

## Mode C: Mutual Fund Analyzer, Rolling Alpha & Overlap

Full rubric: [references/mutual-fund-playbook.md](./references/mutual-fund-playbook.md)

- **NAV & Benchmark Engine (`mfapi.in` + `yfinance`):** Computes `1Y/3Y/5Y/10Y` CAGR, calendar-aligned **1Y & 3Y Rolling Returns** (Mean, Min, Max, Benchmark Beat %), **Alpha, Beta, Sharpe, Sortino, Volatility, Downside Capture, and Max Drawdown** (always defaulting to **Direct Plan – Growth**).
- **20-Point MF Scorecard:** Rolling Consistency (`6 pts`), Risk-Adjusted Alpha (`6 pts`), Direct TER / Manager Tenure / Turnover / AUM scale (`4 pts`), Diversification Overlap & Portfolio Valuation (`4 pts`).
- **Weighted Portfolio Overlap Math:** $\sum_{i \in X \cap Y} \min(w_{X,i}, w_{Y,i})$ — classifies `< 20%` as High Diversification, `20–35%` as Moderate, and `> 40%` as Redundant Duplication.
- **Allocation & Timing:** Core (`60–70%`), Satellite (`20–30%`), Liquid (`10%+`), `3–5` fund cap, plus `^NSEI` drawdown/valuation guidance on **SIP vs. STP vs. Lumpsum**.

---

## Direct CLI Reference & `--out` Export

All scripts support `--json` for machine pipelines and `--out <file.md | file.csv>` to save clean reports directly to disk.

### Fundamental Scanner (`scripts/fundamental_scan.py`)
```bash
# Autonomous discovery across Nifty 200 & export Markdown table
python scripts/fundamental_scan.py --universe nifty200 --top 12 --out reports/top_picks.md

# Single-stock audit (with optional Screener.in overrides)
python scripts/fundamental_scan.py --ticker LUPIN --industry-pe 32.0 --sales-5y 13 --pat-5y 37 --out reports/lupin.md
```

### Intraday Scanner (`scripts/intraday_scan.py`)
```bash
# Scan all 500 Nifty 500 stocks and display ALL qualifying intraday setups
python scripts/intraday_scan.py --universe nifty500 --interval 5m --capital 100000 --risk-pct 1.0

# Scan ALL ~2,400+ EQ-series NSE stocks & save CSV
python scripts/intraday_scan.py --universe all_nse --interval 5m --also-15m --out reports/intraday.csv

# Single-stock intraday Go/Avoid check
python scripts/intraday_scan.py --ticker SBIN --capital 100000 --risk-pct 1.0
```

### Mutual Fund Analyzer & Overlap (`scripts/mf_analyzer.py`)
```bash
# Search scheme codes (Direct Plan - Growth prioritized)
python scripts/mf_analyzer.py search "Parag Parikh Flexi Cap" --direct-only

# Analyze & compare funds vs Nifty 50 (^NSEI) & export Markdown
python scripts/mf_analyzer.py analyze --codes 122639 118989 --benchmark ^NSEI --out reports/mf_compare.md

# Calculate weighted portfolio overlap (%) via stdin, file, or JSON string
echo '{"Fund A": {"HDFC Bank": 8.1, "Coal India": 5.8}, "Fund B": {"HDFCBANK": 9.2, "Coal India": 3.5}}' | python scripts/mf_analyzer.py overlap --stdin
```

---

## FAQ (Frequently Asked Questions)

**1. Is this completely free? Do I need Screener, Kite, or paid API keys?**
Yes, 100% free with zero API keys. It uses `yfinance`, public NSE/Nifty constituent CSVs, and `mfapi.in` for NAV history, paired with your AI agent's built-in web search for Screener.in, brokerage targets, and mutual fund factsheets.

**2. Does this place automated live trades on Zerodha, Groww, or Dhan?**
No—intentionally. It is a **decision-support skill** designed to give you clear `GO / AVOID`, Entry, Stop-Loss, `1:2` / `1:3` Targets, and position size so you can place trades safely yourself without dealing with static-IP SEBI algo server rules.

**3. How accurate is `yfinance` for live NSE intraday trading?**
`yfinance` `5m`/`15m` candles typically lag **15–30 minutes** during active NSE hours (`09:15–15:30 IST`). Use it to spot setups, VWAP structure, and RVOL movers, then **always confirm the live LTP** on your broker terminal before placing trigger orders.

**4. Why does the intraday scanner skip Nifty 50-only limits?**
Many of the strongest intraday momentum moves happen in liquid mid-caps and non-Nifty-50 F&O stocks. By defaulting to `nifty500` (and supporting `all_nse` `EQ`-series stocks with `--top 0`), it surfaces **all** liquid qualifying setups across the NSE.

**5. Why does the Mutual Fund analyzer check Portfolio Overlap %?**
Buying two "different" Flexi-Cap or Large-Cap funds often means owning 45–60% of the exact same stocks while paying two expense ratios. The overlap engine flags duplication above `40%` so your portfolio stays genuinely diversified.

---

## Running Tests & Disclaimers

Run the built-in `unittest` suite anytime (runs automatically in GitHub Actions on every push):
```bash
python -m unittest discover -s tests -v
```

- **Educational & Research Tool Only:** Not SEBI-registered investment advice. Consult a SEBI-registered advisor and perform your own due diligence before investing.
- **Brokerage Target Policy:** Named institutional targets (e.g., JP Morgan, Morgan Stanley) are displayed **only** when directly observed in live search output with firm name, rating, target price, and date.
