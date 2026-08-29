#!/usr/bin/env python3
"""Translate bank measurements into a CF prediction.

The bank score is NOT the target -- it is uncalibrated and (as the tiny stratum
showed) has TPOT cliffs that CF does not have.  What transfers is the relative
move in tp / tdr / tpot.  Those get applied to the 22 real tests through their
recovered scoring parameters, which ARE calibrated (<=1.7 pts per test)."""
import json, math, sys, statistics as st
S = json.load(open("solved.json"))
USABLE = {k for k, v in S.items()
          if all(v.get(x) is not None for x in ('w_tp','tp_base','tp_UB','SLO1','dist_base'))}
CF0 = sum(v['score'] for v in S.values())

def cf(v, tp, tdr, tpot):
    w = v['w_tp']
    ntp = max(0.0, min(1.0, (tp - v['tp_base']) / (v['tp_UB'] - v['tp_base'])))
    e1 = max(0.0, (tdr - v['SLO1']) / v['SLO1'])
    s2 = v['SLO2'] if v['SLO2'] is not None else float('inf')
    e2 = max(0.0, (tpot - s2) / s2) if math.isfinite(s2) else 0.0
    d = math.hypot(e1, e2); db = v['dist_base']
    nc = max(0.0, 1 - d / db) if db > 0 else (1.0 if d == 0 else 0.0)
    return 1000 * (w * ntp + (1 - w) * nc)

def project(dtp, dtdr, dtpot):
    t = 0.0
    for k, v in S.items():
        t += cf(v, v['tp']*(1+dtp), v['tdr']*(1+dtdr), v['tpot']*(1+dtpot)) if k in USABLE else v['score']
    return t

def agg(rows, label, base_label="default"):
    """rows: {cfg: {label: (score,tp,tdr,tpot)}}"""
    dtp, dtdr, dtpot, ch = [], [], [], 0
    for n, r in rows.items():
        b, a = r.get(base_label), r.get(label)
        if not b or not a: continue
        if abs(a[0]-b[0]) > 1e-9: ch += 1
        if b[1] > 0: dtp.append(a[1]/b[1]-1)
        if b[2] > 0: dtdr.append(a[2]/b[2]-1)
        if b[3] > 0: dtpot.append(a[3]/b[3]-1)
    m = lambda v: st.mean(v) if v else 0.0
    return m(dtp), m(dtdr), m(dtpot), ch

if __name__ == "__main__":
    banks = sys.argv[1:] or ["tiny"]
    rows = {}
    for b in banks:
        d = json.load(open(f"best_{b}.json"))
        for n, r in d.items(): rows[f"{b}/{n}"] = r
    labels = [l for l in next(iter(rows.values()))]
    print(f"CF baseline {CF0:.1f};  {len(rows)} configs;  target 16500 (+{16500-CF0:.0f})")
    print(f"{'setting':12} {'chg':>4} {'mean dtp':>9} {'mean dtdr':>10} {'mean dtpot':>11} "
          f"{'CF proj':>9} {'CF delta':>9}")
    res = []
    for l in labels:
        dtp, dtdr, dtpot, ch = agg(rows, l)
        p = project(dtp, dtdr, dtpot)
        res.append((p - CF0, l, ch, dtp, dtdr, dtpot, p))
    for d, l, ch, a, b, c, p in sorted(res, reverse=True):
        print(f"{l:12} {ch:4d} {a:+9.2%} {b:+10.2%} {c:+11.2%} {p:9.1f} {d:+9.1f}")
