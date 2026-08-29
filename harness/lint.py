#!/usr/bin/env python3
"""
Default-value lint + probe report  (测试方案 v2 §4.2 / §4.3 / §4.4).

Why this exists: five times a new branch was added under a switch without
moving that switch's DEFAULT onto it (v5 HOLD==5, v6 HOLD==6, v7 HOLD==7,
v8 EORD=='D', v9 HOLD==4/scoreTarget).  CF sets no environment variables, so
every one shipped as dead code.  This runs the whole bank at the CF default
env and reports, per branch, whether it was reachable (L0) and whether
executing it changed anything (L1).

Usage
  python3 lint.py --bin ./v10                       # full report
  python3 lint.py --bin ./v10 --touched HOLD,EORD   # + gate 4: fail on those
  python3 lint.py --bin ./v10 --baseline v9_pristine.cpp --src ../2251A_v10.cpp
                                                    # derive --touched from a diff
  python3 lint.py --bin ./v10 --compare ./v9        # + §4.4 negative control:
                                                    #   bit-identity on every metric
                                                    #   and on the L2 trace hash
Exit codes
  0  clean
  1  gate failure (§4.3.4 or a §4.2 probe-safety / §4.4 negative-control breach)
"""
import argparse, glob, json, os, re, subprocess, sys, tempfile, time
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# Every env name the solution reads.  The lint MUST run with all of these
# unset, otherwise it reports the experiment's env and not CF's default.
SWITCH_ENV = """ADMIT_W CPF REF COAL EORD MCAP MCAPMODE SPT AORD WAVES LB PIPE HOLD
ACOAL ACOAL_LS ACOAL_ON ACOAL_OFF ACOAL_E ACOAL_G WPIPE RSPT PSPT TDRP TDRP_BETA
KUSE PSPLIT PGUARD PGUARD_L V8DBG PSPLIT_A ENGINE THROT THROT_F THROT_Q
CTRL CTRL_ARM""".split()

METRICS = ('score','tp','tdr','tpot','dist','comp_tp','comp_c',
           'span','frames','mean_grp','max_grp','n_tasks')


FORCE_ENV = {}          # set by --env; re-applied AFTER the scrub


def scrub_env():
    for k in SWITCH_ENV:
        os.environ.pop(k, None)
    os.environ.update(FORCE_ENV)   # deliberate override, reported in the header


def parse_probe(path):
    """-> (switches, probes, trace_hash).  Tolerates a missing/empty file."""
    sw, pr, th = [], [], None
    try:
        txt = open(path).read()
    except OSError:
        return sw, pr, th
    for line in txt.splitlines():
        f = line.split('\t')
        if f[0] == 'PROBE_SW' and len(f) >= 5:
            sw.append(dict(name=f[1], default=f[2], role=f[3], exempt=int(f[4])))
        elif f[0] == 'PROBE_P' and len(f) >= 7:
            pr.append(dict(id=f[1], sw=f[2], lit=f[3],
                           hits=int(f[4]), acts=int(f[5]), name=f[6]))
        elif f[0] == 'TRACE_HASH' and len(f) >= 2:
            th = f[1]
    return sw, pr, th


def run_one(args):
    """One config, default env, PROBE=1.  Returns (name, metrics, probes, hash, err)."""
    cfgfile, binary, probe, force = args
    from interactor import Judge, Violation
    FORCE_ENV.clear(); FORCE_ENV.update(force)
    scrub_env()
    name = os.path.basename(cfgfile)[:-5]
    tmp = None
    if probe:
        os.environ['PROBE'] = '1'
        fd, tmp = tempfile.mkstemp(suffix='.probe'); os.close(fd)
        os.environ['PROBE_OUT'] = tmp
    else:
        os.environ.pop('PROBE', None); os.environ.pop('PROBE_OUT', None)
    try:
        r = Judge(json.load(open(cfgfile)), binary).run()
        met = {k: r[k] for k in METRICS}
        err = None
    except Violation as e:
        met, err = None, f'VIOLATION {e}'
    except Exception as e:                                    # noqa: BLE001
        met, err = None, f'CRASH {type(e).__name__}: {e}'
    sw, pr, th = parse_probe(tmp) if tmp else ([], [], None)
    if tmp:
        os.unlink(tmp)
    return name, met, sw, pr, th, err


def sweep(files, binary, probe=True, jobs=None):
    out = {}
    with ProcessPoolExecutor(max_workers=jobs or os.cpu_count()) as ex:
        for name, met, sw, pr, th, err in ex.map(
                run_one, [(f, binary, probe, dict(FORCE_ENV)) for f in files]):
            out[name] = dict(met=met, sw=sw, pr=pr, hash=th, err=err)
    return out


# ---------------------------------------------------------------- literal check
def literal_admits(lit, default, siblings=()):
    """§4.3.1: does the compile-time default reach the branch guarded by `lit`?

    `siblings` are the other literals of the same switch.  An `else` arm of an
    if/else-if chain is reachable ONLY when no earlier arm matches, so a
    catch-all is NOT automatically admitted -- getting this wrong made
    EORD=='D' look reachable at EORD='B', which is the exact bug the lint
    exists to catch."""
    lit = lit.strip()
    if lit in ('else', '*'):
        return not any(literal_admits(x, default) for x in siblings
                       if x.strip() not in ('else', '*'))
    d = default.strip()
    if lit.startswith("'"):               # char literal
        return d == lit
    try:
        dv = float(d.strip("'"))
    except ValueError:
        return False
    m = re.match(r'^(>=|<=|>|<)\s*(-?[\d.]+)$', lit)
    if m:
        op, v = m.group(1), float(m.group(2))
        return {'>': dv > v, '<': dv < v, '>=': dv >= v, '<=': dv <= v}[op]
    try:
        return dv == float(lit)
    except ValueError:
        return False


def touched_from_diff(baseline, src):
    """Switch names appearing on lines that differ between two sources."""
    d = subprocess.run(['diff', '-u', baseline, src],
                       capture_output=True, text=True).stdout
    changed = [l[1:] for l in d.splitlines()
               if l[:1] in '+-' and not l.startswith(('+++', '---'))]
    return sorted({s for s in SWITCH_ENV
                   for l in changed if re.search(rf'\b{re.escape(s)}\b', l)})


# ---------------------------------------------------------------------- report
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bin', default='./v10')
    ap.add_argument('--dirs', default='tests,bank,bankR,tiny')
    ap.add_argument('--touched', default='')
    ap.add_argument('--baseline', default='')
    ap.add_argument('--src', default='')
    ap.add_argument('--compare', default='')
    ap.add_argument('--env', default='',
                    help='force switches ON for this run, e.g. TDRP=1,PSPT=1.  '
                         'Applied after the scrub.  Use to measure a branch\'s '
                         'acts / binding rate (§4.1) -- NOT for a default-env lint.')
    ap.add_argument('--jobs', type=int, default=0)
    ap.add_argument('--out', default='lint.json')
    a = ap.parse_args()

    files = []
    for d in a.dirs.split(','):
        files += sorted(glob.glob(os.path.join(HERE, d.strip(), '*.json')))
    if not files:
        sys.exit('no configs found')

    if a.env:
        FORCE_ENV.update(dict(kv.split('=', 1) for kv in a.env.split(',') if kv))
    t0 = time.time()
    tag = ('FORCED-ENV ' + a.env) if a.env else 'default-env'
    print(f'# {tag} sweep: {len(files)} configs x {a.bin}')
    if a.env:
        print('#   !! switches forced ON -- this is a §4.1 binding-rate probe, '
              'NOT a valid default-value lint')
    res = sweep(files, a.bin, probe=True, jobs=a.jobs or None)
    ok = [k for k, v in res.items() if v['err'] is None]
    bad = {k: v['err'] for k, v in res.items() if v['err']}
    print(f'#   {len(ok)} ok, {len(bad)} failed, {time.time()-t0:.0f}s\n')
    for k, e in list(bad.items())[:10]:
        print(f'  !! {k}: {e[:110]}')

    # ---- aggregate probes over the whole bank -------------------------------
    agg, switches, order = {}, {}, []
    for v in res.values():
        for s in v['sw']:
            switches[s['name']] = s
        for p in v['pr']:
            if p['id'] not in agg:
                agg[p['id']] = dict(p); order.append(p['id'])
            else:
                agg[p['id']]['hits'] += p['hits']
                agg[p['id']]['acts'] += p['acts']
    if not agg:
        sys.exit('no probe output -- is PROBE=1 reaching the binary?')

    # ---- §4.3 switch table --------------------------------------------------
    print('=' * 100)
    print('SWITCH TABLE  (default value | role | branches reached at default env)')
    print('=' * 100)
    print(f"{'switch':10} {'default':>22} {'role':11} {'branches':>10} "
          f"{'literals in code':32}")
    a1_fail, no_branch = [], []
    for nm, s in switches.items():
        ps = [p for p in agg.values() if p['sw'] == nm]
        live = [p for p in ps if p['hits'] > 0]
        lits = ','.join(sorted({p['lit'] for p in ps})) or '-'
        print(f"{nm:10} {s['default']:>22} {s['role']:11} "
              f"{len(live)}/{len(ps):<8} {lits[:32]:32}")
        if ps and not live and s['role'] == 'ACTIVE':
            no_branch.append(nm)
        sibs = [q['lit'] for q in ps]
        if ps and not s['exempt'] and s['role'] == 'ACTIVE' and not any(
                literal_admits(p['lit'], s['default'], sibs) for p in ps):
            a1_fail.append(nm)

    # ---- §4.2 L0/L1 per branch ---------------------------------------------
    print('\n' + '=' * 100)
    print('BRANCH PROBES   L0 = hits>0 (reachable)   L1 = acts/hits (did it change anything)')
    print('=' * 100)
    print(f"{'probe':20} {'sw':9} {'lit':6} {'hits':>12} {'acts':>12} {'L1':>7}  name")
    dead, live_dead = [], []
    for pid in order:
        p = agg[pid]
        ratio = (p['acts'] / p['hits']) if p['hits'] else 0.0
        flag = '  ' if p['hits'] else '!!'
        print(f"{flag}{p['id']:18} {p['sw']:9} {p['lit']:6} {p['hits']:12d} "
              f"{p['acts']:12d} {ratio:7.3f}  {p['name'][:60]}")
        if p['hits'] == 0:
            sw = switches.get(p['sw'], {})
            # ORPHAN: the compile-time default SATISFIES this branch's guard and
            # it still never ran => the enclosing code is unreachable, which is a
            # different and much stronger finding than "the switch is off".
            sibs = [q['lit'] for q in agg.values() if q['sw'] == p['sw']]
            p['orphan'] = literal_admits(p['lit'], sw.get('default', ''), sibs)
            dead.append(p)
        elif p['acts'] == 0 and 'ACT=n/a' not in p['name']:
            live_dead.append(p)

    # ---- §4.3.3 UNREACHABLE-AT-DEFAULT -------------------------------------
    print('\n' + '=' * 100)
    print('UNREACHABLE-AT-DEFAULT   (hits == 0 over the entire bank, no env set)')
    print('=' * 100)
    orphans = [p for p in dead if p.get('orphan')]
    if orphans:
        print(f'\n  [ORPHAN]  {len(orphans)} branch(es)  <-- the DEFAULT VALUE SATISFIES this')
        print('            branch\'s guard and it still never ran.  The enclosing code is')
        print('            unreachable at default, not merely switched off.  Highest signal.')
        for p in orphans:
            print(f'     {p["id"]:20} {p["sw"]:9} guard {p["sw"]}{p["lit"]:6} '
                  f'default={switches.get(p["sw"],{}).get("default","?"):20} {p["name"][:46]}')
    by_role = {}
    for p in dead:
        if p.get('orphan'):
            continue
        by_role.setdefault(switches.get(p['sw'], {}).get('role', '?'), []).append(p)
    for role in ('ACTIVE', 'EXPERIMENT', 'TUNING', '?'):
        grp = by_role.get(role, [])
        if not grp:
            continue
        note = {'ACTIVE': '<-- switch is ON the CF default path; these are its OTHER arms.'
                          '  A NEWLY ADDED branch here is the v5/v6/v7/v8/v9 failure mode.',
                'EXPERIMENT': '(env-only knobs, off by design -- expected to be dead)',
                'TUNING': '(numeric constants)'}.get(role, '')
        print(f'\n  [{role}]  {len(grp)} branch(es)  {note}')
        for p in grp:
            print(f'     {p["id"]:20} {p["sw"]:9} needs {p["sw"]}=={p["lit"]:6} '
                  f'default={switches.get(p["sw"],{}).get("default","?")}   {p["name"][:52]}')

    if live_dead:
        print('\n' + '=' * 100)
        print('LIVE-BUT-INERT   (§4.2 L1: executed, never changed the outcome --')
        print('                  "活着的死代码".  Not a bug by itself; it means any')
        print('                  experiment on this branch is structurally unmeasurable.)')
        print('=' * 100)
        for p in live_dead:
            print(f'     {p["id"]:20} {p["sw"]:9} hits={p["hits"]:<10d} acts=0   {p["name"][:56]}')

    # ---- §4.2 probe-safety: PROBE=1 must not perturb anything ---------------
    print('\n' + '=' * 100)
    print('PROBE SAFETY (§4.2): PROBE=1 vs PROBE=0 must be bit-identical')
    print('=' * 100)
    sample = files[:24]
    off = sweep(sample, a.bin, probe=False, jobs=a.jobs or None)
    perturbed = []
    for k, v in off.items():
        m1, m0 = res[k]['met'], v['met']
        if m1 is None or m0 is None:
            continue
        if any(repr(m1[x]) != repr(m0[x]) for x in METRICS):
            perturbed.append(k)
    print(f'  {len(sample)} configs checked, {len(perturbed)} perturbed'
          + ('  -> ' + ', '.join(perturbed[:5]) if perturbed else '   OK'))

    # ---- §4.4.4 negative control against another binary --------------------
    cmp_diff, cmp_trace = [], []
    if a.compare:
        print('\n' + '=' * 100)
        print(f'NEGATIVE CONTROL (§4.4.4): {a.bin} vs {a.compare}, default env')
        print('=' * 100)
        other = sweep(files, a.compare, probe=True, jobs=a.jobs or None)
        for k in sorted(res):
            m1, m0 = res[k]['met'], other.get(k, {}).get('met')
            if m1 is None or m0 is None:
                continue
            if any(repr(m1[x]) != repr(m0[x]) for x in METRICS):
                cmp_diff.append(k)
            if res[k]['hash'] and other[k]['hash'] and res[k]['hash'] != other[k]['hash']:
                cmp_trace.append(k)
        n = len([k for k in res if res[k]['met']])
        print(f'  metrics differ:    {len(cmp_diff)}/{n} configs '
              f'{"  -> " + ", ".join(cmp_diff[:6]) if cmp_diff else "  (identical)"}')
        print(f'  L2 trace differs:  {len(cmp_trace)}/{n} configs '
              f'({100*len(cmp_trace)/max(1,n):.1f}%)'
              + (f'  -> {", ".join(cmp_trace[:6])}' if cmp_trace else '  (identical)'))

    # ---- gates --------------------------------------------------------------
    touched = [t.strip() for t in a.touched.split(',') if t.strip()]
    if a.baseline and a.src:
        touched = sorted(set(touched) | set(touched_from_diff(a.baseline, a.src)))
    print('\n' + '=' * 100)
    print('GATES')
    print('=' * 100)
    fails = []
    print(f'  §4.3.1 default in literal set : '
          + ('OK' if not a1_fail else f'FAIL {a1_fail}'))
    if a1_fail:
        fails.append(f'§4.3.1 {a1_fail}')
    print(f'  §4.3.2 switch reaches a branch: '
          + ('OK' if not no_branch else f'FAIL {no_branch}'))
    if no_branch:
        fails.append(f'§4.3.2 {no_branch}')
    print(f'  §4.2   probe is behaviour-free: '
          + ('OK' if not perturbed else f'FAIL {perturbed[:5]}'))
    if perturbed:
        fails.append('§4.2 probe perturbs behaviour')
    orphan_ids = [p['id'] for p in dead if p.get('orphan')]
    print(f'  §4.3.3 orphan branches        : '
          + ('none  OK' if not orphan_ids else f'{orphan_ids}  (report only)'))
    if touched:
        hit = sorted({p['sw'] for p in dead if p['sw'] in touched})
        print(f'  §4.3.4 diff-touched switches  : touched={touched}')
        print(f'         dead branches among them: '
              + ('none  OK' if not hit else f'{hit}  FAIL'))
        if hit:
            fails.append(f'§4.3.4 diff touches switch with a dead branch: {hit}')
    else:
        print('  §4.3.4 diff-touched switches  : (none given -- pass --touched or '
              '--baseline/--src to arm this gate)')
    if a.compare and cmp_diff:
        print(f'  §4.4.4 negative control       : FAIL, {len(cmp_diff)} configs differ')
        fails.append('§4.4.4 negative control')
    elif a.compare:
        print('  §4.4.4 negative control       : OK (bit-identical on all metrics)')

    json.dump(dict(bin=a.bin, configs=len(files), ok=len(ok), failed=bad,
                   switches=switches, probes=agg,
                   dead=[p['id'] for p in dead],
                   orphans=[p['id'] for p in dead if p.get('orphan')],
                   live_but_inert=[p['id'] for p in live_dead],
                   perturbed=perturbed, touched=touched,
                   compare=dict(bin=a.compare, metric_diff=cmp_diff,
                                trace_diff=cmp_trace) if a.compare else None,
                   hashes={k: v['hash'] for k, v in res.items()}),
              open(os.path.join(HERE, a.out), 'w'), indent=1)
    print(f'\nwrote {a.out}   ({time.time()-t0:.0f}s total)')
    if fails:
        print('\nGATE FAILURES: ' + ' | '.join(fails))
        sys.exit(1)
    sys.exit(0)


if __name__ == '__main__':
    main()
