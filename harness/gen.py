#!/usr/bin/env python3
"""Stratified bank across the FULL spec ranges.  Strata that the old bank missed
and that the CF feedback says matter: L_out up to 512, saturated arrivals,
L_out==1 (no decode gaps at all -> pure TDR tests, like CF #9/#15/#18/#21),
and link-latency vs link-bandwidth regimes."""
import json, os, random, sys, bank as B

os.makedirs("bank", exist_ok=True)
budget = int(sys.argv[1]) if len(sys.argv) > 1 else 4000   # max sum(L_out) per config

CASES = []
# (K, R, shape, lout, load, lat, bw, bpt, S, L, tableshape)
for K in (1, 2, 4, 8):
    for lout in ("one", "short", "long", "mixed"):
        for load in (0.5, 1.0, 2.0):
            CASES.append((K, lout, load))

n = 0
for (K, lout, load) in CASES:
    n += 1
    rng = random.Random(7000 + n * 17)
    lat = rng.choice([0.001, 0.5, 2.0, 10.0, 50.0])
    bw, bpt = rng.choice([(100.0, 1), (10.0, 500), (1.0, 2000), (0.5, 20000), (0.01, 125000)])
    S = rng.choice([1.0, 2.0, 5.0, 10.0])
    L = rng.choice([1, 4, 16, 64])
    shape = {0.5: "poisson", 1.0: "poisson", 2.0: "burst"}[load]
    tshape = rng.choice(["sublinear", "sublinear", "affine", "concave"])
    per = {"one": 1, "short": 4, "long": 250, "mixed": 32}[lout]
    R = max(2, min(2000, int(budget / per)))
    part = dict(K=K, S=S, latency_in_ms=lat, bandwidth_gbps=bw, bytes_per_token=bpt,
                num_layers=L, table=B.table_gen(rng, tshape))
    reqs = B.make_requests(rng, R, shape, lout, load, part)
    cfg = dict(part, requests=reqs)
    cfg.update(B.derive(cfg))
    # weights: sweep the whole simplex, the old bank only ever used 0.5/0.5
    cfg["w_tp"] = rng.choice([0.0, 0.05, 0.25, 0.5, 0.65, 0.9, 1.0])
    cfg["w_c"] = 1.0 - cfg["w_tp"]
    name = f"b{n:03d}_K{K}_{lout}_ld{load}_lat{lat}_bw{bw}"
    json.dump(cfg, open(f"bank/{name}.json", "w"))
print(f"{n} configs, sum L_out per config <= {budget}")
