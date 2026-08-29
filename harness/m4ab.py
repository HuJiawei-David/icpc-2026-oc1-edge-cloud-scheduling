#!/usr/bin/env python3
"""M4 acceptance A/B (v11_guidance §3/M4): candidate vs baseline, default env.

Reports, per config: score, mean_tdr/SLO1 (the pure-queueing factor), tpot, tp.
Then checks the four §3/M4 acceptance criteria:
  1. geomean mean_tdr/SLO1 down >= 25% on the overload set (bankM4/o*)
  2. no config's score down > 2 pts (all dirs)
  3. w_tp >= 0.8 subset score within +/-0.5%
  4. full 156-config regression green (no violations/crashes)

Usage: python3 m4ab.py [--new ./v11] [--old ./v10c] [--out m4ab.json]
"""
import argparse, glob, json, math, os, sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lint import SWITCH_ENV                                   # noqa: E402


def run_one(args):
    cfgfile, binary = args
    from interactor import Judge, Violation
    for k in SWITCH_ENV:
        os.environ.pop(k, None)
    os.environ.pop('PROBE', None); os.environ.pop('PROBE_OUT', None)
    cfg = json.load(open(cfgfile))
    name = os.path.basename(cfgfile)[:-5]
    d = os.path.basename(os.path.dirname(cfgfile))
    out = dict(name=name, dir=d, w_tp=cfg.get('w_tp'), slo1=cfg.get('SLO1'), err=None)
    try:
        r = Judge(cfg, binary).run()
        out['met'] = {k: r[k] for k in ('score', 'tp', 'tdr', 'tpot', 'dist',
                                        'comp_tp', 'comp_c')}
    except Violation as e:
        out['err'] = f'VIOLATION {e}'
    except Exception as e:                                    # noqa: BLE001
        out['err'] = f'CRASH {type(e).__name__}: {e}'
    return out


def gm(xs):
    xs = [x for x in xs if x > 0]
    return math.exp(sum(math.log(x) for x in xs) / len(xs)) if xs else float('nan')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--new', default='./v11')
    ap.add_argument('--old', default='./v10c')
    ap.add_argument('--dirs', default='tests,bank,bankR,tiny,bankM4')
    ap.add_argument('--out', default='m4ab.json')
    ap.add_argument('--jobs', type=int, default=0)
    a = ap.parse_args()
    files = []
    for d in a.dirs.split(','):
        files += sorted(glob.glob(os.path.join(HERE, d.strip(), '*.json')))
    with ProcessPoolExecutor(max_workers=a.jobs or os.cpu_count()) as ex:
        new = {r['name']: r for r in ex.map(run_one, [(f, a.new) for f in files])}
        old = {r['name']: r for r in ex.map(run_one, [(f, a.old) for f in files])}

    rows, errs = [], []
    for n in sorted(new):
        N, O = new[n], old[n]
        if N['err'] or O['err']:
            errs.append((n, N['err'] or '', O['err'] or ''))
            continue
        m1, m0 = N['met'], O['met']
        slo1 = N['slo1'] or 1e-12
        rows.append(dict(
            name=n, dir=N['dir'], w_tp=N['w_tp'], slo1=slo1,
            score0=m0['score'], score1=m1['score'], ds=m1['score'] - m0['score'],
            q0=m0['tdr'] / slo1, q1=m1['tdr'] / slo1,
            tdr_r=m1['tdr'] / m0['tdr'] if m0['tdr'] > 0 else float('nan'),
            tp_r=m1['tp'] / m0['tp'] if m0['tp'] > 0 else float('nan'),
            tpot0=m0['tpot'], tpot1=m1['tpot']))

    hdr = (f"{'config':34} {'wtp':>4} {'old':>8} {'new':>8} {'Δscore':>8} "
           f"{'tdr/SLO1 old→new':>20} {'tdr x':>7} {'tp x':>7} {'tpot0→1':>15}")
    print(hdr); print('-' * len(hdr))
    for r in sorted(rows, key=lambda x: (x['dir'], x['name'])):
        mark = ' <<' if r['ds'] < -2 else (' ++' if r['ds'] > 2 else '')
        print(f"{r['name'][:34]:34} {r['w_tp']:4.2f} {r['score0']:8.2f} {r['score1']:8.2f} "
              f"{r['ds']:+8.2f} {r['q0']:9.2f}→{r['q1']:9.2f} {r['tdr_r']:7.3f} "
              f"{r['tp_r']:7.3f} {r['tpot0']:6.1f}→{r['tpot1']:7.1f}{mark}")

    ov  = [r for r in rows if r['dir'] == 'bankM4' and r['name'].startswith('o')]
    mim = [r for r in rows if r['dir'] == 'bankM4' and r['name'].startswith('m')]
    reg = [r for r in rows if r['dir'] != 'bankM4']
    wtp8 = [r for r in reg if r['w_tp'] >= 0.8]

    print('\n' + '=' * 80)
    print('ACCEPTANCE (v11_guidance §3/M4)')
    print('=' * 80)
    g = gm([r['tdr_r'] for r in ov])
    print(f"1. overload geomean mean_tdr/SLO1 ratio new/old = {g:.4f} "
          f"(need <= 0.75): {'PASS' if g <= 0.75 else 'FAIL'}")
    worst = min(rows, key=lambda r: r['ds'])
    print(f"2. worst config Δscore = {worst['ds']:+.2f} ({worst['name']}) "
          f"(need > -2): {'PASS' if worst['ds'] > -2 else 'FAIL'}")
    if wtp8:
        wpct = max(abs(r['ds']) / max(1e-9, r['score0']) * 100 for r in wtp8)
        wname = max(wtp8, key=lambda r: abs(r['ds']) / max(1e-9, r['score0']))['name']
        print(f"3. w_tp>=0.8 subset max |Δscore| = {wpct:.3f}% ({wname}) "
              f"(need <= 0.5%): {'PASS' if wpct <= 0.5 else 'FAIL'}")
    print(f"4. violations/crashes: {len(errs)} "
          f"({'PASS' if not errs else 'FAIL'})")
    for tag, sel in (('overload o*', ov), ('t3-mimic m*', mim),
                     ('regression 156', reg)):
        if not sel:
            continue
        ds = [r['ds'] for r in sel]
        print(f"[{tag:14}] n={len(sel):3d} sum Δscore={sum(ds):+9.2f} "
              f"mean={sum(ds)/len(ds):+7.2f} worst={min(ds):+7.2f} best={max(ds):+7.2f} "
              f"geomean tdr x{gm([r['tdr_r'] for r in sel]):.4f} "
              f"tp x{gm([r['tp_r'] for r in sel]):.4f}")
    if errs:
        print(f'\n!! {len(errs)} FAILURES:')
        for n, e1, e0 in errs:
            print(f'   {n}: new[{e1}] old[{e0}]')
    json.dump(dict(rows=rows, errs=errs), open(os.path.join(HERE, a.out), 'w'), indent=1)
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
