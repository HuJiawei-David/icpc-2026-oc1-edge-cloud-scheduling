#!/usr/bin/env python3
"""M5 oracle sweep: one binary under several FORCED env variants ("arms"),
to map which decode discipline wins on each config -- the reclaimable headroom
a perfect in-run controller could reach.  Analysis tool only; never a lint.

Variants (each = v11 mechanisms already in the code, reached via env):
  DEFAULT   {}                      v11 as CF runs it (hybrid greedy+caged engine)
  GREEDY    ENGINE=0                exact v9 gates everywhere
  BARRIER   ENGINE=0 HOLD=1        v4 barrier: D PRE holds while anyone can join
  H50       ENGINE=0 HOLD=2        fire at 50% of pool
  H75       ENGINE=0 HOLD=3        fire at 75% of pool

Usage: python3 oracle.py [--bin ./v11f] [--dirs tests,bank,bankR,tiny,bankM5]
                         [--out oracle.json]
"""
import argparse, glob, json, math, os, sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lint import SWITCH_ENV                                   # noqa: E402

VARIANTS = [
    ('DEFAULT', {}),
    ('GREEDY',  {'ENGINE': '0'}),
    ('BARRIER', {'ENGINE': '0', 'HOLD': '1'}),
    ('H50',     {'ENGINE': '0', 'HOLD': '2'}),
    ('H75',     {'ENGINE': '0', 'HOLD': '3'}),
]


def run_one(args):
    cfgfile, binary, env = args
    from interactor import Judge, Violation
    for k in SWITCH_ENV:
        os.environ.pop(k, None)
    os.environ.pop('PROBE', None); os.environ.pop('PROBE_OUT', None)
    os.environ.update(env)
    cfg = json.load(open(cfgfile))
    name = os.path.basename(cfgfile)[:-5]
    d = os.path.basename(os.path.dirname(cfgfile))
    try:
        r = Judge(cfg, binary).run()
        met = {k: r[k] for k in ('score', 'tp', 'tdr', 'tpot', 'dist')}
        err = None
    except Violation as e:
        met, err = None, f'VIOLATION {e}'
    except Exception as e:                                    # noqa: BLE001
        met, err = None, f'CRASH {type(e).__name__}: {e}'
    return name, d, cfg.get('w_tp'), met, err


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bin', default='./v11f')
    ap.add_argument('--dirs', default='tests,bank,bankR,tiny,bankM5')
    ap.add_argument('--out', default='oracle.json')
    ap.add_argument('--jobs', type=int, default=0)
    a = ap.parse_args()
    files = []
    for d in a.dirs.split(','):
        files += sorted(glob.glob(os.path.join(HERE, d.strip(), '*.json')))

    res = {}                                   # name -> variant -> met
    meta = {}
    with ProcessPoolExecutor(max_workers=a.jobs or os.cpu_count()) as ex:
        for vname, env in VARIANTS:
            for name, d, wtp, met, err in ex.map(
                    run_one, [(f, a.bin, env) for f in files]):
                res.setdefault(name, {})[vname] = met
                meta[name] = (d, wtp)
                if err:
                    res[name][vname] = {'err': err}

    rows = []
    for name in sorted(res):
        d, wtp = meta[name]
        row = dict(name=name, dir=d, w_tp=wtp)
        base = res[name].get('DEFAULT') or {}
        for vname, _ in VARIANTS:
            m = res[name].get(vname) or {}
            row[vname] = m
        if base.get('score') is not None:
            best_v, best_s = max(
                ((v, (res[name].get(v) or {}).get('score', -1))
                 for v, _ in VARIANTS), key=lambda x: x[1])
            row['best'] = best_v
            row['head'] = best_s - base['score']
        rows.append(row)
    json.dump(rows, open(os.path.join(HERE, a.out), 'w'), indent=1)

    hdr = (f"{'config':34} {'wtp':>4} {'DEF':>8} {'GRDY':>8} {'BARR':>8} "
           f"{'H50':>8} {'H75':>8}  {'best':8} {'head':>7}")
    print(hdr); print('-' * len(hdr))
    tot = {v: 0.0 for v, _ in VARIANTS}
    headsum = 0.0
    for r in rows:
        cells = []
        okall = True
        for v, _ in VARIANTS:
            s = (r.get(v) or {}).get('score')
            cells.append(f"{s:8.2f}" if s is not None else f"{'ERR':>8}")
            if s is None:
                okall = False
            else:
                tot[v] += s
        if okall and r.get('head', 0) > 1.0:
            headsum += r['head']
        mark = f"  {r.get('best','?'):8} {r.get('head',0):+7.2f}" \
            if r.get('best') else ''
        print(f"{r['name'][:34]:34} {r['w_tp']:4.2f} " + ' '.join(cells) + mark)
    print('\ntotals: ' + '  '.join(f'{v}={tot[v]:.1f}' for v, _ in VARIANTS))
    print(f'sum of per-config headroom (>1pt): {headsum:+.1f}')
    print(f'wrote {a.out}')


if __name__ == '__main__':
    main()
