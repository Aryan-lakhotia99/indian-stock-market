"""Fast NSE Intraday Scanner & Single-Stock Trade Decision Helper (Mode B)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any

import numpy as np
import pandas as pd
import yfinance as yf

from common import (
    compute_atr,
    compute_rsi,
    detect_candlestick_patterns,
    export_report,
    fetch_nse_constituents,
    normalize_nse_ticker,
)


def _to_ist(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure OHLCV index is localized/converted to Asia/Kolkata (IST)."""
    out = df.copy()
    if out.index.tz is None:
        out.index = out.index.tz_localize("UTC").tz_convert("Asia/Kolkata")
    else:
        out.index = out.index.tz_convert("Asia/Kolkata")
    return out


def compute_session_vwap(df: pd.DataFrame) -> pd.Series:
    """Compute intraday VWAP anchored daily to each NSE trading session."""
    typical = (df["High"] + df["Low"] + df["Close"]) / 3.0
    pv = typical * df["Volume"]
    dates = df.index.date
    cum_pv = pv.groupby(dates).cumsum()
    cum_vol = df["Volume"].groupby(dates).cumsum().replace(0, np.nan)
    return cum_pv / cum_vol


def evaluate_intraday_df(
    ticker: str,
    df: pd.DataFrame,
    interval: str = "5m",
    capital: float = 100000.0,
    risk_pct: float = 1.0,
    min_rvol: float = 1.2,
    min_price: float = 50.0,
    min_turnover_cr: float = 2.0,
) -> dict[str, Any] | None:
    """Analyze a single stock's intraday OHLCV dataframe for liquidity, setups, and trade levels."""
    if df is None or df.empty:
        return None

    clean = df.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    if "Volume" not in clean.columns:
        clean["Volume"] = 0.0
    clean = clean[clean["Volume"] > 0]
    if len(clean) < 20:
        return None

    clean = _to_ist(clean)
    latest_date = clean.index[-1].date()
    day_df_raw = clean[clean.index.date == latest_date]
    if len(day_df_raw) < 4:
        return None

    # Intraday tradability filter: skip sub-min_price penny stocks and illiquid low-turnover tickers
    latest_close = float(day_df_raw["Close"].iloc[-1])
    session_turnover_cr = float((day_df_raw["Close"] * day_df_raw["Volume"]).sum()) / 1e7
    if latest_close < min_price or session_turnover_cr < min_turnover_cr:
        return None

    clean["vwap"] = compute_session_vwap(clean)
    clean["ema20"] = clean["Close"].ewm(span=20, adjust=False).mean()
    clean["rsi"] = compute_rsi(clean["Close"], period=14)
    clean["atr"] = compute_atr(clean, period=14)
    clean["vol_sma20"] = clean["Volume"].rolling(20, min_periods=5).mean()

    day_df = clean[clean.index.date == latest_date]

    # 15-minute Opening Range Breakout (3 bars on 5m, 1 bar on 15m)
    orb_bars = 3 if interval == "5m" else 1
    orb_slice = day_df.iloc[:orb_bars]
    orb_high = float(orb_slice["High"].max())
    orb_low = float(orb_slice["Low"].min())

    # Previous day High/Low if available
    prev_days = clean[clean.index.date < latest_date]
    pdh = float(prev_days[prev_days.index.date == prev_days.index[-1].date]["High"].max()) if not prev_days.empty else None
    pdl = float(prev_days[prev_days.index.date == prev_days.index[-1].date]["Low"].min()) if not prev_days.empty else None

    last = day_df.iloc[-1]
    prev = day_df.iloc[-2]
    ltp = float(last["Close"])
    sess_open = float(day_df["Open"].iloc[0])
    vwap = float(last["vwap"]) if pd.notna(last["vwap"]) else ltp
    ema20 = float(last["ema20"]) if pd.notna(last["ema20"]) else ltp
    atr = float(last["atr"]) if pd.notna(last["atr"]) and last["atr"] > 0 else max(ltp * 0.005, 0.5)
    rsi = float(last["rsi"]) if pd.notna(last["rsi"]) else 50.0
    avg_vol = float(last["vol_sma20"]) if pd.notna(last["vol_sma20"]) and last["vol_sma20"] > 0 else float(clean["Volume"].mean() or 1.0)
    rvol = float(last["Volume"]) / max(avg_vol, 1.0)
    day_chg_pct = (ltp / sess_open - 1.0) * 100.0
    atr_move = abs(ltp - sess_open) / max(atr, 1e-6)

    # Candlestick scan across latest 3 completed bars (requiring above-avg volume on signal bar)
    patterns = detect_candlestick_patterns(day_df, lookback=3, require_volume=True, min_vol_ratio=min_rvol)
    latest_pat = patterns[-1] if patterns else None

    # ORB breakout detection even if candle is a clean breakout bar
    orb_break_long = ltp > orb_high and ltp > vwap and float(prev["Close"]) <= orb_high * 1.002
    orb_break_short = ltp < orb_low and ltp < vwap and float(prev["Close"]) >= orb_low * 0.998

    bias = "NEUTRAL"
    setup_label = "No High-Conviction Setup"
    sig_high = float(last["High"])
    sig_low = float(last["Low"])
    sig_vol_ratio = rvol

    if latest_pat:
        sig_high = latest_pat["high"]
        sig_low = latest_pat["low"]
        sig_vol_ratio = latest_pat["vol_ratio"]
        if latest_pat["bias"] == "LONG" and ltp >= vwap * 0.998:
            bias = "LONG"
            tag = "ORB Breakout + " if ltp > orb_high else ("VWAP Support + " if abs(ltp - vwap) / ltp < 0.006 else "")
            setup_label = f"{tag}{latest_pat['pattern']}"
        elif latest_pat["bias"] == "SHORT" and ltp <= vwap * 1.002:
            bias = "SHORT"
            tag = "ORB Breakdown + " if ltp < orb_low else ("VWAP Reject + " if abs(ltp - vwap) / ltp < 0.006 else "")
            setup_label = f"{tag}{latest_pat['pattern']}"
    elif orb_break_long and rvol >= max(1.5, min_rvol):
        bias = "LONG"
        setup_label = "15m ORB High Breakout (> VWAP)"
    elif orb_break_short and rvol >= max(1.5, min_rvol):
        bias = "SHORT"
        setup_label = "15m ORB Low Breakdown (< VWAP)"

    # Build strict Entry, Stop-Loss, Targets, and Position Size (capped at 5x MIS exposure)
    entry = sl = target1 = target2 = None
    qty = 0
    if bias == "LONG":
        entry = round(sig_high * 1.0005, 2)
        sl = round(sig_low - 0.15 * atr, 2)
        risk = max(entry - sl, 0.05)
        target1 = round(entry + 2.0 * risk, 2)
        target2 = round(entry + 3.0 * risk, 2)
        risk_qty = math.floor((capital * (risk_pct / 100.0)) / risk)
        max_mis_qty = math.floor((capital * 5.0) / entry)
        qty = max(0, min(risk_qty, max_mis_qty))
    elif bias == "SHORT":
        entry = round(sig_low * 0.9995, 2)
        sl = round(sig_high + 0.15 * atr, 2)
        risk = max(sl - entry, 0.05)
        target1 = round(entry - 2.0 * risk, 2)
        target2 = round(entry - 3.0 * risk, 2)
        risk_qty = math.floor((capital * (risk_pct / 100.0)) / risk)
        max_mis_qty = math.floor((capital * 5.0) / entry)
        qty = max(0, min(risk_qty, max_mis_qty))

    # Conviction score for ranking active movers
    conviction = 0.0
    if bias != "NEUTRAL":
        conviction += min(sig_vol_ratio, 4.0) * 2.0
        conviction += 2.0 if "ORB" in setup_label else 1.0
        conviction += 1.5 if latest_pat else 0.5
        conviction += min(atr_move, 3.0) * 0.5

    return {
        "ticker": ticker,
        "interval": interval,
        "latest_bar": str(day_df.index[-1])[:19],
        "ltp": round(ltp, 2),
        "day_chg_pct": round(day_chg_pct, 2),
        "vwap": round(vwap, 2),
        "ema20": round(ema20, 2),
        "orb_high": round(orb_high, 2),
        "orb_low": round(orb_low, 2),
        "pdh": round(pdh, 2) if pdh else None,
        "pdl": round(pdl, 2) if pdl else None,
        "rsi": round(rsi, 1),
        "atr": round(atr, 2),
        "rvol": round(sig_vol_ratio, 2),
        "turnover_cr": round(session_turnover_cr, 2),
        "atr_move": round(atr_move, 2),
        "bias": bias,
        "setup": setup_label,
        "entry": entry,
        "stop_loss": sl,
        "target_1_2rr": target1,
        "target_2_3rr": target2,
        "suggested_qty": qty,
        "conviction": round(conviction, 2),
    }


def _fetch_nifty_regime(interval: str = "5m") -> dict[str, Any]:
    """Check Nifty 50 (^NSEI) intraday bias vs its session open/EMA."""
    try:
        df = yf.Ticker("^NSEI").history(period="5d", interval=interval)
        if df.empty:
            return {"regime": "UNKNOWN"}
        df = _to_ist(df)
        latest_date = df.index[-1].date()
        day_df = df[df.index.date == latest_date]
        if day_df.empty:
            return {"regime": "UNKNOWN"}
        open_p = float(day_df["Open"].iloc[0])
        close_p = float(day_df["Close"].iloc[-1])
        ema20 = float(day_df["Close"].ewm(span=20, adjust=False).mean().iloc[-1])
        chg = (close_p / open_p - 1.0) * 100.0
        regime = "BULLISH" if close_p > ema20 and chg > 0.15 else ("BEARISH" if close_p < ema20 and chg < -0.15 else "SIDEWAYS")
        return {
            "symbol": "^NSEI",
            "latest_bar": str(day_df.index[-1])[:19],
            "close": round(close_p, 2),
            "day_chg_pct": round(chg, 2),
            "ema20": round(ema20, 2),
            "regime": regime,
        }
    except Exception:
        return {"regime": "UNKNOWN"}


def _batch_download_intraday(
    tickers: list[str],
    interval: str = "5m",
    period: str = "5d",
    chunk_size: int = 250,
) -> dict[str, pd.DataFrame]:
    """Batch-download intraday OHLCV dataframes in chunks concurrently via yfinance."""
    if len(tickers) == 1:
        hist = yf.Ticker(tickers[0]).history(period=period, interval=interval)
        return {tickers[0]: hist} if hist is not None and not hist.empty else {}

    out: dict[str, pd.DataFrame] = {}
    for start in range(0, len(tickers), chunk_size):
        batch = tickers[start : start + chunk_size]
        raw = yf.download(
            tickers=batch,
            period=period,
            interval=interval,
            group_by="ticker",
            auto_adjust=False,
            threads=True,
            progress=False,
        )
        if raw is None or raw.empty:
            continue
        if not isinstance(raw.columns, pd.MultiIndex):
            if len(batch) == 1:
                out[batch[0]] = raw
            continue
        lvl0 = set(raw.columns.get_level_values(0))
        for tk in batch:
            if tk in lvl0:
                sub = raw[tk].dropna(how="all")
                if not sub.empty:
                    out[tk] = sub
    return out


def _print_single_intraday(res_5m: dict[str, Any] | None, res_15m: dict[str, Any] | None, nifty: dict[str, Any]) -> None:
    """Print detailed single-stock intraday Go/Avoid decision."""
    print("=" * 92)
    print(f"NIFTY 50 REGIME: {nifty.get('regime')} (Close: {nifty.get('close')}, Day Chg: {nifty.get('day_chg_pct')}%, Bar: {nifty.get('latest_bar')})")
    for label, r in [("5m", res_5m), ("15m", res_15m)]:
        if not r:
            print(f"[{label}] No valid intraday data.")
            continue
        verdict = "TAKE TRADE" if r["bias"] != "NEUTRAL" else "AVOID / WAIT FOR SETUP"
        print("-" * 92)
        print(f"{r['ticker']} [{label}] | Bar: {r['latest_bar']} | Verdict: {verdict} ({r['bias']})")
        print(f"  LTP: Rs {r['ltp']} ({r['day_chg_pct']:+.2f}%) | VWAP: Rs {r['vwap']} | EMA20: Rs {r['ema20']} | 15m ORB: {r['orb_low']} - {r['orb_high']}")
        print(f"  RVOL: {r['rvol']}x | RSI: {r['rsi']} | ATR({label}): Rs {r['atr']} | Setup: {r['setup']}")
        if r["bias"] != "NEUTRAL":
            print(f"  >>> Entry Trigger: Rs {r['entry']} | Stop-Loss: Rs {r['stop_loss']} | Target 1 (1:2): Rs {r['target_1_2rr']} | Target 2 (1:3): Rs {r['target_2_3rr']} | Qty: {r['suggested_qty']} shares")
    print("=" * 92)
    print("Note: Yahoo Finance intraday data may lag 15-30m during live NSE hours. Confirm live LTP before placing trigger orders.")


def main() -> int:
    """CLI entrypoint for Mode B market scan or single-stock intraday evaluation."""
    parser = argparse.ArgumentParser(description="Fast NSE Intraday Scanner & Trade Decision Helper")
    parser.add_argument("--ticker", type=str, help="Evaluate a single stock intraday (e.g., SBIN or RELIANCE.NS)")
    parser.add_argument(
        "--universe",
        type=str,
        default="nifty500",
        choices=["nifty50", "nifty100", "nifty200", "nifty500", "all_nse"],
        help="NSE universe to scan (default nifty500 across large/mid/small caps; use all_nse for all EQ series stocks)",
    )
    parser.add_argument("--limit", type=int, default=0, help="Max tickers to scan (0 = scan entire universe)")
    parser.add_argument("--interval", type=str, default="5m", choices=["5m", "15m"], help="Primary candle interval")
    parser.add_argument("--also-15m", action="store_true", help="Cross-check 15m timeframe during market scan")
    parser.add_argument("--capital", type=float, default=100000.0, help="Trading capital in INR for position sizing")
    parser.add_argument("--risk-pct", type=float, default=1.0, help="Max risk pct per trade (default 1.0)")
    parser.add_argument("--min-rvol", type=float, default=1.2, help="Minimum Relative Volume on signal bar")
    parser.add_argument("--min-price", type=float, default=50.0, help="Minimum LTP in INR (skips illiquid penny stocks)")
    parser.add_argument("--min-turnover", type=float, default=2.0, help="Minimum intraday session turnover in Rs Cr")
    parser.add_argument("--top", type=int, default=0, help="Limit displayed setups (0 = show ALL qualifying intraday setups)")
    parser.add_argument("--out", type=str, default=None, help="Export qualifying setups to .md or .csv report file")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args()

    nifty = _fetch_nifty_regime(args.interval)

    if args.ticker:
        sym = normalize_nse_ticker(args.ticker)
        d5 = _batch_download_intraday([sym], interval="5m", period="5d").get(sym)
        d15 = _batch_download_intraday([sym], interval="15m", period="10d").get(sym)
        r5 = evaluate_intraday_df(sym, d5, "5m", args.capital, args.risk_pct, args.min_rvol, args.min_price, args.min_turnover)
        r15 = evaluate_intraday_df(sym, d15, "15m", args.capital, args.risk_pct, args.min_rvol, args.min_price, args.min_turnover)
        if args.out:
            rows = [r for r in (r5, r15) if r]
            export_report(args.out, f"Intraday Check: {sym}", rows, [f"Nifty 50 Regime: {nifty.get('regime')} ({nifty.get('latest_bar')})"])
        if args.json:
            print(json.dumps({"nifty_regime": nifty, "5m": r5, "15m": r15}, indent=2))
        else:
            _print_single_intraday(r5, r15, nifty)
        return 0

    constituents = fetch_nse_constituents(args.universe)
    if args.limit > 0:
        constituents = constituents[: args.limit]
    tickers = [x["ticker"] for x in constituents]
    frames = _batch_download_intraday(tickers, interval=args.interval, period="5d")
    evaluated: list[dict[str, Any]] = []
    for tk, df in frames.items():
        res = evaluate_intraday_df(tk, df, args.interval, args.capital, args.risk_pct, args.min_rvol, args.min_price, args.min_turnover)
        if res:
            evaluated.append(res)

    setups = [r for r in evaluated if r["bias"] != "NEUTRAL"]
    setups.sort(key=lambda r: (r["conviction"], r["rvol"]), reverse=True)
    movers_limit = args.top if args.top > 0 else 15
    movers = sorted(evaluated, key=lambda r: (r["rvol"], r["atr_move"]), reverse=True)[:movers_limit]

    if args.also_15m and setups:
        setup_tks = [s["ticker"] for s in setups]
        frames15 = _batch_download_intraday(setup_tks, interval="15m", period="10d")
        for s in setups:
            r15 = evaluate_intraday_df(s["ticker"], frames15.get(s["ticker"]), "15m", args.capital, args.risk_pct, args.min_rvol, args.min_price, args.min_turnover)
            s["15m_bias"] = r15["bias"] if r15 else "N/A"
            s["15m_setup"] = r15["setup"] if r15 else "N/A"

    shown_setups = setups[: args.top] if args.top > 0 else setups
    if args.out:
        export_rows = [{
            "Ticker": s["ticker"], "Bias": s["bias"], "Setup": s["setup"],
            "LTP": s["ltp"], "Entry": s["entry"], "Stop_Loss": s["stop_loss"],
            "Target_1_2RR": s["target_1_2rr"], "Target_2_3RR": s["target_2_3rr"],
            "RVOL": s["rvol"], "Turnover_Cr": s["turnover_cr"], "Qty": s["suggested_qty"],
        } for s in shown_setups]
        export_report(args.out, f"NSE Intraday Scanner ({args.universe}, {args.interval})", export_rows, [f"Nifty 50 Regime: {nifty.get('regime')} | Bar: {nifty.get('latest_bar')}", f"Liquid stocks evaluated: {len(evaluated)} / {len(tickers)} | Qualifying setups: {len(setups)}"])
    if args.json:
        print(json.dumps({"universe": args.universe, "nifty_regime": nifty, "total_universe": len(tickers), "liquid_evaluated": len(evaluated), "total_setups": len(setups), "setups": shown_setups, "top_movers": movers}, indent=2))
        return 0

    print(f"NIFTY 50 REGIME: {nifty.get('regime')} | Bar: {nifty.get('latest_bar')} | Universe: {args.universe} ({len(tickers)} tickers, {len(evaluated)} passed liquidity) | Qualifying Setups: {len(setups)}")
    print("=" * 134)
    if shown_setups:
        print("ALL QUALIFYING HIGH-CONFLUENCE INTRADAY SETUPS:")
        print(f"{'Ticker':14s} | {'Bias':5s} | {'Pattern / Setup':32s} | {'LTP':8s} | {'Entry':8s} | {'SL':8s} | {'T1(1:2)':8s} | {'RVOL':5s} | {'Turn(Cr)':8s} | {'Qty':4s}")
        print("-" * 134)
        for s in shown_setups:
            print(
                f"{s['ticker']:14s} | {s['bias']:5s} | {s['setup'][:32]:32s} | {s['ltp']:8.2f} | "
                f"{s['entry']:8.2f} | {s['stop_loss']:8.2f} | {s['target_1_2rr']:8.2f} | {s['rvol']:4.2f}x | {s['turnover_cr']:8.1f} | {s['suggested_qty']:4d}"
            )
    else:
        print("No high-confluence setups met strict VWAP + RVOL + Pattern criteria on the latest candle.")

    print("\nTOP ACTIVE MOVERS BY RVOL & VELOCITY:")
    print(f"{'Ticker':14s} | {'LTP':8s} | {'Day%':6s} | {'VWAP':8s} | {'ORB Range':17s} | {'RVOL':5s} | {'Turn(Cr)':8s} | {'RSI':5s}")
    print("-" * 96)
    for m in movers[:15]:
        orb = f"{m['orb_low']:.1f}-{m['orb_high']:.1f}"
        print(
            f"{m['ticker']:14s} | {m['ltp']:8.2f} | {m['day_chg_pct']:+5.2f}% | {m['vwap']:8.2f} | "
            f"{orb:17s} | {m['rvol']:4.2f}x | {m['turnover_cr']:8.1f} | {m['rsi']:5.1f}"
        )
    print("\nReminder: yfinance intraday candles can lag 15-30m during market hours. Verify live LTP before executing.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
