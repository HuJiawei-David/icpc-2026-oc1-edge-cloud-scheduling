#!/usr/bin/env python3
"""Full-bank runner for CF 2251A: runs a binary over the 188-config bank via
harness/interactor.py, prints per-config metrics + sum, writes JSON. Optionally
compares two binaries (or a binary against a reference JSON) per-config."""
import json, sys, os, argparse, concurrent.futures as cf

HARNESS = "/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/harness"
sys.path.insert(0, HARNESS)
DIRS = ["tests", "bank", "bankR", "tiny", "bankM4", "bankM5"]

def collect():
    cfgs = []
    for d in DIRS:
        p = os.path.join(HARNESS, d)
        for f in sorted(os.listdir(p)):
            if f.endswith(".json"):
                cfgs.append((d + "/" + f, os.path.join(p, f)))
    return cfgs

def run_one(args):
    name, path, binary, env = args
    import subprocess
    from interactor import Judge, Violation
    cfg = json.load(open(path))
    for k, v in (env or {}).items():
        os.environ[k] = v
    try:
        r = Judge(cfg, binary).run()
        return (name, dict(score=r["score"], tp=r["tp"], tdr=r["tdr"],
                           tpot=r["tpot"], span=r["span"], frames=r["frames"]))
    except Violation as e:
        return (name, dict(score=0.0, error=str(e)))
    except Exception as e:
        return (name, dict(score=0.0, error="EXC:" + repr(e)))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("binary")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("-j", "--jobs", type=int, default=8)
    ap.add_argument("--env", default="", help="K=V,K=V env for the child")
    ap.add_argument("--ref", default=None, help="reference JSON to diff against")
    ap.add_argument("--only", default=None, help="substring filter on config name")
    a = ap.parse_args()
    env = dict(kv.split("=", 1) for kv in a.env.split(",") if kv)
    cfgs = collect()
    if a.only:
        cfgs = [c for c in cfgs if a.only in c[0]]
    jobs = [(n, p, a.binary, env) for n, p in cfgs]
    res = {}
    with cf.ProcessPoolExecutor(max_workers=a.jobs) as ex:
        for name, r in ex.map(run_one, jobs):
            res[name] = r
    total = sum(r["score"] for r in res.values())
    fails = [(n, r) for n, r in sorted(res.items()) if "error" in r]
    print(f"configs={len(res)} sum={total:.1f} fails={len(fails)}")
    for n, r in fails[:20]:
        print("  FAIL", n, r["error"][:120])
    if a.ref:
        ref = json.load(open(a.ref))
        diffs = []
        for n, r in res.items():
            if n in ref and abs(ref[n]["score"] - r["score"]) > 1e-9:
                diffs.append((n, ref[n]["score"], r["score"]))
        print(f"diffs_vs_ref={len(diffs)}")
        for n, a_, b_ in sorted(diffs, key=lambda x: -abs(x[1]-x[2]))[:40]:
            print(f"  DIFF {n}: ref={a_:.4f} new={b_:.4f} d={b_-a_:+.4f}")
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)

if __name__ == "__main__":
    main()
