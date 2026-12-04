"""Indian Mutual Fund Analyzer, Rolling Return / Risk Engine & Overlap Calculator (Mode C)."""

from __future__ import annotations

import argparse
from itertools import combinations
import json
import re
import sys
from typing import Any

import numpy as np
import pandas as pd
import requests
import yfinance as yf

from common import export_report

MFAPI_BASE = "https://api.mfapi.in/mf"


def search_schemes(query: str, direct_only: bool = False, limit: int = 15) -> list[dict[str, Any]]:
    """Search Indian mutual fund schemes on mfapi.in."""
    resp = requests.get(f"{MFAPI_BASE}/search", params={"q": query}, timeout=15)
    resp.raise_for_status()
    items = resp.json() or []
    if direct_only:
        items = [x for x in items if "direct" in x.get("schemeName", "").lower() and "growth" in x.get("schemeName", "").lower()]
    else:
        # Prioritize Direct Growth first in display order
        items.sort(
            key=lambda x: (
                "direct" in x.get("schemeName", "").lower(),
                "growth" in x.get("schemeName", "").lower(),
            ),
            reverse=True,
        )
    return items[:limit]


def fetch_nav_history(scheme_code: str | int) -> tuple[dict[str, Any], pd.DataFrame]:
    """Fetch scheme metadata and chronological daily NAV dataframe from mfapi.in."""
    resp = requests.get(f"{MFAPI_BASE}/{scheme_code}", timeout=20)
    resp.raise_for_status()
    payload = resp.json()
    meta = payload.get("meta", {})
    rows = payload.get("data", [])
    if not rows:
        return meta, pd.DataFrame(columns=["date", "nav"])
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df.dropna(subset=["date", "nav"]).sort_values("date").drop_duplicates(subset=["date"]).reset_index(drop=True)
    return meta, df


def _trailing_cagr(series: pd.Series, years: int) -> float | None:
    """Compute exact calendar-year trailing CAGR (%) from a DatetimeIndex series."""
    if series.empty:
        return None
    end_date = series.index[-1]
    target_start = end_date - pd.DateOffset(years=years)
    if series.index[0] > target_start + pd.Timedelta(days=15):
        return None
    pos = series.index.searchsorted(target_start, side="left")
    pos = min(max(pos, 0), len(series) - 1)
    start_val = float(series.iloc[pos])
    end_val = float(series.iloc[-1])
    actual_years = (end_date - series.index[pos]).days / 365.25
    if start_val <= 0 or end_val <= 0 or actual_years < 0.5:
        return None
    if years == 1:
        return round((end_val / start_val - 1.0) * 100.0, 2)
    return round(((end_val / start_val) ** (1.0 / actual_years) - 1.0) * 100.0, 2)


def compute_rolling_returns(series: pd.Series, years: int) -> pd.Series:
    """Compute daily calendar-aligned rolling CAGR (%) series."""
    if series.empty:
        return pd.Series(dtype=float)
    target_days = int(round(years * 365.25))
    dates = series.index
    vals = series.values
    rolling_vals: list[float] = []
    rolling_dates: list[pd.Timestamp] = []

    for idx, cur_dt in enumerate(dates):
        lookback_dt = cur_dt - pd.Timedelta(days=target_days)
        if lookback_dt < dates[0]:
            continue
        prev_idx = int(dates.searchsorted(lookback_dt, side="left"))
        if prev_idx >= idx:
            continue
        actual_yrs = (cur_dt - dates[prev_idx]).days / 365.25
        start_v, end_v = float(vals[prev_idx]), float(vals[idx])
        if start_v <= 0 or end_v <= 0 or actual_yrs < years * 0.9:
            continue
        cagr = ((end_v / start_v) ** (1.0 / actual_yrs) - 1.0) * 100.0
        rolling_vals.append(cagr)
        rolling_dates.append(cur_dt)

    return pd.Series(rolling_vals, index=pd.DatetimeIndex(rolling_dates))


def compute_max_drawdown(series: pd.Series) -> float | None:
    """Compute maximum peak-to-trough drawdown (%) on a price/NAV series."""
    if series.empty:
        return None
    peak = series.cummax()
    dd = (series / peak - 1.0) * 100.0
    return round(float(dd.min()), 2)


def _fetch_benchmark_series(symbol: str, start_date: pd.Timestamp) -> pd.Series:
    """Fetch benchmark daily Close series via yfinance starting before fund inception."""
    hist = yf.Ticker(symbol).history(start=(start_date - pd.Timedelta(days=10)).strftime("%Y-%m-%d"))
    if hist is None or hist.empty:
        return pd.Series(dtype=float)
    s = hist["Close"].copy()
    if s.index.tz is not None:
        s.index = s.index.tz_localize(None)
    return s.sort_index().dropna()


def analyze_fund(scheme_code: str | int, benchmark_symbol: str = "^NSEI", rf_pct: float = 6.5) -> dict[str, Any]:
    """Compute CAGRs, rolling return stats, Sharpe, Sortino, Alpha, Beta, and Max Drawdown."""
    meta, df = fetch_nav_history(scheme_code)
    if df.empty:
        return {"scheme_code": scheme_code, "error": "No NAV history found"}

    nav_s = df.set_index("date")["nav"]
    bench_s = _fetch_benchmark_series(benchmark_symbol, nav_s.index[0])

    # Trailing CAGRs
    cagr_1y = _trailing_cagr(nav_s, 1)
    cagr_3y = _trailing_cagr(nav_s, 3)
    cagr_5y = _trailing_cagr(nav_s, 5)
    cagr_10y = _trailing_cagr(nav_s, 10)

    # Daily aligned returns (last 3 years for risk ratios, fallback to full history if younger)
    cutoff_3y = nav_s.index[-1] - pd.DateOffset(years=3)
    nav_recent = nav_s[nav_s.index >= cutoff_3y] if nav_s.index[0] < cutoff_3y else nav_s
    ret_f = nav_recent.pct_change().dropna()

    ann_vol = round(float(ret_f.std(ddof=1) * np.sqrt(252) * 100.0), 2) if len(ret_f) > 20 else None
    ann_ret = float((nav_recent.iloc[-1] / nav_recent.iloc[0]) ** (365.25 / max((nav_recent.index[-1] - nav_recent.index[0]).days, 1)) - 1.0) * 100.0
    sharpe = round((ann_ret - rf_pct) / ann_vol, 2) if (ann_vol and ann_vol > 0) else None

    downside = ret_f[ret_f < (rf_pct / 100.0 / 252.0)]
    down_dev = float(np.sqrt(np.mean((downside - (rf_pct / 100.0 / 252.0)) ** 2)) * np.sqrt(252) * 100.0) if len(downside) > 5 else None
    sortino = round((ann_ret - rf_pct) / down_dev, 2) if (down_dev and down_dev > 0) else None

    alpha = beta = down_capture = None
    roll_3y_beat_pct = roll_1y_beat_pct = None
    if not bench_s.empty:
        aligned = pd.concat([nav_recent.rename("fund"), bench_s.rename("bench")], axis=1, sort=True).dropna()
        if len(aligned) > 60:
            r_df = aligned.pct_change().dropna()
            cov = np.cov(r_df["fund"], r_df["bench"])
            var_b = cov[1, 1]
            if var_b > 0:
                beta_val = cov[0, 1] / var_b
                beta = round(float(beta_val), 2)
                mean_f = float(r_df["fund"].mean() * 252 * 100)
                mean_b = float(r_df["bench"].mean() * 252 * 100)
                alpha = round(mean_f - (rf_pct + beta_val * (mean_b - rf_pct)), 2)

            down_days = r_df[r_df["bench"] < 0]
            if not down_days.empty and down_days["bench"].mean() != 0:
                down_capture = round(float((down_days["fund"].mean() / down_days["bench"].mean()) * 100.0), 1)

    # Rolling 1Y & 3Y returns
    roll_1y = compute_rolling_returns(nav_s, 1)
    roll_3y = compute_rolling_returns(nav_s, 3)
    if not bench_s.empty:
        b_roll_1y = compute_rolling_returns(bench_s, 1)
        b_roll_3y = compute_rolling_returns(bench_s, 3)
        j1 = pd.concat([roll_1y.rename("f"), b_roll_1y.rename("b")], axis=1, sort=True).dropna()
        j3 = pd.concat([roll_3y.rename("f"), b_roll_3y.rename("b")], axis=1, sort=True).dropna()
        if not j1.empty:
            roll_1y_beat_pct = round(float((j1["f"] > j1["b"]).mean() * 100.0), 1)
        if not j3.empty:
            roll_3y_beat_pct = round(float((j3["f"] > j3["b"]).mean() * 100.0), 1)

    return {
        "scheme_code": str(meta.get("scheme_code", scheme_code)),
        "scheme_name": meta.get("scheme_name", str(scheme_code)),
        "fund_house": meta.get("fund_house", ""),
        "category": meta.get("scheme_category", ""),
        "latest_date": str(nav_s.index[-1])[:10],
        "latest_nav": round(float(nav_s.iloc[-1]), 2),
        "history_years": round((nav_s.index[-1] - nav_s.index[0]).days / 365.25, 1),
        "cagr_1y": cagr_1y,
        "cagr_3y": cagr_3y,
        "cagr_5y": cagr_5y,
        "cagr_10y": cagr_10y,
        "rolling_1y_mean": round(float(roll_1y.mean()), 2) if not roll_1y.empty else None,
        "rolling_1y_min": round(float(roll_1y.min()), 2) if not roll_1y.empty else None,
        "rolling_1y_beat_pct": roll_1y_beat_pct,
        "rolling_3y_mean": round(float(roll_3y.mean()), 2) if not roll_3y.empty else None,
        "rolling_3y_min": round(float(roll_3y.min()), 2) if not roll_3y.empty else None,
        "rolling_3y_max": round(float(roll_3y.max()), 2) if not roll_3y.empty else None,
        "rolling_3y_beat_pct": roll_3y_beat_pct,
        "volatility_pct": ann_vol,
        "sharpe": sharpe,
        "sortino": sortino,
        "alpha": alpha,
        "beta": beta,
        "down_capture_pct": down_capture,
        "max_drawdown_pct": compute_max_drawdown(nav_s),
    }


def _clean_stock_key(name: str) -> str:
    """Normalize company names/tickers for accurate cross-fund overlap matching."""
    text = re.sub(r"[^A-Z0-9 ]", " ", name.upper())
    stop = {"LTD", "LIMITED", "INDIA", "THE", "OF", "AND", "CO", "CORP", "CORPORATION", "ENTERPRISES", "INDUSTRIES", "PVT", "NS", "BO"}
    tokens = [tok for tok in text.split() if tok not in stop]
    return "".join(tokens)


def calculate_portfolio_overlap(holdings_map: dict[str, dict[str, float]]) -> list[dict[str, Any]]:
    """Compute pairwise weighted equity overlap % across two or more mutual funds."""
    normalized: dict[str, dict[str, tuple[str, float]]] = {}
    for fund_name, stock_weights in holdings_map.items():
        norm_dict: dict[str, tuple[str, float]] = {}
        for raw_stock, weight in stock_weights.items():
            key = _clean_stock_key(raw_stock)
            if not key:
                continue
            prev_label, prev_w = norm_dict.get(key, (raw_stock, 0.0))
            norm_dict[key] = (prev_label, prev_w + float(weight))
        normalized[fund_name] = norm_dict

    results: list[dict[str, Any]] = []
    for fund_a, fund_b in combinations(normalized.keys(), 2):
        map_a, map_b = normalized[fund_a], normalized[fund_b]
        common_keys = set(map_a.keys()) & set(map_b.keys())
        common_stocks = []
        overlap_sum = 0.0
        for key in sorted(common_keys):
            lbl_a, wa = map_a[key]
            _, wb = map_b[key]
            shared = min(wa, wb)
            overlap_sum += shared
            common_stocks.append({"stock": lbl_a, "weight_a": round(wa, 2), "weight_b": round(wb, 2), "overlap_contrib": round(shared, 2)})

        common_stocks.sort(key=lambda x: x["overlap_contrib"], reverse=True)
        overlap_pct = round(overlap_sum, 2)
        if overlap_pct < 20.0:
            verdict = "HIGH DIVERSIFICATION (Complementary)"
        elif overlap_pct <= 35.0:
            verdict = "MODERATE OVERLAP (Acceptable if styles differ)"
        else:
            verdict = "REDUNDANT DUPLICATION (Avoid adding both; consolidate)"

        results.append({
            "fund_a": fund_a,
            "fund_b": fund_b,
            "overlap_pct": overlap_pct,
            "common_stock_count": len(common_stocks),
            "verdict": verdict,
            "top_common_stocks": common_stocks[:10],
        })
    return results


def get_market_deployment_context(benchmark_symbol: str = "^NSEI") -> dict[str, Any]:
    """Check Nifty 50 drawdown vs 52W High and 200-DMA to guide SIP vs STP vs Lumpsum."""
    try:
        hist = yf.Ticker(benchmark_symbol).history(period="1y")
        if hist.empty:
            return {}
        cmp = float(hist["Close"].iloc[-1])
        high_52w = float(hist["High"].max())
        sma200 = float(hist["Close"].rolling(200, min_periods=50).mean().iloc[-1])
        dd_from_peak = round((cmp / high_52w - 1.0) * 100.0, 2)
        vs_sma200 = round((cmp / sma200 - 1.0) * 100.0, 2)
        return {
            "benchmark": benchmark_symbol,
            "level": round(cmp, 2),
            "52w_high": round(high_52w, 2),
            "drawdown_from_peak_pct": dd_from_peak,
            "vs_200dma_pct": vs_sma200,
        }
    except Exception:
        return {}


def main() -> int:
    """CLI entrypoint for MF search, quantitative NAV/risk analysis, and overlap computation."""
    parser = argparse.ArgumentParser(description="Indian Mutual Fund Analyzer & Overlap Engine")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_search = sub.add_parser("search", help="Search mfapi.in scheme codes by name")
    p_search.add_argument("query", type=str, help="Fund name search string")
    p_search.add_argument("--direct-only", action="store_true", help="Return Direct Growth plans only")
    p_search.add_argument("--limit", type=int, default=12)

    p_analyze = sub.add_parser("analyze", help="Compare 1-5 funds on CAGR, rolling returns & risk ratios")
    p_analyze.add_argument("--codes", nargs="+", required=True, help="Scheme codes (from `search`)")
    p_analyze.add_argument("--benchmark", type=str, default="^NSEI", help="Yahoo benchmark ticker (default ^NSEI)")
    p_analyze.add_argument("--rf", type=float, default=6.5, help="Risk-free rate pct (default 6.5)")
    p_analyze.add_argument("--out", type=str, default=None, help="Export comparison table to .md or .csv")
    p_analyze.add_argument("--json", action="store_true")

    p_overlap = sub.add_parser("overlap", help="Calculate pairwise equity overlap pct across funds")
    p_overlap.add_argument("--json", dest="json_str", type=str, help="JSON mapping {fund: {stock: weight}}")
    p_overlap.add_argument("--file", type=str, help="Path to JSON file mapping {fund: {stock: weight}}")
    p_overlap.add_argument("--stdin", action="store_true", help="Read JSON mapping from stdin")
    p_overlap.add_argument("--out", type=str, default=None, help="Export overlap summary to .md or .csv")

    args = parser.parse_args()

    if args.cmd == "search":
        hits = search_schemes(args.query, direct_only=args.direct_only, limit=args.limit)
        for h in hits:
            print(f"{h['schemeCode']} | {h['schemeName']}")
        return 0

    if args.cmd == "analyze":
        funds = [analyze_fund(code, benchmark_symbol=args.benchmark, rf_pct=args.rf) for code in args.codes]
        mkt = get_market_deployment_context(args.benchmark)
        if args.out:
            export_rows = [f for f in funds if "error" not in f]
            notes = [f"Benchmark ({mkt.get('benchmark')}): {mkt.get('level')} | Drawdown from 52W High: {mkt.get('drawdown_from_peak_pct')}% | vs 200-DMA: {mkt.get('vs_200dma_pct'):+.2f}%"] if mkt else None
            export_report(args.out, "Indian Mutual Fund Quantitative Comparison", export_rows, notes)
        if args.json:
            print(json.dumps({"market_context": mkt, "funds": funds}, indent=2))
            return 0
        if mkt:
            print(f"Benchmark ({mkt.get('benchmark')}): {mkt.get('level')} | Drawdown from 52W High: {mkt.get('drawdown_from_peak_pct')}% | vs 200-DMA: {mkt.get('vs_200dma_pct'):+.2f}%")
        print("=" * 124)
        for f in funds:
            if "error" in f:
                print(f"{f['scheme_code']}: {f['error']}")
                continue
            print(f"{f['scheme_name']} ({f['scheme_code']}) | {f['category']} | NAV: Rs {f['latest_nav']} ({f['latest_date']}) | History: {f['history_years']}y")
            print(
                f"  Trailing CAGR -> 1Y:{f['cagr_1y']}% | 3Y:{f['cagr_3y']}% | 5Y:{f['cagr_5y']}% | 10Y:{f['cagr_10y']}%"
            )
            print(
                f"  Rolling 3Y    -> Mean:{f['rolling_3y_mean']}% | Min:{f['rolling_3y_min']}% | Max:{f['rolling_3y_max']}% | "
                f"Beat Benchmark: {f['rolling_3y_beat_pct']}% (1Y Beat: {f['rolling_1y_beat_pct']}%)"
            )
            print(
                f"  Risk Ratios   -> Alpha:{f['alpha']}% | Beta:{f['beta']} | Sharpe:{f['sharpe']} | Sortino:{f['sortino']} | "
                f"Vol:{f['volatility_pct']}% | DownCapture:{f['down_capture_pct']}% | MaxDD:{f['max_drawdown_pct']}%"
            )
            print("-" * 124)
        print("Reminder: Fetch Direct Plan TER (%), AUM, Turnover %, & Top Holdings via web search, then pass holdings to `overlap`.")
        return 0

    if args.cmd == "overlap":
        raw_text = args.json_str
        if args.file:
            with open(args.file, "r", encoding="utf-8") as fh:
                raw_text = fh.read()
        elif args.stdin:
            raw_text = sys.stdin.read()
        if not raw_text:
            print("Provide --json, --file, or --stdin with {fund_name: {stock: weight_pct}}", file=sys.stderr)
            return 1
        data = json.loads(raw_text)
        res = calculate_portfolio_overlap(data)
        if args.out:
            rows = [{
                "Fund_A": r["fund_a"], "Fund_B": r["fund_b"],
                "Overlap_pct": r["overlap_pct"], "Common_Stocks": r["common_stock_count"],
                "Verdict": r["verdict"],
                "Top_Shared": ", ".join(f"{s['stock']} ({s['overlap_contrib']}%)" for s in r["top_common_stocks"][:5]),
            } for r in res]
            export_report(args.out, "Mutual Fund Portfolio Overlap Report", rows)
        print(json.dumps(res, indent=2))
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
