"""Unit tests for fundamental scorecard, candlesticks, intraday VWAP/levels, and MF math."""

import os
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from common import detect_candlestick_patterns, export_report, normalize_nse_ticker, safe_cagr
from fundamental_scan import compute_scorecard
from intraday_scan import compute_session_vwap, evaluate_intraday_df
from mf_analyzer import calculate_portfolio_overlap, compute_max_drawdown, compute_rolling_returns


class SkillMathTests(unittest.TestCase):
    def test_normalize_ticker(self):
        self.assertEqual(normalize_nse_ticker("tcs"), "TCS.NS")
        self.assertEqual(normalize_nse_ticker("POLYCAB.NS"), "POLYCAB.NS")
        self.assertEqual(normalize_nse_ticker("^NSEI"), "^NSEI")

    def test_safe_cagr(self):
        self.assertAlmostEqual(safe_cagr([100.0, 121.0]), 21.0, places=2)
        self.assertIsNone(safe_cagr([100.0]))
        self.assertIsNone(safe_cagr([-50.0, 100.0]))

    def test_scorecard_non_financial_pass(self):
        metrics = {
            "is_financial": False,
            "sales_cagr": 20.0,
            "sales_1y": 25.0,
            "pat_cagr": 22.0,
            "pat_1y": 30.0,
            "opm_1y": 26.0,
            "opm_avg": 23.0,
            "opm_floor": 10.0,
            "roe_1y": 24.0,
            "roe_avg": 21.0,
            "roce_1y": 30.0,
            "roce_avg": 27.0,
            "de": 0.1,
            "cr": 2.4,
            "int_cov": 50.0,
            "rel_pe": 1.1,
            "roa_1y": 15.0,
            "roa_avg": 13.0,
            "roa_min": 8.0,
            "prom_pct": 55.0,
            "public_pct": 12.0,
            "annual": [
                {"rev_cr": 1000, "pat_cr": 150, "opm": 22, "npm": 15, "ret_cr": 500, "debt_cr": 100, "ocf_cr": 140, "ocf_pct": 14, "ddays": 60, "roce": 25, "roe": 20},
                {"rev_cr": 1500, "pat_cr": 240, "opm": 26, "npm": 16, "ret_cr": 800, "debt_cr": 50, "ocf_cr": 250, "ocf_pct": 16.7, "ddays": 50, "roce": 30, "roe": 24},
            ],
            "quarterly": [
                {"rev_cr": 300, "opm": 24}, {"rev_cr": 320, "opm": 24},
                {"rev_cr": 340, "opm": 25}, {"rev_cr": 360, "opm": 25},
                {"rev_cr": 410, "opm": 26},
            ],
        }
        res = compute_scorecard(metrics)
        self.assertTrue(res["stage1_pass"])
        self.assertEqual(res["stage1_score"], 10.0)
        self.assertGreaterEqual(res["stage2_score"], 9.5)
        self.assertGreaterEqual(res["total_score"], 19.5)

    def test_bullish_engulfing_and_intraday_eval(self):
        dates = pd.date_range("2026-12-04 09:15", periods=25, freq="5min", tz="Asia/Kolkata")
        opens = np.full(25, 100.0)
        highs = np.full(25, 101.0)
        lows = np.full(25, 99.5)
        closes = np.full(25, 100.2)
        vols = np.full(25, 10000.0)

        opens[23], highs[23], lows[23], closes[23] = 102.0, 102.2, 101.0, 101.2
        opens[24], highs[24], lows[24], closes[24], vols[24] = 101.0, 104.0, 100.8, 103.8, 25000.0

        df = pd.DataFrame({"Open": opens, "High": highs, "Low": lows, "Close": closes, "Volume": vols}, index=dates)
        pats = detect_candlestick_patterns(df, lookback=2, require_volume=True, min_vol_ratio=1.2)
        self.assertTrue(any(p["pattern"] == "Bullish Engulfing" and p["bias"] == "LONG" for p in pats))

        vwap = compute_session_vwap(df)
        self.assertGreater(float(vwap.iloc[-1]), 100.0)

        res = evaluate_intraday_df("TEST.NS", df, interval="5m", capital=100000.0, risk_pct=1.0, min_rvol=1.2)
        self.assertIsNotNone(res)
        self.assertEqual(res["bias"], "LONG")
        self.assertGreater(res["target_1_2rr"], res["entry"])
        self.assertGreater(res["entry"], res["stop_loss"])
        self.assertGreater(res["suggested_qty"], 0)

        # Illiquid turnover / penny stock gate should filter out sub-min_price or thin tickers
        low_liq = df.copy()
        low_liq["Volume"] = 100.0
        self.assertIsNone(evaluate_intraday_df("ILLIQ.NS", low_liq, min_price=50.0, min_turnover_cr=2.0))
        self.assertIsNone(evaluate_intraday_df("PENNY.NS", df, min_price=500.0, min_turnover_cr=2.0))

    def test_mf_overlap_and_rolling_returns(self):
        holdings = {
            "Fund X": {"HDFC Bank Ltd.": 8.0, "ICICI Bank Ltd": 6.0, "TCS Ltd": 5.0},
            "Fund Y": {"HDFCBANK": 7.0, "ICICI BANK LIMITED": 4.0, "Infosys Ltd": 6.0},
        }
        res = calculate_portfolio_overlap(holdings)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["overlap_pct"], 11.0)
        self.assertEqual(res[0]["common_stock_count"], 2)
        self.assertIn("HIGH DIVERSIFICATION", res[0]["verdict"])

        idx = pd.date_range("2020-01-01", periods=1500, freq="D")
        nav = pd.Series(100.0 * (1.0004 ** np.arange(1500)), index=idx)
        roll_1y = compute_rolling_returns(nav, 1)
        self.assertFalse(roll_1y.empty)
        self.assertLess(abs(float(roll_1y.mean()) - 15.72), 0.5)
        self.assertEqual(compute_max_drawdown(nav), 0.0)

    def test_export_report_md_and_csv(self):
        rows = [{"Ticker": "LUPIN.NS", "Score": 18.5, "MoS_pct": 42.0}]
        with tempfile.TemporaryDirectory() as tmp:
            md_path = os.path.join(tmp, "out.md")
            csv_path = os.path.join(tmp, "out.csv")
            export_report(md_path, "Sample Report", rows, ["Note 1"])
            export_report(csv_path, "Sample Report", rows)
            with open(md_path, "r", encoding="utf-8") as fh:
                md_text = fh.read()
            with open(csv_path, "r", encoding="utf-8") as fh:
                csv_text = fh.read()
            self.assertIn("# Sample Report", md_text)
            self.assertIn("LUPIN.NS", md_text)
            self.assertIn("Ticker,Score,MoS_pct", csv_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
