#!/usr/bin/env python3
"""Does HOLD=5 (kneeSize/cycOf gate) pick the better of {no-hold, strict-hold}?

For each config in the CF-like regime we run:
    HOLD=0 ACOAL=0   -> v3 behaviour (work-conserving D PRE)
    HOLD=1 ACOAL=0   -> v4 behaviour (strict hold)
    HOLD=5 ACOAL=0   -> hold up to kneeSize(pool), the table-derived cycle knee
    (default)        -> v8 (ACOAL link-latency gate)
and ask whether HOLD=5's tp is within 2% of max(HOLD=0, HOLD=1).
Configs are saved so the result is reproducible.
"""
import json, sys, os, io, random, contextlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from interactor import Judge, Violation
import mkcfg

SZ = mkcfg.SIZES


def tbl(pp, pc, ps, dp, dc, ds, ex):
    return [[b, pp[0] + pp[1] * b, pc[0] + pc[1] * b, ps[0] + ps[1] * b,
             dp[0] + dp[1] * b ** ex, dc[0] + dc[1] * b ** ex, ds[0] + ds[1] * b ** ex]
            for b in SZ]


def analytic_slo(cfg):
    """SLO1/SLO2 = uncontended single-request times (verified exact on Example 1)."""
    f = [mkcfg.curve(cfg["table"], i) for i in range(6)]
    S, lat, bw, bpt = cfg["S"], cfg["latency_in_ms"], cfg["bandwidth_gbps"], cfg["bytes_per_token"]
    X = lambda n: lat + 8.0 * n * bpt / (bw * 1e6)
    s1 = sum(3 * S + f[0](li) + f[1](li) + f[2](li) + 2 * X(li)
             for _, li, _ in cfg["requests"]) / len(cfg["requests"])
    s2 = 3 * S + f[3](1) + f[4](1) + f[5](1) + 2 * X(1)
    return s1, s2


def run(cfg, env, binary="./v8"):
    old = {k: os.environ.get(k) for k in env}
    os.environ.update({k: str(v) for k, v in env.items()})
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            return Judge(cfg, binary).run()
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def main():
    rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 777)
    N = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    os.makedirs("bankR", exist_ok=True)
    res = []
    tried = 0
    while len(res) < N and tried < N * 20:
        tried += 1
        K = rng.choice([1, 2, 4, 8]); S = rng.choice([1.0, 2.0, 5.0, 10.0])
        lat = rng.choice([0.001, 0.5, 2.0, 10.0, 50.0])
        bw = rng.choice([0.01, 0.5, 1.0, 10.0, 100.0])
        bpt = rng.choice([1, 500, 4096, 20000, 125000])
        L = rng.choice([1, 4, 16, 64])
        ex = rng.uniform(0.5, 0.9); sc = rng.choice([0.3, 1.0, 4.0])
        T = tbl((rng.uniform(.05, 1) * sc, rng.uniform(1e-4, 5e-3) * sc),
                (rng.uniform(.5, 4) * sc, rng.uniform(2e-3, .2) * sc),
                (rng.uniform(.05, 1) * sc, rng.uniform(1e-4, 5e-3) * sc),
                (rng.uniform(.05, 1) * sc, rng.uniform(2e-3, .09) * sc),
                (rng.uniform(.2, 3) * sc, rng.uniform(.005, .4) * sc),
                (rng.uniform(.05, 1) * sc, rng.uniform(2e-3, .09) * sc), ex)
        R = rng.choice([80, 150, 300, 500])
        linhi = rng.choice([64, 512, 2048, 4096])
        louthi = rng.choice([8, 32, 128, 512])
        gap = rng.choice([0.0, 0.0, 0.5, 3.0, 20.0])
        reqs = []; t = 0.0
        for _ in range(R):
            t += rng.expovariate(1.0 / gap) if gap > 0 else 0.0
            reqs.append([t, rng.randint(1, linhi), rng.randint(1, louthi)])
        if sum(r[2] for r in reqs) > 60000:
            continue
        cfg = dict(K=K, S=S, latency_in_ms=lat, bandwidth_gbps=bw, bytes_per_token=bpt,
                   num_layers=L, table=T, requests=reqs)
        s1, s2 = analytic_slo(cfg)
        cfg.update(SLO1=s1, SLO2=s2, tp_UB=1.0, tp_base=0.0, dist_base=1.0, w_tp=0.5, w_c=0.5)
        try:
            r0 = run(cfg, {"HOLD": 0, "ACOAL": 0})
            r1 = run(cfg, {"HOLD": 1, "ACOAL": 0})
            r5 = run(cfg, {"HOLD": 5, "ACOAL": 0})
            r8 = run(cfg, {})
        except Exception:
            continue
        conc = r0['tp'] * r0['tpot']
        if not (2.0 <= r0['tdr'] / s1 <= 15.0 and 5 <= conc <= 150):
            continue
        n = len(res)
        json.dump(cfg, open("bankR/r%03d.json" % n, "w"))
        best = max(r0['tp'], r1['tp'])
        d = dict(i=n, K=K, S=S, lat=lat, bw=bw, bpt=bpt, L=L, ex=ex, R=R, conc=conc,
                 ratio=r0['tdr'] / s1,
                 tp0=r0['tp'], tp1=r1['tp'], tp5=r5['tp'], tp8=r8['tp'],
                 tpot0=r0['tpot'], tpot1=r1['tpot'], tpot5=r5['tpot'],
                 grp0=r0['mean_grp'], grp1=r1['mean_grp'], grp5=r5['mean_grp'],
                 occE=r0['occ']['E'], occC=r0['occ']['Cmax'], occU=r0['occ']['UP'],
                 lsh=max(r0['occ']['UPlat'], r0['occ']['DOWNlat']),
                 knee_ok=bool(r5['tp'] >= best * 0.98))
        res.append(d)
        print("%3d H1 %+7.2f%%  H5 %+7.2f%%  v8 %+7.2f%%  knee=%s  grp %5.1f/%5.1f/%5.1f  "
              "occE=%.2f occU=%.2f lsh=%.2f"
              % (n, 100 * (r1['tp'] / r0['tp'] - 1), 100 * (r5['tp'] / r0['tp'] - 1),
                 100 * (r8['tp'] / r0['tp'] - 1), "OK " if d['knee_ok'] else "BAD",
                 r0['mean_grp'], r1['mean_grp'], r5['mean_grp'],
                 d['occE'], d['occU'], d['lsh']), flush=True)
    json.dump(res, open("sweep2.json", "w"), indent=1)
    ok = sum(1 for r in res if r['knee_ok'])
    print("kept %d / tried %d   knee picked >=98%% of best on %d/%d" % (len(res), tried, ok, len(res)))


if __name__ == "__main__":
    main()
