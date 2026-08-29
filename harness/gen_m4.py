#!/usr/bin/env python3
"""M4 bank extension (v11_guidance §3/M4 validation set) -> bankM4/.

The existing 156-config bank under-covers the overload-TDR regime that M4
attacks (CF t9/t10/t15/t17/t18) and the t3 near-serial regime.  This adds:

  o01..o20  overload: R 500-2000, arrival storms (all-at-once, Poisson-burst,
            steady ramp at load>1), heavy-tailed Lin with LATE SHORT arrivals
            (early arrivals biased long, later biased short -- exactly the
            traffic where nominal SRPT != actual SRPT), K in {1,4,8}, and each
            of {E, remote, UP-bytes, UP-latency} as the CONSTRUCTED bottleneck
            (tables/link params chosen so that resource dominates the prefill
            path by design, not by accident).
  m01..m06  t3-mimics: K=1, w_c=1, num_layers >= 8, near-serial spaced arrivals
            (gap ~ u x own path time) with 2-3-request clumps at exact ties.
            Clump composition varies: long->short (preemption point pays),
            equal (split must NOT fire), short->long (order already right).
            SLO1 multiplier tight (1.05-1.15) so dist_base > 0 comes from the
            clump queueing itself, like the real t3 (tdr/SLO1 = 1.58).

Scoring lines come from bank.derive (same closed-form serial reference the
judge uses), so scores are the judge's formula, not a proxy.
"""
import json, os, random, sys
import bank as B

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bankM4")
os.makedirs(OUT, exist_ok=True)

SIZES = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096]


def mktable(kind):
    """Constructed-bottleneck task tables.  Columns:
       bs  ppre pproc ppost  dpre dproc dpost   (prefill x = L_in, decode x = group size)"""
    rows = []
    for s in SIZES:
        if kind == "E":        # E-bound: heavy pre/post on E, light remote, ~zero link
            r = [2.0 + 0.004 * s, 0.30 + 0.0008 * s, 1.5 + 0.003 * s,
                 0.30 + 0.05 * s ** 0.5, 0.40 + 0.08 * s ** 0.5, 0.30 + 0.05 * s ** 0.5]
        elif kind == "R":      # remote-bound: pproc dominates everything
            r = [0.15 + 2e-4 * s, 2.5 + 0.02 * s, 0.15 + 2e-4 * s,
                 0.20 + 0.03 * s ** 0.5, 1.0 + 0.30 * s ** 0.5, 0.20 + 0.03 * s ** 0.5]
        elif kind == "UB":     # UP-bytes-bound: light tasks, fat payloads (bw/bpt below)
            r = [0.30 + 5e-4 * s, 0.60 + 1e-3 * s, 0.30 + 5e-4 * s,
                 0.20 + 0.02 * s ** 0.5, 0.40 + 0.05 * s ** 0.5, 0.20 + 0.02 * s ** 0.5]
        else:                  # UL: UP-latency-bound: light tasks, latency-dominated link
            r = [0.30 + 4e-4 * s, 0.80 + 8e-4 * s, 0.30 + 4e-4 * s,
                 0.20 + 0.02 * s ** 0.5, 0.40 + 0.04 * s ** 0.5, 0.20 + 0.02 * s ** 0.5]
        rows.append([s] + [B.clamp(v) for v in r])
    return rows


LINK = {  # (S, latency_in_ms, bandwidth_gbps, bytes_per_token) per bottleneck kind
    "E":  (0.5, 0.05, 100.0, 10),
    "R":  (1.0, 0.10, 100.0, 10),
    "UB": (1.0, 1.00, 0.5, 20000),   # 8*bpt/(bw*1e6) = 0.32 ms per L_in token
    "UL": (0.5, 25.0, 100.0, 10),    # every transfer pays 25 ms latency
}


def heavy_lins(rng, R):
    """Heavy-tailed L_in, late arrivals biased SHORT (they must leapfrog)."""
    lins = []
    for i in range(R):
        frac = i / max(1, R - 1)
        p_long = 0.55 - 0.40 * frac          # early: 55% long, late: 15% long
        if rng.random() < p_long:
            lins.append(rng.randint(1024, 4096))
        else:
            lins.append(rng.randint(16, 256))
    return lins


def overload(seed, kind, K, R, arrival, load, w_tp, lout_kind, L):
    rng = random.Random(seed)
    S, lat, bw, bpt = LINK[kind]
    tbl = mktable(kind)
    lins = heavy_lins(rng, R)
    if lout_kind == "one":
        louts = [1] * R
    elif lout_kind == "few":
        louts = [rng.randint(1, 4) for _ in range(R)]
    else:
        louts = [rng.randint(4, 12) for _ in range(R)]
    part = dict(K=K, S=S, latency_in_ms=lat, bandwidth_gbps=bw, bytes_per_token=bpt,
                num_layers=L, table=tbl)
    cap = B.ceiling_tp(dict(part, requests=[[0.0, l, o] for l, o in zip(lins, louts)]))
    mean_lo = sum(louts) / R
    gap = mean_lo / max(1e-12, cap * load)   # load > 1 => arrivals outrun capacity
    ats = []
    if arrival == "storm":
        ats = [0.0] * R
    elif arrival == "ramp":
        ats = [i * gap for i in range(R)]
    else:  # pburst: Poisson clusters of ~R/12 requests
        csz = max(5, R // 12)
        t = 0.0
        while len(ats) < R:
            n = min(csz, R - len(ats))
            ats += [t] * n
            t += rng.expovariate(1.0 / (gap * csz))
    reqs = sorted([[a, l, o] for a, l, o in zip(ats, lins, louts)], key=lambda x: x[0])
    cfg = dict(part, requests=reqs)
    cfg.update(B.derive(cfg))
    cfg["w_tp"] = w_tp
    cfg["w_c"] = 1.0 - w_tp
    return cfg


def pathtime(tbl, S, lat, bw, bpt, li):
    f = [B.curve(tbl, i) for i in range(6)]
    X = lambda n: lat + 8.0 * n * bpt / (bw * 1e6)
    pre = 3 * S + f[0](li) + f[1](li) + f[2](li) + 2 * X(li)
    dec = 3 * S + f[3](1) + f[4](1) + f[5](1) + 2 * X(1)
    return pre, dec


def mimic(seed, R, L, u, clump_every, clump, lout_rng, slo1_mult, tie=False):
    """t3-mimic: near-serial spaced arrivals with small clumps, K=1, w_c=1.
       clump = L_in draw kinds for the members AFTER the clump's base request.
       By default members arrive a fraction (20-50%) into the base's P PROC --
       too late for SPT admission to reorder them, so only a piece boundary
       (PSPLIT) can let a shorter member cut in.  tie=True puts them at the
       exact same instant instead (SPT already handles that; sentinel for
       'split must not fire')."""
    rng = random.Random(seed)
    S, lat, bw, bpt = 1.0, 4.0, 10.0, 500
    tbl = []
    for s in SIZES:
        tbl.append([s] + [B.clamp(v) for v in
                          (0.5 + 0.002 * s, 1.5 + 0.010 * s, 0.5 + 0.002 * s,
                           0.30 + 0.02 * s ** 0.5, 0.50 + 0.05 * s ** 0.5,
                           0.30 + 0.02 * s ** 0.5)])
    fproc = B.curve(tbl, 1)
    def draw(kind):
        return rng.randint(1024, 4096) if kind == "long" else \
               rng.randint(64, 256) if kind == "short" else rng.randint(256, 2048)
    reqs, t, i = [], 0.0, 0
    while len(reqs) < R:
        i += 1
        base_kind = "long" if (i % clump_every == 0 and clump) else "mid"
        li = draw(base_kind)
        lo = rng.randint(*lout_rng)
        reqs.append([t, li, lo])
        if i % clump_every == 0:
            for j, kind in enumerate(clump):
                if len(reqs) >= R: break
                # land partway into the base's P PROC (after its dispatch) --
                # too late for SPT admission to reorder; only a piece boundary helps
                dt = 0.0 if tie else (0.2 + 0.3 * rng.random()) * fproc(li) * (j + 1)
                reqs.append([t + dt, draw(kind), rng.randint(*lout_rng)])
        pre, dec = pathtime(tbl, S, lat, bw, bpt, li)
        t += u * (pre + 0.6 * lo * dec)      # next arrives before decode fully drains
    reqs = sorted(reqs[:R], key=lambda x: x[0])
    cfg = dict(K=1, S=S, latency_in_ms=lat, bandwidth_gbps=bw, bytes_per_token=bpt,
               num_layers=L, table=tbl, requests=reqs)
    cfg.update(B.derive(cfg, slo1_mult=slo1_mult, slo2_mult=1.3))
    # The serial reference is hopeless on these (it drains all decode before the
    # next arrival), which makes derive's dist_base ~50-120 and the score numb.
    # Real t3 has dist_base ~= 1.16 (m0_params sensitivity: 13.6 pts / -1% tdr at
    # tdr/SLO1 = 1.58).  Pin a t3-like value -- the bank is relative A/B only.
    cfg["dist_base"] = 1.2
    cfg["w_tp"] = 0.0
    cfg["w_c"] = 1.0
    return cfg


VARIANTS = [  # (K, R, arrival, load, w_tp, lout_kind, num_layers)
    (1, 1000, "ramp",   2.0, 0.05, "one",  8),
    (4, 2000, "pburst", 1.8, 0.25, "one", 16),
    (8,  500, "storm",  1.0, 0.45, "few",  8),
    (4, 1000, "ramp",   3.0, 0.15, "few",  1),
    (1,  500, "pburst", 2.5, 0.60, "many", 16),
]

n = 0
for kind in ("E", "R", "UB", "UL"):
    for vi, (K, R, arr, load, wtp, lout, L) in enumerate(VARIANTS):
        n += 1
        cfg = overload(9100 + n * 13, kind, K, R, arr, load, wtp, lout, L)
        name = f"o{n:02d}_{kind}_K{K}_R{R}_{arr}_w{wtp}"
        json.dump(cfg, open(os.path.join(OUT, name + ".json"), "w"))
        print(name, f"SLO1={cfg['SLO1']:.1f} dist_base={cfg['dist_base']:.2f} "
                    f"sumLout={sum(r[2] for r in cfg['requests'])}")

MIMICS = [  # (R, L, u, clump_every, clump, lout_rng, slo1_mult, tie)
    (60, 16, 1.15, 4, ["short"],          (4, 16), 1.00, False),
    (80,  8, 1.05, 3, ["short", "short"], (4, 16), 1.00, False),
    (40, 32, 1.30, 5, ["long"],           (4, 16), 1.05, True),   # tie + equal-length: split must NOT pay
    (60, 16, 1.10, 4, ["long"],           (4, 16), 1.00, False),  # long lands mid-short: order already right
    (90,  8, 1.00, 6, ["short", "mid"],   (4, 16), 1.00, False),
    (50, 16, 1.20, 4, ["short"],          (8, 24), 1.00, False),  # decode-heavy: link collisions
]
for mi, (R, L, u, ce, cl, lr, s1, tie) in enumerate(MIMICS):
    cfg = mimic(9500 + mi * 7, R, L, u, ce, cl, lr, s1, tie)
    name = f"m{mi+1:02d}_K1_L{L}_u{u}"
    json.dump(cfg, open(os.path.join(OUT, name + ".json"), "w"))
    print(name, f"SLO1={cfg['SLO1']:.1f} dist_base={cfg['dist_base']:.3f} "
                f"R={len(cfg['requests'])}")
print(f"{n} overload + {len(MIMICS)} mimics -> bankM4/")
