#!/usr/bin/env python3
"""Bank generator for CF 2251A.

Two things the OLD local loop got wrong and this one fixes:
  * L_out was capped at 12 (spec allows 512) -> the decode phase, where TPOT and
    most of the elapsed time live, was barely exercised.
  * scoring params were hardcoded (tp_base=0, dist_base=1, w_tp=w_c=0.5), so the
    local metric was geomean(tp) rather than the judge's score.  Here tp_base and
    dist_base come from the SAME one-request-at-a-time reference the judge uses,
    computed in closed form, and SLO1/SLO2 are absolute pipeline-latency targets.
"""
import math, random

# ---------------------------------------------------------------- task table
def table_gen(rng, shape="sublinear", nrows=None):
    """7-column rows: batch_size ppre pproc ppost dpre dproc dpost.
    batch_size means L_in for the prefill columns and member count for decode."""
    sizes = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096]
    if nrows: sizes = sizes[:max(2, nrows)]
    # prefill: proc is compute bound -> ~linear in L_in; pre/post are light
    a1, b1 = rng.uniform(.05, .5), rng.uniform(.0005, .01)
    a2, b2 = rng.uniform(.2, 2.0), rng.uniform(.002, .25)
    a3, b3 = rng.uniform(.05, .5), rng.uniform(.0005, .01)
    # decode: sublinear in group size -> this is the only thing that pays for batching
    al = {"sublinear": rng.uniform(.25, .55), "affine": rng.uniform(.85, 1.0),
          "concave": rng.uniform(.05, .25)}[shape]
    c1, d1 = rng.uniform(.05, .8), rng.uniform(.01, .4)
    c2, d2 = rng.uniform(.2, 3.0), rng.uniform(.05, 1.5)
    c3, d3 = rng.uniform(.05, .8), rng.uniform(.01, .4)
    rows = []
    for s in sizes:
        rows.append([s,
                     clamp(a1 + b1 * s), clamp(a2 + b2 * s), clamp(a3 + b3 * s),
                     clamp(c1 + d1 * s ** al), clamp(c2 + d2 * s ** al), clamp(c3 + d3 * s ** al)])
    return rows

def clamp(v):  # every non-missing entry must be in [0.001, 1e4]
    return max(0.001, min(1e4, round(v, 9)))

def curve(rows, col):
    pts = sorted((r[0], r[1 + col]) for r in rows if r[1 + col] >= 0)
    def f(x):
        if x <= pts[0][0]:  return pts[0][1]
        if x >= pts[-1][0]: return pts[-1][1]
        lo, hi = 0, len(pts) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if pts[m][0] <= x: lo = m
            else: hi = m
        (x0, y0), (x1, y1) = pts[lo], pts[hi]
        return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return f

# ------------------------------------------- one-request-at-a-time reference
def reference(cfg):
    """Closed form for the judge's reference schedule: one request in the system
    at a time, every group of size 1.  Returns (tp, tdr, tpot, span)."""
    S, lat, bw, bpt, L = (cfg["S"], cfg["latency_in_ms"], cfg["bandwidth_gbps"],
                          cfg["bytes_per_token"], cfg["num_layers"])
    f = [curve(cfg["table"], i) for i in range(6)]
    X = lambda n: lat + 8.0 * n * bpt / (bw * 1e6)
    t_dec = (S + f[3](1)) + X(1) + (S + f[4](1)) + X(1) + (S + f[5](1))
    now, tdrs, last_tok, tok = 0.0, [], 0.0, 0
    for at, li, lo in cfg["requests"]:
        now = max(now, at)
        now += (S + f[0](li)) + X(li) + (S + f[1](li)) + X(li) + (S + f[2](li))
        tdrs.append(now - at)
        now += lo * t_dec
        last_tok = now; tok += lo
    span = last_tok - min(r[0] for r in cfg["requests"])
    tdr = sum(tdrs) / len(tdrs)
    gaps = sum(lo - 1 for _, _, lo in cfg["requests"])
    return (tok / span if span > 0 else 0.0), tdr, (t_dec if gaps else 0.0), span

def ceiling_tp(cfg):
    """Analytic sustainable-throughput ceiling, in tokens/ms.

    Per TOKEN each resource owes decode work plus its amortised share of the one
    prefill pass every request needs (mean L_out tokens carry one prefill).  The
    old ceiling.py counted only the decode term, which overstated the ceiling by
    orders of magnitude on prefill-heavy configs.  Also capped by the arrival
    rate: a lightly-loaded test cannot exceed the rate work is handed to it.
    """
    S, lat, bw, bpt, K = (cfg["S"], cfg["latency_in_ms"], cfg["bandwidth_gbps"],
                          cfg["bytes_per_token"], cfg["K"])
    f = [curve(cfg["table"], i) for i in range(6)]
    reqs = cfg["requests"]
    R = len(reqs); tok = sum(r[2] for r in reqs)
    mean_lo = tok / R
    li = sorted(r[1] for r in reqs)[R // 2]
    X = lambda n: lat + 8.0 * n * bpt / (bw * 1e6)
    # amortised prefill demand per token
    pE = (2 * S + f[0](li) + f[2](li)) / mean_lo
    pC = (S + f[1](li)) / (mean_lo * K)
    pU = 2 * X(li) / mean_lo
    best = 0.0
    for m in [1,2,3,4,6,8,12,16,24,32,48,64,96,128,192,256,384,512,768,1024,2048,4096]:
        mk = math.ceil(m / K); j = min(K, m)
        dE = (2 * S + f[3](m) + f[5](m)) / m + pE
        dC = (S + f[4](mk)) / (mk * K) + pC
        dU = (j * lat + 8.0 * m * bpt / (bw * 1e6)) / m + pU
        best = max(best, 1.0 / max(dE, dC, dU))
    aspan = max(r[0] for r in reqs) - min(r[0] for r in reqs)
    if aspan > 0:                     # arrival-limited: cannot beat the input rate
        best = min(best, tok / aspan)
    return best

def derive(cfg, slo1_mult=2.0, slo2_mult=1.5, ub_frac=0.85):
    """Scoring line, built the way a setter would: absolute latency targets from
    the ideal single-request pipeline, tp_base from the reference, tp_UB below the
    analytic ceiling, dist_base = how far the reference misses the targets."""
    S, lat, bw, bpt = cfg["S"], cfg["latency_in_ms"], cfg["bandwidth_gbps"], cfg["bytes_per_token"]
    f = [curve(cfg["table"], i) for i in range(6)]
    X = lambda n: lat + 8.0 * n * bpt / (bw * 1e6)
    med = sorted(r[1] for r in cfg["requests"])[len(cfg["requests"]) // 2]
    ideal_tdr = (S + f[0](med)) + X(med) + (S + f[1](med)) + X(med) + (S + f[2](med))
    ideal_tpot = (S + f[3](1)) + X(1) + (S + f[4](1)) + X(1) + (S + f[5](1))
    SLO1 = max(1e-3, min(1e9, slo1_mult * ideal_tdr))
    SLO2 = max(1e-3, min(1e9, slo2_mult * ideal_tpot))
    tp_ref, tdr_ref, tpot_ref, _ = reference(cfg)
    ub = min(1e9, max(tp_ref * 1.0000001, ub_frac * ceiling_tp(cfg)))
    d = math.hypot(max(0.0, (tdr_ref - SLO1) / SLO1), max(0.0, (tpot_ref - SLO2) / SLO2))
    return dict(SLO1=SLO1, SLO2=SLO2, tp_UB=ub, tp_base=tp_ref, dist_base=d)

# ---------------------------------------------------------------- workloads
def make_requests(rng, R, shape, lout_kind, load, cfg_partial):
    """load = target arrival rate as a fraction of the analytic token ceiling."""
    if lout_kind == "one":      lo = lambda: 1
    elif lout_kind == "short":  lo = lambda: rng.randint(1, 8)
    elif lout_kind == "long":   lo = lambda: rng.randint(64, 512)
    elif lout_kind == "heavy":  lo = lambda: rng.choice([1, 1, 2, 4, 512, 256])
    else:                       lo = lambda: rng.randint(1, 64)
    louts = [lo() for _ in range(R)]
    tot = sum(louts)
    if tot > 200_000:                       # spec: sum L_out <= 2e5
        sc = 200_000 / tot
        louts = [max(1, int(v * sc)) for v in louts]
    lins = [rng.randint(1, 4096) for _ in range(R)]
    cfg_partial = dict(cfg_partial, requests=[[0.0, l, o] for l, o in zip(lins, louts)])
    cap = ceiling_tp(cfg_partial)           # tokens/ms the system can sustain
    mean_lo = sum(louts) / R
    # arrival gap that would load the system to `load` x capacity
    gap = mean_lo / max(1e-12, cap * max(1e-6, load))
    ats = []
    t = 0.0
    for i in range(R):
        if shape == "burst":      ats.append(0.0)
        elif shape == "poisson":  t += rng.expovariate(1.0 / gap) if gap > 0 else 0; ats.append(t)
        elif shape == "uniform":  ats.append(i * gap)
        else:                     ats.append(0.0 if i < R // 2 else (i - R // 2) * gap * 2)
    ats = [min(a, 1e9) for a in sorted(ats)]
    return [[a, l, o] for a, l, o in zip(ats, lins, louts)]
