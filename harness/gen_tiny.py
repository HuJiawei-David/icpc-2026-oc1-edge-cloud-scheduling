#!/usr/bin/env python3
"""Tiny-R stratum.  CF #14 reconstructs to R=2 and #3 to R~=3, together worth
~1080 points, and the bank had nothing below R=16.  On these the schedule is
almost enumerable, so 'how much better than one-at-a-time are we' is a sharp
question with a knowable answer."""
import json, os, random, bank as B
os.makedirs("tiny", exist_ok=True)
n = 0
for R in (2, 3, 4, 6, 8, 12):
    for K in (1, 2, 4, 8):
        for lout in ("one", "short", "long"):
            n += 1
            rng = random.Random(4200 + n * 31)
            lat = rng.choice([0.001, 0.5, 2.0, 10.0, 50.0])
            bw, bpt = rng.choice([(100.0,1), (10.0,500), (1.0,2000), (0.5,20000), (0.01,125000)])
            S = rng.choice([1.0, 2.0, 5.0, 10.0])
            L = rng.choice([1, 4, 16, 64])
            part = dict(K=K, S=S, latency_in_ms=lat, bandwidth_gbps=bw, bytes_per_token=bpt,
                        num_layers=L, table=B.table_gen(rng, rng.choice(["sublinear","affine","concave"])))
            louts = {"one": [1]*R, "short": [rng.randint(1,8) for _ in range(R)],
                     "long": [rng.randint(64,512) for _ in range(R)]}[lout]
            reqs = [[0.0, rng.randint(1,4096), o] for o in louts]     # burst, like #3/#14
            cfg = dict(part, requests=reqs); cfg.update(B.derive(cfg))
            cfg["w_tp"] = rng.choice([0.0, 0.35, 0.5, 0.65, 1.0]); cfg["w_c"] = 1 - cfg["w_tp"]
            json.dump(cfg, open(f"tiny/y{n:03d}_R{R}_K{K}_{lout}.json", "w"))
print(n, "tiny configs")
