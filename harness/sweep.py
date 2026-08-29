#!/usr/bin/env python3
"""Run the bank under each env setting, report score/tdr/tp/tpot deltas vs base,
and project the measured relative deltas onto the 22 real CF tests."""
import json, os, subprocess, sys, math, statistics as st

BASE = json.load(open("base.json"))
SOLVED = json.load(open("solved.json"))

def cf_score(p, tp, tdr, tpot):
    w = p['w_tp']; ntp = (tp - p['tp_base']) / (p['tp_UB'] - p['tp_base'])
    ntp = max(0.0, min(1.0, ntp))
    e1 = max(0.0, (tdr - p['SLO1']) / p['SLO1'])
    s2 = p['SLO2'] if p['SLO2'] is not None else float('inf')
    e2 = max(0.0, (tpot - s2) / s2) if math.isfinite(s2) else 0.0
    d = math.hypot(e1, e2); db = p['dist_base']
    nc = (max(0.0, 1 - d / db) if db and db > 0 else (1.0 if d == 0 else 0.0))
    return 1000 * (w * ntp + (1 - w) * nc)

USABLE = {k: v for k, v in SOLVED.items()
          if all(v.get(x) is not None for x in ('w_tp','tp_base','tp_UB','SLO1','dist_base'))}
CF_BASE = sum(v['score'] for v in SOLVED.values())

def project(dtp, dtdr, dtpot):
    """CF total if every test's metrics moved by these relative factors."""
    tot = 0.0
    for k, v in SOLVED.items():
        if k not in USABLE: tot += v['score']; continue
        tot += cf_score(v, v['tp']*(1+dtp), v['tdr']*(1+dtdr), v['tpot']*(1+dtpot))
    return tot

def run(env):
    e = dict(os.environ); e.update(env)
    r = subprocess.run([sys.executable, "runall.py", "./v8", "/tmp/_sw.json"],
                       capture_output=True, text=True, env=e)
    try: return json.load(open("/tmp/_sw.json")), r.returncode
    except Exception: return None, 1

def rel(new, old):
    if old is None or new is None: return None
    if old <= 0: return None
    return new / old - 1.0

CASES = [dict(zip(["_name"], [n])) | k for n, k in [
    ("RSPT=1",      {"RSPT": "1"}),
    ("PSPT=1",      {"PSPT": "1"}),
    ("RSPT+PSPT",   {"RSPT": "1", "PSPT": "1"}),
    ("SPT=0",       {"SPT": "0"}),
    ("LB=0",        {"LB": "0"}),
    ("EORD=A",      {"EORD": "A"}),
    ("EORD=C",      {"EORD": "C"}),
    ("EORD=D",      {"EORD": "D"}),
    ("CPF=0",       {"CPF": "0"}),
    ("TDRP=1",      {"TDRP": "1"}),
    ("ACOAL=0(v3)", {"ACOAL": "0"}),
    ("COAL=0",      {"COAL": "0"}),
    ("COAL=2",      {"COAL": "2"}),
    ("PSPLIT=1",    {"PSPLIT": "1"}),
    ("HOLD=1",      {"HOLD": "1"}),
    ("ADMIT_W=64",  {"ADMIT_W": "64"}),
    ("ADMIT_W=256", {"ADMIT_W": "256"}),
]]
if len(sys.argv) > 1:
    CASES = [c for c in CASES if any(a in c["_name"] for a in sys.argv[1:])]

nb = len(BASE); sb = sum(v['score'] for v in BASE.values())
print(f"baseline: mean score {sb/nb:.3f} over {nb} cfgs;  CF total {CF_BASE:.1f}")
print(f"{'case':14} {'Dscore':>8} {'win/los':>8} {'med.dtdr':>9} {'med.dtp':>9} {'med.dtpot':>10} "
      f"{'CFproj':>9} {'CFdelta':>8}")
for c in CASES:
    name = c.pop("_name")
    R, rc = run(c)
    if R is None: print(f"{name:14} *** run failed"); continue
    common = [k for k in BASE if k in R]
    ds = sum(R[k]['score'] - BASE[k]['score'] for k in common) / len(common)
    win = sum(1 for k in common if R[k]['score'] > BASE[k]['score'] + 1e-6)
    los = sum(1 for k in common if R[k]['score'] < BASE[k]['score'] - 1e-6)
    f = lambda m: [x for x in (rel(R[k][m], BASE[k][m]) for k in common) if x is not None]
    dtdr, dtp, dtpot = (st.median(f('tdr')) if f('tdr') else 0,
                        st.median(f('tp')) if f('tp') else 0,
                        st.median(f('tpot')) if f('tpot') else 0)
    pr = project(dtp, dtdr, dtpot)
    print(f"{name:14} {ds:+8.2f} {win:4d}/{los:<3d} {dtdr:+9.2%} {dtp:+9.2%} {dtpot:+10.2%} "
          f"{pr:9.1f} {pr-CF_BASE:+8.1f}")
