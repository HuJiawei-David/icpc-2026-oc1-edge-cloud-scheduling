#!/usr/bin/env python3
"""v18 G-PULSE gate configs, OFFICIAL scoring semantics (F4 SLO identities +
serial-reference dist_base + tp_UB below the decode f(N) plateau), per
handoff_v18 6: >= 6 coexistence configs from the g17 jcb/jeb/jmix recipe at
OFFICIAL FLAGSHIP SCALE (R up to 2000, sumL up to 2e5 — the mill phase must
dominate the span the way it does on #5/#6), plus a #13-mimic (small
dist_base => short windows) and the #22-mimic (E-bound => pulse declines;
g17_t22 already exists)."""
import json, math, random, os, sys
sys.path.insert(0, "/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/harness")
from gen_g17 import mktable, official, base, paced, lo_cap  # reuse the recipe verbatim

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "g18")
os.makedirs(OUT, exist_ok=True)

cfgs = {}

# --- flagship-scale cloud-bound coexistence (the #5/#6 class: the gate's win column) ---
r = random.Random(1801)
cfgs["g18_cb1"] = official(base(2, 1.0, 0.5, 10, 20000, 8, mktable("cb", r),
    paced(r, 1500, 0.6, 2.4, (16, 256), lo_cap(130, 512))), 0.80)
r = random.Random(1802)
cfgs["g18_cb2"] = official(base(4, 1.0, 0.5, 10, 20000, 8, mktable("cb", r),
    paced(r, 2000, 0.5, 2.0, (16, 192), lo_cap(95, 512))), 0.90)
r = random.Random(1803)  # sharper batching knee, slower arrivals (pool hovers low)
cfgs["g18_cb3"] = official(base(2, 1.0, 0.5, 10, 20000, 8, mktable("knee", r),
    paced(r, 1000, 1.5, 4.5, (32, 384), lo_cap(150, 512))), 0.80)
# --- E-coupled at scale (decline expected) ---
r = random.Random(1804)
cfgs["g18_eb1"] = official(base(2, 1.0, 0.5, 10, 20000, 8, mktable("eb", r),
    paced(r, 1500, 0.6, 2.4, (16, 256), lo_cap(130, 512))), 0.80)
# --- link/mixed at scale ---
r = random.Random(1805)
cfgs["g18_mix1"] = official(base(4, 1.0, 2.0, 5.0, 60000, 16, mktable("t22", r),
    paced(r, 1200, 0.8, 3.0, (32, 384), lo_cap(120, 512))), 0.75)
# --- burst-arrival cloud-bound (all early, pure mill afterwards) ---
r = random.Random(1806)
burst = [[t * 0.4, r.randint(16, 256), min(512, max(1, int(r.expovariate(1 / 110.))))]
         for t in range(1400)]
cfgs["g18_cbburst"] = official(base(2, 1.0, 0.5, 10, 20000, 8, mktable("cb", r), burst), 0.80)
# --- #13-mimic: same cloud physics, sparse arrivals => tiny dist_base, tpot priced ---
r = random.Random(1813)
cfgs["g18_m13"] = official(base(2, 1.0, 0.5, 10, 20000, 8, mktable("cb", r),
    paced(r, 250, 20.0, 60.0, (16, 256), lo_cap(40, 150))), 0.75)

for name, cfg in cfgs.items():
    cfg["_name"] = name
    with open(os.path.join(OUT, name + ".json"), "w") as fh:
        json.dump(cfg, fh)
    tot = sum(q[2] for q in cfg["requests"])
    la = cfg["requests"][-1][0]
    print(f"{name}: R={len(cfg['requests'])} sumL={tot} lastArr={la:.0f} "
          f"SLO1={cfg['SLO1']:.1f} SLO2={cfg['SLO2']:.2f} tp_base={cfg['tp_base']:.4g} "
          f"tp_UB={cfg['tp_UB']:.4g} dist_base={cfg['dist_base']:.4g} w_tp={cfg['w_tp']}")
