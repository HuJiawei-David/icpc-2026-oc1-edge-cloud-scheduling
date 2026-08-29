#!/usr/bin/env python3
"""M0: per-test scoring-parameter recovery from the CF feedback history (v10 guidance §1.2).

Ingests the multi-version protocol (v1..v9 feedback lines, plus any newer version pasted
into the same file) and solves, per test:

    w_tp / w_c        from  w_tp*norm_tp + w_c*norm_c = normalized_score,  w_tp+w_c = 1
    dist_base         from  dist / (1 - norm_c)              (any obs with 0 < norm_c < 1)
    SLO1              exact when some obs has tpot == 0 and dist > 0:  SLO1 = tdr/(1+dist)
    SLO2              propagated through SLO1 via ex2 = sqrt(dist^2 - ex1^2)
    (SLO1, SLO2)      joint 1-D scan when no tpot==0 anchor exists (spread-minimising)
    tp_base, tp_UB    linear fit of tp vs norm_tp over obs with 0 < norm_tp < 1

and reports, for the LATEST version present: which dist term binds, and the marginal
points per -1% mean_tdr, per -1% mean_tpot, per +1% tp.

Usage:
    python3 m0_slo.py [protocol.docx|protocol.txt] [-o m0_params.json]

Accepts the .docx directly (reads word/document.xml) or a plain-text export.
Rerun after every CF submission: append the new feedback block under a new "vN:" header
(or as an unlabeled block -- any "#k: ... points=..." lines are picked up).

Cross-checks against solved.json / params22.json when they sit next to this script.
"""
import json, math, os, re, sys, zipfile

FIELDS = ('tp', 'mean_tdr', 'mean_tpot', 'dist', 'norm_tp', 'norm_c',
          'normalized_score', 'points')
HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- ingest
def load_text(path):
    if path.endswith('.docx'):
        x = zipfile.ZipFile(path).read('word/document.xml').decode('utf-8')
        x = re.sub(r'<w:p( [^>]*)?>', '\n', x)
        x = re.sub(r'<[^>]+>', '', x)
        return x
    return open(path, encoding='utf-8').read()


def parse(text):
    """-> {test:int -> [ (version:str, {field:val}) ]} in file order."""
    obs = {}
    ver = '?'
    for line in text.splitlines():
        mv = re.search(r'\bv(\d+)\s*:', line)
        if mv:
            ver = 'v' + mv.group(1)
        m = re.search(r'#(\d+):\s*OK', line)
        if not m:
            continue
        rec = {}
        for f in FIELDS:
            mm = re.search(rf'\b{f}=([-\d.eE+]+)', line)
            if mm:
                rec[f] = float(mm.group(1))
        if len(rec) == len(FIELDS):
            obs.setdefault(int(m.group(1)), []).append((ver, rec))
    return obs


# ---------------------------------------------------------------- solvers
def solve_w(rows):
    """w_tp from ns = w*ntp + (1-w)*nc.  Weighted by |ntp-nc| (conditioning)."""
    num = den = 0.0
    for _, r in rows:
        sep = r['norm_tp'] - r['norm_c']
        if abs(sep) < 1e-6:
            continue
        w = (r['normalized_score'] - r['norm_c']) / sep
        num += abs(sep) * w
        den += abs(sep)
    if den == 0:
        return None, 0.0
    w = min(1.0, max(0.0, num / den))
    resid = max(abs(w * r['norm_tp'] + (1 - w) * r['norm_c'] - r['normalized_score'])
                for _, r in rows)
    return w, resid


def solve_dist_base(rows):
    cands = [r['dist'] / (1 - r['norm_c']) for _, r in rows
             if 1e-9 < r['norm_c'] < 1 - 1e-9 and r['dist'] > 0]
    if not cands:
        # norm_c==0 everywhere -> only an upper bound dist_base <= min dist
        ub = [r['dist'] for _, r in rows if r['norm_c'] <= 1e-9 and r['dist'] > 0]
        return None, (min(ub) if ub else None), 0.0
    cands.sort()
    med = cands[len(cands) // 2]
    spread = (cands[-1] - cands[0]) / med if med else 0.0
    return med, None, spread


def dedupe(rows):
    seen, out = set(), []
    for v, r in rows:
        key = (round(r['mean_tdr'], 6), round(r['mean_tpot'], 6), round(r['dist'], 6))
        if key in seen:
            continue
        seen.add(key)
        out.append((v, r))
    return out


REL_E2 = 0.05        # e2 below this fraction of dist = quasi-degenerate: bound, not estimate
FEAS = 1e-4          # tolerated relative overshoot of e1 past dist (6-decimal CF rounding)


def solve_slo(rows):
    """Hypothesis-based joint recovery of (SLO1, SLO2).

    The true pair must reproduce every observation's dist = hypot(ex1, ex2).  Candidate
    SLO1 values come from the hypothesis "point i has ex2 == 0" (then SLO1 = tdr/(1+dist)
    exactly -- this includes every tpot == 0 point) plus "ex1 == 0 everywhere" (SLO1 only
    lower-bounded; dist is pure TPOT).  Each candidate is scored by the max relative
    residual |hypot(ex1, ex2) - dist| / dist over all points; dist == 0 points act as
    hard constraints (tdr <= SLO1, tpot <= SLO2)."""
    pts = [(r['mean_tdr'], r['mean_tpot'], r['dist']) for _, r in dedupe(rows)]
    DP = [p for p in pts if p[2] > 0]
    D0 = [p for p in pts if p[2] == 0]
    if not DP:
        return dict(SLO1=None, SLO2=None,
                    SLO1_lb=max(t for t, _, _ in pts) if pts else None,
                    SLO2_lb=max((p for _, p, _ in pts if p > 0), default=None),
                    src='dist==0: bounds only', resid=0.0)

    def evaluate(S1):
        """S1 may be math.inf (= ex1 zero everywhere).  -> (resid, S2, S2_lb, n_est)."""
        est, lbs = [], []
        for tdr, tpot, dist in DP:
            e1 = 0.0 if S1 == math.inf else max(0.0, tdr / S1 - 1)
            if e1 > dist * (1 + FEAS):
                return None
            e2 = math.sqrt(max(0.0, dist * dist - e1 * e1))
            if tpot > 0:
                (est if e2 > REL_E2 * dist else lbs).append(tpot / (1 + e2))
        for tdr, tpot, dist in D0:                 # dist==0 constraints on S1
            if S1 != math.inf and tdr > S1 * (1 + FEAS):
                return None
        S2 = sum(est) / len(est) if est else None
        for tdr, tpot, dist in D0:                 # ...and on S2
            if S2 is not None and tpot > S2 * (1 + FEAS):
                return None
        resid = 0.0
        for tdr, tpot, dist in DP:
            e1 = 0.0 if S1 == math.inf else max(0.0, tdr / S1 - 1)
            e2 = max(0.0, tpot / S2 - 1) if (S2 and tpot > 0) else 0.0
            resid = max(resid, abs(math.hypot(e1, e2) - dist) / dist)
        return resid, S2, (max(lbs) if lbs and not est else None), len(est)

    cands = []                                     # (resid, order, S1, S2, S2_lb, n, tag)
    order = 0
    for tdr, tpot, dist in DP:                     # "this point has ex2==0"
        ev = evaluate(tdr / (1 + dist))
        if ev:
            cands.append((ev[0], order, tdr / (1 + dist), ev[1], ev[2], ev[3],
                          'ex2==0 anchor')); order += 1
    ev = evaluate(math.inf)                        # "ex1==0 everywhere"
    if ev:
        cands.append((ev[0], order, math.inf, ev[1], ev[2], ev[3], 'pure-TPOT')); order += 1
    if not cands:                                  # fallback: log grid on S1
        hi = max(t for t, _, _ in DP) * 10
        for a in range(1, 6001):
            S1 = 1e-9 * (hi / 1e-9) ** (a / 6000)
            ev = evaluate(S1)
            if ev:
                cands.append((ev[0], order, S1, ev[1], ev[2], ev[3], 'grid')); order += 1
    if not cands:
        return dict(SLO1=None, SLO2=None, src='infeasible', resid=None)

    resid, _, S1, S2, S2_lb, n_est, tag = min(cands)

    # Two genuinely-active terms and a nonzero residual: no exact solution exists
    # (README: the 6 double-term tests are fits).  Global 2-D log-grid scan on a
    # least-squares objective, then pattern-search polish from the best cell.
    # Also attempted from a pure-TPOT selection (a large-but-finite SLO1 can fit
    # better -- t12); kept only if it halves the residual, so genuinely
    # TPOT-only tests (t20) keep their honest "SLO1 >= bound" answer.
    was_pure = (S1 == math.inf)
    if S2 is not None and n_est >= 1 and resid > 1e-4:
        def obj(a, b):
            s = 0.0
            for tdr, tpot, dist in DP:
                e1 = max(0.0, tdr / a - 1)
                e2 = max(0.0, tpot / b - 1) if tpot > 0 else 0.0
                s += ((math.hypot(e1, e2) - dist) / dist) ** 2
            for tdr, tpot, dist in D0:
                s += 100 * (max(0.0, tdr / a - 1) + max(0.0, tpot / b - 1)) ** 2
            return s

        a_lo = 0.5 * min(t / (1 + d) for t, _, d in DP)
        a_hi = 2.0 * max(t for t, _, _ in DP)
        tp_pts = [(t, p, d) for t, p, d in DP if p > 0]
        b_lo = 0.5 * min(p / (1 + d) for _, p, d in tp_pts)
        b_hi = 2.0 * max(p for _, p, _ in tp_pts)
        best = (math.inf, a_hi, S2) if was_pure else (obj(S1, S2), S1, S2)
        NA = NB = 160
        for ia in range(NA + 1):
            a = a_lo * (a_hi / a_lo) ** (ia / NA)
            for ib in range(NB + 1):
                b = b_lo * (b_hi / b_lo) ** (ib / NB)
                v = obj(a, b)
                if v < best[0]:
                    best = (v, a, b)
        cur, fS1, fS2 = best
        step = 0.05
        while step > 1e-9:
            moved = False
            for da, db_ in ((1 + step, 1), (1 / (1 + step), 1),
                            (1, 1 + step), (1, 1 / (1 + step)),
                            (1 + step, 1 + step), (1 / (1 + step), 1 / (1 + step)),
                            (1 + step, 1 / (1 + step)), (1 / (1 + step), 1 + step)):
                v = obj(fS1 * da, fS2 * db_)
                if v < cur - 1e-18:
                    fS1, fS2, cur, moved = fS1 * da, fS2 * db_, v, True
                    break
            if not moved:
                step *= 0.5
        fit_resid = max(abs(math.hypot(max(0.0, t / fS1 - 1),
                                       max(0.0, p / fS2 - 1) if p > 0 else 0.0) - d) / d
                        for t, p, d in DP)
        if not (was_pure and fit_resid >= 0.5 * resid):
            S1, S2, resid = fS1, fS2, fit_resid
            S2_lb, tag = None, tag + '+2D fit'

    out = dict(SLO2=S2, SLO2_lb=S2_lb, resid=resid,
               src=f'{tag}, {len(DP)} pts, {n_est} S2 est')
    if S1 == math.inf:
        out['SLO1'] = None
        out['SLO1_lb'] = max(t for t, _, _ in pts)
    else:
        out['SLO1'] = S1
    return out


def solve_tp(rows):
    """Linear fit tp = tp_base + ntp*(tp_UB-tp_base) over obs with 0 < ntp < 1."""
    P = sorted({(r['norm_tp'], r['tp']) for _, r in rows if 1e-9 < r['norm_tp'] < 1 - 1e-9})
    if len(P) < 2 or P[-1][0] - P[0][0] < 1e-6:
        return None, None
    n = len(P)
    sx = sum(p[0] for p in P); sy = sum(p[1] for p in P)
    sxx = sum(p[0] * p[0] for p in P); sxy = sum(p[0] * p[1] for p in P)
    den = n * sxx - sx * sx
    slope = (n * sxy - sx * sy) / den          # tp_UB - tp_base
    base = (sy - slope * sx) / n               # tp_base
    if slope <= 0:
        return None, None
    return base, base + slope


# ---------------------------------------------------------------- report
def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    out_path = os.path.join(HERE, 'm0_params.json')
    if '-o' in sys.argv:
        out_path = sys.argv[sys.argv.index('-o') + 1]
    proto = args[0] if args else os.path.join(HERE, '..', 'v1-v9 protocol.docx')
    obs = parse(load_text(proto))
    if not obs:
        sys.exit(f'no feedback lines found in {proto}')

    solved = {}
    for aux in ('solved.json',):
        p = os.path.join(HERE, aux)
        if os.path.exists(p):
            solved = json.load(open(p))

    nver = max(len(v) for v in obs.values())
    print(f'{len(obs)} tests, up to {nver} observations each\n')
    hdr = (f"{'#':>3} {'w_tp':>6} {'dist_base':>12} {'SLO1':>14} {'SLO2':>10} "
           f"{'binds':>6} {'pts/-1%tdr':>10} {'pts/-1%tpot':>11} {'pts/+1%tp':>9} "
           f"{'hdrm_c':>7} {'hdrm_tp':>8}  src / cross-check")
    print(hdr); print('-' * len(hdr))

    out = {}
    for t in sorted(obs):
        rows = obs[t]
        last = rows[-1][1]                      # latest version's observation
        w, wres = solve_w(rows)
        db, db_ub, db_sp = solve_dist_base(rows)
        slo = solve_slo(rows)
        tpb, tpub = solve_tp(rows)
        s1, s2 = slo.get('SLO1'), slo.get('SLO2')

        ex1 = max(0.0, last['mean_tdr'] / s1 - 1) if s1 else 0.0
        ex2 = max(0.0, last['mean_tpot'] / s2 - 1) if s2 else 0.0
        binds = ('TDR+TPOT' if ex1 > 1e-9 and ex2 > 1e-9 else
                 'TDR' if ex1 > 1e-9 else 'TPOT' if ex2 > 1e-9 else 'none')

        wc = (1 - w) if w is not None else 0.0
        d = last['dist']
        p_tdr = p_tpot = p_tp = 0.0
        if w is not None and db and d > 0 and 0 < last['norm_c'] < 1:
            if s1 and ex1 > 0:
                p_tdr = 1000 * wc * (ex1 / d) * (0.01 * last['mean_tdr'] / s1) / db
            if s2 and ex2 > 0:
                p_tpot = 1000 * wc * (ex2 / d) * (0.01 * last['mean_tpot'] / s2) / db
        if w is not None and tpub and 0 < last['norm_tp'] < 1:
            p_tp = 1000 * w * 0.01 * last['tp'] / (tpub - tpb)
        hd_c = 1000 * wc * (1 - last['norm_c']) if w is not None else 0.0
        hd_tp = 1000 * (w or 0) * (1 - last['norm_tp'])

        # cross-check vs solved.json
        note = slo.get('src', '')
        sv = solved.get(str(t), {})
        for name, mine, theirs, atol in (('SLO1', s1, sv.get('SLO1'), 0.0),
                                         ('SLO2', s2, sv.get('SLO2'), 0.0),
                                         ('db', db, sv.get('dist_base'), 0.0),
                                         ('w', w, sv.get('w_tp'), 0.02)):
            if mine is not None and theirs not in (None, float('inf')):
                dd = abs(mine - theirs) / max(abs(theirs), 1e-12)
                if dd > 0.02 and abs(mine - theirs) > atol:
                    note += f' | {name} DISAGREES solved.json {theirs:.6g} ({100*dd:.1f}%)'
        if wres > 1e-3:
            note += f' | w residual {wres:.2g}'
        if db_sp > 0.02:
            note += f' | dist_base spread {100*db_sp:.1f}%'

        s1txt = (f'{s1:14.3f}' if s1 else
                 f">={slo.get('SLO1_lb'):12.0f}" if slo.get('SLO1_lb') else f"{'n/a':>14}")
        s2txt = (f'{s2:10.3f}' if s2 else
                 f">={slo.get('SLO2_lb'):8.0f}" if slo.get('SLO2_lb') else f"{'n/a':>10}")
        print(f"{t:>3} {w if w is not None else float('nan'):>6.3f} "
              f"{db if db else float('nan'):>12.4f} "
              f"{s1txt} {s2txt} "
              f"{binds:>6.6s} {p_tdr:>10.2f} {p_tpot:>11.2f} {p_tp:>9.2f} "
              f"{hd_c:>7.1f} {hd_tp:>8.1f}  {note}")

        out[str(t)] = dict(
            w_tp=w, w_resid=wres, dist_base=db, dist_base_ub=db_ub,
            SLO1=s1, SLO2=s2, slo_src=slo.get('src'),
            SLO1_lb=slo.get('SLO1_lb'), SLO2_lb=slo.get('SLO2_lb'),
            tp_base=tpb, tp_UB=tpub, binds=binds,
            pts_per_pct_tdr=p_tdr, pts_per_pct_tpot=p_tpot, pts_per_pct_tp=p_tp,
            headroom_c=hd_c, headroom_tp=hd_tp,
            last=dict(last), n_obs=len(rows), n_distinct=len(dedupe(rows)))

    json.dump(out, open(out_path, 'w'), indent=1)
    tot = sum(o['last']['points'] for o in out.values())
    print(f'\nlatest-version total = {tot:.3f}   wrote {out_path}')


if __name__ == '__main__':
    main()
