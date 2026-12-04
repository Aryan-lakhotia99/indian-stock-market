"""Shared utilities for NSE constituent discovery, indicators, and candlesticks."""

from __future__ import annotations

import io
import os
from typing import Any

import numpy as np
import pandas as pd
import requests

UNIVERSE_URLS = {
    "nifty50": "https://www.niftyindices.com/IndexConstituent/ind_nifty50list.csv",
    "nifty100": "https://www.niftyindices.com/IndexConstituent/ind_nifty100list.csv",
    "nifty200": "https://www.niftyindices.com/IndexConstituent/ind_nifty200list.csv",
    "nifty500": "https://www.niftyindices.com/IndexConstituent/ind_nifty500list.csv",
}
NSE_ALL_EQUITY_URL = "https://archives.nseindia.com/content/equities/EQUITY_L.csv"

FALLBACK_LIQUID_NSE = [
    ("TCS", "Information Technology"), ("INFY", "Information Technology"),
    ("HCLTECH", "Information Technology"), ("PERSISTENT", "Information Technology"),
    ("COFORGE", "Information Technology"), ("OFSS", "Information Technology"),
    ("ECLERX", "Information Technology"), ("KPITTECH", "Information Technology"),
    ("HDFCBANK", "Financial Services"), ("ICICIBANK", "Financial Services"),
    ("SBIN", "Financial Services"), ("AXISBANK", "Financial Services"),
    ("KOTAKBANK", "Financial Services"), ("BAJFINANCE", "Financial Services"),
    ("CHOLAFIN", "Financial Services"), ("MUTHOOTFIN", "Financial Services"),
    ("HDFCAMC", "Financial Services"), ("BSE", "Financial Services"),
    ("CDSL", "Financial Services"), ("MCX", "Financial Services"),
    ("HINDUNILVR", "Fast Moving Consumer Goods"), ("ITC", "Fast Moving Consumer Goods"),
    ("NESTLEIND", "Fast Moving Consumer Goods"), ("BRITANNIA", "Fast Moving Consumer Goods"),
    ("VBL", "Fast Moving Consumer Goods"), ("MARICO", "Fast Moving Consumer Goods"),
    ("PIDILITIND", "Chemicals"), ("ASIANPAINT", "Consumer Durables"),
    ("SUNPHARMA", "Healthcare"), ("LUPIN", "Healthcare"),
    ("CIPLA", "Healthcare"), ("DRREDDY", "Healthcare"),
    ("DIVISLAB", "Healthcare"), ("ZYDUSLIFE", "Healthcare"),
    ("AJANTPHARM", "Healthcare"), ("LALPATHLAB", "Healthcare"),
    ("APOLLOHOSP", "Healthcare"), ("MAXHEALTH", "Healthcare"),
    ("MARUTI", "Automobile and Auto Components"), ("M&M", "Automobile and Auto Components"),
    ("BAJAJ-AUTO", "Automobile and Auto Components"), ("EICHERMOT", "Automobile and Auto Components"),
    ("TVSMOTOR", "Automobile and Auto Components"), ("HEROMOTOCO", "Automobile and Auto Components"),
    ("UNOMINDA", "Automobile and Auto Components"), ("LT", "Construction"),
    ("HAL", "Capital Goods"), ("BEL", "Capital Goods"),
    ("POLYCAB", "Capital Goods"), ("CUMMINSIND", "Capital Goods"),
    ("SIEMENS", "Capital Goods"), ("ABB", "Capital Goods"),
    ("SOLARINDS", "Chemicals"), ("CGPOWER", "Capital Goods"),
    ("KEI", "Capital Goods"), ("TRITURBINE", "Capital Goods"),
    ("TITAN", "Consumer Durables"), ("TRENT", "Consumer Services"),
    ("DIXON", "Consumer Durables"), ("DMART", "Consumer Services"),
    ("RELIANCE", "Oil Gas & Consumable Fuels"), ("BHARTIARTL", "Telecommunication"),
    ("NTPC", "Power"), ("POWERGRID", "Power"),
]


def normalize_nse_ticker(symbol: str) -> str:
    """Normalize an Indian equity ticker to Yahoo Finance `.NS` format."""
    cleaned = symbol.strip().upper()
    if cleaned.startswith("^") or cleaned.endswith((".NS", ".BO")):
        return cleaned
    return f"{cleaned}.NS"


def fetch_nse_constituents(universe: str = "nifty200", timeout: int = 12) -> list[dict[str, str]]:
    """Fetch NSE constituents dynamically (`nifty50`..`nifty500` or `all_nse` EQ series)."""
    key = universe.lower().strip()
    if key == "all_nse":
        try:
            resp = requests.get(NSE_ALL_EQUITY_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=timeout)
            resp.raise_for_status()
            df = pd.read_csv(io.StringIO(resp.text))
            df.columns = [str(c).strip() for c in df.columns]
            if {"SYMBOL", "SERIES"}.issubset(df.columns):
                eq_df = df[df["SERIES"].astype(str).str.strip() == "EQ"]
                rows = []
                for _, row in eq_df.iterrows():
                    sym = str(row["SYMBOL"]).strip()
                    if not sym or sym == "nan":
                        continue
                    rows.append({
                        "ticker": normalize_nse_ticker(sym),
                        "symbol": sym,
                        "name": str(row.get("NAME OF COMPANY", sym)).strip(),
                        "industry": "NSE Equity",
                    })
                if rows:
                    return rows
        except Exception:
            pass

    url = UNIVERSE_URLS.get(key)
    if url:
        try:
            resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=timeout)
            resp.raise_for_status()
            df = pd.read_csv(io.StringIO(resp.text))
            if {"Symbol", "Industry"}.issubset(df.columns):
                rows = []
                for _, row in df.iterrows():
                    sym = str(row["Symbol"]).strip()
                    if not sym or sym == "nan":
                        continue
                    rows.append({
                        "ticker": normalize_nse_ticker(sym),
                        "symbol": sym,
                        "name": str(row.get("Company Name", sym)).strip(),
                        "industry": str(row.get("Industry", "Other")).strip(),
                    })
                if rows:
                    return rows
        except Exception:
            pass

    return [
        {"ticker": normalize_nse_ticker(sym), "symbol": sym, "name": sym, "industry": ind}
        for sym, ind in FALLBACK_LIQUID_NSE
    ]


def safe_cagr(values: list[float] | pd.Series) -> float | None:
    """Compute CAGR (%) from an oldest-to-newest numeric sequence."""
    clean = [float(v) for v in values if pd.notna(v)]
    if len(clean) < 2:
        return None
    start, end = clean[0], clean[-1]
    periods = len(clean) - 1
    if start <= 0 or end <= 0:
        return None
    return ((end / start) ** (1.0 / periods) - 1.0) * 100.0


def compute_rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Compute Wilder/SMA-smoothed RSI(14) without external TA dependencies."""
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100.0 - (100.0 / (1.0 + rs))


def compute_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Compute Average True Range (ATR) on OHLC dataframe."""
    prev_close = df["Close"].shift(1)
    tr = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - prev_close).abs(),
        (df["Low"] - prev_close).abs(),
    ], axis=1).max(axis=1)
    return tr.rolling(period, min_periods=min(period, len(df))).mean()


def _candle_parts(df: pd.DataFrame) -> pd.DataFrame:
    """Attach standard candle anatomy columns (body, wicks, range, direction)."""
    out = df.copy()
    out["body"] = (out["Close"] - out["Open"]).abs()
    out["range"] = (out["High"] - out["Low"]).clip(lower=1e-6)
    out["upper_wick"] = out["High"] - out[["Open", "Close"]].max(axis=1)
    out["lower_wick"] = out[["Open", "Close"]].min(axis=1) - out["Low"]
    out["is_green"] = out["Close"] > out["Open"]
    out["is_red"] = out["Close"] < out["Open"]
    out["vol_sma20"] = out["Volume"].rolling(20, min_periods=5).mean()
    return out


def _trend_is_down(df: pd.DataFrame, idx: int, window: int = 5) -> bool:
    """Check if recent closes prior to `idx` were trending lower."""
    start = max(0, idx - window)
    if idx - start < 2:
        return False
    return float(df["Close"].iloc[idx - 1]) < float(df["Close"].iloc[start:idx].mean())


def _trend_is_up(df: pd.DataFrame, idx: int, window: int = 5) -> bool:
    """Check if recent closes prior to `idx` were trending higher."""
    start = max(0, idx - window)
    if idx - start < 2:
        return False
    return float(df["Close"].iloc[idx - 1]) > float(df["Close"].iloc[start:idx].mean())


def _is_doji(row: pd.Series) -> bool:
    """True if candle body is <= 12% of total range."""
    return float(row["body"]) <= 0.12 * float(row["range"])


def detect_candlestick_patterns(
    df: pd.DataFrame,
    lookback: int = 4,
    require_volume: bool = False,
    min_vol_ratio: float = 1.2,
) -> list[dict[str, Any]]:
    """Detect bullish and bearish candlestick patterns across the last `lookback` bars."""
    if df is None or len(df) < 6:
        return []

    work = _candle_parts(df)
    start_idx = max(2, len(work) - lookback)
    hits: list[dict[str, Any]] = []

    for i in range(start_idx, len(work)):
        c0 = work.iloc[i]
        c1 = work.iloc[i - 1]
        c2 = work.iloc[i - 2]

        avg_vol = float(c0["vol_sma20"]) if pd.notna(c0["vol_sma20"]) and c0["vol_sma20"] > 0 else float(work["Volume"].mean() or 1.0)
        vol_ratio = float(c0["Volume"]) / max(avg_vol, 1.0)
        if require_volume and vol_ratio < min_vol_ratio:
            continue

        ts = str(work.index[i])[:19]
        b0, b1, b2 = float(c0["body"]), float(c1["body"]), float(c2["body"])
        r0, r1, r2 = float(c0["range"]), float(c1["range"]), float(c2["range"])
        uw0, lw0 = float(c0["upper_wick"]), float(c0["lower_wick"])

        found: list[tuple[str, str]] = []

        # --- Bullish Patterns ---
        if c1["is_red"] and c0["is_green"] and c0["Close"] >= c1["Open"] and c0["Open"] <= c1["Close"] and b0 >= 2.0 * max(b1, 1e-6):
            found.append(("Bullish Engulfing", "LONG"))
        if c0["is_green"] and b0 >= 0.75 * r0 and uw0 <= 0.15 * r0:
            found.append(("Bullish Marubozu", "LONG"))
        if b0 > 0 and lw0 >= 2.0 * b0 and uw0 <= 0.4 * b0 and _trend_is_down(work, i):
            found.append(("Hammer", "LONG"))
        if b0 > 0 and uw0 >= 2.0 * b0 and lw0 <= 0.4 * b0 and _trend_is_down(work, i):
            found.append(("Inverted Hammer", "LONG"))
        if _is_doji(c0) and lw0 >= 0.6 * r0 and uw0 <= 0.15 * r0 and _trend_is_down(work, i):
            found.append(("Dragonfly Doji", "LONG"))
        if c2["is_red"] and b2 >= 0.4 * r2 and b1 <= 0.35 * b2 and c0["is_green"] and c0["Close"] > (c2["Open"] + c2["Close"]) / 2.0:
            if c1["High"] < min(c2["Low"], c0["Low"]):
                found.append(("Bullish Abandoned Baby", "LONG"))
            else:
                found.append(("Morning Star", "LONG"))
        if c2["is_green"] and c1["is_green"] and c0["is_green"] and b2 > 0.45 * r2 and b1 > 0.45 * r1 and b0 > 0.45 * r0:
            if c0["Close"] > c1["Close"] > c2["Close"] and c1["Open"] >= c2["Open"] and c0["Open"] >= c1["Open"]:
                found.append(("Three White Soldiers", "LONG"))

        # --- Bearish Patterns ---
        if c1["is_green"] and c0["is_red"] and c0["Open"] >= c1["Close"] and c0["Close"] <= c1["Open"] and b0 >= 1.5 * max(b1, 1e-6):
            found.append(("Bearish Engulfing", "SHORT"))
        if c0["is_red"] and b0 >= 0.75 * r0 and lw0 <= 0.15 * r0:
            found.append(("Bearish Marubozu", "SHORT"))
        if b0 > 0 and uw0 >= 2.0 * b0 and lw0 <= 0.4 * b0 and _trend_is_up(work, i):
            found.append(("Shooting Star", "SHORT"))
        if c2["is_green"] and b2 >= 0.4 * r2 and b1 <= 0.35 * b2 and c0["is_red"] and c0["Close"] < (c2["Open"] + c2["Close"]) / 2.0:
            if c1["Low"] > max(c2["High"], c0["High"]):
                found.append(("Bearish Abandoned Baby", "SHORT"))
            else:
                found.append(("Evening Star", "SHORT"))
        if c2["is_green"] and b2 >= 0.4 * r2 and _is_doji(c1) and c0["is_red"] and c0["Close"] < c1["Low"]:
            found.append(("Bearish Doji Star", "SHORT"))
        if c2["is_red"] and c1["is_red"] and c0["is_red"] and b2 > 0.45 * r2 and b1 > 0.45 * r1 and b0 > 0.45 * r0:
            if c0["Close"] < c1["Close"] < c2["Close"] and c1["Open"] <= c2["Open"] and c0["Open"] <= c1["Open"]:
                found.append(("Three Black Crows", "SHORT"))

        for pattern_name, bias in found:
            hits.append({
                "timestamp": ts,
                "pattern": pattern_name,
                "bias": bias,
                "vol_ratio": round(vol_ratio, 2),
                "open": round(float(c0["Open"]), 2),
                "high": round(float(c0["High"]), 2),
                "low": round(float(c0["Low"]), 2),
                "close": round(float(c0["Close"]), 2),
            })

    return hits


def export_report(
    out_path: str,
    title: str,
    rows: list[dict[str, Any]],
    notes: list[str] | None = None,
) -> str:
    """Export structured scan/audit rows to `.csv` or `.md` Markdown report."""
    parent = os.path.dirname(os.path.abspath(out_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    df = pd.DataFrame(rows)
    if out_path.lower().endswith(".csv"):
        df.to_csv(out_path, index=False)
        return out_path

    lines = [f"# {title}", ""]
    if notes:
        for note in notes:
            lines.append(f"- {note}")
        lines.append("")
    if df.empty:
        lines.append("_No qualifying rows found._")
    else:
        headers = [str(c) for c in df.columns]
        lines.append("| " + " | ".join(headers) + " |")
        lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
        for _, row in df.iterrows():
            vals = [str(row[c]).replace("|", "/") if pd.notna(row[c]) else "-" for c in df.columns]
            lines.append("| " + " | ".join(vals) + " |")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return out_path
