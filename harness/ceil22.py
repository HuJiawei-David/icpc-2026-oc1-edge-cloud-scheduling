#!/usr/bin/env python3
"""22 测试的杠杆全表：ex1/ex2, lambda_tdr/lambda_tpot, 单杠杆天花板。

sens22 (分/每 -1% mean_tdr) 是斜率；斜率没有天花板列不能用 —— 一个 13.65/1%
的测试如果总预算只有 40 分,那么 -10% 之后就撞顶了。天花板 = 把该杠杆推到
excess=0、另一杠杆保持不动时能拿到的分数。欧氏范数下两个杠杆不可加。
"""
import json, math

WTP = {1:.50,2:.50,3:.00,4:.30,5:.80,6:.90,7:.00,8:.25,9:.05,10:.15,11:.50,
       12:.99,13:.75,14:.65,15:.45,16:.98,17:.67,18:.58,19:1.00,20:.38,21:.50,22:.50}
d = json.load(open('solved.json'))

def nc_of(dist, db):
    if db is None: return None
    return max(0.0, 1.0 - dist/db) if db > 0 else (1.0 if dist == 0 else 0.0)

rows = []
for k in sorted(d, key=int):
    t = d[k]; i = int(k)
    wc = 1 - WTP[i]
    S1, S2, db, nc, dist = t['SLO1'], t['SLO2'], t['dist_base'], t['nc'], t['dist']
    ex1 = max(0.0, (t['tdr']-S1)/S1) if S1 else 0.0
    ex2 = max(0.0, (t['tpot']-S2)/S2) if (S2 and S2 != float('inf')) else 0.0
    if dist > 0:
        lam1, lam2 = ex1*(1+ex1)/dist**2, ex2*(1+ex2)/dist**2
    else:
        lam1 = lam2 = 0.0
    # infer dist_base where the fit left it out (nc is exact from CF)
    if db is None and nc not in (0.0, 1.0) and dist > 0:
        db = dist/(1-nc)
    # single-lever ceilings: drive one excess to 0, hold the other
    if db and db > 0:
        # a lever whose excess is already 0 has an exactly-zero ceiling by
        # definition; without this clamp the fit residual (dist != ex1 by ~1e-4)
        # leaks out as a spurious -0.35 on #3.
        capT = 1000*wc*(nc_of(ex2, db) - nc) if ex1 > 0 else 0.0
        capP = 1000*wc*(nc_of(ex1, db) - nc) if ex2 > 0 else 0.0
        capB = 1000*wc*(1.0 - nc)                 # both -> 0 == whole latency budget
    else:
        capT = capP = capB = None
    sens = 0.0 if (nc <= 0.0 or nc >= 1.0) else 10*wc*(1-nc)*lam1
    rows.append(dict(i=i, wc=wc, nc=nc, ex1=ex1, ex2=ex2, dist=dist, db=db,
                     lam1=lam1, lam2=lam2, capT=capT, capP=capP, capB=capB, sens=sens))

TWO = {7,8,12,13,16,17}
def fmt(x, w=8, p=2):
    return ' '*(w-3)+'n/a' if x is None else f'{x:{w}.{p}f}'

print('=' * 122)
print('六个双项非零测试（ex1>0 且 ex2>0）—— 只有这些测试的 TPOT 杠杆在几何上非零')
print('=' * 122)
h = (f"{'#':>3} {'w_c':>5} {'norm_c':>7} {'ex1':>10} {'ex2':>8} {'dist':>10} "
     f"{'d_base':>9} {'λ_tdr':>7} {'λ_tpot':>7} {'天花板TDR':>10} {'天花板TPOT':>11} "
     f"{'两者全推':>9} {'sens/1%':>8}")
print(h); print('-'*122)
for r in rows:
    if r['i'] not in TWO: continue
    print(f"{r['i']:>3} {r['wc']:5.2f} {r['nc']:7.4f} {r['ex1']:10.4f} {r['ex2']:8.4f} "
          f"{r['dist']:10.4f} {fmt(r['db'],9,2)} {r['lam1']:7.3f} {r['lam2']:7.3f} "
          f"{fmt(r['capT'],10)} {fmt(r['capP'],11)} {fmt(r['capB'],9)} {r['sens']:8.3f}")

print('\n' + '=' * 122)
print('全部 22 个测试（ex2=0 的 16 个：λ_tpot≡0，TPOT 杠杆天花板恒为 0）')
print('=' * 122)
print(h); print('-'*122)
tc = tp_ = tb = ts = 0.0
for r in rows:
    mark = '*' if r['i'] in TWO else ' '
    print(f"{r['i']:>3}{mark}{r['wc']:5.2f} {r['nc']:7.4f} {r['ex1']:10.4f} {r['ex2']:8.4f} "
          f"{r['dist']:10.4f} {fmt(r['db'],9,2)} {r['lam1']:7.3f} {r['lam2']:7.3f} "
          f"{fmt(r['capT'],10)} {fmt(r['capP'],11)} {fmt(r['capB'],9)} {r['sens']:8.3f}")
    for key, acc in (('capT','tc'),('capP','tp_'),('capB','tb')):
        pass
    tc += r['capT'] or 0; tp_ += r['capP'] or 0; tb += r['capB'] or 0; ts += r['sens']
print('-'*122)
print(f"{'合计':>3} {'':5} {'':7} {'':10} {'':8} {'':10} {'':9} {'':7} {'':7} "
      f"{tc:10.1f} {tp_:11.1f} {tb:9.1f} {ts:8.2f}")
json.dump({str(r['i']): r for r in rows}, open('lever22.json','w'), indent=1)
print('\nwrote lever22.json')
