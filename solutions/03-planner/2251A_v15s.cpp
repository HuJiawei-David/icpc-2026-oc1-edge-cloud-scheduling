#include <bits/stdc++.h>
#include <unistd.h>
using namespace std;
typedef long long ll; typedef uint8_t u8;
enum PrId { PR_OR_DEAD=0, PR_GATE_DROP, PR_FORCE_FIRE, PR_THR_HOLD, PR_PG_HOLD,
PR_ACOAL_HOLD, PR_ENG_FRAME, PR_SPLIT_CUT, PR_PLAN_EPOCH, PR_PLAN_SWITCH,
PR_ROLLOUT, PR_ENDGAME, PR_DEFER, PR_CANARY, PR_N };
static const char* prName[PR_N] = {"oracle_dead","gate_drop","force_fire","thr_hold","pg_hold",
"acoal_hold","eng_frame","split_cut","plan_epoch","plan_switch","rollout","endgame",
"defer_hold","canary"};
static ll prHit[PR_N];
#define PROBE(i) ((void)prHit[i]++)
static FILE* traceF=nullptr;
static unsigned long long traceHash = 1469598103934665603ULL;
static inline void hashBytes(const char* p, size_t n){
for(size_t i=0;i<n;i++){ traceHash ^= (u8)p[i]; traceHash *= 1099511628211ULL; }
}
static char ibuf[1<<16]; static int ipos=0, ilen=0;
static inline int gc(){ if(ipos==ilen){ ssize_t r=read(0,ibuf,sizeof(ibuf));
if(r<=0){ ilen=ipos=0; return -1; } ilen=(int)r; ipos=0; } return (u8)ibuf[ipos++]; }
static char tokb[64];
static inline int readTok(){ int c=gc(); while(c!=-1&&c<=' ')c=gc(); if(c==-1)return 0;
int n=0; while(c!=-1&&c>' '){ if(n<63)tokb[n++]=(char)c; c=gc(); } tokb[n]=0; return n; }
static inline ll RI(){ if(!readTok()) exit(0); return strtoll(tokb,nullptr,10); }
static inline double RD(){ if(!readTok()) exit(0); return strtod(tokb,nullptr); }
static string obuf;
static inline void oInt(ll v){ char b[24]; int n=0; if(v<0){obuf.push_back('-');v=-v;}
if(!v)b[n++]='0'; while(v){b[n++]=char('0'+v%10);v/=10;} while(n)obuf.push_back(b[--n]); }
#define OLIT(s) obuf.append(s, sizeof(s)-1)
static inline void flushOut(){ hashBytes(obuf.data(),obuf.size()); size_t off=0;
while(off<obuf.size()){ ssize_t w=write(1,obuf.data()+off,obuf.size()-off); if(w<=0)break; off+=(size_t)w; }
obuf.clear(); }
static int K=1, numLayers=1;
static double S_cost=1, lat=1, bwGbps=1, bpt=1;
static double SLO1,SLO2,tpUB,tpBase,distBase,wTp,wC;
static double TB[6][4100];
static inline double td(int c, ll x){ if(x<1)x=1; if(x>4096)x=4096; return TB[c][x]; }
static inline double X(double n){ return lat + 8.0*n*bpt/(bwGbps*1e6); }
static inline double pathCost(double L){ return td(0,(ll)L)+td(1,(ll)L)+td(2,(ll)L)+2.0*(lat+8.0*L*bpt/(bwGbps*1e6)); }
static void buildDense(int col, vector<pair<double,double>>& pts){
sort(pts.begin(), pts.end());
int m=(int)pts.size();
for(int x=1;x<=4096;x++){
double xx=(double)x, y;
if(m==0){ y=1.0; }
else if(xx<=pts[0].first) y=pts[0].second;
else if(xx>=pts[m-1].first) y=pts[m-1].second;
else{ int lo=0,hi=m-1;
while(hi-lo>1){ int md=(lo+hi)>>1; (pts[md].first<=xx?lo:hi)=md; }
double x0=pts[lo].first,y0=pts[lo].second,x1=pts[hi].first,y1=pts[hi].second;
y = x1==x0 ? y0 : y0 + (y1-y0)*(xx-x0)/(x1-x0); }
TB[col][x]=y;
}
}
enum : u8 { EV_ARR=0, EV_TDN=1, EV_XDN=2 };
enum : u8 { T_PPRE=0,T_PPROC,T_PPOST,T_DPRE,T_DPROC,T_DPOST };
struct Ev {
double t, dur; ll seq;
u8 kind, step;
int8_t rem;
u8 mark;
int rid;
int ls, le;
int gofs, glen;
};
static vector<int> arena;
struct EvCmp { bool operator()(const Ev&a, const Ev&b) const {
if(a.t!=b.t) return a.t>b.t; return a.seq>b.seq; } };
enum : u8 { R_NEW=0,R_ARRIVED,R_PPRE_RUN,R_UP_PRE,R_PPROC_RDY,R_PPROC_RUN,R_DOWN_PRE,
R_PPOST_RDY,R_PPOST_RUN,R_DPRE_RDY,R_DPRE_RUN,R_UP_DEC,R_DPROC_RDY,R_DPROC_RUN,
R_DOWN_DEC,R_DPOST_RDY,R_DPOST_RUN,R_DONE };
#define NWSLOT 128
static vector<int> hazL; static u8 hazDirty=0;
static double hazSum=0.0;
static inline void hazAdd(int L){ hazL.push_back(L); hazDirty=1; hazSum+=(double)L; }
static vector<double> kmS;
static int kmMax=0;
static double kmTailH=0.1;
static void kmBuild(const vector<int16_t>& itr, const vector<u8>& st, int R){
static vector<int> death, cens;
death.assign(513,0); cens.assign(513,0);
int mx=0; ll expo=0;
for(int L : hazL){ int l=min(L,512); death[l]++; mx=max(mx,l); expo+=l; }
for(int r=0;r<R;r++) if(st[r]!=R_DONE&&st[r]!=R_NEW){ int k=min((int)itr[r],512); cens[k]++; mx=max(mx,k); expo+=k; }
kmMax=mx;
kmTailH = expo>0 ? max(1.0/512.0,min(1.0,(double)hazL.size()/(double)max((ll)1,expo))) : 0.1;
kmS.assign(mx+2,1.0);
ll atRisk=0;
for(int l=0;l<=mx;l++) atRisk+=death[l]+cens[l];
double S=1.0;
for(int l=1;l<=mx;l++){
atRisk-=cens[l-1];
if(atRisk>0&&death[l]>0) S*= 1.0-(double)death[l]/(double)atRisk;
atRisk-=death[l];
kmS[l]=S;
}
kmS[0]=1.0;
}
static int resid(int k, double q, int dflt){
if(hazL.empty()) return dflt;
double Sk = k<=kmMax ? kmS[min(k,kmMax)] : kmS[kmMax];
double target=(1.0-q)*Sk;
int ans=-1;
if(k<kmMax && Sk>0.0){
int lo=k+1, hi=kmMax;
while(lo<=hi){ int md=(lo+hi)>>1; if(kmS[md]<=target){ ans=md; hi=md-1; } else lo=md+1; }
}
if(ans<0){
double Sm=kmS[kmMax];
int base=max(k,kmMax);
if(Sm<=0.0||target<=0.0) ans=base+1;
else{
double need=target/Sm;
double steps=log(max(1e-300,need))/log(max(1e-12,1.0-kmTailH));
ans=kmMax+(int)ceil(max(1.0,steps));
if(ans<=base) ans=base+1;
}
}
if(ans>512) ans=512;
int r=ans-k; return r<1?1:r;
}
struct Sim {
int R=0;
vector<u8> st;
vector<int> lin;
vector<int8_t> rmt;
vector<int16_t> nxLs, itr, lout;
vector<double> arrT, tok1, tokL;
u8 busyE=0; u8 busyC[8]={0};
double upFree=0.0, dnFree=0.0;
vector<Ev> hp; ll seq=0;
u8 predict=1;
u8 isLive=0;
const int16_t* loutTrue=nullptr;
ll pendARR=0;
double tdrSum=0.0, firstArr=0.0, lastTok=-1.0; u8 haveArr=0;
double pfSum=0.0, lastArrT=0.0;
ll toks=0, nFin=0, nAdm=0, nArr=0;
ll stCnt[18]={0};
priority_queue<pair<double,ll>, vector<pair<double,ll>>, greater<pair<double,ll>>> qAdmit;
vector<int> qPProc[8], qDProc[8], upPreQ[8];
vector<int> qPPost, qDPre, qDPost;
double loadW[8]={0}; int loadN[8]={0}, actN[8]={0}, kAct=0;
vector<double> issW;
int ppreRun=-1;
double mE=0, mC[8]={0}, mUp=0, mDn=0, mUpLat=0, mDnLat=0; ll mTask=0;
double mT0=0; u8 haveT0=0;
double occE=0,occC=0,occUp=0,occDn=0,occMax=0,latShare=0; int bneck=0; u8 linkBound=0;
double gapWin[8]={0}; ll gapTot=0; double gapWSum=0; ll gapExposed=0;
double pg2Since=-1.0;
int dInfl[8]={0};
int dRdy[8]={0};
int wRdy[8]={0};
ll tokStop=0, tokA=0, tokB=0; double tA=-1.0, tB=-1.0;
vector<int> qArr;
int admCur=0;
ll inflW=0; ll inflWK[8]={0};
vector<int16_t> waveOf;
int wCnt[NWSLOT]={0}; int8_t wRem[NWSLOT]; int wFree[NWSLOT]; int nwFree=NWSLOT;
ll planKey=-1, planW=1, planM=1; int planAffine=0; ll planPeakP=0;
ll kneeKey=-1, kneeTgt=1, eKneeKey=-1, eKneeTgt=1;
Sim(){ for(int i=0;i<NWSLOT;i++){ wFree[i]=i; wRem[i]=-1; } }
void ensure(int rid){
if(rid<R) return;
int n=rid+1;
st.resize(n,R_NEW); lin.resize(n,1); rmt.resize(n,-1); nxLs.resize(n,0);
itr.resize(n,0); lout.resize(n,-1); arrT.resize(n,0); tok1.resize(n,-1);
tokL.resize(n,-1); issW.resize(n,0); waveOf.resize(n,-1);
stCnt[R_NEW]+=n-R;
R=n;
}
inline void setSt(int rid, u8 ns){ stCnt[st[rid]]--; st[rid]=ns; stCnt[ns]++; }
inline void pushEv(Ev e){ e.seq=++seq; hp.push_back(e); push_heap(hp.begin(),hp.end(),EvCmp()); }
inline void actAdd(int r){ if(r>=0 && actN[r]++==0) kAct++; }
inline void actDel(int r){ if(r>=0 && --actN[r]==0) kAct--; }
inline void dqPut(int rid){ qDPre.push_back(rid); int k=rmt[rid];
if(k>=0){ dRdy[k]++; if(itr[rid]==0) wRdy[k]++; } }
inline void dqTake(int rid){ int k=rmt[rid];
if(k>=0){ dRdy[k]--; if(itr[rid]==0) wRdy[k]--; } }
inline void waveFire(int rem){ if(!nwFree){ curWave=-1; return; }
int s=wFree[--nwFree]; wCnt[s]=0; wRem[s]=(int8_t)rem;
inflW++; if(rem>=0) inflWK[rem]++; curWave=s; }
int curWave=-1;
inline void waveAdd(int rid){ if(curWave>=0){ waveOf[rid]=(int16_t)curWave; wCnt[curWave]++; } }
inline void waveDone(int rid){ int w=waveOf[rid]; if(w<0) return; waveOf[rid]=-1;
if(--wCnt[w]==0){ inflW--; int r=wRem[w]; if(r>=0) inflWK[r]--; wFree[nwFree++]=w; } }
inline void gapPush(double g){ int i=(int)(gapTot&7); if(gapTot>=8) gapWSum-=gapWin[i];
gapWin[i]=g; gapWSum+=g; gapTot++; }
inline double tpotLive() const { ll n=gapTot<8?gapTot:8; return n? gapWSum/(double)n : 0.0; }
void enqXfer(double t, int dir, int remote, ll len, int mark, int gofs, int glen){
double xt = lat + 8.0*(double)len*bpt/(bwGbps*1e6);
double& q = dir==0 ? upFree : dnFree;
double start = t>q ? t : q;
double fin = start + xt;
q = fin;
if(dir==0){ mUp+=xt; mUpLat+=lat; } else { mDn+=xt; mDnLat+=lat; }
if(predict){ Ev e{}; e.t=fin; e.kind=EV_XDN; e.step=(u8)dir; e.rem=(int8_t)remote;
e.mark=(u8)mark; e.le=(int)len; e.gofs=gofs; e.glen=glen; pushEv(e); }
}
void applyEv(const Ev& e, const u8* finF){
double t=e.t;
if(traceF) fprintf(traceF,"E %.12f k%d s%d r%d le%d\n",t,e.kind,e.step,e.rid,e.le);
if(!haveT0){ mT0=t; haveT0=1; }
if(e.kind==EV_ARR){
ensure(e.rid);
lin[e.rid]=e.le; arrT[e.rid]=t; setSt(e.rid,R_ARRIVED); nArr++;
pfSum+=3.0*S_cost+td(0,e.le)+td(1,e.le)+td(2,e.le)+2.0*X((double)e.le);
lastArrT=t;
if(!haveArr){ firstArr=t; haveArr=1; }
qAdmit.push({pathCost((double)e.le), (ll)e.rid});
qArr.push_back(e.rid);
if(pendARR) pendARR--;
return;
}
if(e.kind==EV_XDN){
for(int i=0;i<e.glen;i++){ int r=arena[e.gofs+i];
if(e.step==0){
if(e.mark==0){ if(st[r]==R_UP_PRE){ setSt(r,R_PPROC_RDY); qPProc[e.rem].push_back(r);
auto& v=upPreQ[rmt[r]]; for(size_t z=0;z<v.size();z++) if(v[z]==r){ v[z]=v.back(); v.pop_back(); break; } } }
else { if(st[r]==R_UP_DEC){ setSt(r,R_DPROC_RDY); qDProc[e.rem].push_back(r); } }
} else {
if(e.mark==0){ if(st[r]==R_DOWN_PRE){ setSt(r,R_PPOST_RDY); qPPost.push_back(r); } }
else { if(st[r]==R_DOWN_DEC){ setSt(r,R_DPOST_RDY); qDPost.push_back(r); } }
} }
return;
}
if(e.step==T_PPRE || e.step==T_PPOST || e.step==T_DPRE || e.step==T_DPOST){
busyE=0; mE += S_cost+e.dur; mTask++;
} else {
int k = e.step==T_PPROC ? rmt[e.rid] : e.rem;
if(k>=0&&k<K){ busyC[k]=0; mC[k]+=S_cost+e.dur; mTask++; }
}
switch(e.step){
case T_PPRE: { int r=e.rid;
if(ppreRun==r) ppreRun=-1;
if(st[r]==R_PPRE_RUN){ setSt(r,R_UP_PRE);
int rr=rmt[r]; if(rr>=0) upPreQ[rr].push_back(r);
int go=(int)arena.size(); arena.push_back(r);
enqXfer(t,0,rr,lin[r],0,go,1); }
} break;
case T_PPROC: { int r=e.rid;
if(st[r]==R_PPROC_RUN){
int rr=rmt[r];
if(rr>=0) loadW[rr] = max(0.0, loadW[rr]-(issW[r]+S_cost));
if(e.le>=numLayers){ setSt(r,R_DOWN_PRE);
int go=(int)arena.size(); arena.push_back(r);
enqXfer(t,1,rr,lin[r],0,go,1); }
else { nxLs[r]=(int16_t)e.le; setSt(r,R_PPROC_RDY); if(rr>=0) qPProc[rr].push_back(r); }
}
} break;
case T_PPOST: { int r=e.rid;
if(st[r]==R_PPOST_RUN){ setSt(r,R_DPRE_RDY); dqPut(r);
nAdm++; actAdd(rmt[r]); tdrSum += t-arrT[r]; }
} break;
case T_DPRE: {
int bn[8]; for(int k2=0;k2<K;k2++) bn[k2]=0;
static vector<int> tmp[8];
for(int k2=0;k2<K;k2++) tmp[k2].clear();
for(int i=0;i<e.glen;i++){ int r=arena[e.gofs+i];
if(st[r]==R_DPRE_RUN) setSt(r,R_UP_DEC);
int rr=rmt[r]; if(rr>=0){ tmp[rr].push_back(r); bn[rr]++; } }
for(int k2=0;k2<K;k2++) if(bn[k2]>0){
int go=(int)arena.size();
for(int r: tmp[k2]) arena.push_back(r);
enqXfer(t,0,k2,bn[k2],1,go,bn[k2]); }
} break;
case T_DPROC: {
for(int i=0;i<e.glen;i++){ int r=arena[e.gofs+i];
if(st[r]==R_DPROC_RUN) setSt(r,R_DOWN_DEC); }
enqXfer(t,1,e.rem,e.glen,1,e.gofs,e.glen);
} break;
case T_DPOST: {
for(int i=0;i<e.glen;i++){ int r=arena[e.gofs+i];
if(st[r]!=R_DPOST_RUN) continue;
waveDone(r); itr[r]++; toks++;
if(toks==tokA) tA=t; if(toks==tokB) tB=t;
{ int rr=rmt[r]; if(rr>=0) dInfl[rr]--; }
if(tok1[r]<0) tok1[r]=t; else { double g=t-tokL[r]; gapPush(g); }
if(tokL[r]>=0) ; else gapExposed++;
tokL[r]=t; if(t>lastTok) lastTok=t;
bool fin = finF ? (finF[r]!=0) : (itr[r]>=(loutTrue?loutTrue[r]:lout[r]));
if(fin){ setSt(r,R_DONE); nFin++; actDel(rmt[r]);
int rr=rmt[r]; if(rr>=0) loadN[rr]--;
if(lout[r]<0) lout[r]=itr[r];
if(isLive) hazAdd(itr[r]);
gapExposed--;
} else { setSt(r,R_DPRE_RDY); dqPut(r); }
}
} break;
}
}
double startTask(u8 step, int k, int rid, int ls, int le, int gofs, int glen, double t){
double dur=0;
switch(step){
case T_PPRE:
rmt[rid]=(int8_t)k; loadN[k]++; loadW[k]+=td(1,lin[rid])+S_cost;
setSt(rid,R_PPRE_RUN); ppreRun=rid;
dur=td(0,lin[rid]); busyE=1; break;
case T_PPROC:
setSt(rid,R_PPROC_RUN);
issW[rid]=(double)(le-ls)/(double)numLayers*td(1,lin[rid]);
dur=issW[rid]; busyC[k]=1; break;
case T_PPOST:
setSt(rid,R_PPOST_RUN); dur=td(2,lin[rid]); busyE=1; break;
case T_DPRE:
for(int i=0;i<glen;i++){ int r=arena[gofs+i]; setSt(r,R_DPRE_RUN);
if(rmt[r]>=0) dInfl[rmt[r]]++; }
dur=td(3,glen); busyE=1; break;
case T_DPROC:
for(int i=0;i<glen;i++) setSt(arena[gofs+i],R_DPROC_RUN);
dur=td(4,glen); busyC[k]=1; break;
case T_DPOST:
for(int i=0;i<glen;i++) setSt(arena[gofs+i],R_DPOST_RUN);
dur=td(5,glen); busyE=1; break;
}
if(predict){ Ev e{}; e.t=t+S_cost+dur; e.dur=dur; e.kind=EV_TDN; e.step=step;
e.rem=(int8_t)(step==T_PPRE||step==T_PPOST?rmt[rid]:(step==T_DPRE||step==T_DPOST?-1:k));
e.rid=rid; e.ls=ls; e.le=le; e.gofs=gofs; e.glen=glen; pushEv(e); }
return dur;
}
void meters(double t){
double el=t-mT0;
if(el<=1e-12||mTask<8){ occE=occC=occUp=occDn=occMax=0; bneck=0; return; }
occE=mE/el; occUp=mUp/el; occDn=mDn/el;
occC=0; for(int k=0;k<K;k++) occC=max(occC,mC[k]/el);
double lk=max(occUp,occDn);
double lb=max(1e-12,mUp+mDn);
latShare=(mUpLat+mDnLat)/lb;
occMax=max(max(occE,occC),lk);
bneck = occMax==occE?1:(occMax==occC?2:3);
}
inline ll prefillInflight() const {
return stCnt[R_ARRIVED]+stCnt[R_PPRE_RUN]+stCnt[R_UP_PRE]+stCnt[R_PPROC_RDY]
+ stCnt[R_PPROC_RUN]+stCnt[R_DOWN_PRE]+stCnt[R_PPOST_RDY]+stCnt[R_PPOST_RUN];
}
inline ll inFlight() const {
return stCnt[R_PPRE_RUN]+stCnt[R_UP_PRE]+stCnt[R_PPROC_RUN]+stCnt[R_DOWN_PRE]
+ stCnt[R_PPOST_RUN]+stCnt[R_DPRE_RUN]+stCnt[R_UP_DEC]+stCnt[R_DPROC_RUN]
+ stCnt[R_DOWN_DEC]+stCnt[R_DPOST_RUN];
}
};
static inline double cycOf(Sim& s, double mm, double P){
double share=ceil(mm/(double)K);
double groups=ceil(P/mm);
double eW=groups*(2*S_cost+td(3,(ll)mm)+td(5,(ll)mm));
double rW=groups*(S_cost+td(4,(ll)share));
double xf=groups*(K*lat+8.0*mm*bpt/(bwGbps*1e6));
double lat1=2*S_cost+td(3,(ll)mm)+td(5,(ll)mm)+(lat+8.0*share*bpt/(bwGbps*1e6))
+S_cost+td(4,(ll)share)+(lat+8.0*mm*bpt/(bwGbps*1e6));
return max(max(eW,rW),max(xf,lat1));
}
static ll kneeSize(Sim& s, ll pool){
if(pool<=1) return 1;
if(pool==s.kneeKey) return s.kneeTgt;
s.kneeKey=pool;
double P=(double)pool,best=1e300;
for(ll m=1;m<=pool;m=(m<8?m+1:(ll)(m*1.25)+1)) best=min(best,cycOf(s,min((double)m,P),P));
ll r=pool;
for(ll m=1;m<=pool;m=(m<8?m+1:(ll)(m*1.25)+1))
if(cycOf(s,min((double)m,P),P)<=best*1.10){ r=m; break; }
s.kneeTgt=r; return r;
}
static inline double eDem(double m){ return (2.0*S_cost+td(3,(ll)m)+td(5,(ll)m))/m; }
static ll eKnee(Sim& s, ll pool){
if(pool<=1) return 1;
if(pool==s.eKneeKey) return s.eKneeTgt;
s.eKneeKey=pool;
double fl=eDem((double)pool);
ll r=pool;
for(ll m=1;m<=pool;m=(m<8?m+1:(ll)(m*1.25)+1)){ ll mm=min(m,pool);
if(eDem((double)mm)<=1.05*fl){ r=mm; break; } }
s.eKneeTgt=r; return r;
}
static inline bool linkGainOK(ll n, ll t){
if(t<=n) return false;
auto dem=[&](double m){ double j=min((double)K,m);
return (j*lat+8.0*m*bpt/(bwGbps*1e6))/m; };
return dem((double)max(1LL,n)) > 1.02*dem((double)t);
}
static inline bool eGainOK(ll n, ll t){
if(t<=n) return false;
return eDem((double)max(1LL,n)) > 1.02*eDem((double)t);
}
static void planWM(Sim& s){
ll key=s.nAdm*4096+s.nFin;
if(key==s.planKey) return;
s.planKey=key;
ll P=max(1LL,s.nAdm-s.nFin);
double exTdr=0.0;
if(s.nAdm>0) exTdr=max(0.0,(s.tdrSum/(double)s.nAdm-SLO1)/SLO1);
double bestS=-1e300; ll bW=1,bM=P; int bA=0;
double bytems=8.0*bpt/(bwGbps*1e6);
double KA=(double)max(1,s.kAct);
ll Wmax=min(P,64LL);
for(int fam=0;fam<2;fam++){
if(fam==1&&KA<=1) break;
for(ll W=1;W<=Wmax;W++){
if(fam==1&&W<(ll)KA) continue;
double m=ceil((double)P/(double)W);
double j=fam?1.0:min(KA,m);
double share=fam?m:ceil(m/KA);
double eW=2*S_cost+td(3,(ll)m)+td(5,(ll)m);
double uW=j*lat+m*bytems;
double rW=(S_cost+td(4,(ll)share))*(fam?(double)W/KA:(double)W);
double RT=(S_cost+td(3,(ll)m))+(j*lat+m*bytems)+(S_cost+td(4,(ll)share))
+(j*lat+m*bytems)+(S_cost+td(5,(ll)m));
double T=max(max(W*eW,W*uW),max(rW,RT));
if(fam==0&&RT>=T*(1.0-1e-9)) T=RT*1.15;
double tp=(double)P/T;
double ntp=(tpUB>tpBase)?(tp-tpBase)/(tpUB-tpBase):0.0; ntp=max(0.0,min(1.0,ntp));
double exTpot=max(0.0,(T-SLO2)/SLO2);
double dd=sqrt(exTdr*exTdr+exTpot*exTpot);
double nc=distBase>0?max(0.0,1.0-dd/distBase):(dd==0.0?1.0:0.0);
double tie=wTp*(tp/max(1e-12,tpUB))+wC*(1.0/(1.0+dd));
double sc=wTp*ntp+wC*nc+1e-6*tie;
if(sc>bestS+1e-12){ bestS=sc; bW=W; bM=(ll)m; bA=fam; }
}
}
s.planW=bW; s.planM=bM; s.planAffine=bA;
if(P>=s.planPeakP) s.planPeakP=P;
}
enum { CL_MIXED=0, CL_PURE_TP, CL_PURE_LAT, CL_FLOOR_GUARD };
static struct { double tpCeil,ntpCeil,tpotFloor,distFloor,ncCeil; int cls; } reach;
static void computeReach(){
double bytems=8.0*bpt/(bwGbps*1e6);
double tpBest=0, rtBest=1e300;
for(ll m=1;m<=4096;m=(m<8?m+1:(ll)(m*1.25)+1)){
for(int fam=0;fam<2;fam++){
if(fam==1&&K<=1) break;
double mm=(double)m;
double j=fam?1.0:min((double)K,mm);
double share=fam?mm:ceil(mm/(double)K);
double eW=2*S_cost+td(3,m)+td(5,m);
double uW=j*lat+mm*bytems;
double rW=(S_cost+td(4,(ll)share))*(fam?1.0/(double)K:1.0);
double RT=(S_cost+td(3,m))+(j*lat+mm*bytems)+(S_cost+td(4,(ll)share))
+(j*lat+mm*bytems)+(S_cost+td(5,m));
double bt=max(max(eW,uW),rW);
if(bt>0) tpBest=max(tpBest,mm/bt);
rtBest=min(rtBest,RT);
}
}
reach.tpCeil=tpBest;
reach.ntpCeil=(tpUB>tpBase)?max(0.0,min(1.0,(tpBest-tpBase)/(tpUB-tpBase))):0.0;
reach.tpotFloor=rtBest;
reach.distFloor=max(0.0,(rtBest-SLO2)/SLO2);
reach.ncCeil=distBase>0?max(0.0,1.0-reach.distFloor/distBase):(reach.distFloor==0.0?1.0:0.0);
if(wC<=0.0||reach.ncCeil<=0.0) reach.cls=CL_PURE_TP;
else if(distBase==0.0&&wC>0.0) reach.cls=CL_FLOOR_GUARD;
else if(wTp<=0.0||reach.ntpCeil<=0.005) reach.cls=CL_PURE_LAT;
else reach.cls=CL_MIXED;
if(getenv("REACH"))
fprintf(stderr,"REACH cls=%d tpCeil=%.6g ntpCeil=%.4f tpotFloor=%.6g distFloor=%.4g ncCeil=%.4f wTp=%.3f\n",
reach.cls,reach.tpCeil,reach.ntpCeil,reach.tpotFloor,reach.distFloor,reach.ncCeil,wTp);
}
enum : u8 { PM_AUTO=0, PM_BARRIER, PM_WAVE, PM_CROSS, PM_GREEDY, PM_ENG };
struct Plan { u8 mode; int W; ll M; u8 frac;
int8_t split=-1;
u8 thrF=0;
int ovM=0;
int8_t ovMu=-1;
int8_t ovW=0;
int8_t eOrd=-1;
int8_t theta=-1;
int nStar=0;
int8_t admFifo=0;
};
static Plan curPlan{PM_AUTO,1,1,4};
static int PLAN2=1;
static int ENG=1;
#define FGN 30
static const int fGrid[FGN]={1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,
24,32,48,64,96,128,192,256,384,512,768,1024,1536,2048};
struct FEnt{ int G,W; int8_t mu; u8 bneck; float rate; };
static FEnt fTab[FGN];
static double fCeil[FGN];
static u8 fBuilt=0;
static double wireMs=0.0;
static ll gNStar=1;
struct BM{ double rate,beat,RT,M; int W; u8 bneck; };
static BM beatModel(double N, double G, int mu){
BM o{};
if(G>N) G=N;
double m=ceil(N/(G*(double)K));
double M=min(N,m*(double)K);
double kU=ceil(M/max(1.0,m));
double e = mu ? kU*(S_cost+td(3,(ll)m))+S_cost+td(5,(ll)M)
: 2.0*S_cost+td(3,(ll)M)+td(5,(ll)M);
double up=kU*lat+M*wireMs, dn=kU*lat+M*wireMs;
double cl=S_cost+td(4,(ll)m);
double beat=max(max(e,cl),max(up,dn));
double RT = mu ? S_cost+td(3,(ll)m)+(lat+m*wireMs)+S_cost+td(4,(ll)m)
+(lat+m*wireMs)+S_cost+td(5,(ll)M)
: S_cost+td(3,(ll)M)+up+S_cost+td(4,(ll)m)
+dn+S_cost+td(5,(ll)M);
o.W=(int)min(8.0,max(1.0,ceil(RT/max(1e-9,beat))));
double per=max(beat,RT/G);
o.rate=M/max(1e-9,per); o.beat=beat; o.RT=RT; o.M=M;
o.bneck = beat==e?1:(beat==cl?2:3);
return o;
}
static const FEnt& lookupF(ll pool){
int i=0; while(i<FGN-1 && (ll)fGrid[i+1]<=pool) i++;
if(i<FGN-1 && pool-(ll)fGrid[i] > (ll)fGrid[i+1]-pool) i++;
return fTab[i];
}
struct Act { u8 step; int8_t k; int rid, ls, le, gofs, glen; };
static int PSPLIT=-1;
static double PSPLIT_A=0.10;
static ll THROT_F=2;
static double THROT_Q=2.0;
static inline double remWork(Sim& s, int rid){
return (double)(numLayers-s.nxLs[rid])/(double)numLayers*td(1,s.lin[rid]);
}
static int pickPProc(Sim& s, int k){
auto& q=s.qPProc[k];
size_t bi=0;
for(size_t z=1;z<q.size();z++) if(remWork(s,q[z])<remWork(s,q[bi])) bi=z;
int rid=q[bi]; q.erase(q.begin()+bi); return rid;
}
static int gSplitOv=-1;
static void planPiece(Sim& s, int k, int rid, int& ls, int& le){
ls=s.nxLs[rid]; le=numLayers;
int eff = gSplitOv<0 ? PSPLIT : gSplitOv;
if(eff&&numLayers>1){
bool cont=false;
double rw=remWork(s,rid);
if(s.qDProc[k].empty() && s.nAdm>0 && s.tdrSum>=SLO1*(double)s.nAdm){
auto& q=s.qPProc[k];
for(size_t z=0;z<q.size()&&!cont;z++) if(2.0*remWork(s,q[z])<rw) cont=true;
for(size_t z=0;z<s.upPreQ[k].size()&&!cont;z++)
if(2.0*td(1,s.lin[s.upPreQ[k][z]])<rw) cont=true;
if(!cont && s.ppreRun>=0 && s.rmt[s.ppreRun]==k
&& 2.0*td(1,s.lin[s.ppreRun])<rw) cont=true;
if(!cont && !s.qAdmit.empty()){
int u=(int)s.qAdmit.top().second;
if(2.0*td(1,s.lin[u])<rw) cont=true; }
}
if(cont){
double full=td(1,s.lin[rid]);
ll pieces=(ll)floor(PSPLIT_A*full/max(1e-9,S_cost));
if(pieces<1)pieces=1; if(pieces>numLayers)pieces=numLayers;
int chunk=(int)((numLayers+pieces-1)/pieces); if(chunk<1)chunk=1;
if(ls+chunk<numLayers){ le=ls+chunk; PROBE(PR_SPLIT_CUT); }
}
}
}
static void engPolicy(Sim& s, const Plan& P, double t, bool force, vector<Act>& out){
PROBE(PR_ENG_FRAME);
ll pool=s.nAdm-s.nFin; if(pool<1) pool=1;
ll waitT=0; for(int k=0;k<K;k++) waitT+=s.wRdy[k];
ll committed=pool-waitT; if(committed<0) committed=0;
u8 bneck0 = P.ovM>0 ? 0 : lookupF(pool).bneck;
int theta = P.ovM>0 ? 0 : (P.theta>=0 ? (int)P.theta : (wTp>=0.7 ? (bneck0==1?2:0) : 1));
ll nStar = theta==1 ? (P.nStar>0?(ll)P.nStar:gNStar) : (ll)1<<40;
bool backlog = !s.qAdmit.empty() || s.prefillInflight()>0;
bool defHold = theta==2 && backlog && !force;
ll slots;
if(force) slots=(ll)1<<40;
else if(theta==1){ slots=nStar-committed; if(slots<0) slots=0; }
else if(defHold){
slots=0;
if(s.toks==0 && committed==0 && waitT>0){ slots=min((ll)4,(ll)K); PROBE(PR_CANARY); }
else PROBE(PR_DEFER);
} else slots=(ll)1<<40;
ll nEff = theta==1 ? min(pool,max(committed+slots,(ll)1))
: (theta==2 ? max(committed,(ll)1) : pool);
int G,W; int8_t mu; u8 bneck;
if(P.ovM>0){ G=P.ovM; mu=P.ovMu<0?(int8_t)0:P.ovMu; W=P.ovW>0?(int)P.ovW:2; bneck=0; }
else { const FEnt& f=lookupF(nEff); G=f.G; W=f.W; mu=f.mu; bneck=f.bneck;
if(P.ovW>0) W=(int)P.ovW; if(P.ovMu>=0) mu=P.ovMu; }
if(G<1) G=1;
int eOrd = P.eOrd>=0 ? (int)P.eOrd : 0;
int allocW[8]; int mK[8]; ll Meff=0; ll sl=slots;
for(int k=0;k<K;k++){
allocW[k]=(int)min((ll)s.wRdy[k],sl); sl-=allocW[k];
ll cm=(ll)s.actN[k]-(ll)s.wRdy[k]+(ll)allocW[k];
mK[k]=(int)((cm+G-1)/G);
Meff+=min((ll)mK[k],cm);
}
if(Meff<1) Meff=1;
if(!s.busyE){
ll upSeg=s.stCnt[R_PPRE_RUN]+s.stCnt[R_UP_PRE];
bool thrArmed = wTp<0.7 && s.nAdm>0
&& s.tdrSum>THROT_Q*SLO1*(double)s.nAdm
&& s.tdrSum-SLO1*(double)s.nAdm < distBase*SLO1*(double)s.nAdm;
ll thrFv = P.thrF ? (ll)P.thrF : THROT_F;
bool thrGate = thrArmed && upSeg>=thrFv && !force;
ll inboundM=s.stCnt[R_UP_DEC]+s.stCnt[R_DPROC_RDY]+s.stCnt[R_DPROC_RUN]+s.stCnt[R_DOWN_DEC];
ll qdp=(ll)s.qDPost.size();
ll immM=s.stCnt[R_DOWN_DEC]+(bneck==2?0:s.stCnt[R_DPROC_RUN]);
ll dtgt = mu==1 ? 1 : min(Meff,qdp+immM); if(dtgt<1)dtgt=1;
int take[8]; ll takeT=0; bool anyFull=false;
for(int k=0;k<K;k++){
ll m=(ll)mK[k];
ll elig=(ll)(s.dRdy[k]-s.wRdy[k])+(ll)allocW[k];
ll cap=(ll)W*m-(ll)s.dInfl[k]; if(cap<0)cap=0;
ll tk=elig; if(tk>m)tk=m; if(tk>cap)tk=cap;
if(force) tk=(ll)s.dRdy[k];
take[k]=(int)tk; takeT+=tk;
if(tk>0&&(tk>=m || (elig==(ll)s.actN[k]&&s.loadN[k]==s.actN[k]))) anyFull=true;
}
bool canDPre = takeT>0 && (anyFull||force);
bool canDPost = qdp>0 && (qdp>=dtgt||force);
static const int ord0[4]={0,1,2,3}, ord1[4]={0,2,3,1};
for(int pass=0;pass<2&&!s.busyE;pass++){
if(pass==1){
if(!(bneck==1||s.inFlight()==0)) break;
canDPre = takeT>0 && qdp==0 && inboundM==0;
canDPost = qdp>0 && inboundM==0;
if(!canDPre&&!canDPost) break;
}
for(int oi=0;oi<4&&!s.busyE;oi++){
int op = eOrd? ord1[oi]:ord0[oi];
if(op==0){
if(!s.qPPost.empty()){
int rid=s.qPPost.front(); s.qPPost.erase(s.qPPost.begin());
Act a{}; a.step=T_PPOST; a.k=s.rmt[rid]; a.rid=rid; out.push_back(a); s.busyE=1; }
} else if(op==1){
int rid=-1;
if(P.admFifo){
while(s.admCur<(int)s.qArr.size()&&s.st[s.qArr[s.admCur]]!=R_ARRIVED) s.admCur++;
if(s.admCur<(int)s.qArr.size()) rid=s.qArr[s.admCur];
} else {
while(!s.qAdmit.empty()&&s.st[(int)s.qAdmit.top().second]!=R_ARRIVED) s.qAdmit.pop();
if(!s.qAdmit.empty()) rid=(int)s.qAdmit.top().second;
}
if(rid>=0&&!thrGate){
if(P.admFifo) s.admCur++; else s.qAdmit.pop();
double hzm = hazL.empty()? 8.0 : min(64.0,hazSum/(double)hazL.size());
double dc = td(4,1)*hzm;
bool anyOpen=false; for(int i=0;i<K;i++) if(s.loadN[i]>0){ anyOpen=true; break; }
double openPen = anyOpen ? 2.0*lat*hzm : 0.0;
int b=0; double jb=s.loadW[0]+dc*(double)s.loadN[0]+(s.loadN[0]==0?openPen:0.0);
for(int i=1;i<K;i++){
double j=s.loadW[i]+dc*(double)s.loadN[i]+(s.loadN[i]==0?openPen:0.0);
if(j<jb-1e-12||(fabs(j-jb)<=1e-12&&s.loadN[i]<s.loadN[b])){ b=i; jb=j; } }
Act a{}; a.step=T_PPRE; a.k=(int8_t)b; a.rid=rid; out.push_back(a); s.busyE=1;
} else if(thrArmed) PROBE(PR_THR_HOLD);
} else if(op==2){
if(canDPost){
int glen=(int)s.qDPost.size(); int gofs=(int)arena.size();
for(int r:s.qDPost) arena.push_back(r);
s.qDPost.clear();
Act a{}; a.step=T_DPOST; a.k=-1; a.gofs=gofs; a.glen=glen; out.push_back(a); s.busyE=1; }
} else {
if(canDPre){
int tk2[8], al2[8]; ll tot=0;
if(mu==1&&!force){
int kk=-1; for(int k=0;k<K;k++){ tk2[k]=0; al2[k]=0;
if(take[k]>0&&(kk<0||take[k]>take[kk])) kk=k; }
if(kk>=0){ tk2[kk]=take[kk]; al2[kk]=allocW[kk]; tot=take[kk]; }
} else { for(int k=0;k<K;k++){ tk2[k]=take[k]; al2[k]=force?take[k]:allocW[k]; tot+=take[k]; } }
if(tot>0){
int gofs=(int)arena.size(); int used=0;
static vector<int> keep2; keep2.clear();
for(int r:s.qDPre){ int rr=s.rmt[r];
bool ok = rr>=0&&tk2[rr]>0;
if(ok&&s.itr[r]==0){ if(al2[rr]>0) al2[rr]--; else ok=false; }
if(ok){ tk2[rr]--; s.dqTake(r); arena.push_back(r); used++; }
else keep2.push_back(r); }
s.qDPre.swap(keep2);
if(used>0){ Act a{}; a.step=T_DPRE; a.k=-1; a.gofs=gofs; a.glen=used;
out.push_back(a); s.busyE=1; }
}
}
}
}
}
}
for(int k=0;k<K;k++){
if(s.busyC[k]) continue;
if(!s.qPProc[k].empty()){
int rid=pickPProc(s,k);
int ls,le; planPiece(s,k,rid,ls,le);
Act a{}; a.step=T_PPROC; a.k=(int8_t)k; a.rid=rid; a.ls=ls; a.le=le; out.push_back(a); s.busyC[k]=1;
} else if(!s.qDProc[k].empty()){
int gl=(int)s.qDProc[k].size(); if(gl>mK[k]&&!force) gl=mK[k];
if(gl<1) gl=1;
int gofs=(int)arena.size();
for(int z=0;z<gl;z++) arena.push_back(s.qDProc[k][z]);
s.qDProc[k].erase(s.qDProc[k].begin(),s.qDProc[k].begin()+gl);
Act a{}; a.step=T_DPROC; a.k=(int8_t)k; a.gofs=gofs; a.glen=gl; out.push_back(a); s.busyC[k]=1;
}
}
}
static void policy(Sim& s, const Plan& P, double t, bool force, vector<Act>& out){
out.clear();
gSplitOv=P.split;
if(P.mode==PM_ENG){ engPolicy(s,P,t,force,out); return; }
s.meters(t);
{ double lk=max(s.occUp,s.occDn), other=max(s.occE,s.occC);
if(s.bneck==3&&s.latShare>=0.50&&lk>=other) s.linkBound=1;
else if(lk<other-0.15||s.latShare<0.30) s.linkBound=0; }
if(!s.busyE){
planWM(s);
ll pool=max(1LL,s.nAdm-s.nFin);
ll joinable=s.stCnt[R_ARRIVED]+s.stCnt[R_PPRE_RUN]+s.stCnt[R_UP_PRE]
+s.stCnt[R_PPROC_RDY]+s.stCnt[R_PPROC_RUN]+s.stCnt[R_DOWN_PRE]
+s.stCnt[R_PPOST_RDY]+s.stCnt[R_PPOST_RUN]
+s.stCnt[R_UP_DEC]+s.stCnt[R_DPROC_RDY]+s.stCnt[R_DPROC_RUN]
+s.stCnt[R_DOWN_DEC]+s.stCnt[R_DPOST_RDY]+s.stCnt[R_DPOST_RUN];
ll pfIn=s.prefillInflight()-s.stCnt[R_ARRIVED];
ll inbound=s.stCnt[R_DPROC_RUN]+s.stCnt[R_DOWN_DEC];
bool holdDPre=false;
ll qdp=(ll)s.qDPre.size();
if(s.linkBound && joinable>0 && s.occE+0.05<s.occMax){
ll kn=kneeSize(s,pool);
if(qdp<kn && linkGainOK(qdp,kn)){ holdDPre=true; PROBE(PR_ACOAL_HOLD); } }
ll upSeg=s.stCnt[R_PPRE_RUN]+s.stCnt[R_UP_PRE];
bool thrArmed = wTp<0.7 && s.nAdm>0
&& s.tdrSum>THROT_Q*SLO1*(double)s.nAdm
&& s.tdrSum-SLO1*(double)s.nAdm < distBase*SLO1*(double)s.nAdm;
ll thrF = P.thrF ? (ll)P.thrF : THROT_F;
bool thrGate = thrArmed && upSeg>=thrF;
bool pgFired=false;
if(s.stCnt[R_UP_PRE]>0 && !s.qDPre.empty() && (thrArmed||wC>=0.6)){
bool pgHold=thrArmed;
if(!pgHold){
if(s.pg2Since<0) s.pg2Since=t;
pgHold=(s.gapExposed==0)||(t-s.pg2Since<0.90*SLO2-s.tpotLive());
}
if(pgHold){ holdDPre=true; pgFired=true; PROBE(PR_PG_HOLD); }
} else s.pg2Since=-1.0;
bool holdDPost = inbound>0 && !s.qDPost.empty();
bool pureDecode = pfIn==0 && s.stCnt[R_ARRIVED]==0
&& s.toks>=8*max(1LL,s.nAdm) && 10*(s.nAdm-s.nFin)>=7*s.planPeakP
&& (s.planAffine==1||K==1);
ll dpostTarget=0;
if(pureDecode){
PROBE(PR_ENG_FRAME);
ll expectedMore=s.stCnt[R_DPRE_RUN]+s.stCnt[R_UP_DEC]+s.stCnt[R_DPROC_RDY]
+s.stCnt[R_DPROC_RUN]+s.stCnt[R_DOWN_DEC];
dpostTarget=min(s.planM,(ll)s.qDPost.size()+expectedMore);
holdDPre=(s.inflW>=s.planW);
bool gateFull=(qdp>=s.planM)&&!holdDPre;
holdDPost=!s.qDPost.empty()&&(ll)s.qDPost.size()<dpostTarget&&gateFull;
}
int fireMode=0; int wavK=-1; ll wavTake=0;
if(P.mode!=PM_AUTO){
pureDecode=false;
ll pool2=max(1LL,s.nAdm-s.nFin);
ll expectedMore=s.stCnt[R_DPRE_RUN]+s.stCnt[R_UP_DEC]+s.stCnt[R_DPROC_RDY]
+s.stCnt[R_DPROC_RUN]+s.stCnt[R_DOWN_DEC];
if(P.mode==PM_GREEDY){ holdDPre=false; holdDPost=false; }
else if(P.mode==PM_BARRIER){
ll tgt = P.frac>=4 ? (ll)4e18 : (pool2*P.frac+3)/4;
holdDPre = joinable>0 && qdp<tgt;
} else if(P.mode==PM_WAVE){
ll W=max(1,P.W), M=max((ll)1,P.M);
int cnt[8]={0};
for(int r:s.qDPre) if(s.rmt[r]>=0&&s.rmt[r]<K) cnt[s.rmt[r]]++;
for(int c=0;c<K;c++)
if(cnt[c]>0&&s.inflWK[c]<W&&cnt[c]>(int)wavTake){ wavK=c; wavTake=cnt[c]; }
if(wavTake>M) wavTake=M;
holdDPre=(wavK<0);
ll dpt=min(M,(ll)s.qDPost.size()+expectedMore);
bool gateFull=(wavK>=0)&&(wavTake>=M);
holdDPost=!s.qDPost.empty()&&(ll)s.qDPost.size()<dpt&&gateFull;
fireMode=1;
} else {
ll W=max(1,P.W), M=max((ll)1,P.M);
holdDPre=(s.inflW>=W);
ll dpt=min(M,(ll)s.qDPost.size()+expectedMore);
bool gateFull=(qdp>=M)&&!holdDPre;
holdDPost=!s.qDPost.empty()&&(ll)s.qDPost.size()<dpt&&gateFull;
fireMode=2;
}
}
if(pgFired) holdDPre=true;
bool anyOther=!s.qPPost.empty()||(!s.qAdmit.empty()&&!thrGate)
||(!s.qDPre.empty()&&!holdDPre);
if(holdDPost&&!anyOther) holdDPost=false;
if(force){ holdDPre=false; holdDPost=false; thrGate=false; }
for(int oi=0;oi<4&&!s.busyE;oi++){
if(oi==0){
if(!s.qPPost.empty()){
int rid=s.qPPost.front(); s.qPPost.erase(s.qPPost.begin());
Act a{}; a.step=T_PPOST; a.k=s.rmt[rid]; a.rid=rid; out.push_back(a); s.busyE=1;
}
} else if(oi==1){
while(!s.qAdmit.empty()&&s.st[(int)s.qAdmit.top().second]!=R_ARRIVED) s.qAdmit.pop();
if(!s.qAdmit.empty()&&!thrGate){
if(thrArmed) PROBE(PR_THR_HOLD);
int rid=(int)s.qAdmit.top().second; s.qAdmit.pop();
int b=0; for(int i=1;i<K;i++) if(s.loadW[i]<s.loadW[b]) b=i;
Act a{}; a.step=T_PPRE; a.k=(int8_t)b; a.rid=rid; out.push_back(a); s.busyE=1;
} else if(thrGate) PROBE(PR_THR_HOLD);
} else if(oi==2){
if(!s.qDPost.empty()&&!holdDPost){
int glen=(int)s.qDPost.size(); int gofs=(int)arena.size();
for(int r:s.qDPost) arena.push_back(r);
s.qDPost.clear();
Act a{}; a.step=T_DPOST; a.k=-1; a.gofs=gofs; a.glen=glen; out.push_back(a); s.busyE=1;
}
} else {
if(!s.qDPre.empty()&&!holdDPre){
if(fireMode==1&&wavK>=0){
int take=(int)max((ll)1,wavTake);
int gofs=(int)arena.size();
s.waveFire(wavK);
int used=0; static vector<int> keepw; keepw.clear();
for(int r:s.qDPre){
if(s.rmt[r]==wavK&&used<take){ s.dqTake(r); arena.push_back(r); s.waveAdd(r); used++; }
else keepw.push_back(r); }
s.qDPre.swap(keepw);
if(used>0){ Act a{}; a.step=T_DPRE; a.k=-1; a.gofs=gofs; a.glen=used; out.push_back(a); s.busyE=1; }
} else if(fireMode==2){
int take=(int)min((ll)s.qDPre.size(),max((ll)1,P.M));
int gofs=(int)arena.size();
s.waveFire(-1);
for(int z=0;z<take;z++){ int r=s.qDPre[z]; s.dqTake(r); arena.push_back(r); s.waveAdd(r); }
s.qDPre.erase(s.qDPre.begin(),s.qDPre.begin()+take);
Act a{}; a.step=T_DPRE; a.k=-1; a.gofs=gofs; a.glen=take; out.push_back(a); s.busyE=1;
} else if(pureDecode&&s.planAffine){
int cnt[8]={0};
for(int r:s.qDPre) if(s.rmt[r]>=0) cnt[s.rmt[r]]++;
int bc=0; for(int c=1;c<K;c++) if(cnt[c]>cnt[bc]) bc=c;
int take=(int)min((ll)cnt[bc],max(1LL,s.planM));
if(take>0){
int gofs=(int)arena.size();
s.waveFire(bc);
int used=0; static vector<int> keep; keep.clear();
for(int r:s.qDPre){
if(s.rmt[r]==bc&&used<take){ s.dqTake(r); arena.push_back(r); s.waveAdd(r); used++; }
else keep.push_back(r); }
s.qDPre.swap(keep);
Act a{}; a.step=T_DPRE; a.k=-1; a.gofs=gofs; a.glen=used; out.push_back(a); s.busyE=1;
}
} else {
int take=(int)s.qDPre.size();
if(pureDecode) take=(int)min((ll)take,max(1LL,s.planM));
int gofs=(int)arena.size();
s.waveFire(-1);
for(int z=0;z<take;z++){ int r=s.qDPre[z]; s.dqTake(r); arena.push_back(r); s.waveAdd(r); }
s.qDPre.erase(s.qDPre.begin(),s.qDPre.begin()+take);
Act a{}; a.step=T_DPRE; a.k=-1; a.gofs=gofs; a.glen=take; out.push_back(a); s.busyE=1;
}
}
}
}
}
for(int k=0;k<K;k++){
if(s.busyC[k]) continue;
if(!s.qPProc[k].empty()){
int rid=pickPProc(s,k);
int ls,le; planPiece(s,k,rid,ls,le);
Act a{}; a.step=T_PPROC; a.k=(int8_t)k; a.rid=rid; a.ls=ls; a.le=le; out.push_back(a); s.busyC[k]=1;
} else if(!s.qDProc[k].empty()){
int glen=(int)s.qDProc[k].size(); int gofs=(int)arena.size();
for(int r:s.qDProc[k]) arena.push_back(r);
s.qDProc[k].clear();
Act a{}; a.step=T_DPROC; a.k=(int8_t)k; a.gofs=gofs; a.glen=glen; out.push_back(a); s.busyC[k]=1;
}
}
}
static void traceFrame(double t, vector<Act>& acts){
if(!traceF) return;
fprintf(traceF,"F %.9f |",t);
for(auto& a:acts){
fprintf(traceF," [%d k%d",a.step,(int)a.k);
if(a.step<=T_PPOST) fprintf(traceF," r%d",a.rid);
if(a.step==T_PPROC) fprintf(traceF," %d-%d",a.ls,a.le);
if(a.step>=T_DPRE&&a.step!=T_PPOST){ fprintf(traceF," g");
for(int i=0;i<a.glen;i++) fprintf(traceF,",%d",arena[a.gofs+i]); }
fprintf(traceF,"]");
}
fprintf(traceF,"\n");
}
struct Metrics { double score,tp,tdr,tpot,dist,span,mksp,ncomp; ll frames; };
static Metrics simScore(Sim& s){
Metrics m{};
double span=s.lastTok-s.firstArr;
double tp = span>0 ? (double)s.toks/span : 1e18;
double tdr=s.tdrSum/(double)max(1,s.R);
double sg=0; ll ng=0;
for(int r=0;r<s.R;r++) if(s.itr[r]>=1){ sg+=s.tokL[r]-s.tok1[r]; ng+=s.itr[r]-1; }
double tpot=ng? sg/(double)ng : 0.0;
double ex1=max(0.0,(tdr-SLO1)/SLO1), ex2=max(0.0,(tpot-SLO2)/SLO2);
double dist=sqrt(ex1*ex1+ex2*ex2);
double ctp=(tpUB>tpBase)?max(0.0,min(1.0,(tp-tpBase)/(tpUB-tpBase))):(tp>tpBase?1.0:0.0);
double cc=distBase>0?max(0.0,1.0-dist/distBase):(dist==0.0?1.0:0.0);
m.score=1000.0*(wTp*ctp+wC*cc);
m.tp=tp; m.tdr=tdr; m.tpot=tpot; m.dist=dist; m.span=span; m.mksp=s.lastTok; m.ncomp=cc;
return m;
}
static int runSim(Sim& s, const Plan& P, ll maxEvents, double tEntry=-1.0){
static vector<Act> acts;
static vector<Ev> batch;
ll nev=0;
if(tEntry>=0.0){
policy(s,P,tEntry,false,acts);
if(acts.empty() && s.nFin<s.nArr && s.inFlight()==0 && s.hp.empty()){
policy(s,P,tEntry,true,acts);
if(acts.empty()) return 0;
}
for(auto& a:acts) s.startTask(a.step,a.k,a.rid,a.ls,a.le,a.gofs,a.glen,tEntry);
}
while(!s.hp.empty()){
if(s.pendARR==0 && s.nArr>0 && s.nFin==s.nArr) break;
if(s.tokStop && s.toks>=s.tokStop) return 1;
double t=s.hp.front().t;
batch.clear();
while(!s.hp.empty()&&s.hp.front().t==t){
pop_heap(s.hp.begin(),s.hp.end(),EvCmp()); batch.push_back(s.hp.back()); s.hp.pop_back(); }
for(auto& e:batch){ s.applyEv(e,nullptr); if(++nev>maxEvents) return 0; }
policy(s,P,t,false,acts);
if(acts.empty() && s.nFin<s.nArr && s.inFlight()==0 && s.hp.empty()){
policy(s,P,t,true,acts);
if(acts.empty()) return 0;
PROBE(PR_FORCE_FIRE);
}
traceFrame(t,acts);
for(auto& a:acts) s.startTask(a.step,a.k,a.rid,a.ls,a.le,a.gofs,a.glen,t);
}
return (s.pendARR==0 && s.nFin==s.nArr) ? 1 : 0;
}
static double microRate(ll N, int G, int mu, int W){
Sim w; w.predict=1; w.isLive=0;
ll M=(N+G-1)/G;
ll T=34*M; if(T<64)T=64; if(T>20000)T=20000;
int lo=(int)min((ll)512, T/N+3);
w.ensure((int)N-1);
for(int r=0;r<(int)N;r++){ int k=r%K;
w.lin[r]=1; w.rmt[r]=(int8_t)k; w.arrT[r]=0.0;
w.setSt(r,R_DPRE_RDY); w.dqPut(r);
w.lout[r]=(int16_t)lo; w.actAdd(k); w.loadN[k]++;
}
w.nArr=N; w.nAdm=N; w.haveArr=1; w.firstArr=0.0; w.lastArrT=0.0;
w.tokA=T/10; w.tokB=T-T/10; w.tokStop=w.tokB;
Plan p{}; p.mode=PM_ENG; p.ovM=G; p.ovMu=(int8_t)mu; p.ovW=(int8_t)W; p.split=0;
size_t wm=arena.size();
FILE* tf=traceF; traceF=nullptr;
runSim(w,p,(ll)500000,0.0);
traceF=tf; arena.resize(wm);
if(w.tA<0.0||w.tB<=w.tA) return 0.0;
return (double)(w.tokB-w.tokA)/(w.tB-w.tA);
}
static void buildFN(){
wireMs=8.0*bpt/(bwGbps*1e6);
static const int gGrid[12]={1,2,3,4,5,6,8,10,12,16,24,32};
struct C{ int G,mu,W; double rate; u8 bneck; };
static vector<C> cs;
for(int i=0;i<FGN;i++){
ll N=fGrid[i];
cs.clear();
for(int gi=0;gi<12;gi++){
int G=gGrid[gi]; if((ll)G>N) break;
for(int mu=0;mu<(K>1?2:1);mu++){
BM b=beatModel((double)N,(double)G,mu);
cs.push_back({G,mu,b.W,b.rate,b.bneck});
}
}
sort(cs.begin(),cs.end(),[](const C&a,const C&b){
if(a.rate!=b.rate) return a.rate>b.rate;
if(a.G!=b.G) return a.G<b.G; return a.mu<b.mu; });
double best=-1.0; FEnt fe{1,1,0,1,0.0f};
int tried=0;
for(size_t ci=0;ci<cs.size()&&tried<4;ci++){
if(ci>0&&cs[ci].G==cs[ci-1].G&&cs[ci].mu==cs[ci-1].mu) continue;
tried++;
for(int dw=0;dw<2;dw++){
int Wt=cs[ci].W+dw; if(Wt>8) break;
double r=microRate(N,cs[ci].G,cs[ci].mu,Wt);
if(getenv("FDBG")) fprintf(stderr,"FDBG N=%lld cand G=%d mu=%d W=%d model=%.6g meas=%.6g\n",
N,cs[ci].G,cs[ci].mu,Wt,cs[ci].rate,r);
if(r>best){ best=r;
fe.G=cs[ci].G; fe.W=Wt; fe.mu=(int8_t)cs[ci].mu; fe.bneck=cs[ci].bneck;
fe.rate=(float)r; }
}
}
fTab[i]=fe; fCeil[i]=best;
}
gNStar=1;
for(int i=0;i<FGN;i++){
double per=(double)fGrid[i]/max(1e-12,(double)fTab[i].rate);
if(per<=SLO2 && (ll)fGrid[i]>gNStar) gNStar=fGrid[i];
}
fBuilt=1;
if(const char* e=getenv("FTEST")){
const char* p=e;
int N2,G2,mu2,W2;
while(sscanf(p,"%d,%d,%d,%d",&N2,&G2,&mu2,&W2)==4){
fprintf(stderr,"FTEST N=%d G=%d mu=%d W=%d rate=%.6g model=%.6g\n",
N2,G2,mu2,W2,microRate(N2,G2,mu2,W2),beatModel(N2,G2,mu2).rate);
p=strchr(p,';'); if(!p) break; p++;
}
}
if(getenv("FDUMP")){
for(int i=0;i<FGN;i++)
fprintf(stderr,"FN N=%d G=%d W=%d mu=%d bneck=%d rate=%.6g period=%.6g\n",
fGrid[i],fTab[i].G,fTab[i].W,(int)fTab[i].mu,(int)fTab[i].bneck,
(double)fTab[i].rate,fGrid[i]/max(1e-12,(double)fTab[i].rate));
}
}
struct Obs { u8 kind, step, mark; int srv, rem, rid, ls, le, m; double dur; ll size; int gofs, glen; };
static u8 oracleAlive=1;
static ll orMismatch=0;
static inline double tolT(double t){ return 1e-6+1e-9*fabs(t); }
static void oracleDead(const char* why, double t){
if(!oracleAlive) return;
oracleAlive=0; PROBE(PR_OR_DEAD); orMismatch++;
if(getenv("DBG")) fprintf(stderr,"ORACLE DEAD t=%.9f: %s\n",t,why);
}
static bool matchEv(const Ev& p, const Obs& o){
if(p.kind!=o.kind) return false;
if(o.kind==EV_TDN){
if(p.step!=o.step) return false;
if(o.step==T_PPRE||o.step==T_PPOST){
if(p.rid!=o.rid||p.rem!=o.rem||o.srv!=-1) return false; }
else if(o.step==T_PPROC){
if(p.rid!=o.rid||p.ls!=o.ls||p.le!=o.le||o.srv!=o.rem) return false;
}
else {
if(o.step==T_DPROC&&(o.srv!=o.rem||p.rem!=o.rem)) return false;
if((o.step==T_DPRE||o.step==T_DPOST)&&o.srv!=-1) return false;
if(p.glen!=o.m) return false;
for(int i=0;i<p.glen;i++) if(arena[p.gofs+i]!=arena[o.gofs+i]) return false; }
if(fabs(p.dur-o.dur)>tolT(o.dur)) return false;
} else {
if(p.step!=o.step||p.mark!=o.mark||p.rem!=o.rem) return false;
if((ll)p.le*(ll)bpt!=o.size) return false;
if(p.glen!=o.m) return false;
for(int i=0;i<p.glen;i++) if(arena[p.gofs+i]!=arena[o.gofs+i]) return false;
}
return true;
}
static void probeDump(){
if(!getenv("PROBE")) return;
FILE* f=stderr;
const char* po=getenv("PROBE_OUT");
if(po){ FILE* g=fopen(po,"w"); if(g) f=g; }
for(int i=0;i<PR_N;i++) fprintf(f,"PROBE_P\t%s\t%lld\n",prName[i],prHit[i]);
fprintf(f,"TRACE_HASH\t%016llx\n",traceHash);
fprintf(f,"ORACLE\t%s\t%lld\n",oracleAlive?"alive":"dead",orMismatch);
}
static Sim live;
static vector<int> gateStamp; static int gateV=0;
static bool legalAct(Sim& s, const Act& a){
gateV++;
if((int)gateStamp.size()<s.R) gateStamp.resize(s.R+256,0);
switch(a.step){
case T_PPRE:
return a.rid>=0&&a.rid<s.R&&s.st[a.rid]==R_ARRIVED&&a.k>=0&&a.k<K;
case T_PPROC:
return a.rid>=0&&a.rid<s.R&&s.st[a.rid]==R_PPROC_RDY&&a.k==s.rmt[a.rid]
&&a.ls==s.nxLs[a.rid]&&0<=a.ls&&a.ls<a.le&&a.le<=numLayers;
case T_PPOST:
return a.rid>=0&&a.rid<s.R&&s.st[a.rid]==R_PPOST_RDY&&a.k==s.rmt[a.rid];
case T_DPRE: case T_DPROC: case T_DPOST: {
if(a.glen<1) return false;
u8 need = a.step==T_DPRE?R_DPRE_RDY:(a.step==T_DPROC?R_DPROC_RDY:R_DPOST_RDY);
for(int i=0;i<a.glen;i++){ int r=arena[a.gofs+i];
if(r<0||r>=s.R||s.st[r]!=need) return false;
if(a.step==T_DPROC&&s.rmt[r]!=a.k) return false;
if(gateStamp[r]==gateV) return false;
gateStamp[r]=gateV; }
return true; }
}
return false;
}
static void restitute(Sim& s, const Act& a){
switch(a.step){
case T_PPRE: s.qAdmit.push({pathCost((double)s.lin[a.rid]),(ll)a.rid}); s.admCur=0; s.busyE=0; break;
case T_PPROC: if(a.k>=0&&a.k<K){ s.qPProc[a.k].push_back(a.rid); s.busyC[a.k]=0; } break;
case T_PPOST: s.qPPost.push_back(a.rid); s.busyE=0; break;
case T_DPRE: for(int i=0;i<a.glen;i++) s.dqPut(arena[a.gofs+i]); s.busyE=0; break;
case T_DPROC: if(a.k>=0&&a.k<K){ for(int i=0;i<a.glen;i++) s.qDProc[a.k].push_back(arena[a.gofs+i]); s.busyC[a.k]=0; } break;
case T_DPOST: for(int i=0;i<a.glen;i++) s.qDPost.push_back(arena[a.gofs+i]); s.busyE=0; break;
}
}
static void emitActs(vector<Act>& acts, double t){
static string body; body.clear();
swap(obuf,body);
int n=0;
size_t w=0;
for(size_t i=0;i<acts.size();i++){
if(legalAct(live,acts[i])) acts[w++]=acts[i];
else { PROBE(PR_GATE_DROP); restitute(live,acts[i]); }
}
acts.resize(w);
for(auto& a:acts){
switch(a.step){
case T_PPRE: OLIT("E P PRE "); oInt(a.k); obuf.push_back(' '); oInt(a.rid); break;
case T_PPROC: obuf.push_back('C'); oInt(a.k); OLIT(" P PROC "); oInt(a.ls);
obuf.push_back(' '); oInt(a.le); obuf.push_back(' '); oInt(a.k); obuf.push_back(' '); oInt(a.rid); break;
case T_PPOST: OLIT("E P POST "); oInt(a.k); obuf.push_back(' '); oInt(a.rid); break;
case T_DPRE: OLIT("E D PRE -1 "); oInt(a.glen);
for(int i=0;i<a.glen;i++){ obuf.push_back(' '); oInt(arena[a.gofs+i]); } break;
case T_DPROC: obuf.push_back('C'); oInt(a.k); OLIT(" D PROC "); oInt(a.k);
obuf.push_back(' '); oInt(a.glen);
for(int i=0;i<a.glen;i++){ obuf.push_back(' '); oInt(arena[a.gofs+i]); } break;
case T_DPOST: OLIT("E D POST -1 "); oInt(a.glen);
for(int i=0;i<a.glen;i++){ obuf.push_back(' '); oInt(arena[a.gofs+i]); } break;
}
obuf.push_back('\n'); n++;
}
swap(obuf,body);
oInt(n); obuf.push_back('\n'); obuf.append(body);
flushOut();
for(auto& a:acts) live.startTask(a.step,a.k,a.rid,a.ls,a.le,a.gofs,a.glen,t);
}
static double planSpent=0.0;
static u8 planOff=0;
static chrono::steady_clock::time_point t0Clock;
static double nowSec(){ return chrono::duration<double>(chrono::steady_clock::now()-t0Clock).count(); }
static ll lastPlanFrame=-(1LL<<60), lastPlanFin=-1, lastPlanPool=-1; static u8 hadPrefill=0;
static ll lastPlanArr=-1, lastEndgFrame=-(1LL<<60);
static int lamEst=-1;
static double refTdrLast=0;
static double refTpAt(ll lam){
double loop1=3.0*S_cost+td(3,1)+td(4,1)+td(5,1)+2.0*X(1.0);
double t=0.0,last=0.0,tdrS=0.0;
for(int r=0;r<live.nArr;r++){
if(live.arrT[r]>t) t=live.arrT[r];
int li=live.lin[r];
t+=3.0*S_cost+td(0,li)+td(1,li)+td(2,li)+2.0*X((double)li);
tdrS+=t-live.arrT[r];
t+=(double)lam*loop1;
last=t;
}
refTdrLast=tdrS/(double)max((ll)1,live.nArr);
double span=last-live.firstArr;
return span>0 ? (double)(live.nArr*lam)/span : 0.0;
}
static bool mixOK(){
double pfMean=live.pfSum/(double)live.nArr;
if(fabs(pfMean-SLO1)<=0.05*SLO1) return true;
refTpAt(1);
return fabs(refTdrLast-SLO1)<=0.05*SLO1;
}
static void calibLambda(){
lamEst=-1;
if(live.nArr<8||tpBase<=0) return;
if(!mixOK()){ if(getenv("DBG")) fprintf(stderr,"LAM mixfail pf=%.4g refTdr=%.4g SLO1=%.4g\n",
live.pfSum/(double)live.nArr,refTdrLast,SLO1); return; }
if(refTpAt(1)>=tpBase){ lamEst=1; return; }
if(refTpAt(512)<=tpBase){ lamEst=512; return; }
ll lo=1,hi=512;
while(hi-lo>1){ ll md=(lo+hi)/2; (refTpAt(md)<tpBase?lo:hi)=md; }
lamEst=(int)(fabs(refTpAt(lo)-tpBase)<fabs(refTpAt(hi)-tpBase)?lo:hi);
if(getenv("DBG")){ static int once=0; if(once<3){ once++;
fprintf(stderr,"LAM est=%d nArr=%lld\n",lamEst,live.nArr); } }
}
static ll frameNo=0;
static vector<Ev>* dueRef=nullptr;
static double rollT=-1.0;
static inline double ridQ(int r){
unsigned long long h=(unsigned long long)(r+1)*0x9E3779B97F4A7C15ULL;
h^=h>>33; h*=0xFF51AFD7ED558CCDULL; h^=h>>33;
return 0.06+0.88*((double)(h>>11)/9007199254740992.0);
}
static Metrics rollScore(const Plan& P, double q, int dflt, bool cont=false){
Sim w = live;
w.isLive=0; w.loutTrue=nullptr; w.predict=1;
if(dueRef) for(const Ev& d : *dueRef) w.pushEv(d);
bool usePrior = (ll)hazL.size()<8 && lamEst>0;
for(int r=0;r<w.R;r++)
if(w.st[r]!=R_DONE && w.lout[r]<0){
double qr = q<0.0 ? ridQ(r) : q;
int lo2;
if(usePrior){
double v=(double)lamEst*(-log(1.0-min(0.98,qr))/0.6931471805599453);
lo2=(int)w.itr[r]+max(1,(int)llround(v));
} else lo2=(int)w.itr[r]+resid(w.itr[r],qr,dflt);
w.lout[r]=(int16_t)min(512,max((int)w.itr[r]+1,lo2));
}
if(cont && w.nArr>=2 && w.R<1900){
int nw=(int)min((ll)24,max((ll)4,w.nArr/2));
int tail=(int)min((ll)8,w.nArr-1);
double gap=(w.arrT[w.nArr-1]-w.arrT[w.nArr-1-tail])/(double)tail;
if(gap<1e-6) gap=1e-6;
double t0=max(w.arrT[w.nArr-1],rollT);
int R0=w.R;
for(int j=0;j<nw;j++){
int rid=R0+j;
w.ensure(rid);
int src_=(int)((unsigned long long)(rid*2654435761ULL)%(unsigned long long)R0);
Ev e{}; e.t=t0+gap*(double)(j+1); e.kind=EV_ARR; e.rid=rid; e.le=w.lin[src_];
w.lout[rid]=(int16_t)min(512,resid(0,ridQ(rid),dflt));
w.pushEv(e); w.pendARR++;
}
}
size_t wm=arena.size();
FILE* tf=traceF; traceF=nullptr;
int ok=runSim(w,P,(ll)2500000,rollT);
traceF=tf;
arena.resize(wm);
PROBE(PR_ROLLOUT);
Metrics m{};
if(!ok){ m.score=-1.0; m.ncomp=-1.0; return m; }
m=simScore(w);
return m;
}
static void planEpoch(double tEx, bool endg=false){
rollT=tEx;
PROBE(PR_PLAN_EPOCH);
double eT0=nowSec();
planWM(live);
kmBuild(live.itr,live.st,live.R);
if((ll)hazL.size()<8) calibLambda();
ll W=live.planW, M=live.planM;
static vector<Plan> menu; menu.clear();
menu.push_back(curPlan);
auto addC=[&](Plan c){
for(auto& m2:menu)
if(m2.mode==c.mode&&m2.W==c.W&&m2.M==c.M&&m2.frac==c.frac
&&m2.split==c.split&&m2.thrF==c.thrF) return;
menu.push_back(c);
};
addC({PM_AUTO,1,1,4});
addC({PM_GREEDY,1,1,4});
addC({PM_BARRIER,1,1,4});
addC({PM_BARRIER,1,1,2});
addC({PM_CROSS,(int)W,M,4});
addC({PM_CROSS,(int)W+1,M,4});
addC({PM_CROSS,(int)max(1LL,W-1),M,4});
addC({PM_CROSS,(int)W,max(1LL,M/2),4});
addC({PM_CROSS,(int)W,M*2,4});
addC({PM_WAVE,(int)max(1LL,W/max(1,K)),max(1LL,M/max(1,K)),4});
addC({PM_WAVE,(int)max(1LL,W),max(1LL,M/max(1,K)),4});
if(curPlan.mode==PM_CROSS||curPlan.mode==PM_WAVE){
Plan c=curPlan; c.W=max(1,curPlan.W-1); addC(c);
c=curPlan; c.W=curPlan.W+1; addC(c);
c=curPlan; c.M=max((ll)1,(curPlan.M*3)/4); addC(c);
c=curPlan; c.M=max((ll)1,(curPlan.M*3)/2); addC(c);
}
if(numLayers>1){ Plan c=curPlan; c.split=PSPLIT?0:1; addC(c); }
if(wC>0.0&&wTp<0.7){ Plan c=curPlan; c.thrF=1; addC(c); c.thrF=6; addC(c); }
if(endg){
for(int w2=1;w2<=4;w2++){
addC({PM_CROSS,w2,max((ll)1,M/2),4});
addC({PM_CROSS,w2,M,4});
addC({PM_CROSS,w2,M*2,4});
}
ll pool=max((ll)1,live.nAdm-live.nFin);
addC({PM_CROSS,1,pool,4});
addC({PM_CROSS,2,(pool+1)/2,4});
}
int dfA=4, dfB=16;
static vector<Metrics> mA; mA.assign(menu.size(),Metrics{});
for(auto& m2:mA) m2.score=-2.0;
for(size_t i=0;i<menu.size();i++) mA[i]=rollScore(menu[i],0.50,dfA);
static vector<size_t> ord; ord.clear();
for(size_t i=0;i<menu.size();i++) if(mA[i].score>-2.0) ord.push_back(i);
sort(ord.begin(),ord.end(),[&](size_t a,size_t b){ return mA[a].score>mA[b].score; });
if(ord.size()>4) ord.resize(4);
bool incIn=false; for(size_t i:ord) if(i==0) incIn=true;
if(!incIn) ord.push_back(0);
double bestScore=-3.0; size_t bestI=0;
double incAvg=-3.0, incMin=-3.0, incNcB=2.0;
static vector<Metrics> mA2, mB; mA2.assign(menu.size(),Metrics{}); mB.assign(menu.size(),Metrics{});
static vector<Metrics> mC; mC.assign(menu.size(),Metrics{});
bool streamDone=false;
if(live.nArr>=4){
double meanGap=(live.lastArrT-live.firstArr)/(double)max((ll)1,live.nArr-1);
if(mixOK() && rollT-live.lastArrT>4.0*meanGap) streamDone=true;
}
for(size_t i:ord){
mA2[i]=rollScore(menu[i],-1.0,dfA);
mB[i]=rollScore(menu[i],0.90,dfB);
mC[i]=rollScore(menu[i],-1.0,dfA,!streamDone);
double avg=(mA[i].score+mA2[i].score+mB[i].score+mC[i].score)/4.0;
double mn=min(mA[i].score,min(mA2[i].score,mB[i].score));
if(mC[i].score<0.0) mn=-1.0;
if(i==0){ incAvg=avg; incMin=mn; incNcB=mB[i].ncomp; }
if(avg>bestScore){ bestScore=avg; bestI=i; }
if(getenv("DBG2")) fprintf(stderr,"CAND mode=%d W=%d M=%lld A=%.2f A2=%.2f B=%.2f C=%.2f\n",
menu[i].mode,menu[i].W,menu[i].M,mA[i].score,mA2[i].score,mB[i].score,mC[i].score);
}
double rho=(double)hazL.size()/(double)max(1LL,(ll)hazL.size()+(live.nArr-live.nFin));
if((ll)hazL.size()<8 && lamEst>0) rho=max(rho,0.35);
double margin=((menu[bestI].mode==PM_AUTO)?1.5:2.0)+40.0*(1.0-rho)*(1.0-rho);
if(menu[bestI].mode==curPlan.mode&&menu[bestI].split==curPlan.split
&&menu[bestI].thrF==curPlan.thrF&&menu[bestI].frac==curPlan.frac)
margin=1.0+10.0*(1.0-rho)*(1.0-rho);
if(endg) margin=min(margin,1.0);
if(bestI!=0 && bestScore>incAvg+margin){
double mn=min(mA[bestI].score,min(mA2[bestI].score,mB[bestI].score));
if(mC[bestI].score<0.0) mn=-1.0;
bool ncOK = (wC<0.5) || (mB[bestI].ncomp>=incNcB-1e-9);
if(mn>=incMin-0.001 && ncOK){
curPlan=menu[bestI]; PROBE(PR_PLAN_SWITCH);
if(getenv("DBG")) fprintf(stderr,"PLAN t=%.3f mode=%d W=%d M=%lld frac=%d avg=%.2f inc=%.2f rho=%.2f\n",
nowSec(),curPlan.mode,curPlan.W,curPlan.M,curPlan.frac,bestScore,incAvg,rho);
}
else if(getenv("DBG")) fprintf(stderr,"BLOCKg mode=%d gain=%.2f margin=%.2f rho=%.2f mn=%.2f incMin=%.2f ncOK=%d\n",
menu[bestI].mode,bestScore-incAvg,margin,rho,mn,incMin,(int)ncOK);
} else if(bestI!=0 && getenv("DBG"))
fprintf(stderr,"BLOCKm mode=%d gain=%.2f margin=%.2f rho=%.2f\n",
menu[bestI].mode,bestScore-incAvg,margin,rho);
planSpent+=nowSec()-eT0;
lastPlanFrame=frameNo; lastPlanFin=live.nFin; lastPlanPool=live.nAdm-live.nFin;
}
static void maybePlan(double tEx){
if(!PLAN2||planOff) return;
if(planSpent>8.0||nowSec()>12.0){ planOff=1; curPlan=Plan{PM_AUTO,1,1,4}; return; }
if(frameNo-lastPlanFrame<256) return;
if((ll)hazL.size()<4){
calibLambda();
if(lamEst<=0||live.toks<16) return;
}
ll pool=live.nAdm-live.nFin;
ll pfIn=live.prefillInflight();
bool trig=false;
if(lastPlanPool<0 && (pool>=4||live.nFin>=3)) trig=true;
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
if(!trig && hazL.size()>=8){
double rho2=(double)hazL.size()/(double)max(1LL,(ll)hazL.size()+(live.nArr-live.nFin));
if(rho2>=0.6 && frameNo-lastEndgFrame>=2048 && pool>=2){
ll rem=0;
for(int r=0;r<live.R;r++) if(live.st[r]!=R_DONE)
rem+=resid(live.itr[r],0.5,8);
if(rem<=2048){ trig=true; endg=true; lastEndgFrame=frameNo; PROBE(PR_ENDGAME); }
}
}
if(trig) planEpoch(tEx,endg);
}
static int PLANE=1;
static inline double effScore(const Metrics& m){
if(m.score<0.0) return -1e18;
if(wTp>=0.99) return -m.mksp;
if(wTp<=0.01) return 1000.0*m.ncomp;
return m.score;
}
static void engPlanEpoch(double tEx, bool endg){
rollT=tEx;
PROBE(PR_PLAN_EPOCH);
double eT0=nowSec();
kmBuild(live.itr,live.st,live.R);
if((ll)hazL.size()<8) calibLambda();
static vector<Plan> menu; menu.clear();
menu.push_back(curPlan);
auto addC=[&](Plan c){
for(auto& m2:menu)
if(m2.mode==c.mode&&m2.theta==c.theta&&m2.nStar==c.nStar&&m2.admFifo==c.admFifo
&&m2.thrF==c.thrF&&m2.split==c.split&&m2.eOrd==c.eOrd&&m2.ovM==c.ovM
&&m2.ovW==c.ovW&&m2.ovMu==c.ovMu) return;
menu.push_back(c);
};
Plan base = curPlan.mode==PM_ENG ? curPlan : Plan{};
base.mode=PM_ENG; base.ovM=0; base.ovW=0; base.ovMu=-1;
addC(base);
for(int th=0;th<=2;th++){ Plan c=base; c.theta=(int8_t)th; addC(c); }
{
Plan c=base; c.theta=1;
ll ctr = base.theta==1&&base.nStar>0 ? (ll)base.nStar : gNStar;
int gi=0; while(gi<FGN-1&&(ll)fGrid[gi]<ctr) gi++;
int cand[5]={gi>2?gi-2:0, gi, gi+2<FGN?gi+2:FGN-1, gi+4<FGN?gi+4:FGN-1, gi+6<FGN?gi+6:FGN-1};
for(int z=0;z<5;z++){ c.nStar=fGrid[cand[z]]; addC(c); }
}
{ Plan c=base; c.admFifo=!base.admFifo; addC(c); }
if(wC>0.0&&wTp<0.7){ Plan c=base; c.thrF=1; addC(c); c.thrF=6; addC(c); }
if(numLayers>1){ Plan c=base; c.split = base.split==0?1:0; addC(c); }
if(wTp>=0.5){ Plan c=base; c.eOrd = base.eOrd==1?(int8_t)0:(int8_t)1; addC(c); }
{ Plan c{}; c.mode=PM_AUTO; c.W=1; c.M=1; c.frac=4; addC(c); }
if(endg){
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
bool incIn=false; for(size_t i:ord) if(i==0) incIn=true;
if(!incIn) ord.push_back(0);
bool streamDone=false;
if(live.nArr>=4){
double meanGap=(live.lastArrT-live.firstArr)/(double)max((ll)1,live.nArr-1);
if(mixOK() && rollT-live.lastArrT>4.0*meanGap) streamDone=true;
}
double bestScore=-1e18; size_t bestI=0;
double incAvg=-1e18, incMin=-1e18, incNcB=2.0;
static vector<Metrics> mA2, mB, mC;
mA2.assign(menu.size(),Metrics{}); mB.assign(menu.size(),Metrics{}); mC.assign(menu.size(),Metrics{});
for(size_t i:ord){
mA2[i]=rollScore(menu[i],-1.0,dfA);
mB[i]=rollScore(menu[i],0.90,dfB);
mC[i]=rollScore(menu[i],-1.0,dfA,!streamDone);
double avg=(effScore(mA[i])+effScore(mA2[i])+effScore(mB[i])+0.5*effScore(mC[i]))/3.5;
double mn=min(effScore(mA[i]),min(effScore(mA2[i]),effScore(mB[i])));
if(mC[i].score<0.0) mn=-1e18;
if(i==0){ incAvg=avg; incMin=mn; incNcB=mB[i].ncomp; }
if(avg>bestScore){ bestScore=avg; bestI=i; }
if(getenv("DBG2")) fprintf(stderr,
"ECAND mode=%d th=%d n*=%d fifo=%d thrF=%d eO=%d ovM=%d A=%.2f A2=%.2f B=%.2f C=%.2f\n",
menu[i].mode,(int)menu[i].theta,menu[i].nStar,(int)menu[i].admFifo,(int)menu[i].thrF,
(int)menu[i].eOrd,menu[i].ovM,effScore(mA[i]),effScore(mA2[i]),effScore(mB[i]),effScore(mC[i]));
}
double margin = wTp>=0.99 ? 0.0005*max(1.0,fabs(incAvg)) : (endg?0.5:1.5);
if(bestI!=0 && bestScore>incAvg+margin){
double mn=min(effScore(mA[bestI]),min(effScore(mA2[bestI]),effScore(mB[bestI])));
if(mC[bestI].score<0.0) mn=-1e18;
auto resTheta=[&](const Plan& p)->int{
if(p.mode!=PM_ENG) return 1;
return p.theta>=0 ? (int)p.theta : (wTp>=0.7?2:1); };
bool thetaRaise = resTheta(menu[bestI]) > resTheta(curPlan);
double tol = thetaRaise ? 0.001 : max(0.001, 0.5*(bestScore-incAvg));
if(mn>=incMin-1e-9*fabs(incMin)-tol){
curPlan=menu[bestI]; PROBE(PR_PLAN_SWITCH);
if(getenv("DBG")) fprintf(stderr,
"EPLAN t=%.3f mode=%d th=%d n*=%d fifo=%d avg=%.2f inc=%.2f\n",
nowSec(),curPlan.mode,(int)curPlan.theta,curPlan.nStar,(int)curPlan.admFifo,bestScore,incAvg);
}
}
planSpent+=nowSec()-eT0;
lastPlanFrame=frameNo; lastPlanFin=live.nFin; lastPlanPool=live.nAdm-live.nFin;
}
static void maybeEngPlan(double tEx){
if(!PLANE||planOff) return;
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
if(!trig && hazL.size()>=8){
double rho2=(double)hazL.size()/(double)max(1LL,(ll)hazL.size()+(live.nArr-live.nFin));
if(rho2>=0.6 && frameNo-lastEndgFrame>=2048 && pool>=2){
ll rem=0;
for(int r=0;r<live.R;r++) if(live.st[r]!=R_DONE)
rem+=resid(live.itr[r],0.5,8);
if(rem<=2048){ trig=true; endg=true; lastEndgFrame=frameNo; PROBE(PR_ENDGAME); }
}
}
if(trig) engPlanEpoch(tEx,endg);
}
static void readStartup(){
K=(int)RI(); S_cost=RD(); lat=RD(); bwGbps=RD(); bpt=RD(); numLayers=(int)RI();
SLO1=RD(); SLO2=RD(); tpUB=RD(); tpBase=RD(); distBase=RD(); wTp=RD(); wC=RD();
int N=(int)RI();
static vector<pair<double,double>> pts[6];
for(int i=0;i<N;i++){ double bs=RD();
for(int j=0;j<6;j++){ double v=RD(); if(v>=0) pts[j].push_back({bs,v}); } }
for(int j=0;j<6;j++) buildDense(j,pts[j]);
if(PSPLIT<0) PSPLIT=(wC>=0.45&&numLayers>=4)?1:0;
}
static void applyActivation(){
if(reach.cls==CL_FLOOR_GUARD){ PLAN2=0; ENG=0; }
if(ENG){ buildFN(); Plan p{}; p.mode=PM_ENG;
if(const char* e=getenv("EPLAN")){ int th,ns,af,tf,eo;
if(sscanf(e,"%d,%d,%d,%d,%d",&th,&ns,&af,&tf,&eo)==5){
p.theta=(int8_t)th; p.nStar=ns; p.admFifo=(int8_t)af; p.thrF=(u8)tf; p.eOrd=(int8_t)eo;
PLANE=0; } }
curPlan=p; PLAN2=0; }
}
static vector<int16_t> simTrueLout;
static int simMain(){
readStartup();
computeReach();
applyActivation();
int R=(int)RI();
Sim s; s.predict=1; s.isLive=1;
simTrueLout.resize(R);
for(int i=0;i<R;i++){
double at=RD(); int li=(int)RI(); int lo=(int)RI();
s.ensure(i); s.lin[i]=li; simTrueLout[i]=(int16_t)lo;
Ev e{}; e.t=at; e.kind=EV_ARR; e.rid=i; e.le=li; s.pushEv(e); s.pendARR++;
}
s.loutTrue=simTrueLout.data();
int ok=runSim(s,curPlan,(ll)4e9);
Metrics m=simScore(s);
printf("ok=%d score=%.17g tp=%.17g tdr=%.17g tpot=%.17g dist=%.17g span=%.17g mksp=%.17g\n",
ok,m.score,m.tp,m.tdr,m.tpot,m.dist,m.span,m.mksp);
return 0;
}
int main(){
t0Clock=chrono::steady_clock::now();
atexit(probeDump);
if(const char* e=getenv("PSPLIT")) PSPLIT=atoi(e);
if(const char* e=getenv("THROT_F")) THROT_F=atoll(e);
if(const char* e=getenv("PLAN2")) PLAN2=atoi(e);
if(const char* e=getenv("ENG")) ENG=atoi(e);
if(const char* e=getenv("PLANE")) PLANE=atoi(e);
if(const char* e=getenv("FORCEPLAN")){ int m2,w2,fr2; ll M2;
if(sscanf(e,"%d,%d,%lld,%d",&m2,&w2,&M2,&fr2)==4){
Plan p{}; p.mode=(u8)m2; p.W=w2; p.M=M2; p.frac=(u8)fr2;
curPlan=p; PLAN2=0; ENG=0; } }
if(const char* e=getenv("TRACE")) traceF=fopen(e,"w");
if(const char* e=getenv("SIM")) if(atoi(e)) return simMain();
readStartup();
computeReach();
applyActivation();
live.predict=1; live.isLive=1;
arena.reserve(1<<20);
obuf.reserve(1<<16);
static vector<Obs> obs; static vector<int> finList;
static vector<u8> finF;
static vector<Ev> confirmed, due;
static vector<Act> acts;
for(;;){
if(!readTok()) break;
if(tokb[0]=='E'&&tokb[1]=='N') break;
double T=strtod(tokb,nullptr);
ll e=RI();
obs.clear(); finList.clear(); confirmed.clear();
for(ll i=0;i<e;i++){
if(!readTok()) return 0;
char t0=tokb[0];
Obs o{};
if(t0=='A'){ o.kind=EV_ARR; o.rid=(int)RI(); o.le=(int)RI(); obs.push_back(o); }
else if(t0=='T'){
o.kind=EV_TDN;
readTok(); o.srv = tokb[0]=='E' ? -1 : atoi(tokb+1);
readTok(); char stg=tokb[0];
int slen=readTok(); bool isPre=(slen==3); bool isProc=(!isPre&&tokb[1]=='R');
if(stg=='P'){
if(isPre){ o.step=T_PPRE; o.rem=(int)RI(); o.rid=(int)RI(); }
else if(isProc){ o.step=T_PPROC; o.ls=(int)RI(); o.le=(int)RI(); o.rem=(int)RI(); o.rid=(int)RI(); }
else { o.step=T_PPOST; o.rem=(int)RI(); o.rid=(int)RI(); }
} else {
if(isPre){ o.step=T_DPRE; o.rem=(int)RI(); o.m=(int)RI(); }
else if(isProc){ o.step=T_DPROC; o.rem=(int)RI(); o.m=(int)RI(); }
else { o.step=T_DPOST; o.rem=(int)RI(); o.m=(int)RI(); }
o.gofs=(int)arena.size(); o.glen=o.m;
for(int j=0;j<o.m;j++) arena.push_back((int)RI());
}
o.dur=RD();
obs.push_back(o);
}
else if(t0=='X'){
o.kind=EV_XDN;
readTok(); o.step = tokb[0]=='U' ? 0 : 1;
o.rem=(int)RI(); o.size=RI();
readTok(); o.mark = tokb[0]=='P' ? 0 : 1;
o.m=(int)RI();
o.gofs=(int)arena.size(); o.glen=o.m;
for(int j=0;j<o.m;j++) arena.push_back((int)RI());
obs.push_back(o);
}
else if(t0=='F'){ int rid=(int)RI(); finList.push_back(rid);
Obs f{}; f.kind=3; f.rid=rid; obs.push_back(f); }
else return 0;
}
double tEx=T;
if(oracleAlive){
for(const Ev& d:due) if(d.t<T-tolT(T)){ oracleDead("missed event",T); break; }
if(oracleAlive){
while(!live.hp.empty()&&live.hp.front().t<=T+tolT(T)){
pop_heap(live.hp.begin(),live.hp.end(),EvCmp());
due.push_back(live.hp.back()); live.hp.pop_back(); }
bool got=false;
for(auto& o:obs){
if(o.kind!=EV_TDN&&o.kind!=EV_XDN) continue;
int hit=-1;
for(size_t di=0;di<due.size();di++)
if(fabs(due[di].t-T)<=tolT(T)&&matchEv(due[di],o)){ hit=(int)di; break; }
if(hit<0){
if(getenv("DBG"))
fprintf(stderr,"MISMATCH obs(kind=%d step=%d srv=%d rem=%d mark=%d rid=%d ls=%d le=%d m=%d dur=%.9f size=%lld) T=%.9f due=%zu\n",
o.kind,o.step,o.srv,o.rem,o.mark,o.rid,o.ls,o.le,o.m,o.dur,o.size,T,due.size());
oracleDead("mismatch",T); break; }
if(!got){ tEx=due[hit].t; got=true; }
confirmed.push_back(due[hit]);
due.erase(due.begin()+hit);
}
}
if(!oracleAlive){ live.hp.clear(); due.clear(); live.predict=0; confirmed.clear(); }
}
if((int)finF.size()<live.R+4096) finF.resize(live.R+8192,0);
for(int r:finList){ if(r<(int)finF.size()) finF[r]=1; }
size_t ci=0;
for(auto& o:obs){
if(o.kind==3) continue;
if(o.kind==EV_ARR){
Ev e2{}; e2.t=tEx; e2.kind=EV_ARR; e2.rid=o.rid; e2.le=o.le;
live.ensure(o.rid);
if((int)finF.size()<live.R+64) finF.resize(live.R+8192,0);
live.applyEv(e2,nullptr);
} else if(oracleAlive){
live.applyEv(confirmed[ci++],finF.data());
} else {
Ev e2{}; e2.t=T; e2.kind=o.kind; e2.step=o.step; e2.mark=o.mark;
e2.rem=(int8_t)o.rem; e2.rid=o.rid; e2.ls=o.ls; e2.le=o.le; e2.dur=o.dur;
if(o.kind==EV_TDN&&(o.step==T_DPRE||o.step==T_DPROC||o.step==T_DPOST)){
e2.gofs=o.gofs; e2.glen=o.glen; }
if(o.kind==EV_XDN){ e2.gofs=o.gofs; e2.glen=o.glen; e2.le=(int)(o.size/(ll)bpt); }
live.applyEv(e2,finF.data());
}
}
for(int r:finList){ if(r<(int)finF.size()) finF[r]=0; }
frameNo++;
static ll drillAt=-1; static u8 drillInit=0;
if(!drillInit){ drillInit=1; if(const char* e=getenv("DRILL")) drillAt=atoll(e); }
if(drillAt>=0 && frameNo==drillAt && oracleAlive){
oracleDead("drill",tEx); live.hp.clear(); due.clear(); live.predict=0; }
if(oracleAlive){ dueRef=&due; if(ENG) maybeEngPlan(tEx); else maybePlan(tEx); dueRef=nullptr; }
policy(live,curPlan,tEx,false,acts);
if(acts.empty() && live.inFlight()==0 && live.nArr>live.nFin){
policy(live,curPlan,tEx,true,acts);
if(!acts.empty()) PROBE(PR_FORCE_FIRE);
}
traceFrame(tEx,acts);
emitActs(acts,tEx);
}
if(getenv("DBG")){
Metrics m=simScore(live);
fprintf(stderr,"LIVE score=%.9f tp=%.9f tdr=%.9f tpot=%.9f span=%.9f oracle=%s\n",
m.score,m.tp,m.tdr,m.tpot,m.span,oracleAlive?"alive":"dead");
}
return 0;
}
