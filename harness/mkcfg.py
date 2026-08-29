#!/usr/bin/env python3
"""Config builder for CF 2251A local bank.  Table respects the statement:
   batch_size axis = L_in for the 3 prefill columns, member count for the 3 decode columns."""
import random, json, math

SIZES = [1,2,3,4,6,8,12,16,24,32,48,64,96,128,192,256,384,512,768,1024,1536,2048,3072,4096]

def table_gen(rng, shape="sublinear", sizes=SIZES):
    # prefill: roughly affine in L_in
    a1,b1 = rng.uniform(0.05,2.0),  rng.uniform(1e-4,5e-3)     # ppre
    a2,b2 = rng.uniform(0.5,5.0),   rng.uniform(2e-3,0.25)     # pproc (dominant)
    a3,b3 = rng.uniform(0.05,2.0),  rng.uniform(1e-4,5e-3)     # ppost
    # decode: sublinear in group size
    ex = {"sublinear":rng.uniform(0.55,0.85), "affine":1.0, "concave":rng.uniform(0.3,0.55)}[shape]
    c1,d1 = rng.uniform(0.05,1.5), rng.uniform(2e-3,0.08)      # dpre
    c2,d2 = rng.uniform(0.2,3.0),  rng.uniform(0.01,0.5)       # dproc
    c3,d3 = rng.uniform(0.05,1.5), rng.uniform(2e-3,0.08)      # dpost
    rows=[]
    for bs in sizes:
        r=[bs,
           a1+b1*bs, a2+b2*bs, a3+b3*bs,
           c1+d1*bs**ex, c2+d2*bs**ex, c3+d3*bs**ex]
        rows.append([r[0]]+[min(1e4,max(1e-3,v)) for v in r[1:]])
    return rows

def curve(rows,col):
    pts=sorted((r[0],r[1+col]) for r in rows if r[1+col]>=0)
    def f(x):
        if x<=pts[0][0]: return pts[0][1]
        if x>=pts[-1][0]: return pts[-1][1]
        lo,hi=0,len(pts)-1
        while hi-lo>1:
            m=(lo+hi)//2
            if pts[m][0]<=x: lo=m
            else: hi=m
        (x0,y0),(x1,y1)=pts[lo],pts[hi]
        return y0 if x1==x0 else y0+(y1-y0)*(x-x0)/(x1-x0)
    return f

def ref_serial(cfg):
    """tp_base / dist_base reference: strictly one request at a time, group size 1
       (the statement's 'fixed one-request-at-a-time reference schedule')."""
    f=[curve(cfg["table"],i) for i in range(6)]
    S=cfg["S"]; lat=cfg["latency_in_ms"]; bw=cfg["bandwidth_gbps"]; bpt=cfg["bytes_per_token"]
    X=lambda ln: lat+8.0*ln*bpt/(bw*1e6)
    t=0.0; tdrs=[]; gaps=[]; last=0.0
    for (at,li,lo) in cfg["requests"]:
        t=max(t,at)
        t+= S+f[0](li); t+=X(li); t+=S+f[1](li); t+=X(li); t+=S+f[2](li)
        tdrs.append(t-at)
        prev=None
        for _ in range(lo):
            t+= S+f[3](1); t+=X(1); t+=S+f[4](1); t+=X(1); t+=S+f[5](1)
            if prev is not None: gaps.append(t-prev)
            prev=t
        last=t
    span=last-min(r[0] for r in cfg["requests"])
    tot=sum(r[2] for r in cfg["requests"])
    tp=tot/span if span>0 else 0.0
    tdr=sum(tdrs)/len(tdrs)
    tpot=sum(gaps)/len(gaps) if gaps else 0.0
    return tp,tdr,tpot

def build(seed, K, R, S, lat, bw, bpt, L, shape, arrival, lin_rng, lout_rng,
          w_tp=0.5, slo_slack=(1.0,1.0), name=""):
    rng=random.Random(seed)
    tbl=table_gen(rng,shape)
    reqs=[]
    t=0.0
    for i in range(R):
        if arrival=="burst":     at=0.0
        elif arrival=="poisson": t+=rng.expovariate(1.0/arrival_gap); at=t
        elif arrival=="half":    at=0.0 if i<R//2 else (i-R//2)*rng.uniform(1,120)
        else:                    at=i*arrival
        reqs.append([at, rng.randint(*lin_rng), rng.randint(*lout_rng)])
    reqs.sort(key=lambda x:x[0])
    cfg=dict(K=K,S=float(S),latency_in_ms=lat,bandwidth_gbps=bw,bytes_per_token=bpt,
             num_layers=L,table=tbl,requests=reqs)
    tpb,tdrb,tpotb=ref_serial(cfg)
    cfg.update(SLO1=tdrb*slo_slack[0], SLO2=max(1e-3,tpotb*slo_slack[1]),
               tp_UB=tpb*8.0, tp_base=tpb, dist_base=1.0, w_tp=w_tp, w_c=1.0-w_tp)
    cfg["_name"]=name or f"s{seed}_K{K}_R{R}"
    return cfg
