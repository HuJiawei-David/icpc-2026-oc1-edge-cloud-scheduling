#!/usr/bin/env python3
"""GENFAM (handoff_v23 SS6): randomized config family over the FULL constraint space.
300 TRAIN + 200 HOLDOUT (sealed: iterate on TRAIN only; holdout evaluated once per
ship decision — any other evaluation is a recorded gate violation).

Usage:
  python3 genfam.py gen                # writes genfam_train/*.json + genfam_holdout/*.json
  python3 genfam.py run <binary> train|holdout [-j N] [-o out.json] [--env K=V,...]
  python3 genfam.py cover              # coverage stats over TRAIN (G-FAM validity row)

Deterministic: config content depends only on (master seed, index).
"""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mkcfg import table_gen, ref_serial

H = os.path.dirname(os.path.abspath(__file__))
TRAIN_SEED = 20260828
HOLDOUT_SEED = 977261923   # SEALED 2026-08-28: holdout evaluated only at G-SHIP time

W_TP = [0.0,0.15,0.30,0.45,0.60,0.80,0.90,0.99,1.0]

def gen_requests(rng, R):
    """arrival process + L_in family + L_out family, per SS6."""
    arr = rng.choice(["steady","poisson","burst","clumped","ramp","bimodal"])
    lin = rng.choice(["narrow","widelog","bimodal"])
    lout = rng.choice(["short","geom","longtail","mixed","one"])
    # token budget cap keeps the family runnable (recorded deviation: total decode
    # tokens <= ~24k; R itself spans [1,2000])
    def draw_lin():
        if lin=="narrow":
            base=rng.randint(1,64); return max(1,min(4096,base+rng.randint(0,16)))
        if lin=="widelog":
            return max(1,min(4096,int(math.exp(rng.uniform(0,math.log(4096))))))
        return rng.randint(1,32) if rng.random()<0.6 else rng.randint(512,4096)
    def draw_lout():
        if lout=="one": return 1
        if lout=="short": return max(1,min(512,int(rng.expovariate(1/3.0))+1))
        if lout=="geom": return max(1,min(512,int(rng.expovariate(1/16.0))+1))
        if lout=="longtail":
            v=int((rng.paretovariate(1.3)-1.0)*8)+1; return max(1,min(512,v))
        return draw_lout_mixed()
    def draw_lout_mixed():
        return max(1,min(512,int(rng.expovariate(1/2.0))+1 if rng.random()<0.7
                   else int(rng.expovariate(1/48.0))+1))
    # scale mean gap so load is interesting: relative to a rough service guess
    gapU = math.exp(rng.uniform(math.log(0.5), math.log(2000.0)))
    reqs=[]; t=0.0
    for i in range(R):
        if arr=="steady":   t=i*gapU
        elif arr=="poisson": t+=rng.expovariate(1.0/gapU)
        elif arr=="burst":  t=0.0 if rng.random()<0.8 else t+rng.expovariate(1.0/gapU)
        elif arr=="clumped":
            if i%max(2,int(rng.uniform(3,12)))==0: t+=gapU*rng.uniform(4,20)
            else: t+=gapU*rng.uniform(0.01,0.2)
        elif arr=="ramp":   t+=gapU*max(0.05,(1.0-i/max(1,R)))
        else:               # bimodal lulls
            t+=gapU*(8.0 if (i*2//max(1,R))%2 else 0.15)
        reqs.append([round(t,6), draw_lin(), draw_lout()])
    # enforce token budget by truncating L_out tail (keeps arrival/lin shape intact)
    tot=sum(r[2] for r in reqs)
    if tot>24000:
        sc=24000.0/tot
        for r in reqs: r[2]=max(1,int(r[2]*sc))
    reqs.sort(key=lambda x:x[0])
    return reqs, dict(arr=arr,lin=lin,lout=lout)

def gen_one(master, idx):
    rng=random.Random((master<<20)^idx)
    K=rng.choice([1,1,2,2,4,4,8,8][rng.randint(0,7)] if False else [1,2,3,4,6,8])
    L=rng.choice([1,2,4,8,16,32,64])
    S=math.exp(rng.uniform(math.log(1.0),math.log(10.0)))
    lat=math.exp(rng.uniform(math.log(0.001),math.log(50.0)))
    bw=math.exp(rng.uniform(math.log(0.001),math.log(100.0)))
    bpt=int(math.exp(rng.uniform(math.log(1.0),math.log(1e6))))
    R=max(1,min(2000,int(math.exp(rng.uniform(math.log(2),math.log(2000))))))
    if R>400 and rng.random()<0.7: R=rng.randint(20,400)   # runtime shaping (recorded)
    shape=rng.choice(["sublinear","sublinear","affine","concave"])
    reqs,meta=gen_requests(rng,R)
    tbl=table_gen(rng,shape)
    cfg=dict(K=K,S=round(S,4),latency_in_ms=round(lat,6),bandwidth_gbps=round(bw,6),
             bytes_per_token=bpt,num_layers=L,table=tbl,requests=reqs)
    tpb,tdrb,tpotb=ref_serial(cfg)
    # weight/SLO geometry spanning the params22 personalities
    w=rng.choice(W_TP)
    slo1=tdrb*rng.choice([1.0,1.0,1.5,3.0,8.0])
    slo2=max(1e-3,tpotb*rng.choice([0.5,1.0,2.0,6.0]))
    dbreg=rng.random()
    if dbreg<0.12 and w<1.0: db=0.0                       # F-class floors
    elif dbreg<0.45: db=rng.uniform(0.3,3.0)
    elif dbreg<0.80: db=rng.uniform(3.0,30.0)
    else: db=rng.uniform(30.0,3000.0)
    ub=tpb*rng.choice([1.2,2.0,4.0,8.0,16.0])
    cfg.update(SLO1=slo1,SLO2=slo2,tp_base=tpb,tp_UB=ub,dist_base=db,
               w_tp=w,w_c=round(1.0-w,4))
    cfg["_meta"]=dict(idx=idx,**meta,shape=shape,R=R)
    return cfg

def gen():
    for name,seed,n in (("genfam_train",TRAIN_SEED,300),("genfam_holdout",HOLDOUT_SEED,200)):
        d=os.path.join(H,name); os.makedirs(d,exist_ok=True)
        for i in range(n):
            cfg=gen_one(seed,i)
            json.dump(cfg,open(os.path.join(d,f"f{i:03d}.json"),"w"))
        print(f"{name}: {n} configs written")
    print("HOLDOUT SEALED: evaluate only at G-SHIP; any other run is a gate violation.")

def cover():
    import collections
    d=os.path.join(H,"genfam_train")
    cnt=collections.Counter(); cls=collections.Counter()
    for f in sorted(os.listdir(d)):
        c=json.load(open(os.path.join(d,f)))
        m=c["_meta"]
        cnt[("K",c["K"])]+=1; cnt[("arr",m["arr"])]+=1; cnt[("lin",m["lin"])]+=1
        cnt[("lout",m["lout"])]+=1; cnt[("w",c["w_tp"])]+=1; cnt[("layers",c["num_layers"])]+=1
        w,ub,db=c["w_tp"],c["tp_UB"],c["dist_base"]
        if db==0.0 and c["w_c"]>0: k="F"
        elif w>=0.99 or (w>=0.45 and ub>=0.2): k="M"
        elif db>=30.0 and ub<0.2: k="O"
        elif w>=0.6: k="M"
        else: k="L"
        cls[k]+=1
    for key in sorted(set(k for k,_ in cnt)):
        row={v:n for (k,v),n in cnt.items() if k==key}
        print(key, dict(sorted(row.items(),key=lambda x:str(x[0]))))
    print("predicted classes:", dict(cls))

def _one(args):
    f,d,binary,env=args
    from interactor import Judge, Violation
    cfg=json.load(open(os.path.join(d,f)))
    for k,v in (env or {}).items(): os.environ[k]=v
    try:
        r=Judge(cfg,binary).run()
        return f, dict(score=r["score"])
    except Violation as e: return f, dict(score=0.0,error=str(e)[:200])
    except Exception as e: return f, dict(score=0.0,error=("EXC:"+repr(e))[:200])

def run(binary, which, jobs=8, out=None, env=None):
    import concurrent.futures as cf
    d=os.path.join(H,f"genfam_{which}")
    files=sorted(os.listdir(d))
    res={}
    with cf.ProcessPoolExecutor(max_workers=jobs) as ex:
        for f,r in ex.map(_one,[(f,d,binary,env) for f in files]): res[f]=r
    tot=sum(v["score"] for v in res.values()); n=len(res)
    fails=[(f,v) for f,v in sorted(res.items()) if "error" in v]
    print(f"{which}: n={n} mean={tot/max(1,n):.3f} sum={tot:.1f} fails={len(fails)}")
    for f,v in fails[:15]: print("  FAIL",f,v["error"][:100])
    if out: json.dump(res,open(out,"w"),indent=1)

if __name__=="__main__":
    a=sys.argv[1:]
    if a and a[0]=="gen": gen()
    elif a and a[0]=="cover": cover()
    elif a and a[0]=="run":
        binary=a[1]; which=a[2]
        jobs=8; out=None; env={}
        i=3
        while i<len(a):
            if a[i]=="-j": jobs=int(a[i+1]); i+=2
            elif a[i]=="-o": out=a[i+1]; i+=2
            elif a[i]=="--env": env=dict(kv.split("=",1) for kv in a[i+1].split(",") if kv); i+=2
            else: i+=1
        run(binary,which,jobs,out,env)
    else: print(__doc__)
