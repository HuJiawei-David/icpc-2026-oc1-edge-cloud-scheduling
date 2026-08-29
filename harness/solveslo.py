#!/usr/bin/env python3
"""用 v1..v5 的多工作点联立解 SLO1 / SLO2。

单工作点只给一条方程 dist = hypot((tdr-S1)/S1, (tpot-S2)/S2)，两未知数解不开
—— 这正是 PLAN 附 B 对 6 个双项测试判断过头的地方。多版本 = 多条方程。

解法（一维求根，避开二维网格的局部极小）：
  给定 S1，每个工作点各自反推 ex2 = sqrt(dist^2 - ex1^2)，进而 S2_i = tpot_i/(1+ex2_i)。
  真正的 S1 是让全部 S2_i 相互一致的那个 => 目标 = S2_i 的相对离散度。
"""
import json, math

V = json.load(open('verdicts.json'))
VERS = ['v1','v2','v3','v4','v5']

def s2_spread(S1, pts):
    """给定 S1，返回 (相对离散度, S2 估计, 可用点数)。不可行则 inf。"""
    s2s = []
    for tdr, tpot, dist in pts:
        if S1 <= 0 or S1 > tdr * (1 + 1e-12): return float('inf'), None, 0
        e1 = (tdr - S1) / S1
        if e1 > dist * (1 + 1e-9): return float('inf'), None, 0   # ex1 不能超过 dist
        e2 = math.sqrt(max(0.0, dist*dist - e1*e1))
        if e2 <= 1e-12 or tpot <= 0: continue                     # 该点对 S2 无约束
        s2s.append(tpot / (1 + e2))
    if len(s2s) < 2: return float('inf'), (s2s[0] if s2s else None), len(s2s)
    m = sum(s2s) / len(s2s)
    return max(abs(x - m) for x in s2s) / m, m, len(s2s)

def solve(pts):
    tdrs = [p[0] for p in pts]
    lo, hi = 1e-9, min(tdrs)
    best = (float('inf'), None, None, 0)
    N = 4000
    for a in range(1, N + 1):                       # 对数网格：SLO1 跨 8 个数量级
        S1 = lo * (hi/lo) ** (a/N)
        sp, s2, n = s2_spread(S1, pts)
        if sp < best[0]: best = (sp, S1, s2, n)
    sp, S1, s2, n = best
    if S1 is None: return None, None, float('inf'), 0
    step = S1 * 1e-2                                 # 局部精修
    for _ in range(400):
        moved = False
        for d in (step, -step):
            if S1 + d <= 0: continue
            t, _, _ = s2_spread(S1 + d, pts)
            if t < sp: S1 += d; sp = t; moved = True
        if not moved: step *= 0.5
        if step < S1 * 1e-13: break
    sp, s2, n = s2_spread(S1, pts)
    return S1, s2, sp, n

APB = {1:30.0,3:842.8854,4:184.7331,5:309.6182,6:505.0464,9:554.0308,10:1258.9051,
       14:163.5922,15:209950.0397,18:125997.9096,20:660.7385,21:237.1894,22:7.5025}
out = {}
print(f"{'#':>3} {'点':>3} {'约束S2的点':>10} {'SLO1 联立':>16} {'SLO2 联立':>12} "
      f"{'S2离散':>9} {'已知精确SLO1':>15} {'差%':>8}")
for k in map(str, range(1, 23)):
    pts = sorted({(V[v][k]['tdr'], V[v][k]['tpot'], V[v][k]['dist'])
                  for v in VERS if v in V and k in V[v]})
    ref = APB.get(int(k))
    if len(pts) < 2 or all(p[2] == 0 for p in pts):
        out[k] = dict(SLO1=ref, SLO2=None, src='工作点不足/dist≡0' if not ref else '单点精确')
        print(f"{k:>3} {len(pts):>3} {'-':>10} {(f'{ref:16.4f}' if ref else ' '*13+'n/a')} "
              f"{'n/a':>12} {'-':>9} {'(单点或不可定)':>15}"); continue
    S1, S2, sp, n = solve(pts)
    d = f"{100*abs(S1-ref)/ref:7.3f}%" if (ref and S1) else "     n/a"
    out[k] = dict(SLO1=S1, SLO2=S2, spread=sp, n_pts=len(pts), n_s2=n,
                  src=f'{len(pts)} 工作点联立')
    print(f"{k:>3} {len(pts):>3} {n:>10} {S1:16.4f} {(f'{S2:12.4f}' if S2 else ' '*9+'n/a')} "
          f"{sp:9.2e} {(f'{ref:15.4f}' if ref else ' '*12+'n/a')} {d:>8}")
json.dump(out, open('slo_joint.json','w'), indent=1)
print('\nwrote slo_joint.json')
