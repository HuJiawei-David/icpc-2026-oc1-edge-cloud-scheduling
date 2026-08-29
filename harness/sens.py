#!/usr/bin/env python3
"""CF sensitivity table: for each of the 22 preliminary tests, how many points a
relative change in tp / tdr / tpot is worth.  Built from solved.json (hidden
scoring params recovered from CF feedback) + v8's achieved tp/tdr/tpot."""
import json, math, sys
D = json.load(open("solved.json"))

def score(p, tp, tdr, tpot):
    w = p['w_tp']; wc = 1 - w
    ntp = (tp - p['tp_base']) / (p['tp_UB'] - p['tp_base']) if p['tp_UB'] else 0.0
    ntp = max(0.0, min(1.0, ntp))
    e1 = max(0.0, (tdr - p['SLO1']) / p['SLO1'])
    e2 = max(0.0, (tpot - p['SLO2']) / p['SLO2']) if p['SLO2'] and math.isfinite(p['SLO2']) else 0.0
    d = math.hypot(e1, e2)
    db = p['dist_base']
    nc = (max(0.0, 1 - d / db) if db and db > 0 else (1.0 if d == 0 else 0.0))
    return 1000 * (w * ntp + wc * nc)

def usable(v):
    return all(v.get(k) is not None for k in ('w_tp','tp_base','tp_UB','SLO1','dist_base'))

DELTAS = [float(x) for x in (sys.argv[1:] or ["-0.10"])]
rows = []
for k in sorted(D, key=int):
    v = D[k]
    if not usable(v):
        rows.append((k, v['score'], None)); continue
    p = dict(v); p['SLO2'] = v['SLO2'] if v['SLO2'] is not None else float('inf')
    base = score(p, v['tp'], v['tdr'], v['tpot'])
    r = {'base': base, 'reported': v['score']}
    for d in DELTAS:
        r[f'tdr{d:+.0%}']  = score(p, v['tp'], v['tdr']*(1+d), v['tpot']) - base
        r[f'tpot{d:+.0%}'] = score(p, v['tp'], v['tdr'], v['tpot']*(1+d)) - base
        r[f'tp{-d:+.0%}']  = score(p, v['tp']*(1-d), v['tdr'], v['tpot']) - base
    rows.append((k, v['score'], r))

cols = [c for c in rows[0][2] if c not in ('base','reported')] if rows[0][2] else []
for _, _, r in rows:
    if r: cols = [c for c in r if c not in ('base','reported')]; break
print('%3s %8s %8s'%('#','score','fit') + ''.join('%12s'%c for c in cols))
tot = {c: 0.0 for c in cols}
for k, sc, r in rows:
    if r is None:
        print('%3s %8.1f %8s'%(k, sc, '  n/a') + ''.join('%12s'%'-' for c in cols)); continue
    print('%3s %8.1f %8.1f'%(k, sc, r['base']-r['reported']) + ''.join('%12.1f'%r[c] for c in cols))
    for c in cols: tot[c] += r[c]
print('%3s %8s %8s'%('SUM','','') + ''.join('%12.1f'%tot[c] for c in cols))
