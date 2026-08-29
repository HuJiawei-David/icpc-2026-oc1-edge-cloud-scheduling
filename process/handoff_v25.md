# handoff_v25.md — SPLICE (v25): compose the best officially-measured behavior per class — engine on L, legacy planner on M — then D2 it. The clock is the contract: 23:00 NZST TONIGHT.

*Strategy-side brief for a fresh implementation session. Written 2026-08-28 ~17:20 NZST. **Supersedes `handoff_v23.md` as the campaign contract.** Where silent, v23 → v22 → v21a → v21 govern. candidates.md §1.2 (F1–F8) stays normative. Where this file conflicts with any predecessor, THIS FILE WINS.*

---

## 0. Situation (read this table first; every number is official, not local)

Contest 2251 closes **23:00 NZST TODAY**. The finals (20 frozen tests) run on the **LAST submission**. Submissions are operator-clicked; feedback has been arriving ~45–90 min after submit.

| build | official | status |
|---|---|---|
| `2251A_v19s.cpp` | **16,109.151** | campaign best; insurance |
| `2251A_v21s.cpp` | 16,109.078 | bit-identical to v20; its T6-M word: **the M solver never engaged on ANY official M test** (state 0 everywhere; #16 state 1/no adoptions) |
| `2251A_v23s.cpp` | 16,075.323 | REFORGE engine: **#8 +23.258 (the campaign's first official L movement ever), #6 +3.123, #5 +0.273, #12 +0.143 — but #14 −48.834, #13 −10.873, #19 −0.846** |
| `2251A_v24s.cpp` | **16,075.323 — per-test IDENTICAL to v23** | **the LAST submission on record** — if nothing else ships, the finals run this net-negative build |

**Why v24 was inert (accept; do not re-debug)**: both v24 fixes (endgame margin 0.5, drain-phase cadence) are keyed behind `strDone`/`evD` = `lullOK() && mixOK()` ([solution.cpp:1733](solution.cpp), [solution.cpp:1848](solution.cpp)) — and the v21s T6-M decode had already proven those predicates **never hold on official #13/#14/#5/#6/#12/#19/#22** (solverState 0 = `lull ∧ mix ∧ rem` never all true). The fixes could never fire on the tests they targeted. Do not attempt a third repair of the engine's M side tonight.

**What the v23/v24 evidence settles**:
1. **The engine's L half is a proven winner**: #8 +23.258, #3/#4/#7 unchanged — zero official L losses, and L CPU is safe (≈2.0 s/test).
2. **The engine's M half is strictly worse than the deleted legacy planner**: −60.6 of losses vs +3.5 of wins, plus a CPU hazard the finals cannot tolerate (#19 **11.7 s** raw, #6 9.0 s, vs 3.4 s / 2.8 s under the legacy planner — TL is 15 s and the finals workloads are unknown).
3. #14's −48.8 is the deleted planner's adoption value (v23 T7: engaged, adopted NOTHING at the flat 1.5 margin); #13's −10.9 is engine adoption churn (state 2). The legacy planner's official M behavior is fully known: it is the v21s rows.

## 1. The v25 decision — SPLICE

**Ship ONE build that routes by announced class: telCls==M ⇒ the restored v21s legacy planner (verbatim, Appendix A); telCls==L ⇒ the v24 engine exactly as-is; O/F ⇒ untouched frozen paths.** Both halves' official per-test behavior is already measured, so the predicted official score is arithmetic, not hope:

> every v21s row, except #8 → 833.935011. **Predicted total = 16,109.078 + 23.258 = 16,132.336 (+23.19 over the campaign best).**

It also removes both finals CPU hazards (#19 back to 3.4 s, #6 to 2.8 s) — worth as much as the points. Then the **D2 clean build on v25** (TEL=0 one-byte flip) is the final submission. No other mechanism work of any kind tonight: the M-tp axis (94.8% of the remaining deficit per G-AUD) is real and is where a future campaign would aim, but there is no future window — certainty beats upside at T-minus-hours.

## 2. The build (base = current `solution.cpp`, the v24 dev state)

1. **Restore the legacy posture planner** — `engPlanEpoch` + `maybeEngPlan` + their six globals — verbatim from Appendix A (transcribed from the pre-REFORGE v21 dev source; `2251A_v21s.cpp` is the minified cross-check). Its dependencies all still exist in the v24 codebase: `rollScore`/`ridQ`/`effScore`, `kmBuild`/`calibLambda`/`resid`/`hazL`, `lullOK`/`mixOK`, `fGrid`/`FGN`/`gNStar`/`lookupF`, `tpotFree`, `curPlan`, `planSpent`/`planOff`, `nowSec`/`t0Clock` (present at [solution.cpp:1468](solution.cpp)), `rollT`, `frameNo`, `live`.
2. **Route by class**:
   - In `egMaybe` ([solution.cpp:1824](solution.cpp)): change `if(telCls!=1&&telCls!=3) return;` → `if(telCls!=3) return;` (engine becomes L-only).
   - At the call site ([solution.cpp:2159](solution.cpp)): `if(ENG){ maybeEngPlan(tEx); egMaybe(tEx,sawArr2,xsurp); }` — `maybeEngPlan` self-gates to `telCls==1`. Confirm `dueRef=&due` wraps this site exactly as it wraps the current `egMaybe` call (the rollouts must see due events).
   - The overlay execution points in `engPolicy` are automatically inert on M (`ovLive.on` stays 0 because `egSolve` never runs there) — verify with a probe, don't assume.
3. **Recorded deltas from verbatim** (each intentional, none others permitted): (a) `maybeEngPlan` gains `!EG2` in its gate (rung semantics: `EG2=0` ⇒ both deciders off ⇒ reactive defaults); (b) its class line becomes `if(telCls!=1) return;` (was `telCls==2` exclusion — in v25, L belongs to the engine); (c) `PROBE(PR_ENDGAME)` restored only if that enum id still exists, else dropped (diagnostics only).
4. **Bytes**: v24s is 61,601 B; the restoration adds ≈3.2 KB minified → ≈64.8 KB < 65,535. If headroom < 400 B, strip the `EGDBG` fprintf blocks from the artifact (env-gated diagnostics; behavior-free).
5. **Touch nothing else.** No tuning, no lane changes on L, no new candidates, no cleanup refactors. Every unforced diff is finals risk.

## 3. Gates (all must pass before C1; report in `iteration_log_v25.md` + `gates_v25.md`)

- **G-P0**: current base re-verified — Example 1 bit-exact; bank vs the v24 reference (130,989.5) 0 diffs; MinGW rc=0.
- **G-SPLIT-L**: v25 ≡ `2251A_v24s.cpp` **bit-identical** (token streams) on the bank L subset + all L fingerprints (mim3/mim3w/mim4/mim8/mim8w) + O/F subsets. Any diff = the routing leaked; fix before proceeding.
- **G-SPLIT-M**: v25 vs `2251A_v21s.cpp` on the bank M subset: **bit-identical except** on configs where the v21s artifact's own probes show Move A engaged (`PROBE=1`, xsolve>0 — Move A is deleted and officially never engaged, so its local strongholds x8/t13/m12b/bankR-class are the only legitimate diffs; list each with its score delta). Any OTHER diff = restoration infidelity; fix before proceeding.
- **Ship battery (compressed but not skipped)**: Example 1 bit-exact dev+artifact; dev ≡ artifact token streams; MinGW rc=0 both; DRILL=100 full bank legal; determinism 4/4 on ≥ 3 engaged configs **including one M config** (the restored planner's wall-clock caps were unreachable on the v21s bank — confirm that still holds); flood ≤ v24 + 0.2 s; EOF ⇒ exit 0; stderr silent; PROBE=1 ≡ PROBE=0; size ≤ 65,535; fuzz: target the full 2,000 artifact + 200 ASan configs in parallel shards — if the clock forces it, the floor is 1,000 + 100 with explicit operator sign-off at C1.

## 4. Timeline (hard; slipping a checkpoint by >30 min triggers the decision tree, §5)

- **17:30–18:45** — restore + route + compile + Example 1 + G-SPLIT gates started.
- **18:45–20:00** — G-SPLIT-L/M complete; spot set (t13/l4/mim4/f153/f180) sane; battery running in parallel.
- **20:00–20:45** — battery complete → **C1: present gates to operator → submit v25**.
- **20:45–21:30** — while feedback pends: build `2251A_D2_v25.cpp` = v25 with the `TEL=1` → `TEL=0` one-byte default flip (the D2 doctrine, gates_v20 §9); verify: diff = that byte only, Example 1 bit-exact, MinGW rc=0, one spot config metric-identical to v25 at TEL=0, EOF/stderr clean.
- **21:30–22:15** — v25 feedback expected. **C3 decision (§5) → submit the FINAL build.**
- **22:30** — absolute last-click buffer. Nothing is ever submitted after a failed gate.

## 5. The endgame decision tree (C3; the final submission is D2-shaped, always)

| state at ~22:00 | final submission |
|---|---|
| v25 official ≥ 16,109.151 (expected: ≈16,132.3) | **`2251A_D2_v25.cpp`** |
| v25 official in (16,075.323, 16,109.151) | **`2251A_D2_v19.cpp`** (best-proven behavior wins the finals seat) |
| v25 official ≤ 16,075.323 or any test 0 | **`2251A_D2_v19.cpp`** immediately |
| v25 feedback NOT yet resolved | if every gate in §3 passed clean (both SPLIT identities exact): recommend **`2251A_D2_v25.cpp`** — the per-class identity argument makes its official behavior near-deterministic; present the choice to the operator with that framing and follow their call. If any gate was waived: `2251A_D2_v19.cpp`. |
| v25 missed its gates / build aborted | **`2251A_D2_v19.cpp`** (already verified this session: one-byte TEL flip vs v19s, byte position 1988) — submit by 22:15 |

`2251A_D2_v19.cpp` is the pre-built floor: its provenance is verified (exactly one byte differs from the 16,109.151 artifact: the TEL default). Whatever else happens tonight, one of the two D2 files must be the last submission — **the current last submission is the net-negative v24 and leaving it in place is the one unacceptable outcome.**

## 6. Prohibitions (scope freeze)

All standing prohibitions inherited (fail-closed, legality FSM, liveness, no test-ID keying, no live trials, wall-clock never in decisions, O/F untouched). Tonight additionally: **no new mechanisms, no tuning of engine lanes or margins, no third attempt at the engine's M side, no GENFAM iteration, no byte-campaign beyond what §2.4 forces, no re-litigating the v23/v24 readings.** The M-tp axis finding (G-AUD: 94.8% of the M deficit is decode-throughput shape; leaders' edge lives there) is the headline for any post-mortem — it is not tonight's work.

---

## Appendix A — the legacy planner, restoration source

Transcribed verbatim from the pre-REFORGE v21 dev `solution.cpp` (the three recorded deltas from §2.3 are already applied and marked). Cross-check against the minified `2251A_v21s.cpp` if anything looks off. Place the globals near the other planner state, the functions after `effScoreX` (before the REFORGE engine block is fine).

```cpp
// ---- legacy posture planner globals (v15..v21 lineage; restored for SPLICE) ----
static ll lastPlanFrame=-(1LL<<60), lastPlanFin=-1, lastPlanPool=-1; static u8 hadPrefill=0;
static ll lastPlanArr=-1, lastEndgFrame=-(1LL<<60);

static void engPlanEpoch(double tEx, bool endg){
  rollT=tEx;
  PROBE(PR_PLAN_EPOCH);
  double eT0=nowSec();
  kmBuild(live.itr,live.st,live.R);
  if((ll)hazL.size()<8) calibLambda();
  static vector<Plan> menu; menu.clear();
  menu.push_back(curPlan);
  auto addC=[&](Plan c){
    for(size_t z=0;z<menu.size();z++){ Plan& m2=menu[z];
      if(m2.mode==c.mode&&m2.theta==c.theta&&m2.nStar==c.nStar&&m2.admFifo==c.admFifo
         &&m2.thrF==c.thrF&&m2.split==c.split&&m2.eOrd==c.eOrd&&m2.ovM==c.ovM
         &&m2.ovW==c.ovW&&m2.ovMu==c.ovMu) return; }
    menu.push_back(c);
  };
  Plan base = curPlan.mode==PM_ENG ? curPlan : Plan{};
  base.mode=PM_ENG; base.ovM=0; base.ovW=0; base.ovMu=-1;
  addC(base);
  for(int th=0;th<=2;th++){ Plan c=base; c.theta=(int8_t)th; addC(c); }
  { Plan c=base; c.theta=1;
    ll ctr = base.theta==1&&base.nStar>0 ? (ll)base.nStar : gNStar;
    int gi=0; while(gi<FGN-1&&(ll)fGrid[gi]<ctr) gi++;
    int cand[5]={gi>2?gi-2:0, gi, gi+2<FGN?gi+2:FGN-1, gi+4<FGN?gi+4:FGN-1, gi+6<FGN?gi+6:FGN-1};
    for(int z=0;z<5;z++){ c.nStar=fGrid[cand[z]]; addC(c); }
  }
  { Plan c=base; c.admFifo=!base.admFifo; addC(c); }
  if(wC>0.0&&wTp<0.7){ Plan c=base; c.thrF=1; addC(c); c.thrF=6; addC(c); }
  if(numLayers>1){ Plan c=base; c.split = base.split==0?1:0; addC(c); }
  if(wTp>=0.5){ Plan c=base; c.eOrd = base.eOrd==1?(int8_t)0:(int8_t)1; addC(c); }
  { Plan c{}; c.mode=PM_AUTO; addC(c); }
  if(endg){   // E3 endgame: dense sweep over the drain's conveyor shape
    for(int g2=1;g2<=4;g2++){
      Plan c=base; c.theta=0; c.ovM=g2; addC(c);
      if(K>1){ c.ovMu=1; addC(c); c.ovMu=-1; }
    }
  }
  int dfA=4, dfB=16;
  static vector<Metrics> mA; mA.assign(menu.size(),Metrics{});
  for(auto& m2:mA) m2.score=-2.0;
  for(size_t i=0;i<menu.size();i++) mA[i]=rollScore(menu[i],0.50,dfA);
  static vector<size_t> ord; ord.clear();
  for(size_t i=0;i<menu.size();i++) if(mA[i].score>-2.0) ord.push_back(i);
  sort(ord.begin(),ord.end(),[&](size_t a,size_t b){ return effScore(mA[a])>effScore(mA[b]); });
  if(ord.size()>4) ord.resize(4);
  { bool incIn=false; for(size_t i:ord) if(i==0) incIn=true;
    if(!incIn) ord.push_back(0); }
  bool streamDone = lullOK(rollT)&&mixOK();
  double bestScore=-1e18; size_t bestI=0;
  double incAvg=-1e18, incMin=-1e18;
  static vector<Metrics> mA2, mB, mC;
  mA2.assign(menu.size(),Metrics{}); mB.assign(menu.size(),Metrics{}); mC.assign(menu.size(),Metrics{});
  for(size_t i:ord){
    mA2[i]=rollScore(menu[i],-1.0,dfA);
    mB[i]=rollScore(menu[i],0.90,dfB);
    mC[i]=rollScore(menu[i],-1.0,dfA,!streamDone);
    double avg=(effScore(mA[i])+effScore(mA2[i])+effScore(mB[i])+0.5*effScore(mC[i]))/3.5;
    double mn=min(effScore(mA[i]),min(effScore(mA2[i]),effScore(mB[i])));
    if(mC[i].score<0.0) mn=-1e18;
    if(i==0){ incAvg=avg; incMin=mn; }
    if(avg>bestScore){ bestScore=avg; bestI=i; }
  }
  double margin = wTp>=0.99 ? 0.0005*max(1.0,fabs(incAvg)) : (endg?0.5:1.5);
  auto ntpOf=[&](const Metrics& m){
    return (tpUB>tpBase)?max(0.0,min(1.0,(m.tp-tpBase)/(tpUB-tpBase))):0.0; };
  auto resTheta=[&](const Plan& p)->int{
    if(p.mode!=PM_ENG) return 1;
    if(p.theta>=0) return (int)p.theta;
    return wTp>=0.7?2:1; };
  if(bestI!=0 && bestScore>incAvg+margin){
    double mn=min(effScore(mA[bestI]),min(effScore(mA2[bestI]),effScore(mB[bestI])));
    if(mC[bestI].score<0.0) mn=-1e18;
    bool thetaRaise = resTheta(menu[bestI]) > resTheta(curPlan);
    if(tpotFree) thetaRaise=false;
    double tol = thetaRaise ? 0.001 : max(0.001, 0.5*(bestScore-incAvg));
    bool ok5=true;
    if(wTp>0.01){
      double dntp=ntpOf(mA[0])-ntpOf(mA[bestI]);
      if(dntp>1e-3 && ntpOf(mA[0])<0.995 && wTp*1000.0*dntp>2.0){
        tol=0.001;
        ok5 = bestScore>incAvg+2.0*margin;
      }
    }
    if(ok5 && mn>=incMin-1e-9*fabs(incMin)-tol){
      curPlan=menu[bestI]; PROBE(PR_PLAN_SWITCH);
    }
  }
  planSpent+=nowSec()-eT0;
  lastPlanFrame=frameNo; lastPlanFin=live.nFin; lastPlanPool=live.nAdm-live.nFin;
}
static void maybeEngPlan(double tEx){
  if(!EG2||!PLANE||planOff) return;          // DELTA (a): EG2 added — the rung kills both deciders
  if(telCls!=1) return;                      // DELTA (b): M ONLY in v25 (v21 excluded only O)
  if(planSpent>6.0||nowSec()>10.0){ planOff=1; Plan p{}; p.mode=PM_ENG; curPlan=p; return; }
  ll pool=live.nAdm-live.nFin;
  ll pfIn=live.prefillInflight();
  bool evid = live.nFin>=2*max(1LL,lastPlanFin)+2 || (hadPrefill&&pfIn==0);
  if(frameNo-lastPlanFrame < (evid?64:256)) return;
  bool trig=false;
  if(lastPlanPool<0 && (live.nArr>=4 || pool>=2 || (live.nArr>=1&&frameNo>=1024))) trig=true;
  if(lastPlanFin>=0){
    if(live.nFin>=2*max(1LL,lastPlanFin)+2) trig=true;
    if(pool>=2*lastPlanPool+4) trig=true;
    if(lastPlanPool>=8 && 2*pool<lastPlanPool) trig=true;
    if(hadPrefill && pfIn==0) trig=true;
    if(frameNo-lastPlanFrame>=8192) trig=true;
  }
  if(live.nArr>=6 && live.nArr!=lastPlanArr){
    double longGap=(live.lastArrT-live.firstArr)/(double)(live.nArr-1);
    double rec=(live.arrT[live.nArr-1]-live.arrT[live.nArr-5])/4.0;
    if(longGap>0 && (rec<0.25*longGap || tEx-live.lastArrT>6.0*longGap)){
      trig=true; lastPlanArr=live.nArr; }
  }
  hadPrefill = pfIn>0;
  bool endg=false;
  if(!trig&&hazL.size()>=8&&frameNo-lastEndgFrame>=2048&&pool>=2){
    double rho2=(double)hazL.size()/(double)max(1LL,(ll)hazL.size()+(live.nArr-live.nFin));
    if(rho2>=0.6){
      ll rem=0;
      for(int r=0;r<live.R;r++) if(live.st[r]!=R_DONE)
        rem+=resid(live.itr[r],0.5,8);
      if(rem<=2048){ trig=true; endg=true; lastEndgFrame=frameNo; }  // DELTA (c): PROBE(PR_ENDGAME)
    }                                                                // restored only if the enum id exists
  }
  if(trig) engPlanEpoch(tEx,endg);
}
```

**Note on fidelity**: the endgame trigger above (`rho2 ≥ 0.6 && rem ≤ 2048`, NO lull/mix) is exactly why the legacy planner's drain adoptions fired on official M physics while every lull/mix-keyed door (Move A's `xEl`, v24's `evD`/`strDone`) read dead. That asymmetry is the single most important line in this appendix — preserve it exactly.
