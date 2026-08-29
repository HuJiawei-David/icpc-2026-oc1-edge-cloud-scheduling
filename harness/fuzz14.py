#!/usr/bin/env python3
"""G-CRASH (a): fuzz M-class small-R configs through interactor.py against the
v17 dev ASan+UBSan build, hunting the #14 EOF-at-93ms death.
Config recipe per handoff_v18 G-CRASH: R in [1,64], degenerate mixes
(num_layers=1, K=1, L_out=1-heavy, simultaneous arrivals, tiny/huge tables)."""
import json, math, os, random, subprocess, sys, traceback

HARNESS = "/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/harness"
sys.path.insert(0, HARNESS)
from interactor import Judge, Violation

BIN = sys.argv[1]
SEED0 = int(sys.argv[2]) if len(sys.argv) > 2 else 0
NCFG = int(sys.argv[3]) if len(sys.argv) > 3 else 400
OUTDIR = os.path.dirname(os.path.abspath(__file__)) + "/fuzzcrash"
os.makedirs(OUTDIR, exist_ok=True)

def xfer(lat, bw, bpt, n):
    return lat + 8.0 * n * bpt / (bw * 1e6)

def pl(rows, col, x):
    pts = sorted((r[0], r[col]) for r in rows if r[col] >= 0)
    if not pts: return 1.0
    if x <= pts[0][0]: return pts[0][1]
    if x >= pts[-1][0]: return pts[-1][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[-1][1]

def gen(rng):
    K = rng.choice([1, 1, 2, 4, 8])
    S = rng.uniform(1, 10)
    lat = rng.choice([0.001, 0.05, 1.0, 5.0, 50.0])
    bw = rng.choice([0.001, 0.02, 1.0, 100.0])
    bpt = rng.choice([1, 1000, 125000, 1000000])
    nl = rng.choice([1, 1, 2, 8, 64])
    # table: tiny (2 rows) .. huge; values at the constraint extremes allowed
    nrows = rng.choice([2, 2, 3, 6, 40])
    sizes = sorted(rng.sample(range(1, 4097), nrows))
    rows = []
    for bs in sizes:
        row = [bs]
        for c in range(6):
            if rng.random() < 0.15 and len(rows) > 0:
                row.append(-1.0)          # missing entry
            else:
                base = rng.choice([0.001, 0.5, 5.0, 100.0, 10000.0])
                row.append(base * rng.uniform(0.5, 1.5))
        rows.append(row)
    # guarantee every column has one entry
    for c in range(1, 7):
        if all(r[c] < 0 for r in rows):
            rows[0][c] = rng.uniform(0.5, 5.0)
    R = rng.randint(1, 64)
    simul = rng.random() < 0.4            # simultaneous arrivals
    burst = rng.random() < 0.5
    t = 0.0
    reqs = []
    for i in range(R):
        if simul:
            at = 0.0
        elif burst:
            at = 0.0 if rng.random() < 0.7 else rng.uniform(0, 1000)
        else:
            t += rng.expovariate(1 / 50.0)
            at = t
        li = rng.choice([1, 1, 2, 16, 512, 4096])
        lo = 1 if rng.random() < 0.6 else rng.randint(1, 64)  # L_out=1-heavy
        reqs.append([round(at, 6), li, lo])
    reqs.sort()
    # scoring line: force telCls==M (w_tp>=0.6 fallback or >=0.99), dist_base>0
    w_tp = rng.choice([0.99, 0.99, 0.65, 0.8, 0.6, 0.45])
    tp_UB = rng.choice([0.3, 2.0, 0.001])
    if w_tp == 0.45 and tp_UB < 0.2:
        tp_UB = 0.3                       # keep it M-class
    # F4-ish SLO identities (rough is fine for a crash hunt; must be > 0)
    slo2 = 3 * S + pl(rows, 4, 1) + pl(rows, 5, 1) + pl(rows, 6, 1) + 2 * xfer(lat, bw, bpt, 1)
    slo1 = 3 * S + sum(pl(rows, 1, r[1]) + pl(rows, 2, r[1]) + pl(rows, 3, r[1])
                       + 2 * xfer(lat, bw, bpt, r[1]) for r in reqs) / R
    return dict(K=K, S=S, latency_in_ms=lat, bandwidth_gbps=bw, bytes_per_token=bpt,
                num_layers=nl, table=rows, requests=reqs,
                SLO1=max(slo1, 0.001), SLO2=max(slo2, 0.001),
                tp_base=tp_UB * rng.uniform(0.01, 0.5), tp_UB=tp_UB,
                dist_base=rng.choice([0.5, 16.0, 1694.0, 30.0]),
                w_tp=w_tp, w_c=round(1 - w_tp, 9))

crashes = 0
for it in range(NCFG):
    seed = SEED0 * 1000003 + it
    rng = random.Random(seed)
    cfg = gen(rng)
    err = None
    try:
        r = Judge(cfg, BIN, max_frames=200000).run()
    except Violation as e:
        err = f"VIOLATION {e}"
    except Exception as e:
        err = f"EXC {type(e).__name__} {e}"
    if err and ("crashed" in err or "closed stdout" in err or "EXC" in err):
        crashes += 1
        fn = f"{OUTDIR}/crash_{seed}.json"
        json.dump(cfg, open(fn, "w"))
        print(f"[{it}] seed={seed} CRASH-CANDIDATE: {err}  -> {fn}", flush=True)
        if crashes >= 6:
            break
    elif err:
        print(f"[{it}] seed={seed} violation (legal-side): {err[:110]}", flush=True)
print(f"done: {it+1} configs, {crashes} crash candidates", flush=True)
