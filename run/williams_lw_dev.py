#!/usr/bin/env python3
"""Larry Williams day-trade rules on 15m bars, DEV only (ADR 0117).

Runs exactly the 5 trials of
``run/audit/evidence_williams_20261205/prereg_williams_lw_v1.json`` (committed
before any result): LW1 volatility breakout long (open + 0.5 x prior range,
exit next open), LW2 two-sided breakout with 1R stop and bailout exit, LW3
greatest swing value (180%), LW4 smash day reversal, LW5 month-end long.

Stop-entry fills at the trigger (or the bar open on a gap through it), stops
are checked on 15m highs/lows from the entry bar on (worst case inside the
entry bar), bailout = first profitable daily open, time exit at D+5.  Cost
rows, segments and the decision rule are the ADR 0045 ones
(``fast_short_dev``); missing bars / funding gaps make the affected days NaN
(ADR 0116), never zero.

    python3 run/williams_lw_dev.py --data-dir <dir with klines/ and funding/>
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "discovery"))
import broad_universe_dev as bu  # noqa: E402
import fast_short_dev as fs  # noqa: E402
import research_data_integrity as rdi  # noqa: E402
from engine_lib import deflated_sharpe, expected_max_sr  # noqa: E402

VERSION = "williams-lw-dev-v1"
EVID = HERE / "audit" / "evidence_williams_20261205"
PREREG = EVID / "prereg_williams_lw_v1.json"
TRIALS = HERE / "audit" / "dev_search_trials.jsonl"
CONTEXT_ID = "ALT15-15m-williams-lw-v1"
CONFIGS = ["LW1_VBO_LONG_K05", "LW2_VBO_BOTH_K05_BAILOUT", "LW3_GSV_180", "LW4_SMASH_DAY", "LW5_MONTH_END_LONG"]
BD = fs.BARS_DAY
BAR_MS = fs.BAR_MS
K_VBO, K_GSV, STOP_R, MAX_DAYS = 0.5, 1.8, 1.0, 5
FUND_TOL_MS = 5 * 60_000


# ---------------------------------------------------------------- data

def load_segment(data: Path, seg: str) -> dict:
    """fast_short_dev.load_segment plus high/low and raw funding with declared interval."""
    lo_s, hi_s, first = fs.SEGMENTS[seg]
    t0, t1 = bu.ms(lo_s), bu.ms(hi_s) + bu.DAY_MS - 1
    bu.assert_allowed(t0, t1)
    n_days = int(round((t1 + 1 - t0) / bu.DAY_MS))
    nb = n_days * BD
    ns = len(fs.SYMBOLS)
    arr = {c: np.full((nb, ns), np.nan) for c in ("open", "high", "low", "close", "qv")}
    fund = []
    for k, sym in enumerate(fs.SYMBOLS):
        for p in sorted((data / "klines").glob(f"{sym}-15m-*.csv")):
            m0, m1 = fs.month_range(p.stem)
            if m1 <= t0 or m0 > t1:
                continue
            with p.open() as fh:
                has_header = fh.readline().startswith("open_time")
            df = pd.read_csv(p, usecols=[0, 1, 2, 3, 4, 7], header=0 if has_header else None,
                             names=["t", "open", "high", "low", "close", "qv"])
            df = df[(df["t"] >= t0) & (df["t"] <= t1)]
            idx = ((df["t"].values - t0) // BAR_MS).astype(int)
            for c in ("open", "high", "low", "close", "qv"):
                arr[c][idx, k] = df[c].values
        ts, rate, iv = [], [], []
        for p in sorted((data / "funding").glob(f"{sym}-fundingRate-*.csv")):
            m0, m1 = fs.month_range(p.stem)
            if m1 <= t0 or m0 > t1:
                continue
            for f in bu.read_rows(p):
                t = int(f[0])
                if t0 <= t <= t1:
                    ts.append(t)
                    rate.append(float(f[2]))
                    iv.append(float(f[1]) if f[1] not in ("", None) else float("nan"))
        o = np.argsort(ts, kind="stable")
        fund.append((np.array(ts, dtype=np.int64)[o], np.array(rate)[o], np.array(iv)[o]))
    return {"T0": t0, "n_days": n_days, "nb": nb, "arr": arr, "fund": fund,
            "start_bar": int(round((bu.ms(first) - t0) / bu.DAY_MS)) * BD}


def daily_ohlc(arr: dict, n_days: int) -> dict:
    """Daily O/H/L/C per symbol from 96 bars; NaN when any bar of the day is missing."""
    ns = arr["open"].shape[1]
    sh = (n_days, BD, ns)
    o, h, l, c = (arr[x].reshape(sh) for x in ("open", "high", "low", "close"))
    ok = np.isfinite(o).all(1) & np.isfinite(h).all(1) & np.isfinite(l).all(1) & np.isfinite(c).all(1)
    d = {"O": o[:, 0, :].copy(), "H": h.max(1), "L": l.min(1), "C": c[:, -1, :].copy()}
    for x in d.values():
        x[~ok] = np.nan
    d["ok"] = ok
    return d


# ---------------------------------------------------------------- setups

def setups(cfg: str, dy: dict, d: int, k: int):
    """(long level, short level, long stop dist, short stop dist, exit mode) for day d or None.

    Returns "UNKNOWN" when an input day is missing (the day is then unobserved)."""
    O, H, L, C = dy["O"][:, k], dy["H"][:, k], dy["L"][:, k], dy["C"][:, k]
    need = {"LW1_VBO_LONG_K05": 1, "LW2_VBO_BOTH_K05_BAILOUT": 1, "LW3_GSV_180": 7, "LW4_SMASH_DAY": 2}[cfg]
    if d - need < 0:
        return None
    if not all(np.isfinite(O[d - j]) for j in range(0, need + 1)) or not np.isfinite(O[d]):
        return "UNKNOWN"
    if cfg in ("LW1_VBO_LONG_K05", "LW2_VBO_BOTH_K05_BAILOUT"):
        r = H[d - 1] - L[d - 1]
        if not r > 0:
            return None
        if cfg == "LW1_VBO_LONG_K05":
            return O[d] + K_VBO * r, None, None, None, "next_open"
        return O[d] + K_VBO * r, O[d] - K_VBO * r, STOP_R * r, STOP_R * r, "bailout"
    if cfg == "LW3_GSV_180":
        w = range(d - 4, d)
        down = [H[i] - O[i] for i in w if C[i] < O[i]]
        up = [O[i] - L[i] for i in w if C[i] > O[i]]
        rng = float(np.mean([H[i] - L[i] for i in w]))
        lv = O[d] + K_GSV * float(np.mean(down)) if (down and C[d - 1] < C[d - 6]) else None
        sv = O[d] - K_GSV * float(np.mean(up)) if (up and C[d - 1] > C[d - 7]) else None
        if lv is not None and not lv > O[d]:
            lv = None
        if sv is not None and not sv < O[d]:
            sv = None
        if lv is None and sv is None or not rng > 0:
            return None
        return lv, sv, STOP_R * rng, STOP_R * rng, "bailout"
    # LW4 smash day: S = d-1
    s = d - 1
    lv = sv = ls = ss = None
    if C[s] < L[s - 1]:
        lv, ls = H[s], ("abs", L[s])
    if C[s] > H[s - 1]:
        sv, ss = L[s], ("abs", H[s])
    if lv is None and sv is None:
        return None
    return lv, sv, ls, ss, "bailout"


# ---------------------------------------------------------------- execution

def funding_ok(fk, te: int, tx: int) -> bool:
    """True when the settlements around [te, tx] have no gap longer than the declared interval."""
    ts, _, iv = fk
    if len(ts) == 0:
        return False
    a = int(np.searchsorted(ts, te, "right")) - 1
    b = int(np.searchsorted(ts, tx, "left"))
    if a < 0 or b >= len(ts):
        return False
    for j in range(a + 1, b + 1):
        h = iv[j] if np.isfinite(iv[j]) and iv[j] > 0 else 8.0
        if ts[j] - ts[j - 1] > h * 3_600_000 + FUND_TOL_MS:
            return False
    return True


def run_trade(seg, ctx, k, side, e, pe, stop, mode, d, x_fixed=None):
    """Walk 15m bars from the entry bar e. Returns a trade dict or ("INVALID", last bar)."""
    a = seg["arr"]
    op, hi, lo = a["open"][:, k], a["high"][:, k], a["low"][:, k]
    nb = seg["nb"]
    xmax = x_fixed if x_fixed is not None else (d + (1 if mode == "next_open" else MAX_DAYS)) * BD
    if xmax > nb - 1:
        return ("INVALID", nb - 1)
    px = xb = kind = None
    for b in range(e, xmax + 1):
        if not (np.isfinite(op[b]) and np.isfinite(hi[b]) and np.isfinite(lo[b])):
            return ("INVALID", xmax)
        if b > e and b % BD == 0 and x_fixed is None and mode == "bailout":
            if side * (op[b] - pe) > 0 or b == xmax:
                px, xb, kind = op[b], b, ("bailout" if b < xmax else "time")
                break
        if b == xmax:
            px, xb, kind = op[b], b, ("time" if mode == "bailout" else mode)
            break
        if stop is not None:
            if side > 0 and lo[b] <= stop:
                px, xb, kind = (stop if b == e else min(stop, op[b])), b, "stop"
                break
            if side < 0 and hi[b] >= stop:
                px, xb, kind = (stop if b == e else max(stop, op[b])), b, "stop"
                break
    te = seg["T0"] + e * BAR_MS + 1
    tx = seg["T0"] + xb * BAR_MS + (1 if kind == "stop" else 0)
    fk = seg["fund"][k]
    if not funding_ok(fk, te, tx):
        return ("INVALID", xb)
    ts, rate, _ = fk
    f = float(rate[int(np.searchsorted(ts, te, "right")):int(np.searchsorted(ts, tx, "left"))].sum())
    gross = side * (px / pe - 1.0) - side * f
    be, bx = ctx["qf"][e - 1, k], ctx["qf"][xb - 1, k]
    if not (be > 0 and bx > 0):
        return ("INVALID", xb)
    qe, qx = ctx["q30"][e - 1, k], ctx["q30"][xb - 1, k]
    qe = qe if qe > 0 else be
    qx = qx if qx > 0 else bx
    ce = {r: ctx["fns"]["one"](r, be, qe, True) for r in fs.COST_ROWS}
    cx = {r: ctx["fns"]["one"](r, bx, qx, False) for r in fs.COST_ROWS}
    if bu.ORDER_VALUE / min(be, bx) > ctx["fns"]["maxp"]:
        ctx["cnt"]["participation_over_max"] += 1
    return {"k": k, "e": e, "x": xb, "side": side, "gross": gross, "cost_e": ce, "cost_x": cx,
            "cost": {r: ce[r] + cx[r] for r in fs.COST_ROWS}, "exit": kind, "hold_bars": xb - e}


def month_end_days(seg) -> list:
    """(entry day index = last calendar day of a month, exit day index = day 4 of the next month)."""
    out = []
    for d in range(seg["n_days"]):
        t = dt.datetime.fromtimestamp((seg["T0"] + d * bu.DAY_MS) / 1000, dt.timezone.utc)
        if (t + dt.timedelta(days=1)).month != t.month:
            nxt = t + dt.timedelta(days=4)
            out.append((d, d + (nxt - t).days))
    return out


def simulate(cfg: str, seg: dict, ctx: dict) -> dict:
    a = seg["arr"]
    hi, lo, op = a["high"], a["low"], a["open"]
    dy = ctx["daily"]
    ns, n_days = len(fs.SYMBOLS), seg["n_days"]
    trades, unknown_days = [], set()
    cnt = {"participation_over_max": 0, "invalid_trades": 0, "unknown_signal_days": 0, "both_sides_same_bar": 0}
    ctx["cnt"] = cnt
    if cfg == "LW5_MONTH_END_LONG":
        for d, dx in month_end_days(seg):
            e = d * BD
            if e < seg["start_bar"]:
                continue
            for k in range(ns):
                if not np.isfinite(op[e, k]):
                    cnt["invalid_trades"] += 1
                    unknown_days.update(range(d, min(dx, n_days - 1) + 1))
                    continue
                t = run_trade(seg, ctx, k, 1.0, e, op[e, k], None, "fixed", d, x_fixed=dx * BD)
                if isinstance(t, tuple):
                    cnt["invalid_trades"] += 1
                    unknown_days.update(range(d, min(t[1] // BD, n_days - 1) + 1))
                else:
                    trades.append(t)
        return {"trades": trades, "unknown_days": unknown_days, **cnt}
    for k in range(ns):
        free = 0  # first bar at which a new entry is allowed
        for d in range(1, n_days):
            base = d * BD
            if base < seg["start_bar"] or base + BD <= free:
                continue
            st = setups(cfg, dy, d, k)
            if st is None:
                continue
            if st == "UNKNOWN":
                cnt["unknown_signal_days"] += 1
                unknown_days.add(d)
                continue
            lv, sv, ls, ss, mode = st
            entry = None
            for b in range(max(base, free), base + BD):
                if not (np.isfinite(hi[b, k]) and np.isfinite(lo[b, k]) and np.isfinite(op[b, k])):
                    cnt["unknown_signal_days"] += 1
                    unknown_days.add(d)
                    break
                up = lv is not None and hi[b, k] >= lv
                dn = sv is not None and lo[b, k] <= sv
                if up and dn:
                    cnt["both_sides_same_bar"] += 1
                    break
                if up:
                    entry = (1.0, b, max(lv, op[b, k]), ls)
                    break
                if dn:
                    entry = (-1.0, b, min(sv, op[b, k]), ss)
                    break
            if entry is None:
                continue
            side, b, pe, sd = entry
            stop = None
            if sd is not None:
                stop = sd[1] if isinstance(sd, tuple) else pe - side * sd
            t = run_trade(seg, ctx, k, side, b, pe, stop, mode, d)
            if isinstance(t, tuple):
                cnt["invalid_trades"] += 1
                unknown_days.update(range(d, min(t[1] // BD, n_days - 1) + 1))
                free = t[1] + 1
                continue
            trades.append(t)
            # one entry per symbol per day (prereg clarification, committed before results)
            free = max(t["x"] + (1 if t["exit"] == "stop" else 0), (d + 1) * BD)
    return {"trades": trades, "unknown_days": unknown_days, **cnt}


def daily_series(res: dict, seg: dict) -> tuple:
    gross, cost = fs.daily_series(res["trades"], seg)
    for d in res["unknown_days"]:
        gross[d] = np.nan
        for r in cost:
            cost[r][d] = np.nan
    return gross, cost


# ---------------------------------------------------------------- driver

def prior_trials() -> int:
    rows = [json.loads(ln) for ln in TRIALS.read_text().splitlines() if ln.strip()]
    return sum(r.get("dev_evaluated", 0) for r in rows if r.get("context_id") != CONTEXT_ID)


def ne_moments(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    sd = x.std(ddof=1)
    if not sd > 0:
        return 0.0, 0.0, 3.0
    z = (x - x.mean()) / sd
    return float(x.mean() / sd), float(np.mean(z ** 3)), float(np.mean(z ** 4))


def exit_mix(trades) -> dict:
    out = {}
    for t in trades:
        out[t["exit"]] = out.get(t["exit"], 0) + 1
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", required=True, type=Path)
    ap.add_argument("--out", type=Path, default=EVID / "williams_lw_dev.json")
    a = ap.parse_args(argv)
    costs = {"measured": bu.load_cost_record(fs.COST_RECORD), "assumed": bu.load_cost(),
             "volume_scaled": bu.load_cost_calibration(fs.CALIBRATION)}
    out = {"version": VERSION, "prereg_sha256": bu.sha(PREREG), "script_sha256": bu.sha(Path(__file__)),
           "engine_sha256": bu.sha(HERE / "fast_short_dev.py"), "configs": {}, "segments": {}}
    segs = {}
    for s in fs.SEGMENTS:
        seg = load_segment(a.data_dir, s)
        arr = seg["arr"]
        qf = pd.DataFrame(arr["qv"]).where(lambda d: d > 0).ffill(limit=fs.GAP_FILL_BARS).values
        q30 = pd.DataFrame(arr["qv"]).rolling(fs.Q30_BARS, min_periods=480).mean().values
        ctx = {"qf": qf, "q30": q30, "fns": fs.make_cost_fns(costs), "daily": daily_ohlc(arr, seg["n_days"])}
        op = arr["open"]
        ref = np.array([op[min((d + 1) * BD, seg["nb"] - 1)] / op[d * BD] - 1.0 for d in range(seg["n_days"])])
        mkt = np.array([np.nanmean(r) if np.isfinite(r).any() else 0.0 for r in ref])
        runs = {}
        for cfg in CONFIGS:
            res = simulate(cfg, seg, ctx)
            res["gross_d"], res["cost_d"] = daily_series(res, seg)
            runs[cfg] = res
        segs[s] = {"seg": seg, "mkt": mkt, "start_day": seg["start_bar"] // BD, "runs": runs}
        out["segments"][s] = {"n_days": seg["n_days"], "first_entry_day": seg["start_bar"] // BD,
                              "missing_15m_bars": int((~np.isfinite(arr["open"])).sum()),
                              "days_with_any_missing_bar": int((~ctx["daily"]["ok"]).any(1).sum())}
    y1 = (segs["S1"]["seg"]["n_days"] - segs["S1"]["start_day"]) / 365.0
    n = len(CONFIGS)
    prior = prior_trials()
    null = expected_max_sr(n) / math.sqrt(y1)
    out["null_max_sr_ann"] = {f"N={n}": null, f"N={prior + n} cumulative": expected_max_sr(prior + n) / math.sqrt(y1)}
    s1_series = {}
    for cfg in CONFIGS:
        row = {}
        for s, r in segs.items():
            run, sd, mk = r["runs"][cfg], r["start_day"], r["mkt"]
            sl = slice(sd, None)
            d = {c: bu.stats((run["gross_d"] + run["cost_d"][c])[sl], mk[sl]) for c in fs.COST_ROWS}
            net = (run["gross_d"] + run["cost_d"]["measured"])[sl]
            half = len(net) // 2
            d["halves_sr_ann"] = [bu.stats(net[:half], mk[sl][:half])["sr_ann"], bu.stats(net[half:], mk[sl][half:])["sr_ann"]]
            d["trades"] = fs.trade_stats(run["trades"])
            d["exit_mix"] = exit_mix(run["trades"])
            d["counts"] = {x: run[x] for x in ("participation_over_max", "invalid_trades", "unknown_signal_days",
                                               "both_sides_same_bar")}
            d["data_status"] = rdi.series_status(len(net), int((~np.isfinite(net)).sum()))
            row[s] = d
            if s == "S1":
                s1_series[cfg] = net
        row["flag"] = rdi.withhold_flag(fs.flag(row, null), [row[s]["measured"] for s in fs.SEGMENTS])
        out["configs"][cfg] = row
    srs = {c: ne_moments(x) for c, x in s1_series.items()}
    var_sr = float(np.var([v[0] for v in srs.values()], ddof=1))
    for c, (sr, sk, ku) in srs.items():
        L = int(np.isfinite(s1_series[c]).sum())
        out["configs"][c][f"dsr_N{n}"] = deflated_sharpe(sr, L, sk, ku, n, var_sr)
        out["configs"][c]["dsr_cumulative"] = deflated_sharpe(sr, L, sk, ku, prior + n, var_sr)
    out["multiple_testing"] = {"n_trials_here": n, "prior_trials": prior, "cumulative": prior + n}
    a.out.write_text(json.dumps(out, indent=1, default=float))
    print("null", {k: round(v, 2) for k, v in out["null_max_sr_ann"].items()})
    print("segments", out["segments"])
    for cid, row in out["configs"].items():
        for s in fs.SEGMENTS:
            t = row[s]["trades"]
            print(cid, s, row["flag"], f"n={t.get('n', 0)} gross {t.get('mean_gross_bp', 0):.1f}bp cost {t.get('mean_cost_bp', 0):.1f}"
                  f" net {t.get('mean_net_bp', 0):.1f} hit {t.get('hit_rate', 0):.2f} SR {row[s]['measured']['sr_ann']:.2f}"
                  f" c0 {row[s]['cost0']['sr_ann']:.2f} vs {row[s]['volume_scaled']['sr_ann']:.2f}"
                  f" at {row[s]['measured']['alpha_t']:.2f} halves {[round(v, 2) for v in row[s]['halves_sr_ann']]}"
                  f" exits {row[s]['exit_mix']} {row[s]['counts']} {row[s]['data_status']['status']}")
        print(cid, "DSRcum", round(row["dsr_cumulative"], 3))
    return 0


if __name__ == "__main__":
    sys.exit(main())
