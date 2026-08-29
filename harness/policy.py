#!/usr/bin/env python3
"""Evaluate candidate ACOAL gate settings over the saved bank.
Baseline is HOLD=0 ACOAL=0 (= v3).  Reports geomean tp ratio, median, worst, #losses."""
import json, sys, os, io, glob, math, contextlib, statistics as st
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from interactor import Judge, Violation

POLICIES = [
    ("v3   HOLD=0 ACOAL=0",        {"HOLD": 0, "ACOAL": 0}),
    ("v8   default",               {}),
    ("A  ACOAL_LS=0",              {"ACOAL_LS": 0.0}),
    ("B  ACOAL_LS=0 G=1.0",        {"ACOAL_LS": 0.0, "ACOAL_G": 1.0}),
    ("C  ACOAL_G=1.0",             {"ACOAL_G": 1.0}),
    ("D  ACOAL_LS=0 G=1.0 E=0.0",  {"ACOAL_LS": 0.0, "ACOAL_G": 1.0, "ACOAL_E": 0.0}),
]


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


files = sorted(glob.glob("bankR/*.json"))
base = {}
res = {name: {} for name, _ in POLICIES}
for f in files:
    cfg = json.load(open(f))
    try:
        b = run(cfg, {"HOLD": 0, "ACOAL": 0})
    except Exception:
        continue
    base[f] = b['tp']
    for name, env in POLICIES:
        try:
            r = run(cfg, env)
            res[name][f] = r['tp']
        except Exception:
            pass

print("%-24s %9s %9s %9s %9s %9s" % ("policy", "geomean", "median", "worst", "best", "#losses"))
for name, _ in POLICIES:
    v = [res[name][f] / base[f] - 1 for f in files if f in res[name] and base.get(f)]
    if not v:
        continue
    g = math.exp(sum(math.log(1 + x) for x in v) / len(v)) - 1
    print("%-24s %+8.2f%% %+8.2f%% %+8.2f%% %+8.2f%% %6d/%d"
          % (name, 100 * g, 100 * st.median(v), 100 * min(v), 100 * max(v),
             sum(1 for x in v if x < -0.005), len(v)))
json.dump({k: {f: v for f, v in d.items()} for k, d in res.items()},
          open("policy.json", "w"), indent=1)
