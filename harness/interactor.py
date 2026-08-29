#!/usr/bin/env python3
"""
Spec-accurate local interactor for CF 2251A (Edge-Cloud Collaborative Scheduling).

Models EXACTLY what the statement specifies:
  * task duration = piecewise-linear table lookup; machine busy for S + dur
  * P PROC piece duration = (le-ls)/num_layers * prefill_proc(L_in)
  * transfers: two independent one-at-a-time FIFO queues (UP / DOWN),
    time = latency + 8*len*bytes_per_token/(bw_gbps*1e6)
  * frames coalesce only events with identical internal timestamps
  * FIN is emitted in the same frame as the final D POST TDN
and validates every zero-point rule, then computes the 0..1000 score.
"""
import subprocess, heapq, math, sys, json

class Violation(Exception):
    pass

# request states
NEW, ARRIVED, PPRE_RUN, UP_PRE, PPROC_RDY, PPROC_RUN, DOWN_PRE, PPOST_RDY, \
PPOST_RUN, DPRE_RDY, DPRE_RUN, UP_DEC, DPROC_RDY, DPROC_RUN, DOWN_DEC, \
DPOST_RDY, DPOST_RUN, DONE = range(18)

NAMES = "NEW ARRIVED PPRE_RUN UP_PRE PPROC_RDY PPROC_RUN DOWN_PRE PPOST_RDY PPOST_RUN " \
        "DPRE_RDY DPRE_RUN UP_DEC DPROC_RDY DPROC_RUN DOWN_DEC DPOST_RDY DPOST_RUN DONE".split()


def curve(rows, col):
    pts = sorted((bs, r[col]) for bs, r in rows if r[col] >= 0)
    if not pts:
        raise Violation(f"table column {col} entirely missing (statement forbids)")
    def f(x):
        if x <= pts[0][0]:  return pts[0][1]
        if x >= pts[-1][0]: return pts[-1][1]
        lo, hi = 0, len(pts) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if pts[mid][0] <= x: lo = mid
            else: hi = mid
        (x0, y0), (x1, y1) = pts[lo], pts[hi]
        return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return f


class Judge:
    def __init__(self, cfg, binary, trace=False, max_frames=2_000_000, shuffle_lines=False):
        self.c = cfg; self.binary = binary; self.trace = trace
        self.max_frames = max_frames
        self.shuffle_lines = shuffle_lines
        self.rng = __import__('random').Random(12345)
        self.K = cfg["K"]; self.S = cfg["S"]
        self.lat = cfg["latency_in_ms"]; self.bw = cfg["bandwidth_gbps"]
        self.bpt = cfg["bytes_per_token"]; self.L = cfg["num_layers"]
        rows = [(r[0], r[1:]) for r in cfg["table"]]
        self.f_ppre  = curve(rows, 0); self.f_pproc = curve(rows, 1)
        self.f_ppost = curve(rows, 2); self.f_dpre  = curve(rows, 3)
        self.f_dproc = curve(rows, 4); self.f_dpost = curve(rows, 5)
        self.reqs = cfg["requests"]              # list of (arrival, Lin, Lout)
        self.R = len(self.reqs)

    # ---------- helpers ----------
    def xfer_time(self, ln):
        return self.lat + 8.0 * ln * self.bpt / (self.bw * 1e6)

    def push(self, t, kind, payload):
        self.seq += 1
        heapq.heappush(self.heap, (t, self.seq, kind, payload))
        return self.seq

    def enqueue_xfer(self, t, direction, remote, ln, marker, rids):
        q = self.up if direction == "UP" else self.down
        start = max(t, q[0])
        dt = self.xfer_time(ln)
        fin = start + dt
        q[0] = fin
        d = self.xbusy[direction]
        d['busy'] += dt; d['lat'] += self.lat; d['n'] += 1
        d['pre' if marker=='PRE' else 'dec'] += dt
        d['wait'] += start - t
        self.push(fin, "XDN", (direction, remote, ln, marker, list(rids)))

    # ---------- main ----------
    def run(self):
        c = self.c
        p = subprocess.Popen([self.binary], stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, text=True, bufsize=1 << 20)
        self.p = p
        self.log = []
        def w(x):
            self.log.append(x)
            p.stdin.write(x)
        w(f"{self.K} {self.S:.9f} {self.lat:.9f} {self.bw:.9f} {self.bpt} {self.L}\n")
        w(f"{c['SLO1']:.9f} {c['SLO2']:.9f} {c['tp_UB']:.9f} {c['tp_base']:.9f} "
          f"{c['dist_base']:.9f} {c['w_tp']:.9f} {c['w_c']:.9f}\n")
        w(f"{len(c['table'])}\n")
        for r in c["table"]:
            w(f"{r[0]} " + " ".join(f"{v:.9f}" for v in r[1:]) + "\n")
        p.stdin.flush()

        self.heap = []; self.seq = 0
        self.up = [0.0]; self.down = [0.0]         # FIFO "free at" cursors
        self.busyE = None                          # None or task descr
        self.busyC = [None] * self.K
        self.state = [NEW] * self.R
        self.remote = [-1] * self.R
        self.next_ls = [0] * self.R
        self.iters = [0] * self.R
        self.tdr = [None] * self.R
        self.tokens = [[] for _ in range(self.R)]
        self.finished = set()
        self.max_n = 0; self.max_grp = 0; self.n_tasks = 0
        self.nstep = {}; self.grpsum = {}
        self.grp_sum = 0; self.grp_n = 0
        self.ebusy = {'PPRE':0.0,'PPOST':0.0,'DPRE':0.0,'DPOST':0.0}
        self.cbusy = 0.0
        self.cbusy_k = [0.0]*self.K
        self.cbusy_pre = 0.0; self.cbusy_dec = 0.0
        self.xbusy = {'UP':dict(busy=0.0,lat=0.0,n=0,pre=0.0,dec=0.0,wait=0.0),
                      'DOWN':dict(busy=0.0,lat=0.0,n=0,pre=0.0,dec=0.0,wait=0.0)}
        self.t_first = None

        for i, (at, li, lo) in enumerate(self.reqs):
            self.push(at, "ARR", i)

        frames = 0
        while self.heap:
            if len(self.finished) == self.R:
                break
            frames += 1
            if frames > self.max_frames:
                raise Violation("frame limit exceeded")
            t = self.heap[0][0]
            batch = []
            while self.heap and self.heap[0][0] == t:
                batch.append(heapq.heappop(self.heap))
            # apply effects (free machines, queue transfers, advance states)
            lines = []
            for (_, sq, kind, pl) in sorted(batch, key=lambda x: x[1]):
                lines.extend(self.apply(t, kind, pl))
            if self.shuffle_lines: self.rng.shuffle(lines)   # line order carries no priority
            # send frame
            w("%.9f\n%d\n%s" % (t, len(lines), "".join(l + "\n" for l in lines)))
            p.stdin.flush()
            if self.trace:
                print(f"  << t={t:.6f} " + " | ".join(lines), file=sys.stderr)
            # read response
            self.read_response(t)

        if len(self.finished) != self.R:
            raise Violation(f"STUCK: {len(self.finished)}/{self.R} finished, no future event "
                            f"(states: {[NAMES[s] for s in self.state]})")
        w("END\n"); p.stdin.flush(); p.stdin.close()
        try: p.wait(timeout=10)
        except subprocess.TimeoutExpired: p.kill(); raise Violation("solver did not exit after END")
        return self.score(frames)

    # ---------- event application ----------
    def apply(self, t, kind, pl):
        out = []
        if kind == "ARR":
            i = pl; self.state[i] = ARRIVED
            out.append(f"ARR {i} {self.reqs[i][1]}")
        elif kind == "XDN":
            d, remote, ln, marker, rids = pl
            size = ln * self.bpt
            out.append(f"XDN {d} {remote} {size} {marker} {len(rids)} " + " ".join(map(str, rids)))
            for r in rids:
                if d == "UP" and marker == "PRE":   self.state[r] = PPROC_RDY
                elif d == "UP":                     self.state[r] = DPROC_RDY
                elif marker == "PRE":               self.state[r] = PPOST_RDY
                else:                               self.state[r] = DPOST_RDY
        elif kind == "TDN":
            server, spec, dur, info = pl
            out.append(f"TDN {server} {spec} {dur:.9f}")
            if server == "E": self.busyE = None
            else: self.busyC[int(server[1:])] = None
            step = info["step"]
            if step == "PPRE":
                r = info["rid"]; self.state[r] = UP_PRE
                self.enqueue_xfer(t, "UP", self.remote[r], self.reqs[r][1], "PRE", [r])
            elif step == "PPROC":
                r = info["rid"]
                if info["le"] >= self.L:
                    self.state[r] = DOWN_PRE
                    self.enqueue_xfer(t, "DOWN", self.remote[r], self.reqs[r][1], "PRE", [r])
                else:
                    self.state[r] = PPROC_RDY; self.next_ls[r] = info["le"]
            elif step == "PPOST":
                r = info["rid"]; self.state[r] = DPRE_RDY
                self.tdr[r] = t - self.reqs[r][0]
            elif step == "DPRE":
                grp = info["rids"]
                by = {}
                for r in grp:
                    self.state[r] = UP_DEC
                    by.setdefault(self.remote[r], []).append(r)
                for rem in sorted(by):                       # increasing remote index
                    self.enqueue_xfer(t, "UP", rem, len(by[rem]), "DEC", by[rem])
            elif step == "DPROC":
                grp = info["rids"]
                for r in grp: self.state[r] = DOWN_DEC
                self.enqueue_xfer(t, "DOWN", info["remote"], len(grp), "DEC", grp)
            elif step == "DPOST":
                for r in info["rids"]:
                    self.iters[r] += 1
                    self.tokens[r].append(t)
                    if self.iters[r] >= self.reqs[r][2]:
                        self.state[r] = DONE; self.finished.add(r)
                        out.append(f"FIN {r}")
                    else:
                        self.state[r] = DPRE_RDY
        return out

    # ---------- response validation ----------
    def read_response(self, t):
        line = self.p.stdout.readline()
        if line == "": raise Violation("solver closed stdout / crashed")
        try: n = int(line.strip())
        except ValueError: raise Violation(f"malformed count line {line!r}")
        if n < 0 or n > self.K + 1: raise Violation(f"n={n} out of [0,K+1]")
        self.max_n = max(self.max_n, n)
        used = set()
        for _ in range(n):
            l = self.p.stdout.readline()
            if l == "": raise Violation("solver closed stdout mid-response")
            f = l.split()
            if len(f) < 3: raise Violation(f"short assignment {l!r}")
            srv = f[0]
            if srv in used: raise Violation(f"two tasks assigned to {srv} in one response")
            used.add(srv)
            self.assign(t, srv, f[1:])

    def _free(self, srv):
        if srv == "E":
            if self.busyE is not None: raise Violation("assigned to busy E")
            return
        if not (srv[0] == "C" and srv[1:].isdigit()): raise Violation(f"bad server {srv}")
        k = int(srv[1:])
        if not 0 <= k < self.K: raise Violation(f"server index {k} out of range")
        if self.busyC[k] is not None: raise Violation(f"assigned to busy {srv}")

    def _group(self, f):
        m = int(f[0]); rids = [int(x) for x in f[1:1 + m]]
        if m < 1: raise Violation("group size < 1")
        if len(rids) != m: raise Violation("group id count mismatch")
        if len(set(rids)) != m: raise Violation("duplicate ids in group")
        for r in rids:
            if not 0 <= r < self.R: raise Violation(f"unknown rid {r}")
            if r in self.finished: raise Violation(f"rid {r} already FIN")
        self.max_grp = max(self.max_grp, m); self.grp_sum += m; self.grp_n += 1
        return rids

    def assign(self, t, srv, f):
        stage, step = f[0], f[1]
        key = stage + step
        self._free(srv)
        if key == "PPRE":
            rem, rid = int(f[2]), int(f[3])
            if not 0 <= rem < self.K: raise Violation("P PRE remote out of [0,K)")
            if srv != "E": raise Violation("P PRE not on E")
            if self.state[rid] != ARRIVED: raise Violation(f"P PRE on rid {rid} in state {NAMES[self.state[rid]]}")
            self.remote[rid] = rem; self.state[rid] = PPRE_RUN
            dur = self.f_ppre(self.reqs[rid][1])
            self.start(t, "E", f"P PRE {rem} {rid}", dur, {"step": "PPRE", "rid": rid})
        elif key == "PPROC":
            ls, le, rem, rid = int(f[2]), int(f[3]), int(f[4]), int(f[5])
            if srv != f"C{rem}": raise Violation("P PROC on wrong server")
            if self.remote[rid] != rem: raise Violation("P PROC remote != assigned remote")
            if self.state[rid] != PPROC_RDY: raise Violation(f"P PROC on rid {rid} in state {NAMES[self.state[rid]]}")
            if not (0 <= ls < le <= self.L): raise Violation(f"illegal piece [{ls},{le})")
            if ls != self.next_ls[rid]: raise Violation(f"piece gap: expected ls={self.next_ls[rid]} got {ls}")
            self.state[rid] = PPROC_RUN
            dur = (le - ls) / self.L * self.f_pproc(self.reqs[rid][1])
            self.start(t, srv, f"P PROC {ls} {le} {rem} {rid}", dur,
                       {"step": "PPROC", "rid": rid, "le": le})
        elif key == "PPOST":
            rem, rid = int(f[2]), int(f[3])
            if srv != "E": raise Violation("P POST not on E")
            if self.remote[rid] != rem: raise Violation("P POST remote != assigned remote")
            if self.state[rid] != PPOST_RDY: raise Violation(f"P POST on rid {rid} in state {NAMES[self.state[rid]]}")
            self.state[rid] = PPOST_RUN
            dur = self.f_ppost(self.reqs[rid][1])
            self.start(t, "E", f"P POST {rem} {rid}", dur, {"step": "PPOST", "rid": rid})
        elif key == "DPRE":
            if srv != "E": raise Violation("D PRE not on E")
            if int(f[2]) != -1: raise Violation("D PRE marker must be -1")
            rids = self._group(f[3:])
            for r in rids:
                if self.state[r] != DPRE_RDY: raise Violation(f"D PRE on rid {r} in state {NAMES[self.state[r]]}")
            for r in rids: self.state[r] = DPRE_RUN
            dur = self.f_dpre(len(rids))
            self.start(t, "E", "D PRE -1 %d %s" % (len(rids), " ".join(map(str, rids))), dur,
                       {"step": "DPRE", "rids": rids})
        elif key == "DPROC":
            rem = int(f[2])
            if srv != f"C{rem}": raise Violation("D PROC on wrong server")
            rids = self._group(f[3:])
            for r in rids:
                if self.remote[r] != rem: raise Violation(f"D PROC member {r} belongs to C{self.remote[r]}")
                if self.state[r] != DPROC_RDY: raise Violation(f"D PROC on rid {r} in state {NAMES[self.state[r]]}")
            for r in rids: self.state[r] = DPROC_RUN
            dur = self.f_dproc(len(rids))
            self.start(t, srv, "D PROC %d %d %s" % (rem, len(rids), " ".join(map(str, rids))), dur,
                       {"step": "DPROC", "rids": rids, "remote": rem})
        elif key == "DPOST":
            if srv != "E": raise Violation("D POST not on E")
            if int(f[2]) != -1: raise Violation("D POST marker must be -1")
            rids = self._group(f[3:])
            for r in rids:
                if self.state[r] != DPOST_RDY: raise Violation(f"D POST on rid {r} in state {NAMES[self.state[r]]}")
            for r in rids: self.state[r] = DPOST_RUN
            dur = self.f_dpost(len(rids))
            self.start(t, "E", "D POST -1 %d %s" % (len(rids), " ".join(map(str, rids))), dur,
                       {"step": "DPOST", "rids": rids})
        else:
            raise Violation(f"unknown task spec {stage} {step}")

    def start(self, t, srv, spec, dur, info):
        self.n_tasks += 1
        k = info['step']
        self.nstep[k] = self.nstep.get(k, 0) + 1
        self.grpsum[k] = self.grpsum.get(k, 0) + len(info.get('rids', [1]))
        if srv == 'E': self.ebusy[k] = self.ebusy.get(k,0.0) + self.S + dur
        else:
            self.cbusy += self.S + dur
            self.cbusy_k[int(srv[1:])] += self.S + dur
            if k == 'PPROC': self.cbusy_pre += self.S + dur
            else:            self.cbusy_dec += self.S + dur
        if dur <= 0: raise Violation("non-positive duration (table/interp bug)")
        end = t + self.S + dur
        d = (srv, spec, dur, info)
        if srv == "E": self.busyE = d
        else: self.busyC[int(srv[1:])] = d
        self.push(end, "TDN", d)

    # ---------- scoring ----------
    def score(self, frames):
        c = self.c
        last = max(max(v) for v in self.tokens)
        first = min(r[0] for r in self.reqs)
        total_tok = sum(r[2] for r in self.reqs)
        span = last - first
        tp = total_tok / span if span > 0 else float("inf")
        tdr = sum(self.tdr) / self.R
        gaps = [b - a for v in self.tokens for a, b in zip(v, v[1:])]
        tpot = sum(gaps) / len(gaps) if gaps else 0.0
        ex1 = max(0.0, (tdr - c["SLO1"]) / c["SLO1"])
        ex2 = max(0.0, (tpot - c["SLO2"]) / c["SLO2"])
        dist = math.hypot(ex1, ex2)
        comp_tp = max(0.0, min(1.0, (tp - c["tp_base"]) / (c["tp_UB"] - c["tp_base"])))
        db = c["dist_base"]
        comp_c = (max(0.0, 1 - dist / db) if db > 0 else (1.0 if dist == 0 else 0.0))
        s = 1000.0 * (c["w_tp"] * comp_tp + c["w_c"] * comp_c)
        eb = sum(self.ebusy.values())
        occ = dict(E=eb/span if span>0 else 0,
                   C=[c/span for c in self.cbusy_k] if span>0 else [],
                   Cmax=max(self.cbusy_k)/span if (span>0 and self.K) else 0,
                   UP=self.xbusy['UP']['busy']/span if span>0 else 0,
                   DOWN=self.xbusy['DOWN']['busy']/span if span>0 else 0,
                   UPlat=self.xbusy['UP']['lat']/max(1e-12,self.xbusy['UP']['busy']),
                   DOWNlat=self.xbusy['DOWN']['lat']/max(1e-12,self.xbusy['DOWN']['busy']),
                   UPn=self.xbusy['UP']['n'], DOWNn=self.xbusy['DOWN']['n'],
                   UPwait=self.xbusy['UP']['wait'], DOWNwait=self.xbusy['DOWN']['wait'],
                   Cpre=self.cbusy_pre/max(1e-12,self.cbusy), Cdec=self.cbusy_dec/max(1e-12,self.cbusy),
                   Epre=(self.ebusy['PPRE']+self.ebusy['PPOST'])/max(1e-12,eb),
                   Lpre=(self.xbusy['UP']['pre']+self.xbusy['DOWN']['pre'])/
                        max(1e-12,self.xbusy['UP']['busy']+self.xbusy['DOWN']['busy']),
                   CpreOcc=self.cbusy_pre/self.K/span if span>0 else 0)
        # how much of each resource's busy time is pure schedule cost S
        nE = sum(self.nstep.get(k,0) for k in ('PPRE','PPOST','DPRE','DPOST'))
        nC = sum(self.nstep.get(k,0) for k in ('PPROC','DPROC'))
        waste = dict(E_S=self.S*nE/max(1e-12,eb), C_S=self.S*nC/max(1e-12,self.cbusy),
                     nstep=dict(self.nstep), grp=dict(self.grpsum),
                     E_dec=(self.ebusy['DPRE']+self.ebusy['DPOST'])/max(1e-12,eb),
                     C_dec=self.cbusy_dec/max(1e-12,self.cbusy),
                     E_idle=1-(eb/span if span>0 else 0),
                     C_idle=1-(max(self.cbusy_k)/span if span>0 else 0))
        return dict(waste=waste, score=s, tp=tp, tdr=tdr, tpot=tpot, dist=dist, span=span, occ=occ,
                    comp_tp=comp_tp, comp_c=comp_c, frames=frames, makespan=last,
                    max_n=self.max_n, max_grp=self.max_grp, n_tasks=self.n_tasks,
                    mean_grp=(self.grp_sum/self.grp_n if self.grp_n else 0),
                    ebusy=self.ebusy, cbusy=self.cbusy)


def run_cfg(cfg, binary="/home/claude/sol/main", trace=False):
    return Judge(cfg, binary, trace).run()


if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1]))
    print(json.dumps(run_cfg(cfg, sys.argv[2] if len(sys.argv) > 2 else "/home/claude/sol/main"), indent=2))
