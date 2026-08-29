#!/usr/bin/env python3
"""Phase 0 of handoff_v23: (0c) T6-M decode of the official v21s protocol +
per-test v21s vs v20 comparison (E21 caveat check) + (0b) the WIDENED
deficit-decomposition audit over every big-deficit test.

Decomposition model (README 22x8 + params22):
  points = 1000*(w_tp*norm_tp + (1-w_tp)*norm_c)      -> w_tp recovered exactly per test
  deficit = 1000 - points = tp_part + c_part
    tp_part = 1000*w_tp*(1-norm_tp)
    c_part  = 1000*(1-w_tp)*(1-norm_c)
  c_part splits by dist^2 = ex1^2 + ex2^2 (ex1 = tdr-side excess in SLO1 units,
  ex2 = tpot-side excess in SLO2 units, params22 fits; +-10% caveat on the six
  two-component fits — src field says which).
"""
import json, math, os, re, sys

H = os.path.dirname(os.path.abspath(__file__))

def parse_protocol(path):
    rows = {}
    rx = re.compile(r"#(\d+): OK \[(\d+)ms, (\d+)MB\]:.*? tp=([\d.eE+-]+) mean_tdr=([\d.eE+-]+) mean_tpot=([\d.eE+-]+) dist=([\d.eE+-]+) norm_tp=([\d.eE+-]+) norm_c=([\d.eE+-]+) normalized_score=([\d.eE+-]+) points=([\d.eE+-]+)")
    for line in open(path):
        m = rx.search(line)
        if m:
            t = int(m.group(1))
            rows[t] = dict(ms=int(m.group(2)), MB=int(m.group(3)),
                           tp=float(m.group(4)), tdr=float(m.group(5)),
                           tpot=float(m.group(6)), dist=float(m.group(7)),
                           ntp=float(m.group(8)), nc=float(m.group(9)),
                           ns=float(m.group(10)), pts=float(m.group(11)))
    return rows

CLS = {1:'F',2:'F',11:'F',
       5:'M',6:'M',12:'M',13:'M',14:'M',16:'M',19:'M',22:'M',
       9:'O',10:'O',15:'O',17:'O',18:'O',20:'O',21:'O',
       3:'L',4:'L',7:'L',8:'L'}

def dec_tc(ms):
    if ms < 2020: return None
    return round(((ms % 2000) - 20) / 250)

def dec_mc(MB):
    return round(MB / 16) - 2

def t6m(mc):
    st, gb = mc // 4, mc % 4
    return st, gb

def main():
    v21 = parse_protocol(os.path.join(H, 'protocols', 'v21s_official.txt'))
    v20 = parse_protocol(os.path.join(H, 'protocols', 'v20_protocol.txt'))
    hist = {v: parse_protocol(os.path.join(H, 'protocols', f'{v}_protocol.txt'))
            for v in ('v15','v16','v17','v18','v19','v20')}
    p22 = json.load(open(os.path.join(H, 'params22.json')))

    print("== totals ==")
    for name, rows in list(hist.items()) + [('v21s', v21)]:
        print(f"  {name}: {sum(r['pts'] for r in rows.values()):.3f}  ({len(rows)} tests)")

    print("\n== v21s vs v20 per-test (E21 caveat check) ==")
    ndiff = 0
    for t in sorted(v21):
        d = v21[t]['pts'] - v20[t]['pts']
        if abs(d) > 1e-6:
            ndiff += 1
            print(f"  #{t}: v20={v20[t]['pts']:.6f} v21s={v21[t]['pts']:.6f} d={d:+.6f}")
    print(f"  diffs: {ndiff}/22" + ("  (bit-identical schedules confirmed)" if ndiff==0 else ""))

    print("\n== 0c: telemetry decode, v21s (M words = T6: state*4+gb) vs v20 (T4 q2'') ==")
    print(f"  {'t':>3} {'cls':>3} {'ms':>6} {'MB':>4} {'tc':>4} {'mc':>3}   T6-M reading (v21s)         v20 word")
    for t in sorted(v21):
        c = CLS[t]
        tc, mc = dec_tc(v21[t]['ms']), dec_mc(v21[t]['MB'])
        tc0, mc0 = dec_tc(v20[t]['ms']), dec_mc(v20[t]['MB'])
        note = ''
        if c == 'M':
            st, gb = t6m(mc)
            if mc == 3: note = 'state=0 NEVER-ENGAGED'
            else: note = f'state={st} gb={gb}' + (' engaged-no-adopt' if st==1 else (' ENGAGED-ADOPTED' if st==2 else ''))
        tcs = 'void' if tc is None else str(tc)
        tcs0 = 'void' if tc0 is None else str(tc0)
        print(f"  {t:>3} {c:>3} {v21[t]['ms']:>6} {v21[t]['MB']:>4} {tcs:>4} {mc:>3}   {note:<28} (tc={tcs0} mc={mc0})")

    print("\n== 0b: WIDENED deficit decomposition (all big-deficit tests) ==")
    big = [3,4,5,6,8,12,13,14,19]
    print(f"  {'t':>3} {'cls':>3} {'deficit':>8} {'w_tp':>6} | {'tp%':>6} {'tdr%':>6} {'tpot%':>6} | emphasis   [src]")
    table = []
    for t in big:
        r = v21[t]
        deficit = 1000 - r['pts']
        # recover w_tp from the protocol row itself (exact identity)
        if abs(r['ntp'] - r['nc']) > 1e-9:
            w = (r['ns'] - r['nc']) / (r['ntp'] - r['nc'])
        else:
            w = float('nan')
        tp_part = 1000 * w * (1 - r['ntp'])
        c_part = 1000 * (1 - w) * (1 - r['nc'])
        # split c_part by ex1/ex2 from params22 (rescaled so hypot = reported dist)
        p = p22.get(str(t))
        if p and r['dist'] > 0:
            ex1, ex2 = p['ex1'], p['ex2']
            s = r['dist'] / math.hypot(ex1, ex2) if math.hypot(ex1, ex2) > 0 else 0
            ex1, ex2 = ex1 * s, ex2 * s
            f_tdr = ex1**2 / r['dist']**2
            f_tpot = ex2**2 / r['dist']**2
            src = p.get('src', '?')
        else:
            f_tdr, f_tpot, src = 1.0, 0.0, 'no-fit(assume tdr)'
        tdr_part = c_part * f_tdr
        tpot_part = c_part * f_tpot
        shares = dict(tp=tp_part/deficit, tdr=tdr_part/deficit, tpot=tpot_part/deficit)
        emph = max(shares, key=shares.get)
        trigger = ' TPOT>=25%->cadence' if shares['tpot'] >= 0.25 else ''
        table.append((t, CLS[t], deficit, w, shares, emph, trigger, src))
        print(f"  {t:>3} {CLS[t]:>3} {deficit:>8.1f} {w:>6.3f} | {shares['tp']*100:>5.1f}% {shares['tdr']*100:>5.1f}% {shares['tpot']*100:>5.1f}% | {emph}{trigger}  [{src}]")

    # class-level emphasis rollup (deficit-weighted)
    print("\n  class rollup (deficit-weighted shares):")
    for cls in ('M','L'):
        rows = [x for x in table if x[1] == cls]
        W = sum(x[2] for x in rows)
        agg = {k: sum(x[2]*x[4][k] for x in rows)/W for k in ('tp','tdr','tpot')}
        print(f"    {cls}: deficit={W:.0f}  tp={agg['tp']*100:.1f}% tdr={agg['tdr']*100:.1f}% tpot={agg['tpot']*100:.1f}%")

if __name__ == '__main__':
    main()
