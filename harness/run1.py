#!/usr/bin/env python3
import json,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from interactor import Judge, Violation
cfg=json.load(open(sys.argv[1])); b=sys.argv[2] if len(sys.argv)>2 else "./v8"
try:
    r=Judge(cfg,b).run()
    print("score=%9.3f  ntp=%.4f nc=%.4f  tp=%.6g  tdr=%.6g  tpot=%.6g  span=%.6g  grp=%.1f  E%%=%.1f Cmx%%=%.1f UP%%=%.1f DN%%=%.1f  frames=%d"%(
        r['score'],r['comp_tp'],r['comp_c'],r['tp'],r['tdr'],r['tpot'],r['span'],r['mean_grp'],
        100*r['occ']['E'],100*r['occ']['Cmax'],100*r['occ']['UP'],100*r['occ']['DOWN'],r['frames']))
except Violation as e:
    print("VIOLATION:",e)
