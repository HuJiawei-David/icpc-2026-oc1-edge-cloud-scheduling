#!/usr/bin/env python3
"""G-SPLIT runner (handoff_v25 SS3): run a binary over config dirs with PROBE=1,
capture per-config score/metrics + TEL cls + TRACE_HASH + selected PROBE_P
counters (PR_XSOLVE = Move A engagement on v21s). Writes JSON keyed by cfg name."""
import json, sys, os, argparse, re, tempfile, concurrent.futures as cf

HARNESS = "/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/harness"
sys.path.insert(0, HARNESS)

def collect(dirs):
    cfgs = []
    for d in dirs:
        p = os.path.join(HARNESS, d)
        for f in sorted(os.listdir(p)):
            if f.endswith(".json"):
                cfgs.append((d + "/" + f, os.path.join(p, f)))
    return cfgs

def run_one(args):
    name, path, binary = args
    from interactor import Judge, Violation
    cfg = json.load(open(path))
    probe = tempfile.mktemp(prefix="split_", suffix=".prb")
    os.environ["PROBE"] = "1"
    os.environ["PROBE_OUT"] = probe
    out = dict(score=0.0)
    try:
        r = Judge(cfg, binary).run()
        out = dict(score=r["score"], tp=r["tp"], tdr=r["tdr"],
                   tpot=r["tpot"], span=r["span"], frames=r["frames"])
    except Violation as e:
        out = dict(score=0.0, error=str(e))
    except Exception as e:
        out = dict(score=0.0, error="EXC:" + repr(e))
    cls = th = None; xsolve = 0; pepoch = 0; pswitch = 0; endgame = 0
    try:
        for line in open(probe):
            m = re.match(r"PROBE_P\t(\S+)\t(\d+)", line)
            if m:
                nm, ct = m.group(1), int(m.group(2))
                if nm == "xsolve": xsolve = ct
                elif nm == "pepoch": pepoch = ct
                elif nm == "pswitch": pswitch = ct
                elif nm == "endg": endgame = ct
            m = re.match(r"TEL\tcls=(-?\d+)", line)
            if m: cls = int(m.group(1))
            m = re.match(r"TRACE_HASH\t([0-9a-f]+)", line)
            if m: th = m.group(1)
    except FileNotFoundError:
        pass
    finally:
        try: os.unlink(probe)
        except OSError: pass
    out.update(cls=cls, hash=th, xsolve=xsolve, pepoch=pepoch,
               pswitch=pswitch, endgame=endgame)
    return (name, out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("binary")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("-j", "--jobs", type=int, default=8)
    ap.add_argument("--dirs", default="tests,bank,bankR,tiny,bankM4,bankM5")
    a = ap.parse_args()
    cfgs = collect(a.dirs.split(","))
    jobs = [(n, p, a.binary) for n, p in cfgs]
    res = {}
    with cf.ProcessPoolExecutor(max_workers=a.jobs) as ex:
        for name, r in ex.map(run_one, jobs):
            res[name] = r
    total = sum(r["score"] for r in res.values())
    fails = [(n, r) for n, r in sorted(res.items()) if "error" in r]
    print(f"configs={len(res)} sum={total:.1f} fails={len(fails)}")
    for n, r in fails[:20]:
        print("  FAIL", n, r["error"][:120])
    json.dump(res, open(a.out, "w"), indent=1)

if __name__ == "__main__":
    main()
