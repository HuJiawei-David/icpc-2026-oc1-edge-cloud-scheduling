#!/usr/bin/env python3
"""G-S1/G-J gate runner: run configs through interactor.py for two binaries, report table.
Usage: g17run.py cfg1,cfg2,... binA binB [envJSON]"""
import json, sys, os, resource, concurrent.futures as cf
sys.path.insert(0, "/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/harness")
SCRATCH = os.path.dirname(os.path.abspath(__file__))

def run_one(args):
    name, binary, env = args
    from interactor import Judge, Violation
    for k, v in env.items(): os.environ[k] = v
    cfg = json.load(open(os.path.join(SCRATCH, "g17", name + ".json")))
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        r = Judge(cfg, binary).run()
    except Violation as e:
        return (name, binary, dict(score=0.0, error=str(e)[:100], cpu=0))
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (r1.ru_utime + r1.ru_stime) - (r0.ru_utime + r0.ru_stime)
    return (name, binary, dict(score=r["score"], tp=r["tp"], tdr=r["tdr"], tpot=r["tpot"],
                               cpu=cpu, frames=r["frames"]))

if __name__ == "__main__":
    names = sys.argv[1].split(",")
    bins = [sys.argv[2], sys.argv[3]]
    env = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
    jobs = [(n, b, env) for n in names for b in bins]
    res = {}
    with cf.ProcessPoolExecutor(max_workers=8) as ex:
        for name, b, r in ex.map(run_one, jobs):
            res[(name, b)] = r
    print(f"{'config':<14} {'A:'+os.path.basename(bins[0]):>16} {'B:'+os.path.basename(bins[1]):>16} {'B-A':>10}  {'cpuA':>6} {'cpuB':>6}")
    for n in names:
        a, b = res[(n, bins[0])], res[(n, bins[1])]
        print(f"{n:<14} {a['score']:>16.4f} {b['score']:>16.4f} {b['score']-a['score']:>+10.4f}  "
              f"{a['cpu']:>6.2f} {b['cpu']:>6.2f}"
              + ("  ERR_A:" + a["error"] if "error" in a else "")
              + ("  ERR_B:" + b["error"] if "error" in b else ""))
    json.dump({f"{n}|{b}": v for (n, b), v in res.items()},
              open(os.path.join(SCRATCH, "g17_results.json"), "w"), indent=1)
