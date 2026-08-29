#!/usr/bin/env python3
"""Per-config best over knob settings = an approximation of the achievable
ceiling.  If some setting beats the default a lot on a stratum, the question
becomes whether a table-derived rule can pick it ONLINE (CF sets no env vars)."""
import json, glob, os, sys, itertools, statistics as st
from interactor import Judge

SETTINGS = [
    ("default",   {}),
    ("EORD=A",    {"EORD":"A"}), ("EORD=C",{"EORD":"C"}), ("EORD=D",{"EORD":"D"}),
    ("CPF=0",     {"CPF":"0"}),
    ("HOLD=1",    {"HOLD":"1"}), ("HOLD=2",{"HOLD":"2"}), ("HOLD=3",{"HOLD":"3"}),
    ("HOLD=4",    {"HOLD":"4"}), ("HOLD=5",{"HOLD":"5"}),
    ("ACOAL=0",   {"ACOAL":"0"}), ("ACOAL=2",{"ACOAL":"2"}), ("ACOAL=3",{"ACOAL":"3"}),
    ("COAL=0",    {"COAL":"0"}),  ("COAL=2",{"COAL":"2"}),
    ("SPT=0",     {"SPT":"0"}),   ("RSPT=1",{"RSPT":"1"}), ("PSPT=1",{"PSPT":"1"}),
    ("LB=0",      {"LB":"0"}),
    ("TDRP=1",    {"TDRP":"1"}),
    ("PSPLIT=1",  {"PSPLIT":"1"}),
    ("WAVES=2",   {"WAVES":"2"}),
    ("MCAP=8",    {"MCAP":"8"}),  ("MCAP=64",{"MCAP":"64"}),
    ("ADMIT_W=8", {"ADMIT_W":"8"}), ("ADMIT_W=64",{"ADMIT_W":"64"}),
]
pat = sys.argv[1] if len(sys.argv) > 1 else "tiny"
files = sorted(glob.glob(f"{pat}/*.json"))
out = {}
for f in files:
    cfg = json.load(open(f)); n = os.path.basename(f)[:-5]
    row = {}
    for label, env in SETTINGS:
        for k, v in env.items(): os.environ[k] = v
        try: r = Judge(cfg, "./v8").run(); row[label] = (r['score'], r['tp'], r['tdr'], r['tpot'])
        except Exception: row[label] = None
        for k in env: os.environ.pop(k, None)
    out[n] = row
json.dump(out, open(f"best_{pat}.json","w"))

dflt = {n: r["default"] for n, r in out.items() if r.get("default")}
gains, wins = [], {}
for n, r in out.items():
    if not r.get("default"): continue
    b = max((v[0], l) for l, v in r.items() if v)
    g = b[0] - r["default"][0]
    gains.append(g)
    if g > 1e-6: wins[b[1]] = wins.get(b[1], 0) + 1
print(f"--- {pat}: {len(dflt)} configs ---")
print(f"mean score at default : {st.mean(v[0] for v in dflt.values()):.2f}")
print(f"mean score at per-cfg best: {st.mean(v[0] for v in dflt.values())+st.mean(gains):.2f}"
      f"   (headroom +{st.mean(gains):.2f} mean, {sum(1 for g in gains if g>1e-6)} cfgs improvable)")
print("which setting wins, when any does:")
for l, c in sorted(wins.items(), key=lambda x: -x[1]): print(f"   {l:12} wins on {c:3d} configs")
print("\nbiggest single-config gains:")
rows = sorted(((max((v[0],l) for l,v in r.items() if v)[0]-r["default"][0],
                max((v[0],l) for l,v in r.items() if v)[1], n, r) for n,r in out.items() if r.get("default")),
              reverse=True)[:10]
for g, l, n, r in rows:
    d = r["default"]; b = r[l]
    print(f"  {n[:22]:22} {d[0]:7.1f} -> {b[0]:7.1f} ({g:+7.1f}) via {l:10} "
          f"tp {b[1]/d[1]-1:+7.1%}  tdr {b[2]/d[2]-1:+7.1%}")
