#!/usr/bin/env python3
"""Where does the capacity go?  For each config: bottleneck resource, how much of
its busy time is pure schedule cost S, and the mean group size at each step."""
import json, glob, os, sys
from interactor import Judge
rows=[]
for f in sorted(glob.glob("bank/*.json")):
    cfg=json.load(open(f)); n=os.path.basename(f)[:-5]
    try: r=Judge(cfg,"./v8").run()
    except Exception as e: print(f"{n[:26]:26} FAIL {str(e)[:40]}"); continue
    o=r['occ']; w=r['waste']
    b=max([('E',o['E']),('C',o['Cmax']),('UP',o['UP']),('DN',o['DOWN'])],key=lambda x:x[1])
    g=lambda k: w['grp'][k]/w['nstep'][k] if w['nstep'].get(k) else 0
    rows.append((b[1],n,b[0],o,w,g('DPRE'),g('DPROC'),g('DPOST'),r))
print(f"{'cfg':26} {'btl':>4} {'occ%':>5} {'E%':>5} {'C%':>5} {'E_S%':>5} {'C_S%':>5} "
      f"{'Edec%':>6} {'Cdec%':>6} {'gDPRE':>7} {'gDPROC':>7} {'gDPOST':>7}")
for occ,n,b,o,w,g1,g2,g3,r in sorted(rows,key=lambda x:-x[0]):
    print(f"{n[:26]:26} {b:>4} {100*occ:5.1f} {100*o['E']:5.1f} {100*o['Cmax']:5.1f} "
          f"{100*w['E_S']:5.1f} {100*w['C_S']:5.1f} {100*w['E_dec']:6.1f} {100*w['C_dec']:6.1f} "
          f"{g1:7.1f} {g2:7.1f} {g3:7.1f}")
sat=[x for x in rows if x[0]>0.85]
print(f"\n--- {len(sat)}/{len(rows)} configs have a resource >85% busy ---")
import statistics as st
for lbl,idx in (("E_S%",'E_S'),("C_S%",'C_S')):
    v=[100*x[4][idx] for x in sat]
    print(f"  saturated: median {lbl} = {st.median(v):.1f}   max = {max(v):.1f}")
