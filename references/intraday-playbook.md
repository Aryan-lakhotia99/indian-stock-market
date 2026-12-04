# Intraday Strategy & Risk Playbook (Mode B)

Designed for **fast market scanning** and **single-stock intraday Go/Avoid decisions** so the user can place manual `MIS` trades with exact risk parameters.

---

## 1. Broad NSE Universe & Intraday Tradability Filters
- **Never limit scans to Nifty 50 alone:** Default to **`nifty500`** (500 NSE stocks spanning Large, Mid, and Small Caps) or **`all_nse`** (all `EQ`-series NSE stocks from `EQUITY_L.csv`, automatically excluding `BE`/`BZ` Trade-to-Trade stocks where intraday MIS is barred).
- **Show ALL Qualifying Stocks:** Use `--top 0` (the default) so every stock that passes strict liquidity & setup rules is surfaced, ranked by conviction and RVOL.
- **Intraday Liquidity Gate ("Good for Intraday"):** Filter out penny stocks (`LTP < ₹50`) and illiquid tickers (`session turnover < ₹2.0 Cr`), avoiding wide bid-ask spreads and fake wick traps.
- **Important Data Caveat:** Public `yfinance` `5m`/`15m` feeds can lag by **15–30 minutes** during active NSE hours (`09:15–15:30 IST`). Always tell the user to verify the **live LTP** on their broker terminal before placing the trigger order.

---

## 2. The 4-Confluence Intraday Stack

Never recommend a raw candlestick pattern in isolation. High-conviction setups align across 4 factors on **completed** candles:

1. **Anchored Intraday VWAP (Resets daily at 09:15 IST):**
   $$\text{VWAP} = \frac{\sum (\frac{H+L+C}{3} \times \text{Volume})}{\sum \text{Volume}}$$
   - **Longs:** Price trading `> VWAP` (or reclaiming VWAP with `RVOL >= 1.5x`).
   - **Shorts:** Price trading `< VWAP` (or rejecting VWAP with `RVOL >= 1.5x`).

2. **15-Minute Opening Range Breakout (ORB) & Structure:**
   - $\text{ORB}_{\text{High}}$ and $\text{ORB}_{\text{Low}}$ = High/Low of `09:15–09:30 IST` (first three `5m` candles).
   - Also track Previous Day High (`PDH`), Previous Day Low (`PDL`), and `20-EMA`.
   - **Breakout Setup:** Completed `5m`/`15m` bar closes decisively outside $\text{ORB}_{\text{High}}$ / $\text{ORB}_{\text{Low}}$ (or `PDH`/`PDL`).
   - **Pullback Reversal Setup:** High-RVOL mover pulls back on lower volume to rising `VWAP` or `20-EMA` and prints a reversal candle.

3. **Relative Volume (RVOL) & ATR Expansion ("Stocks in Play"):**
   - $\text{RVOL} = \text{Signal Candle Volume} / \text{20-Bar SMA Volume}$.
   - Minimum filter: `RVOL >= 1.3x` (Breakouts require `>= 1.8x`; ideal `>= 2.0x`).
   - Day range / `14-period ATR` ensures actual price velocity.

4. **Exact Completed Candlestick Patterns:**
   - **Bullish (Longs):**
     - *Bullish Engulfing:* Prior red candle, current green candle body completely engulfs prior body AND `Green Body >= 2 × Red Body`.
     - *Bullish Marubozu Breakout:* Long green body (`>= 75%` of candle range), minimal upper wick, closing near high on `RVOL >= 1.8x`.
     - *Hammer:* Small upper body, lower wick `>= 2 × Body`, minimal upper wick, after a short intraday dip onto VWAP/support.
     - *Dragonfly Doji:* Tiny body (`<= 10%` of range) near high, long lower shadow (`>= 60%` of range) at intraday support.
     - *Morning Star:* Long red → small indecision body → long green closing above midpoint of candle 1.
     - *Three White Soldiers:* 3 consecutive strong green candles closing progressively higher.
   - **Bearish (Shorts):**
     - *Bearish Engulfing:* Prior green candle, large red candle body completely engulfing prior body.
     - *Bearish Marubozu Breakdown:* Long red body (`>= 75%` of range) breaking support/ORB Low on `RVOL >= 1.8x`.
     - *Shooting Star:* Small lower body, upper wick `>= 2 × Body`, minimal lower wick, rejecting resistance/PDH/ORB High.
     - *Evening Star:* Long green → small upper-gapped body → long red closing deep into candle 1.
     - *Three Black Crows:* 3 consecutive strong red candles closing progressively lower.

---

## 3. Trade Levels & Position Sizing Rules

- **Trigger Entry:** Signal Candle High `+ 0.05%` buffer (Longs) or Signal Candle Low `- 0.05%` buffer (Shorts) — enter via **SL-Limit / Limit** trigger so price confirms direction.
- **Stop-Loss (SL):** Signal Pattern Low `- 0.15 × ATR` (Longs) or Pattern High `+ 0.15 × ATR` (Shorts). Never widen an intraday SL.
- **Targets:**
  - **Target 1 (`1:2 R:R`):** $\text{Entry} \pm 2 \times |\text{Entry} - \text{SL}|$ (book 50% & shift SL to cost).
  - **Target 2 (`1:3 R:R`):** $\text{Entry} \pm 3 \times |\text{Entry} - \text{SL}|$ (or trail via `9-EMA` / `VWAP`).
- **Position Size Formula (1% Max Risk Discipline):**
  $$\text{Quantity} = \left\lfloor \frac{\text{Capital} \times \text{Risk\%}}{|\text{Entry} - \text{Stop Loss}|} \right\rfloor$$
- **Time-of-Day Discipline (IST):**
  - **Best Trading Windows:** `09:30–11:30 IST` & `13:30–15:00 IST`.
  - **Caution Window:** `12:00–13:15 IST` (low-volume chop; avoid marginal signals).
  - **Hard Exit:** Square off all intraday (`MIS`) trades by `15:10–15:15 IST`.
  - **Daily Risk Cap:** Stop trading for the day if realized losses reach `2%` of capital or after 3 consecutive stop-outs.
