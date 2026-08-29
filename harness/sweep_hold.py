#!/usr/bin/env python3
"""Scan config space for the SIGN of the strict-D-PRE-hold effect (v3 vs v4),
   restricted to the CF #5/#6 regime, recording v8's online meters as candidate
   predictors of that sign."""
import json,sys,os,math,random,itertools,subprocess,io,contextlib
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from interactor import Judge, Violation
import mkcfg

SZ=mkcfg.SIZES
def tbl(pp,pc,ps,dp,dc,ds,ex):
    return [[b, pp[0]+pp[1]*b, pc[0]+pc[1]*b, ps[0]+ps[1]*b,
                dp[0]+dp[1]*b**ex, dc[0]+dc[1]*b**ex, ds[0]+ds[1]*b**ex] for b in SZ]

def analytic_slo(cfg):
    f=[mkcfg.curve(cfg["table"],i) for i in range(6)]
    S,lat,bw,bpt=cfg["S"],cfg["latency_in_ms"],cfg["bandwidth_gbps"],cfg["bytes_per_token"]
    X=lambda n: lat+8.0*n*bpt/(bw*1e6)
    s1=sum(3*S+f[0](li)+f[1](li)+f[2](li)+2*X(li) for _,li,_ in cfg["requests"])/len(cfg["requests"])
    s2=3*S+f[3](1)+f[4](1)+f[5](1)+2*X(1)
    return s1,s2

def run(cfg,env,binary):
    old={k:os.environ.get(k) for k in env}
    os.environ.update({k:str(v) for k,v in env.items()})
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            r=Judge(cfg,binary).run()
        return r
    finally:
        for k,v in old.items():
            if v is None: os.environ.pop(k,None)
            else: os.environ[k]=v

rng=random.Random(int(sys.argv[1]) if len(sys.argv)>1 else 4242)
N=int(sys.argv[2]) if len(sys.argv)>2 else 60
out=[]
tried=0
while len(out)<N and tried<N*14:
    tried+=1
    K=rng.choice([1,2,4,8]); S=rng.choice([1.0,2.0,5.0,10.0])
    lat=rng.choice([0.001,0.5,2.0,10.0,50.0]); bw=rng.choice([0.01,0.5,1.0,10.0,100.0])
    bpt=rng.choice([1,500,4096,20000,125000]); L=rng.choice([1,4,16,64])
    ex=rng.uniform(0.5,0.9)
    sc=rng.choice([0.3,1.0,4.0])
    cfgT=tbl(pp=(rng.uniform(.05,1)*sc, rng.uniform(1e-4,5e-3)*sc),
             pc=(rng.uniform(.5,4)*sc,  rng.uniform(2e-3,.2)*sc),
             ps=(rng.uniform(.05,1)*sc, rng.uniform(1e-4,5e-3)*sc),
             dp=(rng.uniform(.05,1)*sc, rng.uniform(2e-3,.09)*sc),
             dc=(rng.uniform(.2,3)*sc,  rng.uniform(.005,.4)*sc),
             ds=(rng.uniform(.05,1)*sc, rng.uniform(2e-3,.09)*sc), ex=ex)
    R=rng.choice([80,150,300,500])
    linhi=rng.choice([64,512,2048,4096]); louthi=rng.choice([8,32,128,512])
    gap=rng.choice([0.0,0.0,0.5,3.0,20.0])
    reqs=[]; t=0.0
    for i in range(R):
        t+= rng.expovariate(1.0/gap) if gap>0 else 0.0
        reqs.append([t,rng.randint(1,linhi),rng.randint(1,louthi)])
    if sum(r[2] for r in reqs)>60000: continue
    cfg=dict(K=K,S=S,latency_in_ms=lat,bandwidth_gbps=bw,bytes_per_token=bpt,num_layers=L,
             table=cfgT,requests=reqs)
    s1,s2=analytic_slo(cfg)
    cfg.update(SLO1=s1,SLO2=s2,tp_UB=1.0,tp_base=0.0,dist_base=1.0,w_tp=0.5,w_c=0.5)
    try:
        a=run(cfg,{"HOLD":0,"ACOAL":0},"./v8")      # v3
        b=run(cfg,{"HOLD":1,"ACOAL":0},"./v8")      # v4
    except (Violation,Exception):
        continue
    conc=a['tp']*a['tpot']; ratio=a['tdr']/s1 if s1>0 else 0
    if not (3.0<=ratio<=12.0 and 15<=conc<=120): continue   # CF #5/#6 regime
    o=a['occ']
    out.append(dict(K=K,S=S,lat=lat,bw=bw,bpt=bpt,L=L,ex=ex,R=R,linhi=linhi,louthi=louthi,gap=gap,
        dtp=b['tp']/a['tp']-1.0, dtpot=(b['tpot']/a['tpot']-1.0) if a['tpot'] else 0,
        conc=conc, ratio=ratio, grp_a=a['mean_grp'], grp_b=b['mean_grp'],
        occE=o['E'],occC=o['Cmax'],occUP=o['UP'],occDN=o['DOWN'],
        latUP=o['UPlat'],latDN=o['DOWNlat'],Lpre=o['Lpre'],Cpre=o['Cpre'],Epre=o['Epre']))
    print("%3d dtp=%+7.3f%% dtpot=%+8.2f%% conc=%6.1f tdr/SLO1=%5.2f grp %6.1f->%6.1f  occ E=%.2f C=%.2f U=%.2f D=%.2f latsh=%.2f"%(
        len(out),100*out[-1]['dtp'],100*out[-1]['dtpot'],conc,ratio,a['mean_grp'],b['mean_grp'],
        o['E'],o['Cmax'],o['UP'],o['DOWN'],max(o['UPlat'],o['DOWNlat'])),flush=True)
json.dump(out,open("sweep_hold.json","w"),indent=1)
print("kept %d of %d tried"%(len(out),tried))
