"""Tests for the Larry Williams DEV round (ADR 0117). Needs numpy and pandas."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import williams_lw_dev as lw  # noqa: E402

BD = lw.BD
NS = len(lw.fs.SYMBOLS)


def make_seg(n_days=10, price=100.0):
    nb = n_days * BD
    arr = {c: np.full((nb, NS), price) for c in ("open", "high", "low", "close")}
    arr["qv"] = np.full((nb, NS), 1e7)
    ts = np.arange(-1, n_days * 3 + 2, dtype=np.int64) * 8 * 3_600_000
    fund = [(ts, np.full(len(ts), 0.0001), np.full(len(ts), 8.0)) for _ in range(NS)]
    seg = {"T0": 0, "n_days": n_days, "nb": nb, "arr": arr, "fund": fund, "start_bar": BD}
    ctx = {"qf": arr["qv"], "q30": arr["qv"], "fns": {"one": lambda r, b, q, e: 0.001, "maxp": 1.0},
           "cnt": {"participation_over_max": 0}}
    return seg, ctx


class WilliamsLwTest(unittest.TestCase):
    def test_prereg_matches_the_code(self):
        p = json.loads(lw.PREREG.read_text())
        self.assertTrue(p["written_before_any_result"])
        self.assertEqual(p["n_trials"], len(lw.CONFIGS))
        self.assertEqual(p["context_id"], lw.CONTEXT_ID)
        self.assertEqual(sorted(p["trials"]), sorted(lw.CONFIGS))

    def test_daily_ohlc_missing_bar_is_nan(self):
        seg, _ = make_seg(3)
        seg["arr"]["high"][BD + 5, 0] = np.nan
        dy = lw.daily_ohlc(seg["arr"], 3)
        self.assertTrue(np.isnan(dy["H"][1, 0]))
        self.assertFalse(dy["ok"][1, 0])
        self.assertTrue(dy["ok"][1, 1])

    def test_vbo_level_and_fill(self):
        seg, ctx = make_seg(4)
        a = seg["arr"]
        a["high"][BD:2 * BD, 0] = 104.0  # day 1 range 4 (low 100)
        a["high"][2 * BD + 10, 0] = 103.0  # day 2: level 100 + 0.5 * 4 = 102
        a["open"][3 * BD, 0] = 101.0  # exit at the open of day 3
        ctx["daily"] = lw.daily_ohlc(a, 4)
        st = lw.setups("LW1_VBO_LONG_K05", ctx["daily"], 2, 0)
        self.assertAlmostEqual(st[0], 102.0)
        res = lw.simulate("LW1_VBO_LONG_K05", seg, ctx)
        t = [x for x in res["trades"] if x["k"] == 0]
        self.assertEqual(len(t), 1)
        self.assertEqual(t[0]["e"], 2 * BD + 10)
        self.assertEqual(t[0]["x"], 3 * BD)
        # gross = 101/102 - 1 minus the settlements paid inside the hold
        self.assertLess(t[0]["gross"], 101 / 102 - 1 + 1e-12)

    def test_stop_in_entry_bar_is_worst_case(self):
        seg, ctx = make_seg(9)
        a = seg["arr"]
        a["low"][:, 0] = 101.5
        t = lw.run_trade(seg, ctx, 0, 1.0, 2 * BD + 3, 102.0, 101.0, "bailout", 2)
        self.assertEqual(t["exit"], "time")
        a["low"][2 * BD + 3, 0] = 100.5
        t = lw.run_trade(seg, ctx, 0, 1.0, 2 * BD + 3, 102.0, 101.0, "bailout", 2)
        self.assertEqual(t["exit"], "stop")
        self.assertEqual(t["x"], 2 * BD + 3)

    def test_bailout_first_profitable_open(self):
        seg, ctx = make_seg(9)
        a = seg["arr"]
        a["open"][4 * BD, 0] = 100.5  # entry 100.2 on day 2, day 3 open 100 (loss), day 4 open 100.5
        t = lw.run_trade(seg, ctx, 0, 1.0, 2 * BD + 1, 100.2, None, "bailout", 2)
        self.assertEqual(t["exit"], "bailout")
        self.assertEqual(t["x"], 4 * BD)
        t = lw.run_trade(seg, ctx, 1, 1.0, 2 * BD + 1, 100.2, None, "bailout", 2)
        self.assertEqual(t["exit"], "time")
        self.assertEqual(t["x"], (2 + lw.MAX_DAYS) * BD)

    def test_missing_bar_in_hold_is_invalid_not_zero(self):
        seg, ctx = make_seg(6)
        seg["arr"]["low"][2 * BD + 20, 0] = np.nan
        t = lw.run_trade(seg, ctx, 0, 1.0, 2 * BD + 3, 102.0, 90.0, "next_open", 2)
        self.assertIsInstance(t, tuple)
        self.assertEqual(t[0], "INVALID")

    def test_funding_gap_is_invalid(self):
        seg, ctx = make_seg(6)
        ts, r, iv = seg["fund"][0]
        keep = ts != 7 * 8 * 3_600_000
        seg["fund"][0] = (ts[keep], r[keep], iv[keep])
        self.assertFalse(lw.funding_ok(seg["fund"][0], 2 * lw.bu.DAY_MS + 1, 3 * lw.bu.DAY_MS))
        self.assertTrue(lw.funding_ok(seg["fund"][1], 2 * lw.bu.DAY_MS + 1, 3 * lw.bu.DAY_MS))

    def test_smash_day(self):
        seg, ctx = make_seg(5)
        a = seg["arr"]
        a["low"][BD:2 * BD, 0] = 99.0          # day 1 low 99
        a["close"][3 * BD - 1, 0] = 98.0       # day 2 closes below day 1 low
        a["low"][2 * BD:3 * BD, 0] = 97.0
        a["high"][2 * BD:3 * BD, 0] = 101.0
        ctx["daily"] = lw.daily_ohlc(a, 5)
        lv, sv, ls, ss, mode = lw.setups("LW4_SMASH_DAY", ctx["daily"], 3, 0)
        self.assertEqual(lv, 101.0)
        self.assertEqual(ls, ("abs", 97.0))
        self.assertIsNone(sv)

    def test_month_end_days(self):
        seg = {"T0": lw.bu.ms("2021-01-28"), "n_days": 10}
        me = lw.month_end_days(seg)
        self.assertEqual(me, [(3, 7)])  # Jan 31 -> Feb 4


if __name__ == "__main__":
    unittest.main()
