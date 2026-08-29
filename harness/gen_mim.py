#!/usr/bin/env python3
"""G-MIM (handoff_v21 s8): official-fingerprint L configs matching the T5 words.

Targets (gates_v20 s1, official T5 decode):
  mim3 : #3-like  cls=L tc=7 mc=5  (cause=1 CLOUD-busy, mag=2)  K=1, layers>8, w_tp=0
  mim4 : #4-like  cls=L tc=7 mc=8  (cause=2 UP-queue,  mag=2)  K<=4, layers>8, w_tp=.30
  mim8 : #8-like  cls=L tc=6 mc=5  (cause=1 CLOUD-busy, mag=2)  K<=4, layers<=8, w_tp=.15
  mim7 : #7-like  cls=L mag=0 (floors control; official mc=9 cause=DOWN) K=8, w_tp=0

Verification loop = mimcheck.py (reads the shipped binary's own TEL/TEL5 words).
Class rule guard: every config must land telCls==L. Where dist_base >= 30 the
O-clause is dodged by tp_UB >= 0.2 (ub_abs) -- w_tp stays faithful, tp component
is score-inert at w_tp 0/.15/.30 magnitudes involved here.
"""
import json, math, random, os, sys
sys.path.insert(0, "/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/harness")
from gen_g17 import official, base, mktable

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mim")
os.makedirs(OUT, exist_ok=True)

def table_cloudheavy(rng, b2):
    """pproc dominant (cloud-bound prefill); decode cheap and sublinear so the
    decode tail stays short and the mill keeps pace."""
    rows = []
    sizes = [1,2,4,8,16,32,64,128,256,512,1024,2048,4096]
    for bs in sizes:
        rows.append([bs,
            0.30 + 5e-4*bs,          # ppre  (small)
            4.0  + b2*bs,            # pproc (dominant)
            0.30 + 5e-4*bs,          # ppost (small)
            max(1e-3, 0.5 + 0.010*bs**0.40),   # dpre
            max(1e-3, 0.8 + 0.030*bs**0.40),   # dproc
            max(1e-3, 0.5 + 0.010*bs**0.40)])  # dpost
    return rows

def table_linklight(rng):
    """everything-cheap table for link-bound configs: pproc small."""
    rows = []
    sizes = [1,2,4,8,16,32,64,128,256,512,1024,2048,4096]
    for bs in sizes:
        rows.append([bs,
            0.30 + 5e-4*bs,
            1.2  + 2e-3*bs,
            0.30 + 5e-4*bs,
            max(1e-3, 0.5 + 0.010*bs**0.40),
            max(1e-3, 0.8 + 0.030*bs**0.40),
            max(1e-3, 0.5 + 0.010*bs**0.40)])
    return rows

def clump_then_none(rng, R, window, lin, lout_hi):
    """arrivals uniform over [0,window): the T5-L tc=6..7 shape (drain >= 75%)."""
    ts = sorted(rng.uniform(0.0, window) for _ in range(R))
    return [[t, rng.randint(*lin), rng.randint(1, lout_hi)] for t in ts]

cfgs = {}

# --- mim3: #3-like. K=1 single cloud is the bottleneck; fast link; short clump,
#     long cloud drain. cloud work ~ R*(S+pproc) >> window. ---
r = random.Random(213)
cfgs["mim3"] = official(
    base(1, 1.0, 0.3, 20, 20000, 12, table_cloudheavy(r, 0.010),
         clump_then_none(r, 220, 260.0, (64, 512), 4)), 0.00, ub_abs=0.25)

# --- mim8: #8-like. K=4 clouds bound; tc=6 needs drain 75-87.5%. S small and
#     pproc heavy so the per-cloud queue (not E) carries the wait. ---
r = random.Random(218)
cfgs["mim8"] = official(
    base(4, 0.5, 0.3, 20, 20000, 6, table_cloudheavy(r, 0.080),
         clump_then_none(r, 320, 520.0, (64, 512), 4)), 0.15, ub_abs=0.25)

# --- mim3w / mim8w: wide-dispersion variants (log-spread Lin 32..4096) of the
#     cloud-busy pair; same target words. ---
def clump_wide(rng, R, window, lout_hi):
    import math as _m
    ts = sorted(rng.uniform(0.0, window) for _ in range(R))
    return [[t, max(32, min(4096, int(_m.exp(rng.uniform(_m.log(32), _m.log(4096)))))),
             rng.randint(1, lout_hi)] for t in ts]
r = random.Random(313)
cfgs["mim3w"] = official(
    base(1, 1.0, 0.3, 20, 20000, 12, table_cloudheavy(r, 0.010),
         clump_wide(r, 180, 300.0, 4)), 0.00, ub_abs=0.25)
r = random.Random(318)
cfgs["mim8w"] = official(
    base(4, 0.5, 0.3, 20, 20000, 6, table_cloudheavy(r, 0.080),
         clump_wide(r, 260, 700.0, 4)), 0.15, ub_abs=0.25)

# --- mim4: #4-like. UP link is the bottleneck: big wire cost, cheap cloud. ---
r = random.Random(214)
cfgs["mim4"] = official(
    base(4, 1.0, 2.0, 1.0, 100000, 12, table_linklight(r),
         clump_then_none(r, 120, 700.0, (32, 320), 3)), 0.30, ub_abs=0.25)

# --- mim7: floors control. K=8, fast link, R~K: everyone gets a cloud with no
#     queue; long own pproc keeps it drain-shaped while attributed wait ~ 0. ---
r = random.Random(217)
def sparse7(rng):
    reqs = [[rng.uniform(0.0, 25.0), rng.randint(384, 768), rng.randint(1, 4)]
            for _ in range(8)]
    reqs.sort(key=lambda x: x[0])
    return reqs
cfgs["mim7"] = official(
    base(8, 1.0, 1.0, 40, 20000, 12, table_cloudheavy(r, 0.150), sparse7(r)),
    0.00, ub_abs=0.25)

for name, c in cfgs.items():
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump(c, f)
    tot = sum(q[2] for q in c["requests"])
    wtp = c["w_tp"]; ub = c["tp_UB"]; db = c["dist_base"]
    if db == 0 and c["w_c"] > 0: cls = "F"
    elif wtp >= 0.99 or (wtp >= 0.45 and ub >= 0.2): cls = "M"
    elif db >= 30 and ub < 0.2: cls = "O"
    elif wtp >= 0.6: cls = "M"
    else: cls = "L"
    print("%-6s K=%d L=%2d w_tp=%.2f R=%3d totL=%4d SLO1=%.4g SLO2=%.4g tp_UB=%.4g dist_base=%.4g cls=%s"
          % (name, c["K"], c["num_layers"], wtp, len(c["requests"]), tot,
             c["SLO1"], c["SLO2"], ub, db, cls))
