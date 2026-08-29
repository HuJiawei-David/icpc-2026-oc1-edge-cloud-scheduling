#!/usr/bin/env python3
"""Run the bank and report the JUDGE'S SCORE (the old runner reported geomean tp,
which is why local said 'neutral' while CF regressed)."""
import json, sys, glob, os, math, traceback, time
from interactor import Judge, Violation

binary = sys.argv[1] if len(sys.argv) > 1 else "./v8"
out    = sys.argv[2] if len(sys.argv) > 2 else "res.json"
pat    = sys.argv[3] if len(sys.argv) > 3 else ""
files = sorted(glob.glob("tests/*.json")) + sorted(glob.glob("bank/*.json"))
if pat: files = [f for f in files if pat in f]

print(f"{'cfg':30} {'score':>8} {'ntp':>6} {'nc':>6} {'tp':>11} {'tdr':>12} {'tpot':>10} "
      f"{'E%':>5} {'C%':>5} {'UP%':>5} {'DN%':>5} {'grp':>6} {'s':>5}")
res = {}; bad = 0; t00 = time.time()
for f in files:
    cfg = json.load(open(f)); name = os.path.basename(f)[:-5]
    t0 = time.time()
    try:
        r = Judge(cfg, binary).run(); o = r['occ']
        res[name] = {k: r[k] for k in ('score','tp','tdr','tpot','dist','comp_tp','comp_c',
                                       'span','frames','mean_grp','max_grp','n_tasks')}
        res[name]['occ'] = {k: o[k] for k in ('E','Cmax','UP','DOWN','latE') if k in o}
        res[name]['occ'] = dict(E=o['E'], Cmax=o['Cmax'], UP=o['UP'], DOWN=o['DOWN'])
        res[name]['wtp'] = cfg['w_tp']
        print(f"{name[:30]:30} {r['score']:8.2f} {r['comp_tp']:6.3f} {r['comp_c']:6.3f} "
              f"{r['tp']:11.5g} {r['tdr']:12.5g} {r['tpot']:10.4g} "
              f"{100*o['E']:5.1f} {100*o['Cmax']:5.1f} {100*o['UP']:5.1f} {100*o['DOWN']:5.1f} "
              f"{r['mean_grp']:6.1f} {time.time()-t0:5.1f}")
    except Violation as e:
        bad += 1; print(f"{name[:30]:30} *** {e}"[:150])
    except Exception:
        bad += 1; print(f"{name[:30]:30} *** CRASH"); traceback.print_exc()
json.dump(res, open(out, "w"), indent=1)
if res:
    tot = sum(v['score'] for v in res.values())
    print(f"--- MEAN SCORE = {tot/len(res):.3f}   (sum {tot:.1f} over {len(res)} cfgs)  "
          f"failures={bad}  wall={time.time()-t00:.0f}s")
sys.exit(1 if bad else 0)
