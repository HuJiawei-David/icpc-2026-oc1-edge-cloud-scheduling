#!/usr/bin/env python3
"""Where does the v4 barrier (HOLD=1) beat/lose to v9's default? Feeds the
mixed-phase segregate-vs-overlap discriminator."""
import json, glob, os, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lint import SWITCH_ENV


def run_one(args):
    f, env = args
    from interactor import Judge
    for k in SWITCH_ENV:
        os.environ.pop(k, None)
    os.environ.update(env)
    try:
        r = Judge(json.load(open(f)), './v9').run()
        return os.path.basename(f)[:-5], {k: r[k] for k in ('score', 'tp', 'tdr', 'tpot')}
    except Exception:                                       # noqa: BLE001
        return os.path.basename(f)[:-5], None


def main():
    files = sorted(glob.glob('tests/*.json') + glob.glob('bank/*.json')
                   + glob.glob('bankR/*.json') + glob.glob('tiny/*.json'))
    with ProcessPoolExecutor() as ex:
        base = dict(ex.map(run_one, [(f, {}) for f in files]))
        hold = dict(ex.map(run_one, [(f, {'HOLD': '1'}) for f in files]))
    out = {}
    for n in base:
        if base[n] and hold[n]:
            out[n] = dict(base=base[n], hold=hold[n],
                          ds=hold[n]['score'] - base[n]['score'],
                          tp_r=hold[n]['tp'] / base[n]['tp'] if base[n]['tp'] > 0 else 0)
    json.dump(out, open('hold_study.json', 'w'), indent=1)
    mov = sorted([x for x in out.items() if abs(x[1]['ds']) > 2], key=lambda x: -x[1]['ds'])
    print(f'{len(mov)} configs move >2 pts under HOLD=1 (v4 barrier) vs v9:')
    for n, v in mov:
        print(f"  {n[:38]:38} {v['ds']:+8.2f}  tp x{v['tp_r']:.3f}")


if __name__ == '__main__':
    main()
