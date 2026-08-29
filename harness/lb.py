#!/usr/bin/env python3
"""Lower bound on mean TDR, so we stop guessing whether TDR is improvable.

The r-th request to complete P POST needs at least r requests' worth of work on
EVERY resource, so the classic SPT partial-sum bound applies per resource:
   C_E(r) = sum of the r smallest (2S + ppre + ppost)        [E, one machine]
   C_C(r) = (sum of r smallest (S + pproc) ) / K             [K remotes]
   C_U(r) = sum of the r smallest one-direction transfer times [link is two
            independent FIFO channels, so only ONE direction binds]
and the r-th completion is also >= the r-th SMALLEST own critical path
(using min() there instead was far too weak and invented a 3.5x 'gap').
Valid for burst arrivals (everything at t=0), which is what CF #3/#14 look like.
"""
import json, glob, os, math, sys, statistics as st
from interactor import Judge
import bank as B

def bound(cfg):
    S, lat, bw, bpt, K = (cfg["S"], cfg["latency_in_ms"], cfg["bandwidth_gbps"],
                          cfg["bytes_per_token"], cfg["K"])
    f = [B.curve(cfg["table"], i) for i in range(6)]
    X = lambda n: lat + 8.0 * n * bpt / (bw * 1e6)
    reqs = cfg["requests"]; R = len(reqs)
    e = sorted(2*S + f[0](r[1]) + f[2](r[1]) for r in reqs)
    p = sorted(S + f[1](r[1]) for r in reqs)
    u = sorted(X(r[1]) for r in reqs)   # UP and DOWN are INDEPENDENT channels:
                                        # the binding one is a single direction
    # each request's OWN serial critical path; among any r requests the largest
    # own-path is >= the r-th smallest, so the r-th completion is bounded by it
    tp_own = sorted((2*S + f[0](r[1]) + f[2](r[1])) + 2*X(r[1]) + (S + f[1](r[1])) for r in reqs)
    ce = cc = cu = 0.0; tot = 0.0
    for r in range(R):
        ce += e[r]; cc += p[r]/K; cu += u[r]
        tot += max(ce, cc, cu, tp_own[r])
    return tot / R

rows = []
for pat in (sys.argv[1:] or ["tiny"]):
    for fn in sorted(glob.glob(f"{pat}/*.json")):
        cfg = json.load(open(fn)); n = os.path.basename(fn)[:-5]
        if max(r[0] for r in cfg["requests"]) > 0: continue     # burst only
        lo = bound(cfg)
        try: r = Judge(cfg, "./v8").run()
        except Exception: continue
        rows.append((r['tdr']/lo, n, r['tdr'], lo, cfg['K'], len(cfg['requests'])))
print("%-22s %3s %3s %12s %12s %8s"%("cfg","R","K","v8 mean tdr","lower bound","ratio"))
for ratio,n,tdr,lo,K,R in sorted(rows, reverse=True):
    print("%-22s %3d %3d %12.5g %12.5g %8.2fx"%(n[:22],R,K,tdr,lo,ratio))
v=[x[0] for x in rows]
print("\nv8 mean TDR / lower bound:  min %.2fx  median %.2fx  max %.2fx  (n=%d)"%(min(v),st.median(v),max(v),len(v)))
print("configs within 20%% of the bound: %d/%d"%(sum(1 for x in v if x<1.2),len(v)))
