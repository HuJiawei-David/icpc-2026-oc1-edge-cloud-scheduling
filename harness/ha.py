#!/usr/bin/env python3
"""G-HA -- the headroom audit (handoff_v21a A0). Zero artifact bytes, zero
submissions. Splits each L fingerprint's mag=2 into intrinsic vs recoverable.

Per config:
  1  conveyor tdr    : realized trace of the shipped build (v20s)
  2  LB_minpath      : mean zero-queue path (== SLO1 by F4 construction)
  3  LB_cloud        : preemptive SRPT relaxation of the cloud stage
                       r_i = ARR + (S+ppre) + X(Lin)   (empty-queue release)
                       p_i = S + pproc(Lin), machine speed K
                       bound_i = C_i^SRPT + X(Lin) + (S+ppost)
  4  LB_up           : same on the UP link: r_i = ARR + (S+ppre), p_i = X(Lin),
                       speed 1; bound_i = C_i + (S+pproc) + X + (S+ppost)
  5  LB_tdr          = max(2,3,4)
  6  REF_tdr         : realized trace of refpol.py (a real schedule)
  7  score conversion at LB_tdr / REF_tdr holding the conveyor's tp and tpot

Validity control: on the floors fingerprint (mim7) score(LB)-score(conveyor)
must be < 10 or the method is broken."""
import json, math, os, sys, subprocess
HARNESS = "/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/harness"
sys.path.insert(0, HARNESS)
from interactor import Judge, Violation, curve

def srpt(jobs, speed):
    """preemptive SRPT on one machine of given speed. jobs = [(r_i, p_i, id)].
    Returns {id: completion}."""
    jobs = sorted(jobs)                     # by release
    import heapq
    active = []                             # (remaining, id)
    comp = {}
    t = 0.0
    i = 0
    n = len(jobs)
    while i < n or active:
        if not active:
            t = max(t, jobs[i][0])
        # admit all released
        while i < n and jobs[i][0] <= t + 1e-15:
            heapq.heappush(active, (jobs[i][1], jobs[i][2]))
            i += 1
        if not active:
            continue
        rem, jid = heapq.heappop(active)
        # run until completion or next release
        fin = t + rem / speed
        if i < n and jobs[i][0] < fin - 1e-15:
            run = (jobs[i][0] - t) * speed
            heapq.heappush(active, (rem - run, jid))
            t = jobs[i][0]
        else:
            t = fin
            comp[jid] = t
    return comp

def audit(cfg, name, binary):
    S = cfg["S"]; K = cfg["K"]
    f_ppre, f_pproc, f_ppost = (curve([(r[0], r[1:]) for r in cfg["table"]], c)
                                for c in (0, 1, 2))
    X = lambda n: cfg["latency_in_ms"] + 8.0 * n * cfg["bytes_per_token"] / (cfg["bandwidth_gbps"] * 1e6)
    reqs = cfg["requests"]; R = len(reqs)

    # 1. conveyor
    env0 = dict(os.environ)
    os.environ["TEL"] = "0"                # metric-identical, skips the pad
    rc = Judge(cfg, binary).run()
    # 6. REF
    rr = Judge(cfg, os.path.join(HARNESS, "refpol.py")).run()
    os.environ.clear(); os.environ.update(env0)

    # 2. LB_minpath
    lb_min = sum((S + f_ppre(li)) + X(li) + (S + f_pproc(li)) + X(li) + (S + f_ppost(li))
                 for _, li, _ in reqs) / R
    # 3. LB_cloud -- speed-K SRPT relaxation, tightened by the valid own-service
    #    floor C_i >= r_i + p_i (a job runs at unit rate on a real machine)
    jobs = [(at + (S + f_ppre(li)) + X(li), S + f_pproc(li), i)
            for i, (at, li, _) in enumerate(reqs)]
    rel = {i: r for r, p, i in jobs}
    prc = {i: p for r, p, i in jobs}
    comp = srpt(jobs, float(K))
    lb_cloud = sum(max(comp[i], rel[i] + prc[i]) - reqs[i][0]
                   + X(reqs[i][1]) + (S + f_ppost(reqs[i][1]))
                   for i in range(R)) / R
    # 4. LB_up
    jobs = [(at + (S + f_ppre(li)), X(li), i) for i, (at, li, _) in enumerate(reqs)]
    comp = srpt(jobs, 1.0)
    lb_up = sum(comp[i] - reqs[i][0] + (S + f_pproc(reqs[i][1])) + X(reqs[i][1])
                + (S + f_ppost(reqs[i][1])) for i in range(R)) / R
    lb = max(lb_min, lb_cloud, lb_up)

    # 7. score at a given tdr holding conveyor tp/tpot
    def score_at(tdr):
        ex1 = max(0.0, (tdr - cfg["SLO1"]) / cfg["SLO1"])
        ex2 = max(0.0, (rc["tpot"] - cfg["SLO2"]) / cfg["SLO2"])
        dist = math.hypot(ex1, ex2)
        ctp = max(0.0, min(1.0, (rc["tp"] - cfg["tp_base"]) / (cfg["tp_UB"] - cfg["tp_base"])))
        db = cfg["dist_base"]
        cc = (max(0.0, 1 - dist / db) if db > 0 else (1.0 if dist == 0 else 0.0))
        return 1000.0 * (cfg["w_tp"] * ctp + cfg["w_c"] * cc)

    s_conv = rc["score"]; s_lb = score_at(lb); s_ref = score_at(rr["tdr"])
    return dict(name=name, conv_tdr=rc["tdr"], conv_score=s_conv,
                lb_min=lb_min, lb_cloud=lb_cloud, lb_up=lb_up, lb=lb,
                ref_tdr=rr["tdr"], ref_score_conv=rr["score"],
                s_lb=s_lb, s_ref=s_ref,
                gain_lb=s_lb - s_conv, gain_ref=s_ref - s_conv)

if __name__ == "__main__":
    binary = "./v20s"
    paths = [a for a in sys.argv[1:] if not a.startswith("--")]
    for i, a in enumerate(sys.argv):
        if a == "--bin": binary = sys.argv[i + 1]
    if not paths:
        paths = [os.path.join(HARNESS, "mim", n + ".json")
                 for n in ("mim3", "mim8", "mim4", "mim7")]
    print("%-8s %9s %9s %9s %9s %9s | %9s %9s | %8s %8s | %9s %9s" %
          ("cfg", "conv_tdr", "LB_min", "LB_cloud", "LB_up", "LB_tdr",
           "REF_tdr", "convScr", "scr(LB)", "scr(REF)", "gainLB", "gainREF"))
    for p in paths:
        cfg = json.load(open(p))
        a = audit(cfg, os.path.basename(p)[:-5], binary)
        print("%-8s %9.1f %9.1f %9.1f %9.1f %9.1f | %9.1f %9.3f | %8.2f %8.2f | %+9.2f %+9.2f" %
              (a["name"], a["conv_tdr"], a["lb_min"], a["lb_cloud"], a["lb_up"],
               a["lb"], a["ref_tdr"], a["conv_score"], a["s_lb"], a["s_ref"],
               a["gain_lb"], a["gain_ref"]))
