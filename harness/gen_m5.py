#!/usr/bin/env python3
"""M5 bank extension -> bankM5/.

Two gaps the M5 review flagged:
  * the fence band w_tp in [0.7, 0.9) is EMPTY in the existing bank (bank uses
    {0..0.65, 0.9, 1.0}, bankR is all 0.5), yet t13 (0.75) and t5 (0.8) live
    there and amendment 2 moves the M4 arming fence across it;
  * the controller's J runs at the test's own weights, so the tp-heavy regime
    (t5 0.8 / t6 0.9) needs configs AT those weights, not only bankR's 0.5.

Configs: t5/t6-class = prefill-saturated, decode-heavy (long/mixed L_out),
sublinear decode tables (batching pays), K in {4,8}, load 1.5-2.5.
  c01_w075 .. c04_w090   the fence band + t6 anchor
  c05_w035_guard         controller-on (w_tp > 0.25) with w_c = 0.65 >= 0.6:
                         pg2 budget holds overlap controller windows -> exercises
                         the "guarded" pseudo-arm path (amendment 3)
  c06_w050_K8            y072/r-class shape at K=8 for the wave arm
"""
import json, os, random, sys
import bank as B

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "bankM5")
os.makedirs(OUT, exist_ok=True)

CASES = [  # (name, K, lout, load, arrival, w_tp, L, lat, bw, bpt, S)
    ("c01_t13c_w075", 4, "long",  1.8, "poisson", 0.75,  8,  2.0, 10.0,  500, 1.0),
    ("c02_t5c_w080",  4, "mixed", 2.0, "burst",   0.80, 16, 10.0,  1.0, 2000, 2.0),
    ("c03_t5c_w085",  8, "long",  1.5, "poisson", 0.85,  4,  0.5, 10.0,  500, 1.0),
    ("c04_t6c_w090",  8, "mixed", 2.5, "burst",   0.90, 16,  2.0,  1.0, 2000, 2.0),
    ("c05_w035_guard",4, "mixed", 2.0, "poisson", 0.35, 16, 10.0,  1.0, 2000, 1.0),
    ("c06_w050_K8",   8, "long",  2.0, "burst",   0.50,  8,  0.5, 10.0,  500, 1.0),
]

for i, (name, K, lout, load, arr, wtp, L, lat, bw, bpt, S) in enumerate(CASES):
    rng = random.Random(9700 + i * 31)
    tbl = B.table_gen(rng, "sublinear")           # decode batching pays
    part = dict(K=K, S=S, latency_in_ms=lat, bandwidth_gbps=bw, bytes_per_token=bpt,
                num_layers=L, table=tbl)
    per = {"long": 250, "mixed": 32}[lout]
    R = max(8, min(2000, int(4000 / per)))
    reqs = B.make_requests(rng, R, arr, lout, load, part)
    cfg = dict(part, requests=reqs)
    cfg.update(B.derive(cfg))
    cfg["w_tp"] = wtp
    cfg["w_c"] = 1.0 - wtp
    json.dump(cfg, open(os.path.join(OUT, name + ".json"), "w"))
    print(name, f"K={K} R={len(reqs)} sumLout={sum(r[2] for r in reqs)} "
                f"SLO1={cfg['SLO1']:.1f} SLO2={cfg['SLO2']:.2f} dist_base={cfg['dist_base']:.2f}")
print("6 configs -> bankM5/")
