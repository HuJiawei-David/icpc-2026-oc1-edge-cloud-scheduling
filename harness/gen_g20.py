#!/usr/bin/env python3
"""v20 gate configs (G-L / G-END), OFFICIAL scoring semantics (the gen_g17 recipe).

L-cluster family (G-L): keyed to the decoded L fingerprints (gates_v19 1.4 + T4):
mean L_out in [2,4); #3 K=1 layers>8 w_tp=0; #4 K<=4 layers>8 w_tp=.30 drain-shaped;
#7 K>4 layers>8 w_tp=0; #8 K<=4 layers<=8 w_tp=.15. Plus a clumped-arrival variant
(the lessons_learned self-interference physics) and a link-latency-bound variant.

G-END extras: an engineered straggler drain (uncapped L_out tail) and a second
#12-mimic (wire-bound, w_tp .99, < 64 tokens) at different K/layers.
"""
import json, math, random, os, sys
sys.path.insert(0, "/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/harness")
from gen_g17 import mktable, official, base, paced

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "g20")
os.makedirs(OUT, exist_ok=True)

cfgs = {}
rng = random.Random(2020)

def lout_range(rng, lo, hi):
    return lambda r: r.randint(lo, hi)

# --- G-L: the L-cluster family (mean L_out ~2-3, latency-weighted) ---
# #3 mimic: K=1, deep layers, pure latency, arrival-paced with mild clumping
cfgs["g20_l3"] = official(base(1, 1.0, 2.0, 5, 60000, 12, mktable("t22", rng),
    paced(rng, 240, 1.0, 14.0, (32, 512), lout_range(rng, 1, 4))), 0.00)
# #4 mimic: K=4, deep layers, mixed weight
cfgs["g20_l4"] = official(base(4, 1.0, 1.0, 8, 40000, 12, mktable("t22", rng),
    paced(rng, 320, 0.8, 8.0, (32, 384), lout_range(rng, 1, 5))), 0.30)
# #7 mimic: K=8, deep layers, pure latency
cfgs["g20_l7"] = official(base(8, 1.0, 0.8, 10, 30000, 12, mktable("t22", rng),
    paced(rng, 400, 0.5, 5.0, (16, 384), lout_range(rng, 1, 4))), 0.00)
# #8 mimic: K=4, shallow layers, latency-heavy
cfgs["g20_l8"] = official(base(4, 1.0, 1.5, 6, 50000, 6, mktable("eb", rng),
    paced(rng, 280, 0.8, 7.0, (24, 320), lout_range(rng, 1, 4))), 0.15)

# clumped arrivals (self-interference inside clumps; K=4 deep layers)
def clumped(rng, nclump, per, gap_in, gap_between, lin, lout):
    t, reqs = 0.0, []
    for c in range(nclump):
        t += rng.uniform(*gap_between)
        tc = t
        for i in range(per):
            tc += rng.uniform(*gap_in)
            reqs.append([tc, rng.randint(*lin), lout(rng)])
    reqs.sort(key=lambda r: r[0])
    return reqs
cfgs["g20_lclump"] = official(base(4, 1.0, 1.0, 8, 40000, 12, mktable("t22", rng),
    clumped(rng, 24, 12, (0.0, 0.4), (60.0, 140.0), (32, 384),
            lout_range(rng, 1, 4))), 0.30)
# link-latency-bound flavor (big latency, small bw: UP queue is the binding cause)
cfgs["g20_llat"] = official(base(4, 1.0, 20.0, 0.8, 120000, 8, mktable("t22", rng),
    paced(rng, 220, 2.0, 12.0, (16, 256), lout_range(rng, 1, 4))), 0.15)

# --- G-END extras ---
# engineered straggler drain: one long-L_out tail inside a short-L_out crowd
def strag_reqs(rng, R, gap, lin):
    reqs = []
    t = 0.0
    for i in range(R):
        t += rng.uniform(0.2, gap)
        lo = 480 if i % 97 == 3 else max(1, int(rng.expovariate(1 / 6.0)))
        reqs.append([t, rng.randint(*lin), min(512, lo)])
    return reqs
cfgs["g20_strag2"] = official(base(4, 1.0, 0.5, 10, 20000, 8, mktable("cb", rng),
    strag_reqs(rng, 200, 2.2, (16, 256))), 0.85)
# second #12-mimic: wire-bound tiny instance, other K/layers corner
r3 = random.Random(31)
cfgs["g20_m12b"] = official(base(4, 2.0, 8.0, 0.02, 500000, 4, mktable("t22", r3),
    [[i * 3.0, r3.randint(64, 1024), r3.randint(1, 4)] for i in range(12)]), 0.99,
    ub_abs=None)

for name, c in cfgs.items():
    with open(os.path.join(OUT, name + ".json"), "w") as f:
        json.dump(c, f)
    tot = sum(r[2] for r in c["requests"])
    print("%-12s K=%d L=%2d w_tp=%.2f SLO1=%.4g SLO2=%.4g tp_UB=%.4g dist_base=%.4g R=%d totL=%d"
          % (name, c["K"], c["num_layers"], c["w_tp"], c["SLO1"], c["SLO2"],
             c["tp_UB"], c["dist_base"], len(c["requests"]), tot))
