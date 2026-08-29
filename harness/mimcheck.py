#!/usr/bin/env python3
"""G-MIM fingerprint checker: run a config through the shipped binary with probes
on and report the binary's OWN T5 words (cls/tc/mc from the TEL line -- the same
encoder the official run uses) plus the raw TEL5 cause accumulators and score
metrics. Usage: mimcheck.py <cfg.json...> [--bin ./v20s]"""
import json, sys, os, re, subprocess
HARNESS = "/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/harness"
sys.path.insert(0, HARNESS)
from interactor import Judge, Violation

args = [a for a in sys.argv[1:] if not a.startswith("--")]
binary = "./v20s"
for i, a in enumerate(sys.argv):
    if a == "--bin": binary = sys.argv[i + 1]

CLS = {0: "F", 1: "M", 2: "O", 3: "L"}
print("%-10s %s %2s %2s  %-28s %9s %9s %9s %8s" %
      ("cfg", "cls", "tc", "mc", "mc-decode", "score", "tdr", "tpot", "drainSh"))
for path in args:
    cfg = json.load(open(path))
    probe = "/tmp/mimprobe_%d.txt" % os.getpid()
    env = dict(os.environ); env["PROBE"] = "1"; env["PROBE_OUT"] = probe
    os.environ.update(PROBE="1", PROBE_OUT=probe)
    try:
        r = Judge(cfg, binary).run()
    except Violation as e:
        print(os.path.basename(path), "VIOLATION:", e); continue
    enc = dict(cls=None, tc=None, mc=None)
    acc = None
    for line in open(probe):
        m = re.match(r"TEL\tcls=(-?\d+) tc=(-?\d+) mc=(-?\d+)", line)
        if m: enc = dict(cls=int(m.group(1)), tc=int(m.group(2)), mc=int(m.group(3)))
        m = re.match(r"TEL5\t(\d+) ([\d.eE+-]+) ([\d.eE+-]+) ([\d.eE+-]+) ([\d.eE+-]+)", line)
        if m: acc = [float(m.group(i)) for i in range(2, 6)]
    os.unlink(probe)
    # drainShare recomputed from the trace-level metrics
    last_arr = max(q[0] for q in cfg["requests"])
    first_arr = min(q[0] for q in cfg["requests"])
    last_tok = r["makespan"]
    ds = (last_tok - last_arr) / (last_tok - first_arr) if last_tok > first_arr else 0.0
    mc = enc["mc"]
    mcd = ""
    if enc["cls"] == 3 and mc is not None and mc >= 0:
        cause, mag = mc // 3, mc % 3
        mcd = "cause=%d(%s) mag=%d" % (cause, ["E", "CLOUD", "UP", "DOWN"][cause], mag)
    accs = ""
    if acc:
        accs = "  accE=%.3g accC=%.3g accUP=%.3g accDN=%.3g" % tuple(acc)
    print("%-10s %3s %2s %2s  %-28s %9.3f %9.1f %9.2f %8.3f%s" %
          (os.path.basename(path)[:-5], CLS.get(enc["cls"], "?"), enc["tc"], mc,
           mcd, r["score"], r["tdr"], r["tpot"], ds, accs))
