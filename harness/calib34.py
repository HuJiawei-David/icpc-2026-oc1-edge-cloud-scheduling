#!/usr/bin/env python3
"""v3 -> v4 (HOLD 0->1) 的 22 维校准。

先说结论性的前提：v3->v4 的 mean_tdr 变动 ~0（12 个可解测试里 11 个是 0.00%），
动的是 mean_tpot。所以这个校准点：
  - 能检验「评分模型」本身（dist/norm_c/score 的重算）；
  - 能检验 TPOT 通道（lambda_tpot、TPOT 天花板的下行对称性）；
  - **不能**检验 TDR 灵敏度模型（sens22 / lambda_tdr）—— 自变量没动过。
"""
import json, math, statistics as st

WTP = {1:.50,2:.50,3:.00,4:.30,5:.80,6:.90,7:.00,8:.25,9:.05,10:.15,11:.50,
       12:.99,13:.75,14:.65,15:.45,16:.98,17:.67,18:.58,19:1.00,20:.38,21:.50,22:.50}
SLO1 = {3:842.8854,4:184.7331,5:309.6182,6:505.0464,9:554.0308,10:1258.9051,
        14:163.5922,15:209950.0397,18:125997.9096,20:660.7385,21:237.1894,22:7.5025}
V = json.load(open('verdicts.json')); v3, v4 = V['v3'], V['v4']

print("A) 评分模型重算：score = 1000*(w_tp*ntp + w_c*nc)，nc = 1 - dist/dist_base")
print("   零自由度 —— 参数全部由 v3 解出，代入 v4 的直报量\n")
print(f"{'#':>3} {'w_c':>5} {'nc(v3)':>9} {'nc(v4)':>9} {'Δscore实测':>11} "
      f"{'其中吞吐侧':>11} {'其中延迟侧':>11} {'重算score':>11} {'误差':>8}")
tot_a=tot_p=0.0; errs=[]
for k in map(str,range(1,23)):
    a,b=v3[k],v4[k]; i=int(k); wc=1-WTP[i]
    sc=1000*(WTP[i]*b['ntp']+wc*b['nc'])
    e=abs(sc-b['score']); errs.append(e)
    dtp=1000*WTP[i]*(b['ntp']-a['ntp']); dnc=1000*wc*(b['nc']-a['nc'])
    d=b['score']-a['score']; tot_a+=d; tot_p+=dtp+dnc
    if abs(d)>0.05:
        print(f"{i:>3} {wc:5.2f} {a['nc']:9.5f} {b['nc']:9.5f} {d:11.2f} "
              f"{dtp:11.2f} {dnc:11.2f} {sc:11.3f} {e:8.4f}")
print(f"\n  22 个测试的 score 重算误差：中位 {st.median(errs):.2e}  最大 {max(errs):.2e}")
print(f"  Δ总分 实测 {tot_a:+.3f}  分解求和 {tot_p:+.3f}  （两者必须相等，差 {abs(tot_a-tot_p):.2e}）")

print("\nB) v3->v4 到底动了哪个通道")
dt=[];dp=[]
for i,s1 in sorted(SLO1.items()):
    a,b=v3[str(i)],v4[str(i)]
    dt.append(abs(100*(b['tdr']/a['tdr']-1)))
    if a['tpot']>0: dp.append(abs(100*(b['tpot']/a['tpot']-1)))
print(f"  |Δmean_tdr%|  中位 {st.median(dt):8.4f}%   最大 {max(dt):8.3f}%")
print(f"  |Δmean_tpot%| 中位 {st.median(dp):8.4f}%   最大 {max(dp):8.1f}%")
print("  => TDR 侧自变量基本没动。sens22 / lambda_tdr 在这个校准点上无法被检验。")

print("\nC) TPOT 通道：v4 上 ex2 变正的测试，反解 SLO2 并检验模型自洽")
print(f"{'#':>3} {'tpot(v3)':>11} {'tpot(v4)':>11} {'ex1(v4)':>9} {'ex2(v4)推':>10} "
      f"{'SLO2 反解':>11} {'v3 是否在SLO2内':>16}")
for i,s1 in sorted(SLO1.items()):
    a,b=v3[str(i)],v4[str(i)]
    ex1=(b['tdr']-s1)/s1
    ex2=math.sqrt(max(0.0,b['dist']**2-ex1**2))
    if ex2<1e-3: continue
    s2=b['tpot']/(1+ex2)
    print(f"{i:>3} {a['tpot']:11.3f} {b['tpot']:11.3f} {ex1:9.4f} {ex2:10.4f} {s2:11.3f} "
          f"{'是 ✔' if a['tpot']<=s2*(1+1e-6) else '否 ✗ 矛盾':>16}")

print("\n" + "="*104)
print("D) v4 -> v5：近乎纯 TDR 的跳变（|Δtpot%| 中位 0.000%）—— 灵敏度模型的真正检验")
print("="*104)
v5 = V['v5']
print(f"{'#':>3} {'w_c':>5} {'λ_tdr(v4)':>10} {'Δtdr%':>9} {'Δdist%实测':>11} {'Δdist%线性':>11} "
      f"{'Δnc实测':>10} {'Δnc预测':>10} {'Δ延迟分实测':>12} {'Δ延迟分预测':>12}")
act=[]; pre=[]; rows2=[]
for i, s1 in sorted(SLO1.items()):
    k=str(i); a,b = v4[k], v5[k]
    db = a['dist']/(1-a['nc']) if 0 < a['nc'] < 1 else None
    if db is None or a['dist']<=0 or a['tdr']<=0: continue
    wc = 1-WTP[i]
    ex1a=(a['tdr']-s1)/s1
    lam = ex1a*(1+ex1a)/a['dist']**2
    dpct = 100*(b['tdr']/a['tdr']-1)
    if abs(dpct) < 0.05: continue                 # 自变量没动的测试不参与检验
    dd_act = 100*(b['dist']/a['dist']-1)
    dd_lin = 100*(math.exp(lam*math.log(b['tdr']/a['tdr']))-1)
    nc_pred = max(0.0, 1 - a['dist']*(1+dd_lin/100)/db)
    dnc_act = b['nc']-a['nc']; dnc_pre = nc_pred-a['nc']
    sc_act = 1000*wc*dnc_act; sc_pre = 1000*wc*dnc_pre
    sens = 10*wc*(1-a['nc'])*lam
    act.append(sc_act); pre.append(sc_pre)
    rows2.append((i,sens,dpct,sc_act,sc_pre))
    print(f"{i:>3} {wc:5.2f} {lam:10.3f} {dpct:8.3f}% {dd_act:10.3f}% {dd_lin:10.3f}% "
          f"{dnc_act:10.5f} {dnc_pre:10.5f} {sc_act:12.2f} {sc_pre:12.2f}")

n=len(act)
sign = sum(1 for x,y in zip(act,pre) if (x>0)==(y>0) or (abs(x)<1e-9 and abs(y)<1e-9))
mx=sum(act)/n; my=sum(pre)/n
cov=sum((x-mx)*(y-my) for x,y in zip(act,pre))
sx=math.sqrt(sum((x-mx)**2 for x in act)); sy=math.sqrt(sum((y-my)**2 for y in pre))
r=cov/(sx*sy) if sx and sy else float('nan')
print(f"\n  参与检验的测试数 n = {n}")
print(f"  符号一致率  {sign}/{n} = {100*sign/n:.0f}%      （PLAN §4.5 判据：<60% 则模型作废）")
print(f"  相关系数    r = {r:.4f}")
print(f"  延迟分合计  实测 {sum(act):+.2f}   预测 {sum(pre):+.2f}   比值 {sum(pre)/sum(act):.3f}")
err=[abs(y-x) for x,y in zip(act,pre)]
print(f"  逐测试绝对误差：中位 {st.median(err):.2f} 分  最大 {max(err):.2f} 分")
