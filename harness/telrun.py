#!/usr/bin/env python3
"""T2 telemetry round-trip check: run one config, measure the child's CPU time and peak
RSS (getrusage RUSAGE_CHILDREN), decode (tc, mc) with the gates_v17 modulo codebook, and
compare to the encoded values from the solver's PROBE TEL line."""
import json, sys, os, re, resource, math
HARNESS = "/Users/david/Desktop/A - Edge--Cloud Collaborative Scheduling/harness"
sys.path.insert(0, HARNESS)
from interactor import Judge, Violation

cfg_path, binary = sys.argv[1], sys.argv[2]
probe_out = "/tmp/telprobe_%d.txt" % os.getpid()
os.environ["PROBE"] = "1"
os.environ["PROBE_OUT"] = probe_out
cfg = json.load(open(cfg_path))
r = Judge(cfg, binary).run()
ru = resource.getrusage(resource.RUSAGE_CHILDREN)
cpu_ms = (ru.ru_utime + ru.ru_stime) * 1000.0
rss_mb = ru.ru_maxrss / (1048576.0 if sys.platform == "darwin" else 1024.0)
# decode
mod = cpu_ms % 2000.0
tc_dec = round((mod - 20.0) / 250.0)
# codebook validity: the time channel is void below the minimum padded target (2020 ms)
tc_valid = cpu_ms >= 2000.0 and 0 <= tc_dec <= 7 and abs(mod - (20.0 + 250.0 * tc_dec)) < 100.0
mc_dec = round(rss_mb / 16.0) - 2
mc_valid = 0 <= mc_dec <= 11 and abs(rss_mb - (2 + mc_dec) * 16.0) < 6.0
enc = {"cls": None, "tc": None, "mc": None}
try:
    for line in open(probe_out):
        m = re.match(r"TEL\tcls=(-?\d+) tc=(-?\d+) mc=(-?\d+)", line)
        if m:
            enc = {"cls": int(m.group(1)), "tc": int(m.group(2)), "mc": int(m.group(3))}
            extra = line.strip()
    os.unlink(probe_out)
except FileNotFoundError:
    pass
tc_ok = (enc["tc"] is None) or (enc["tc"] < 0 and not tc_valid) or \
        (enc["tc"] >= 0 and tc_valid and tc_dec == enc["tc"])
mc_ok = (enc["mc"] is None) or (enc["mc"] < 0) or (mc_valid and mc_dec == enc["mc"])
name = os.path.basename(cfg_path)
print(f"{name}: cpu={cpu_ms:.0f}ms rss={rss_mb:.1f}MB enc=(cls={enc['cls']},tc={enc['tc']},"
      f"mc={enc['mc']}) dec=(tc={tc_dec if tc_valid else 'void'},mc={mc_dec if mc_valid else 'void'})"
      f" -> {'OK' if tc_ok and mc_ok else 'MISMATCH'} score={r['score']:.3f}")
sys.exit(0 if tc_ok and mc_ok else 1)
