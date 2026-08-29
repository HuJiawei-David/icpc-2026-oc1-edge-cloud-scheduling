#!/usr/bin/env python3
"""v17 gate configs (G-S1 / G-S2 / G-J / G-T2), OFFICIAL scoring semantics:
   SLO1 = 3S + mean_i[ppre+pproc+ppost+2X(Lin)]   (F4 zero-queue prefill floor)
   SLO2 = 3S + dpre(1)+dproc(1)+dpost(1)+2X(1)    (single-request decode loop)
   tp_base/dist_base from the serial one-at-a-time reference; tp_UB below the decode
   f(N) plateau so the scored rate needs pool (the g3 recipe of gates_v16 2)."""
import json, math, random, os, sys
sys.path.insert(0, "/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/harness")
from mkcfg import curve, ref_serial

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "g17")
os.makedirs(OUT, exist_ok=True)

def mktable(kind, rng):
    """decode columns strongly sublinear => f(N) rises steeply (the mill exists)."""
    rows = []
    sizes = [1,2,3,4,6,8,12,16,24,32,48,64,96,128,192,256,384,512,768,1024,1536,2048,4096]
    if kind == "eb":      # decode E-bound: dpre/dpost dominant, sublinear
        p = dict(a1=.6,b1=1e-3, a2=3.,b2=8e-3, a3=.5,b3=1e-3,
                 c1=1.2,d1=.05, c2=.6,d2=.02, c3=1.2,d3=.05, ex=.42)
    elif kind == "cb":    # cloud-bound: dproc dominant, batching knee
        p = dict(a1=.3,b1=5e-4, a2=4.,b2=1e-2, a3=.3,b3=5e-4,
                 c1=.3,d1=.01, c2=2.5,d2=.35, c3=.3,d3=.01, ex=.38)
    elif kind == "knee":  # sharp batching knee (barrier-like physics)
        p = dict(a1=.3,b1=5e-4, a2=2.,b2=6e-3, a3=.3,b3=5e-4,
                 c1=.5,d1=.008, c2=6.,d2=.05, c3=.5,d3=.008, ex=.30)
    else:                 # balanced high-rate (t22-like)
        p = dict(a1=.4,b1=8e-4, a2=2.5,b2=6e-3, a3=.4,b3=8e-4,
                 c1=.7,d1=.02, c2=1.1,d2=.06, c3=.7,d3=.02, ex=.5)
    for bs in sizes:
        rows.append([bs,
            p['a1']+p['b1']*bs, p['a2']+p['b2']*bs, p['a3']+p['b3']*bs,
            max(1e-3,p['c1']+p['d1']*bs**p['ex']),
            max(1e-3,p['c2']+p['d2']*bs**p['ex']),
            max(1e-3,p['c3']+p['d3']*bs**p['ex'])])
    return rows

def plateau_rate(cfg):
    """coarse decode plateau estimate over (G,mu) at pool 1024 — mirrors beatModel"""
    f = [curve(cfg["table"], i) for i in range(6)]
    S = cfg["S"]; lat = cfg["latency_in_ms"]
    wire = 8.0*cfg["bytes_per_token"]/(cfg["bandwidth_gbps"]*1e6)
    K = cfg["K"]; N = 1024.0
    best = 0.0
    for G in [1,2,3,4,6,8,12,16,24,32]:
        for mu in ([0,1] if K > 1 else [0]):
            m = math.ceil(N/(G*K)); M = min(N, m*K); kU = math.ceil(M/max(1,m))
            e = (kU*(S+f[3](m))+S+f[5](M)) if mu else (2*S+f[3](M)+f[5](M))
            up = kU*lat+M*wire; cl = S+f[4](m)
            beat = max(e, cl, up)
            RT = S+f[3](M)+up+S+f[4](m)+up+S+f[5](M)
            r = M/max(1e-9, max(beat, RT/G))
            best = max(best, r)
    return best

def official(cfg, w_tp, ub_frac=0.6, ub_abs=None):
    f = [curve(cfg["table"], i) for i in range(6)]
    S = cfg["S"]; lat = cfg["latency_in_ms"]
    X = lambda ln: lat+8.0*ln*cfg["bytes_per_token"]/(cfg["bandwidth_gbps"]*1e6)
    reqs = cfg["requests"]
    slo1 = 3*S + sum(f[0](li)+f[1](li)+f[2](li)+2*X(li) for _,li,_ in reqs)/len(reqs)
    slo2 = 3*S + f[3](1)+f[4](1)+f[5](1)+2*X(1)
    cfg.update(SLO1=slo1, SLO2=slo2)
    tpb, tdrb, tpotb = ref_serial(cfg)
    ex1 = max(0.0,(tdrb-slo1)/slo1); ex2 = max(0.0,(tpotb-slo2)/slo2)
    db = math.hypot(ex1, ex2)
    ub = ub_abs if ub_abs is not None else max(tpb*1.5, ub_frac*plateau_rate(cfg))
    cfg.update(tp_base=tpb, tp_UB=ub, dist_base=max(1e-6, db), w_tp=w_tp, w_c=1.0-w_tp)
    return cfg

def paced(rng, R, gap_lo, gap_hi, lin, lout):
    t = 0.0; reqs = []
    for i in range(R):
        t += rng.uniform(gap_lo, gap_hi)
        reqs.append([t, rng.randint(*lin), lout(rng)])
    return reqs

def base(K, S, lat, bw, bpt, L, table, reqs):
    return dict(K=K, S=float(S), latency_in_ms=float(lat), bandwidth_gbps=float(bw),
                bytes_per_token=int(bpt), num_layers=L, table=table, requests=reqs)

cfgs = {}
rng = random.Random(1717)

# --- G-S1: g3-style official-semantics mill physics (arrival-paced) ---
lo_cap = lambda mu, cap: (lambda r: min(cap, max(1, int(r.expovariate(1.0/mu)))))
cfgs["g17_eb"] = official(base(4,1.0,0.5,10,20000,8, mktable("eb",rng),
    paced(rng,600,1.2,4.0,(16,256),lo_cap(35,100))), 0.80)
cfgs["g17_cb"] = official(base(4,1.0,0.5,10,20000,8, mktable("cb",rng),
    paced(rng,600,1.5,4.5,(16,256),lo_cap(35,100))), 0.80)
cfgs["g17_lb"] = official(base(4,1.0,12.0,2.0,120000,8, mktable("t22",rng),
    paced(rng,500,2.0,6.0,(16,192),lo_cap(30,100))), 0.80)
cfgs["g17_t22"] = official(base(8,1.0,0.2,20,15000,4, mktable("t22",rng),
    paced(rng,800,0.8,2.4,(8,128),lo_cap(40,100))), 0.55)

# --- G-S1: fixed-pool (all-arrive-t0) knee physics at N in {256, 2000} ---
r2 = random.Random(99)
cfgs["g17_knee256"] = official(base(4,1.0,0.5,10,20000,8, mktable("knee",r2),
    [[0.0, r2.randint(8,64), min(100,max(1,int(r2.expovariate(1/40.))))] for _ in range(256)]), 0.85)
cfgs["g17_knee2000"] = official(base(4,1.0,0.5,10,20000,8, mktable("knee",r2),
    [[0.0, r2.randint(8,64), min(100,max(1,int(r2.expovariate(1/40.))))] for _ in range(2000)]), 0.90)

# --- G-S1: straggler tail (F6): uncapped exp L_out, heavy tails arrive throughout ---
r3 = random.Random(4242)
strag = paced(r3,300,1.0,5.0,(16,128),lambda r: min(512,max(1,int(r.expovariate(1/60.)))))
cfgs["g17_strag"] = official(base(4,1.0,0.5,10,20000,8, mktable("knee",r3), strag), 0.80)

# --- G-S1: #12-mimic: tiny tokens, extreme wire, w_tp=.99 ---
r4 = random.Random(12)
m12 = [[i*400.0, r4.randint(1,4), r4.randint(1,6)] for i in range(9)]
cfgs["g17_m12"] = official(base(2,2.0,30.0,0.005,1000000,8, mktable("t22",r4), m12),
                           0.99, ub_abs=None, ub_frac=0.5)

# --- G-S2: adversarial flood, O-class constants (search must never trigger) ---
r5 = random.Random(7)
flood = [[0.0, r5.randint(64,512), 100] for _ in range(2000)]
cfgs["g17_floodO"] = official(base(4,1.0,0.5,10,20000,8, mktable("cb",r5), flood), 0.15,
                              ub_abs=0.15)
# --- G-S2: largest M-mimic, forced-search stress (default path IS the search) ---
r6 = random.Random(8)
mstr = paced(r6,2000,0.15,0.7,(8,64),lambda r: 100)
cfgs["g17_mstress"] = official(base(4,1.0,0.5,10,20000,8, mktable("cb",r6), mstr), 0.90)

# --- G-J: arrival-paced coexistence, 4 binding resources ---
r7 = random.Random(21)
cfgs["g17_jcb"] = official(base(2,1.0,0.5,10,20000,8, mktable("cb",r7),
    paced(r7,400,3.0,9.0,(64,512),lo_cap(30,80))), 0.80)
cfgs["g17_jeb"] = official(base(2,1.0,0.5,10,20000,8, mktable("eb",r7),
    paced(r7,400,3.0,9.0,(64,512),lo_cap(30,80))), 0.80)
cfgs["g17_jlb"] = official(base(2,1.0,8.0,1.5,150000,8, mktable("t22",r7),
    paced(r7,300,4.0,12.0,(32,256),lo_cap(25,80))), 0.80)
cfgs["g17_jmix"] = official(base(4,1.0,2.0,5.0,60000,16, mktable("t22",r7),
    paced(r7,400,2.5,8.0,(32,384),lo_cap(30,80))), 0.75)

for name, cfg in cfgs.items():
    cfg["_name"] = name
    with open(os.path.join(OUT, name+".json"), "w") as fh:
        json.dump(cfg, fh)
    tot = sum(r[2] for r in cfg["requests"])
    wtp=cfg["w_tp"]; ub=cfg["tp_UB"]; db=cfg["dist_base"]
    if db==0 and cfg["w_c"]>0: cls="F"
    elif wtp>=0.99 or (wtp>=0.45 and ub>=0.2): cls="M"
    elif db>=30 and ub<0.2: cls="O"
    elif wtp>=0.6: cls="M"
    else: cls="L"
    print(f"{name}: R={len(cfg['requests'])} sumL={tot} SLO1={cfg['SLO1']:.1f} SLO2={cfg['SLO2']:.2f} "
          f"tp_base={cfg['tp_base']:.4g} tp_UB={cfg['tp_UB']:.4g} dist_base={db:.4g} w_tp={wtp} cls={cls}")
