#!/usr/bin/env python3
"""G-HA REF policy (handoff_v21a A0.6): constructive drain schedule, run as a
real client of the interactor. P PRE order = SPT by full (zero-queue) simulated
path cost; assignment = earliest-simulated-completion cloud; P PROC FIFO (full
piece); decode = pi0-approximation (grouped, prefill-first on E).
A real legal schedule: its realized mean tdr is an ACHIEVABLE reference
(REF >= optimum >= LB on the tdr axis)."""
import sys, os

def main():
    data = sys.stdin
    first = data.readline().split()
    K = int(first[0]); S = float(first[1]); lat = float(first[2])
    bw = float(first[3]); bpt = int(first[4]); NL = int(first[5])
    data.readline()  # scoring line (unused by the policy)
    N = int(data.readline())
    rows = []
    for _ in range(N):
        f = data.readline().split()
        rows.append((int(f[0]), [float(x) for x in f[1:]]))

    def curve(col):
        pts = sorted((bs, r[col]) for bs, r in rows if r[col] >= 0)
        def f(x):
            if x <= pts[0][0]: return pts[0][1]
            if x >= pts[-1][0]: return pts[-1][1]
            lo, hi = 0, len(pts) - 1
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if pts[mid][0] <= x: lo = mid
                else: hi = mid
            (x0, y0), (x1, y1) = pts[lo], pts[hi]
            return y0 if x1 == x0 else y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        return f
    ppre, pproc, ppost = curve(0), curve(1), curve(2)
    X = lambda n: lat + 8.0 * n * bpt / (bw * 1e6)

    # request state
    Lin = {}
    st = {}          # rid -> state string
    remote = {}
    cloudFree = [0.0] * K     # committed-work horizon per cloud (heuristic)
    ebusy = False
    cbusy = [False] * K
    t = 0.0

    ARRIVED, PPRE_RUN, UP_PRE, PPROC_RDY, PPROC_RUN, DOWN_PRE, PPOST_RDY, \
    PPOST_RUN, DPRE_RDY, DPRE_RUN, UP_DEC, DPROC_RDY, DPROC_RUN, DOWN_DEC, \
    DPOST_RDY, DPOST_RUN, DONE = range(17)

    out = sys.stdout
    while True:
        line = data.readline()
        if not line: return
        line = line.strip()
        if line == "END": return
        t = float(line)
        e = int(data.readline())
        for _ in range(e):
            ev = data.readline().split()
            if ev[0] == "ARR":
                r = int(ev[1]); Lin[r] = int(ev[2]); st[r] = ARRIVED
            elif ev[0] == "TDN":
                srv = ev[1]
                if srv == "E": ebusy = False
                else: cbusy[int(srv[1:])] = False
                step = ev[2] + ev[3]
                if step == "PPRE":
                    r = int(ev[5]); st[r] = UP_PRE
                elif step == "PPROC":
                    r = int(ev[7]); st[r] = DOWN_PRE
                elif step == "PPOST":
                    r = int(ev[5]); st[r] = DPRE_RDY
                elif step == "DPRE":
                    m = int(ev[5])
                    for r in ev[6:6 + m]: st[int(r)] = UP_DEC
                elif step == "DPROC":
                    m = int(ev[5])
                    for r in ev[6:6 + m]: st[int(r)] = DOWN_DEC
                elif step == "DPOST":
                    m = int(ev[5])
                    for r in ev[6:6 + m]: st[int(r)] = DPRE_RDY
            elif ev[0] == "XDN":
                d, marker = ev[1], ev[4]
                m = int(ev[5])
                for rr in ev[6:6 + m]:
                    r = int(rr)
                    if d == "UP" and marker == "PRE":   st[r] = PPROC_RDY
                    elif d == "UP":                     st[r] = DPROC_RDY
                    elif marker == "PRE":               st[r] = PPOST_RDY
                    else:                               st[r] = DPOST_RDY
            elif ev[0] == "FIN":
                st[int(ev[1])] = DONE

        acts = []
        # clouds: P PROC FIFO (smallest rid first = arrival order), else D PROC group
        for k in range(K):
            if cbusy[k]: continue
            pk = sorted(r for r, s in st.items() if s == PPROC_RDY and remote.get(r) == k)
            if pk:
                r = pk[0]
                acts.append("C%d P PROC 0 %d %d %d" % (k, NL, k, r))
                st[r] = PPROC_RUN; cbusy[k] = True
                continue
            dk = sorted(r for r, s in st.items() if s == DPROC_RDY and remote.get(r) == k)
            if dk:
                acts.append("C%d D PROC %d %d %s" % (k, k, len(dk), " ".join(map(str, dk))))
                for r in dk: st[r] = DPROC_RUN
                cbusy[k] = True
        # E: P POST > P PRE (SPT by zero-queue path cost) > D POST > D PRE
        if not ebusy:
            post = sorted(r for r, s in st.items() if s == PPOST_RDY)
            arr = [r for r, s in st.items() if s == ARRIVED]
            dpost = sorted(r for r, s in st.items() if s == DPOST_RDY)
            dpre = sorted(r for r, s in st.items() if s == DPRE_RDY)
            if post:
                r = post[0]
                acts.append("E P POST %d %d" % (remote[r], r))
                st[r] = PPOST_RUN; ebusy = True
            elif arr:
                cost = lambda r: (ppre(Lin[r]) + pproc(Lin[r]) + ppost(Lin[r])
                                  + 2.0 * X(Lin[r]), r)
                r = min(arr, key=cost)
                # earliest-simulated-completion cloud
                est = lambda k: (max(cloudFree[k], t + S + ppre(Lin[r]) + X(Lin[r]))
                                 + S + pproc(Lin[r]), k)
                k = min(range(K), key=est)
                cloudFree[k] = est(k)[0]
                remote[r] = k
                acts.append("E P PRE %d %d" % (k, r))
                st[r] = PPRE_RUN; ebusy = True
            elif dpost:
                acts.append("E D POST -1 %d %s" % (len(dpost), " ".join(map(str, dpost))))
                for r in dpost: st[r] = DPOST_RUN
                ebusy = True
            elif dpre:
                acts.append("E D PRE -1 %d %s" % (len(dpre), " ".join(map(str, dpre))))
                for r in dpre: st[r] = DPRE_RUN
                ebusy = True
        out.write("%d\n" % len(acts))
        for a in acts: out.write(a + "\n")
        out.flush()

main()
