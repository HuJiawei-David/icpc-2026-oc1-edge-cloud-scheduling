#!/usr/bin/env python3
"""M2 A/B: candidate binary vs baseline over the full config set, default env.

Per config: score/tp/tdr/tpot deltas, violations, and the §5.1 planner-honesty
check -- the candidate's PLAN_INFO probe (predicted binding resource) against
the interactor's measured occupancies.

Usage: python3 ab.py [--new ./v10] [--old ./v9] [--dirs tests,bank,bankR,tiny]
                     [--out ab.json]
"""
import argparse, glob, json, math, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lint import SWITCH_ENV                                   # noqa: E402

BINDS = ('E', 'LINK', 'REMOTE', 'RT')


def run_one(args):
    cfgfile, binary, probe = args
    from interactor import Judge, Violation
    for k in SWITCH_ENV:
        os.environ.pop(k, None)
    name = os.path.basename(cfgfile)[:-5]
    tmp = None
    if probe:
        os.environ['PROBE'] = '1'
        fd, tmp = tempfile.mkstemp(suffix='.probe'); os.close(fd)
        os.environ['PROBE_OUT'] = tmp
    else:
        os.environ.pop('PROBE', None); os.environ.pop('PROBE_OUT', None)
    cfg = json.load(open(cfgfile))
    out = dict(name=name, w_tp=cfg.get('w_tp'), err=None, plan=None)
    try:
        r = Judge(cfg, binary).run()
        out['met'] = {k: r[k] for k in ('score', 'tp', 'tdr', 'tpot', 'dist',
                                        'comp_tp', 'comp_c', 'mean_grp', 'frames')}
        o = r['occ']
        out['occ'] = dict(E=o['E'], C=o['Cmax'], UP=o['UP'], DN=o['DOWN'])
    except Violation as e:
        out['err'] = f'VIOLATION {e}'
    except Exception as e:                                    # noqa: BLE001
        out['err'] = f'CRASH {type(e).__name__}: {e}'
    if tmp:
        try:
            for line in open(tmp):
                f = line.rstrip('\n').split('\t')
                if f[0] == 'PLAN_INFO':
                    cnt = list(map(int, f[5:9]))
                    out['plan'] = dict(W=int(f[1]), m=int(f[2]), P=int(f[3]),
                                       peak_bind=BINDS[int(f[4])], bind_cnt=cnt,
                                       affine=int(f[9]) if len(f) > 9 else 0,
                                       maj_bind=BINDS[cnt.index(max(cnt))] if max(cnt) else '-')
        except OSError:
            pass
        os.unlink(tmp)
    return out


def gm(ratios):
    r = [x for x in ratios if x > 0]
    return math.exp(sum(math.log(x) for x in r) / len(r)) if r else float('nan')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--new', default='./v10')
    ap.add_argument('--old', default='./v9')
    ap.add_argument('--dirs', default='tests,bank,bankR,tiny')
    ap.add_argument('--out', default='ab.json')
    ap.add_argument('--jobs', type=int, default=0)
    a = ap.parse_args()
    files = []
    for d in a.dirs.split(','):
        files += sorted(glob.glob(os.path.join(HERE, d.strip(), '*.json')))
    with ProcessPoolExecutor(max_workers=a.jobs or os.cpu_count()) as ex:
        new = {r['name']: r for r in ex.map(run_one, [(f, a.new, True) for f in files])}
        old = {r['name']: r for r in ex.map(run_one, [(f, a.old, False) for f in files])}

    rows, errs = [], []
    for n in sorted(new):
        N, O = new[n], old[n]
        if N['err'] or O['err']:
            errs.append((n, N['err'] or '', O['err'] or ''))
            continue
        m1, m0 = N['met'], O['met']
        occ = N['occ']
        meas = max(occ, key=occ.get)
        meas = {'E': 'E', 'C': 'REMOTE', 'UP': 'LINK', 'DN': 'LINK'}[meas]
        p = N['plan'] or {}
        rows.append(dict(
            name=n, w_tp=N['w_tp'],
            score0=m0['score'], score1=m1['score'], ds=m1['score'] - m0['score'],
            tp_r=m1['tp'] / m0['tp'] if m0['tp'] > 0 else float('nan'),
            tdr_r=m1['tdr'] / m0['tdr'] if m0['tdr'] > 0 else float('nan'),
            tpot0=m0['tpot'], tpot1=m1['tpot'],
            grp0=m0['mean_grp'], grp1=m1['mean_grp'],
            planW=p.get('W'), planM=p.get('m'), planP=p.get('P'),
            affine=p.get('affine', 0),
            pred=p.get('maj_bind', '-'), peak_pred=p.get('peak_bind', '-'),
            meas=meas, occ=occ))

    hdr = (f"{'config':32} {'wtp':>4} {'v9':>8} {'v10':>8} {'Δscore':>8} "
           f"{'tp x':>7} {'tdr x':>7} {'grp0→1':>11} {'W*':>3} {'m*':>4} "
           f"{'pred':>6} {'meas':>6}")
    print(hdr); print('-' * len(hdr))
    for r in sorted(rows, key=lambda x: x['ds']):
        mark = ' <<' if r['ds'] < -3 else (' ++' if r['ds'] > 3 else '')
        agree = ' ' if r['pred'] == r['meas'] else '!'
        print(f"{r['name'][:32]:32} {r['w_tp']:4.2f} {r['score0']:8.2f} {r['score1']:8.2f} "
              f"{r['ds']:+8.2f} {r['tp_r']:7.3f} {r['tdr_r']:7.3f} "
              f"{r['grp0']:5.1f}→{r['grp1']:5.1f} {r['planW'] or 0:3d} {r['planM'] or 0:4d} "
              f"{r['pred']:>6} {agree}{r['meas']:>5}{mark}")

    for tag, sel in (('ALL', rows),
                     ('w_tp>=0.6', [r for r in rows if r['w_tp'] >= 0.6]),
                     ('w_c>=0.6', [r for r in rows if r['w_tp'] <= 0.4]),
                     ('mixed', [r for r in rows if 0.4 < r['w_tp'] < 0.6])):
        if not sel:
            continue
        ds = [r['ds'] for r in sel]
        agree = sum(1 for r in sel if r['pred'] == r['meas'])
        print(f"\n[{tag:9}] n={len(sel):3d}  mean Δscore={sum(ds)/len(ds):+8.3f}  "
              f"sum={sum(ds):+9.2f}  worst={min(ds):+8.2f}  best={max(ds):+8.2f}  "
              f"geomean tp x{gm([r['tp_r'] for r in sel]):.4f}  "
              f"tdr x{gm([r['tdr_r'] for r in sel]):.4f}  "
              f"bind agree {agree}/{len(sel)}")
    if errs:
        print(f'\n!! {len(errs)} FAILURES:')
        for n, e1, e0 in errs:
            print(f'   {n}: new[{e1}] old[{e0}]')
    json.dump(dict(rows=rows, errs=errs), open(os.path.join(HERE, a.out), 'w'), indent=1)
    print(f'\nwrote {a.out}')


if __name__ == '__main__':
    main()
