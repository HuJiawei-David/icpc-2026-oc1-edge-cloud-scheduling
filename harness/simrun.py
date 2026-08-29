#!/usr/bin/env python3
"""Run a config through the solver's SIM mode (bit-exact internal world, wire-precision
inputs) and report score + solver CPU. Usage: simrun.py cfg.json binary [ENV=V ...]"""
import json, sys, os, subprocess, resource, tempfile

def sim_input(cfg):
    L = []
    L.append("%d %.9f %.9f %.9f %d %d" % (cfg["K"], cfg["S"], cfg["latency_in_ms"],
             cfg["bandwidth_gbps"], cfg["bytes_per_token"], cfg["num_layers"]))
    L.append("%.9f %.9f %.9f %.9f %.9f %.9f %.9f" % (cfg["SLO1"], cfg["SLO2"], cfg["tp_UB"],
             cfg["tp_base"], cfg["dist_base"], cfg["w_tp"], cfg["w_c"]))
    L.append(str(len(cfg["table"])))
    for r in cfg["table"]:
        L.append(str(r[0]) + " " + " ".join("%.9f" % v for v in r[1:]))
    L.append(str(len(cfg["requests"])))
    for at, li, lo in cfg["requests"]:
        L.append("%.9f %d %d" % (at, li, lo))
    return "\n".join(L) + "\n"

def run(cfg_path, binary, env_extra):
    cfg = json.load(open(cfg_path))
    env = dict(os.environ); env["SIM"] = "1"; env.update(env_extra)
    inp = sim_input(cfg)
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    p = subprocess.run([binary], input=inp.encode(), capture_output=True, env=env, timeout=900)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu = (r1.ru_utime + r1.ru_stime) - (r0.ru_utime + r0.ru_stime)
    out = p.stdout.decode().strip().splitlines()
    last = out[-1] if out else ""
    return last, cpu, p.stderr.decode()

if __name__ == "__main__":
    cfg_path, binary = sys.argv[1], sys.argv[2]
    env_extra = dict(kv.split("=", 1) for kv in sys.argv[3:])
    last, cpu, err = run(cfg_path, binary, env_extra)
    name = os.path.basename(cfg_path)
    print(f"{name} [{os.path.basename(binary)}] cpu={cpu:.2f}s {last}")
    if err and os.environ.get("SHOWERR"):
        sys.stderr.write(err)
