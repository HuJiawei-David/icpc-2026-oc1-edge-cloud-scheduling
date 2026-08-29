#include <bits/stdc++.h>
#include <unistd.h>
using namespace std;
static unsigned long long traceHash = 1469598103934665603ULL;
static inline void hashBytes(const char* p, size_t n){
for(size_t i = 0; i < n; i++){
traceHash ^= (unsigned char)p[i]; traceHash *= 1099511628211ULL; }
}
enum PrId { PR_PLAN = 0, PR_ENG0, PR_E1_DPRE_M, PR_E1_DPRE_IDLE, PR_E1_DPRE_HOLD,
PR_E1_DPOST_FIRE, PR_E1_DPOST_HOLD,
PR_THR_HOLD, PR_THR_PASS, PR_PSPLIT_CUT, PR_PG2_HOLD,
PR_CTRL_TRIAL, PR_CTRL_GUARD, PR_CTRL_COMMIT, PR_CTRL_FENCE,
PR_ARM_INC, PR_ARM_GREEDY, PR_ARM_BARRIER, PR_ARM_WAVE, PR_ARM_CROSS,
PR_N };
static long long prHit[PR_N], prAct[PR_N];
#define PROBE_HIT(i)        ((void)prHit[i]++)
#define PROBE_HITA(i, cond) ((void)(prHit[i]++, ((cond) ? prAct[i]++ : 0)))
#define ENGINE_DEFAULT 1
#define PSTR2(x) #x
#define PSTR(x) PSTR2(x)
struct PrDef { const char *id, *sw, *lit, *name; };
static const PrDef prDefs[PR_N] = {
{"plan_recompute","PLAN","1","planner (W*,m*) recomputed; ACT=plan changed"},
{"eng0_emulate","ENGINE","0","v9-emulation D PRE fired; ACT=n/a"},
{"eng1_dpre_m","ENGINE","1","D PRE fired at size>=m* under W* cap; ACT=n/a"},
{"eng1_dpre_idle","ENGINE","1","D PRE idle-fired below m*; ACT=n/a"},
{"eng1_dpre_hold","ENGINE","1","D PRE held (W* waves in flight); ACT=n/a"},
{"eng1_dpost_fire","ENGINE","1","D POST fired; ACT=at/above coalesce target"},
{"eng1_dpost_hold","ENGINE","1","D POST held below target; ACT=n/a"},
{"thr_hold","THROT","1","M4a P PRE held: in-flight prefill >= F; ACT=n/a"},
{"thr_pass","THROT","1","M4a P PRE dispatched under throttle; ACT=n/a"},
{"psplit_cut","THROT","1","M4c split gate armed by a shorter waiter; ACT=emitted a partial piece"},
{"pg2_hold","THROT","1","M4d D PRE held: prefill UP pending (overload, or wC>=0.6 in budget); ACT=n/a"},
{"ctrl_trial","CTRL","1","M5 window scored; ACT=window J beat incumbent's last J"},
{"ctrl_guard","CTRL","1","M5 window discarded (pg2 hold / pool churn / unmeasurable); ACT=n/a"},
{"ctrl_commit","CTRL","1","M5 incumbent committed (bracket/exploration/verify); ACT=incumbent != A_INC"},
{"ctrl_fence","CTRL","1","M5 controller fenced (wTp<0.25) at entry-size pool; ACT=n/a"},
{"arm_inc","CTRL","1","M5 D PRE fired under A_INC (v11 hybrid incumbent); ACT=n/a"},
{"arm_greedy","CTRL","1","M5 D PRE fired under A_GREEDY (v9 gates, engine off); ACT=n/a"},
{"arm_barrier","CTRL","1","M5 D PRE fired under A_BARRIER (v4 hold, 100/75/50% target); ACT=n/a"},
{"arm_wave","CTRL","1","M5 D PRE fired under A_WAVE (per-remote W,m waves); ACT=n/a"},
{"arm_cross","CTRL","1","M5 D PRE fired under A_CROSS (global W,m waves); ACT=n/a"},
};
struct SwDef { const char *name, *dflt, *role; int exempt; };
static const SwDef swDefs[] = {
{"PLAN",   "1",                  "ACTIVE", 1},
{"ENGINE", PSTR(ENGINE_DEFAULT), "ACTIVE", 0},
{"THROT",  "1",                  "ACTIVE", 0},
{"CTRL",   "1",                  "ACTIVE", 0},
{"CTRL_ARM","0",                 "EXPERIMENT", 1},
};
static long long planBindCnt[4];
static long long planPeakP = 0, planPeakW = 1, planPeakM = 1;
static int planPeakBind = 0, planPeakAffine = 0;
static void probeDump(){
if(!getenv("PROBE")) return;
const char* op = getenv("PROBE_OUT");
FILE* f = op ? fopen(op, "w") : stderr;
if(!f) f = stderr;
for(const SwDef& s : swDefs)
fprintf(f, "PROBE_SW\t%s\t%s\t%s\t%d\n", s.name, s.dflt, s.role, s.exempt);
for(int i = 0; i < PR_N; i++)
fprintf(f, "PROBE_P\t%s\t%s\t%s\t%lld\t%lld\t%s\n",
prDefs[i].id, prDefs[i].sw, prDefs[i].lit, prHit[i], prAct[i],
prDefs[i].name);
fprintf(f, "TRACE_HASH\t%016llx\n", traceHash);
fprintf(f, "PLAN_INFO\t%lld\t%lld\t%lld\t%d\t%lld\t%lld\t%lld\t%lld\t%d\n",
planPeakW, planPeakM, planPeakP, planPeakBind,
planBindCnt[0], planBindCnt[1], planBindCnt[2], planBindCnt[3],
planPeakAffine);
if(f != stderr) fclose(f);
}
static char ibuf[1 << 16]; static int ipos = 0, ilen = 0;
static inline int gc() {
if (ipos == ilen) { ssize_t r = read(0, ibuf, sizeof(ibuf));
if (r <= 0) { ilen = ipos = 0; return -1; } ilen = (int)r; ipos = 0; }
return (unsigned char)ibuf[ipos++];
}
static char tok[64];
static inline int readTok() {
int c = gc(); while (c != -1 && c <= ' ') c = gc(); if (c == -1) return 0;
int n = 0; while (c != -1 && c > ' ') { if (n < 63) tok[n++] = (char)c; c = gc(); }
tok[n] = 0; return n;
}
static inline long long RI() { if (!readTok()) exit(0); return strtoll(tok, nullptr, 10); }
static inline double    RD() { if (!readTok()) exit(0); return strtod(tok, nullptr); }
static string obuf, body;
static inline void oInt(long long v) {
char b[24]; int n = 0; if (v < 0) { obuf.push_back('-'); v = -v; }
if (!v) b[n++] = '0'; while (v) { b[n++] = char('0' + v % 10); v /= 10; }
while (n) obuf.push_back(b[--n]);
}
static inline void oStr(const char* s, size_t n) { obuf.append(s, n); }
#define OLIT(lit) oStr(lit, sizeof(lit) - 1)
static inline void flushOut() {
hashBytes(obuf.data(), obuf.size());
size_t off = 0;
while (off < obuf.size()) { ssize_t w = write(1, obuf.data()+off, obuf.size()-off);
if (w <= 0) break; off += (size_t)w; }
obuf.clear();
}
struct Curve {
vector<pair<double,double>> pts;
void finalize() { sort(pts.begin(), pts.end()); }
double at(double x) const {
if (pts.empty()) return 1.0;
if (x <= pts.front().first) return pts.front().second;
if (x >= pts.back().first)  return pts.back().second;
int lo = 0, hi = (int)pts.size()-1;
while (hi-lo > 1) { int m=(lo+hi)>>1; (pts[m].first<=x?lo:hi)=m; }
double x0=pts[lo].first,y0=pts[lo].second,x1=pts[hi].first,y1=pts[hi].second;
return x1==x0 ? y0 : y0 + (y1-y0)*(x-x0)/(x1-x0);
}
};
static Curve Cppre, Cpproc, Cppost, Cdpre, Cdproc, Cdpost;
enum St : uint8_t { S_NONE=0, S_WAIT_PPRE,S_PPRE_RUN,S_UP_PRE, S_WAIT_PPROC,S_PPROC_RUN,S_DOWN_PRE,
S_WAIT_PPOST,S_PPOST_RUN, S_WAIT_DPRE,S_DPRE_RUN,S_UP_DEC,
S_WAIT_DPROC,S_DPROC_RUN,S_DOWN_DEC, S_WAIT_DPOST,S_DPOST_RUN, S_FIN };
static int K=1, numLayers=1;
static double S_cost=1, latency=1, bwGbps=1, bytesPerTok=1;
static double SLO1,SLO2,tpUB,tpBase,distBase,wTp,wC;
static vector<uint8_t> st; static vector<int> lin, remoteOf, loadCnt, nextLs;
static vector<double> issuedWork;
static vector<double> loadWork;
static vector<char> busyC; static bool busyE=false;
static deque<int> qPPost;
static priority_queue<pair<double,int>, vector<pair<double,int>>, greater<pair<double,int>>> qPPreS;
static deque<int> qPPre; static vector<deque<int>> qPProc;
static vector<int> qDPre,qDPost; static vector<vector<int>> qDProc;
static long long nAdmitted=0, nFin=0, nTokens=0;
static vector<double> arrTime;
static double tdrSum=0.0, frameT=0.0;
static double mT0 = 0.0; static bool haveT0=false;
static double mE=0.0;
static vector<double> mC;
static double mUp=0.0, mDn=0.0;
static double mUpLat=0.0, mDnLat=0.0;
static long long mUpN=0, mDnN=0, mTask=0;
static double occE=0, occC=0, occUp=0, occDn=0, occMax=0, latShare=0;
static int    bottleneck=0;
static bool   linkBound=false;
static inline void meters(){
double el = frameT - mT0;
if(el <= 1e-12 || mTask < 8){ occE=occC=occUp=occDn=occMax=0; bottleneck=0; return; }
occE = mE/el; occUp = mUp/el; occDn = mDn/el;
occC = 0; for(double v : mC) occC = max(occC, v/el);
double lk = max(occUp, occDn);
double lb = max(1e-12, mUp+mDn);
latShare = (mUpLat+mDnLat)/lb;
occMax = max(max(occE,occC), lk);
bottleneck = (occMax==occE) ? 1 : (occMax==occC ? 2 : 3);
(void)0;
}
static long long stCount[20];
static inline void setSt(int rid, uint8_t ns){ stCount[st[rid]]--; st[rid]=ns; stCount[ns]++; }
static long long ADMIT_W = (long long)4e18;
static bool  C_PREFILL_FIRST = true;
static bool  REF_MODE = false;
static int   refActive = -1;
static int   COAL = 1;
static char  EORD = 'B';
static long long MCAP = (long long)4e18;
static int   SPT = 1;
static int   AORD = 1;
static bool  admitLPT = false;
static long long WAVES = 1;
static int    ACOAL   = 1;
static double ACOAL_LS= 0.50;
static double ACOAL_ON= 0.00;
static double ACOAL_OFF=0.15;
static double ACOAL_E = 0.05;
static double ACOAL_G = 1.02;
static inline bool linkGainOK(long long n, long long t){
if(t <= n) return false;
auto dem = [&](double m){
double j = min((double)K, m);
return (j*latency + 8.0*m*bytesPerTok/(bwGbps*1e6)) / m;
};
return dem((double)max(1LL,n)) > ACOAL_G * dem((double)t);
}
static inline double eDem(double m){
return (2.0*S_cost + Cdpre.at(m) + Cdpost.at(m)) / m;
}
static double ACOAL_EG = 1.02;
static double ACOAL_EK = 1.05;
static inline bool eGainOK(long long n, long long t){
if(t <= n) return false;
return eDem((double)max(1LL,n)) > ACOAL_EG * eDem((double)t);
}
static long long eKneeTarget = 1, eKneeKey = -1;
static inline long long eKnee(long long pool){
if(pool <= 1) return 1;
if(pool == eKneeKey) return eKneeTarget;
eKneeKey = pool;
double floorD = eDem((double)pool);
long long r = pool;
for(long long m=1; m<=pool; m = (m<8 ? m+1 : (long long)(m*1.25)+1)){
long long mm = min(m, pool);
if(eDem((double)mm) <= ACOAL_EK * floorD){ r = mm; break; }
}
eKneeTarget = r; return r;
}
static int    PGUARD   = 0;
static double PGUARD_L = 1.0;
static int    WPIPE   = 0;
static int    RSPT    = 1;
static int    PSPT    = 0;
static int    TDRP    = 0;
static int    KUSE    = 0;
static int    V8DBG   = 0;
static long long armedFrames=0, totFrames=0;
static int    PSPLIT  = -1;
static double PSPLIT_A= 0.10;
static int   MCAP_MODE = 0;
static int ENGINE = ENGINE_DEFAULT;
static long long inflightWaves = 0;
static vector<int> actCnt;
static int kAct = 0;
static inline void actAdd(int r){ if(r >= 0 && actCnt[r]++ == 0) kAct++; }
static inline void actDel(int r){ if(r >= 0 && --actCnt[r] == 0) kAct--; }
static vector<int> waveOfRid;
static vector<int> waveOut;
static vector<int> waveRem;
static vector<long long> inflWavesK;
static inline void waveFire(int rem = -1){
waveOut.push_back(0); waveRem.push_back(rem); inflightWaves++;
if(rem >= 0 && rem < (int)inflWavesK.size()) inflWavesK[rem]++;
}
static inline void waveAdd(int rid){ waveOfRid[rid] = (int)waveOut.size()-1; waveOut.back()++; }
static inline void waveDone(int rid){
int w = waveOfRid[rid];
if(w >= 0){ waveOfRid[rid] = -1;
if(--waveOut[w] == 0){ inflightWaves--;
int rem = waveRem[w];
if(rem >= 0 && rem < (int)inflWavesK.size()) inflWavesK[rem]--; } }
}
static int THROT = 1;
static long long THROT_F = 0;
static vector<vector<int>> upPreV;
static int ppreRunRid = -1;
static vector<double> lastTokT;
static double gapWin[8];
static long long gapTot = 0; static double gapWSum = 0.0;
static inline void gapPush(double g){
int i = (int)(gapTot & 7); if(gapTot >= 8) gapWSum -= gapWin[i];
gapWin[i] = g; gapWSum += g; gapTot++;
}
static inline double tpotLive(){
long long n = gapTot < 8 ? gapTot : 8;
return n ? gapWSum / (double)n : 0.0;
}
static double pg2Since = -1.0;
static long long gapExposed = 0;
static double THROT_Q = 2.0;
static inline double pathCost(double L){
return Cppre.at(L) + Cpproc.at(L) + Cppost.at(L)
+ 2.0*(latency + 8.0*L*bytesPerTok/(bwGbps*1e6));
}
static inline void ensureRid(int rid){
if((int)st.size()<=rid){ size_t n=(size_t)rid+1; st.resize(n,S_NONE); lin.resize(n,1); remoteOf.resize(n,-1); arrTime.resize(n,0.0); nextLs.resize(n,0); issuedWork.resize(n,0.0); waveOfRid.resize(n,-1); lastTokT.resize(n,-1.0);} }
static int   HOLD = 0;
static int PIPE = 0;
static int LB = 1;
static inline int pickRemote(int rid){
int b=0, KK = (KUSE>0 && KUSE<K) ? KUSE : K;
if(LB){ for(int i=1;i<KK;i++) if(loadWork[i] < loadWork[b]) b=i; }
else  { for(int i=1;i<KK;i++) if(loadCnt[i]  < loadCnt[b])  b=i; }
(void)rid; return b;
}
static inline int cohortOf(int rid){
if(WPIPE<=1) return 0;
int r = remoteOf[rid]; if(r<0) return 0;
int W = min(WPIPE, K);
return (int)((long long)r * W / K);
}
static long long cachedTarget = 1, cachedKey = -1;
static long long kneeTarget = 1, kneeKey = -1;
static inline double cycOf(double mm, double P){
double share = ceil(mm/(double)K);
double groups= ceil(P/mm);
double eW    = groups * (2*S_cost + Cdpre.at(mm) + Cdpost.at(mm));
double rW    = groups * (S_cost + Cdproc.at(share));
double xf    = groups * (K*latency + 8.0*mm*bytesPerTok/(bwGbps*1e6));
double lat1  = 2*S_cost + Cdpre.at(mm) + Cdpost.at(mm)
+ (latency + 8.0*share*bytesPerTok/(bwGbps*1e6)) + S_cost + Cdproc.at(share)
+ (latency + 8.0*mm*bytesPerTok/(bwGbps*1e6));
return max(max(eW, rW), max(xf, lat1));
}
static inline long long kneeSize(long long pool){
if(pool <= 1) return 1;
if(pool == kneeKey) return kneeTarget;
kneeKey = pool;
double P = (double)pool, best = 1e300;
for(long long m=1; m<=pool; m = (m<8 ? m+1 : (long long)(m*1.25)+1))
best = min(best, cycOf(min((double)m,P), P));
long long r = pool;
for(long long m=1; m<=pool; m = (m<8 ? m+1 : (long long)(m*1.25)+1))
if(cycOf(min((double)m,P), P) <= best*1.10){ r = m; break; }
kneeTarget = r; return r;
}
static inline long long scoreTarget(long long pool){
long long key = nAdmitted*4096 + nFin;
if(key == cachedKey) return min(cachedTarget, pool);
cachedKey = key;
auto X = [&](double n){ return latency + 8.0*n*bytesPerTok/(bwGbps*1e6); };
double exTdr = 0.0;
if(nAdmitted > 0) exTdr = max(0.0, (tdrSum/(double)nAdmitted - SLO1)/SLO1);
double bestS = -1e300; long long bestM = 1;
double P = (double)max(1LL, pool);
for(long long m=1; m<=4096; m = (m<8 ? m+1 : (long long)(m*1.25)+1)){
if((double)m > P + 1) break;
double mm    = min((double)m, P);
double share = ceil(mm/(double)K);
double groups= ceil(P/mm);
double eW    = groups * (2*S_cost + Cdpre.at(mm) + Cdpost.at(mm));
double rW    = groups * (S_cost + Cdproc.at(share));
double upW   = groups * (K*latency + 8.0*mm*bytesPerTok/(bwGbps*1e6));
double dnW   = upW;
double lat1  = 2*S_cost + Cdpre.at(mm) + Cdpost.at(mm)
+ X(share) + S_cost + Cdproc.at(share) + X(mm);
double cyc   = max(max(eW, rW), max(max(upW, dnW), lat1));
double tp    = P / cyc;
double ntp   = (tpUB > tpBase) ? (tp - tpBase)/(tpUB - tpBase) : 0.0;
ntp = max(0.0, min(1.0, ntp));
double exTpot= max(0.0, (cyc - SLO2)/SLO2);
double d     = sqrt(exTdr*exTdr + exTpot*exTpot);
double nc    = distBase > 0 ? max(0.0, 1.0 - d/distBase) : (d==0.0 ? 1.0 : 0.0);
double tie   = wTp*(tp/max(1e-12,tpUB)) + wC*(1.0/(1.0+d));
double sc    = wTp*ntp + wC*nc + 1e-6*tie;
if(sc > bestS + 1e-12){ bestS = sc; bestM = m; }
}
cachedTarget = bestM;
return min(bestM, pool);
}
static inline long long waveSize(long long pool){
if(!PIPE || pool <= 1) return (long long)4e18;
double best = -1; long long bestM = pool;
long long Wmax = min(pool, 64LL);
for(long long W = 1; W <= Wmax; W++){
double m = ceil((double)pool / (double)W);
double share = ceil(m / (double)K);
double eW = 2*S_cost + Cdpre.at(m) + Cdpost.at(m);
double rt = (latency + 8.0*share*bytesPerTok/(bwGbps*1e6))
+ S_cost + Cdproc.at(share)
+ (latency + 8.0*m*bytesPerTok/(bwGbps*1e6));
double C = max(W*eW, max(eW + rt, W*(S_cost + Cdproc.at(share))));
double tp = (double)pool / C;
if(tp > best*(1.0+1e-9)){ best = tp; bestM = (long long)m; }
}
return bestM;
}
static double TDRP_BETA = 0.50;
static inline long long tdrCap(){
if(!TDRP || wC <= 0.0 || SLO1 <= 0.0) return (long long)4e18;
double budget = TDRP_BETA * SLO1, X;
long long best = 1;
for(long long m=1; m<=4096; m = (m<8 ? m+1 : (long long)(m*1.25)+1)){
double share = ceil((double)m/(double)K);
X = (double)K*latency + 8.0*(double)m*bytesPerTok/(bwGbps*1e6);
double blk = (S_cost + max(Cdpre.at((double)m), Cdpost.at((double)m)))
+ (S_cost + Cdproc.at(share)) + X;
if(blk <= budget) best = m; else break;
}
return best;
}
static long long planW = 1, planM = 1;
static int planAffine = 0;
static long long planKey = -1;
static inline void planWM(){
long long key = nAdmitted*4096 + nFin;
if(key == planKey) return;
planKey = key;
long long P = max(1LL, nAdmitted - nFin);
double exTdr = 0.0;
if(nAdmitted > 0) exTdr = max(0.0, (tdrSum/(double)nAdmitted - SLO1)/SLO1);
double bestS = -1e300; long long bW = 1, bM = P; int bA = 0;
double bytems = 8.0*bytesPerTok/(bwGbps*1e6);
double KA = (double)max(1, kAct);
long long Wmax = min(P, 64LL);
for(int fam = 0; fam < 2; fam++){
if(fam == 1 && KA <= 1) break;
for(long long W = 1; W <= Wmax; W++){
if(fam == 1 && W < (long long)KA) continue;
double m     = ceil((double)P / (double)W);
double j     = fam ? 1.0 : min(KA, m);
double share = fam ? m : ceil(m / KA);
double eW    = 2*S_cost + Cdpre.at(m) + Cdpost.at(m);
double uW    = j*latency + m*bytems;
double rW    = (S_cost + Cdproc.at(share)) * (fam ? (double)W/KA : (double)W);
double RT    = (S_cost + Cdpre.at(m))
+ (j*latency + m*bytems)
+ (S_cost + Cdproc.at(share))
+ (j*latency + m*bytems)
+ (S_cost + Cdpost.at(m));
double T     = max(max(W*eW, W*uW), max(rW, RT));
if(fam == 0 && RT >= T*(1.0 - 1e-9)) T = RT * 1.15;
double tp    = (double)P / T;
double ntp   = (tpUB > tpBase) ? (tp - tpBase)/(tpUB - tpBase) : 0.0;
ntp = max(0.0, min(1.0, ntp));
double exTpot= max(0.0, (T - SLO2)/SLO2);
double dd    = sqrt(exTdr*exTdr + exTpot*exTpot);
double nc    = distBase > 0 ? max(0.0, 1.0 - dd/distBase) : (dd==0.0 ? 1.0 : 0.0);
double tie   = wTp*(tp/max(1e-12,tpUB)) + wC*(1.0/(1.0+dd));
double sc    = wTp*ntp + wC*nc + 1e-6*tie;
if(sc > bestS + 1e-12){ bestS = sc; bW = W; bM = (long long)m; bA = fam; }
}
}
bool changed = (bW != planW) || (bM != planM) || (bA != planAffine);
planW = bW; planM = bM; planAffine = bA;
PROBE_HITA(PR_PLAN, changed);
{
double m     = (double)bM;
double j     = bA ? 1.0 : min(KA, m);
double share = bA ? m : ceil(m/KA);
double eT    = bW * (2*S_cost + Cdpre.at(m) + Cdpost.at(m));
double uT    = bW * (j*latency + m*bytems);
double rT    = (S_cost + Cdproc.at(share)) * (bA ? (double)bW/KA : (double)bW);
double RT    = (S_cost + Cdpre.at(m)) + 2*(j*latency + m*bytems)
+ (S_cost + Cdproc.at(share)) + (S_cost + Cdpost.at(m));
int bind = 0; double bv = eT;
if(uT > bv){ bv = uT; bind = 1; }
if(rT > bv){ bv = rT; bind = 2; }
if(RT > bv){ bv = RT; bind = 3; }
planBindCnt[bind]++;
if(P >= planPeakP){ planPeakP = P; planPeakW = bW; planPeakM = bM; planPeakBind = bind; planPeakAffine = bA; }
}
}
static int CTRL = 1;
static int CTRL_ARM = 0;
enum CtrlArm { ARM_INC = 0, ARM_GREEDY, ARM_BARRIER, ARM_WAVE, ARM_CROSS, ARM_N };
static bool ctrlEntered = false;
static int  ctrlInc = ARM_INC;
static int  ctrlCur = ARM_INC;
static bool ctrlLiveF = false;
static int  barBf = 0;
static long long wavW = 1, wavM = 1, crsW = 1, crsM = 1;
static bool nbrTrial = false; static int tBf = 0;
static long long tW = 1, tM = 1;
static bool ctrlWinOpen = false; static int winArm = ARM_INC;
static int  winKind = 0;
static double winT0 = 0.0; static long long winTok0 = 0, winPool0 = 1;
static long long winPoolMin = 1, winPoolMax = 1, winETasks = 0;
static double winGapSum = 0.0; static long long winGapN = 0;
static bool winDirty = false;
static long long winSeq = 0;
static double winRefGap = 0.0;
static long long winWarm = 0;
static int  winPrevArm = -1;
static double ctrlGapAllSum = 0.0; static long long ctrlGapAllN = 0;
static int bracketIdx = -1;
static const int bracketArms[5] = {ARM_INC, ARM_GREEDY, ARM_WAVE, ARM_CROSS, ARM_BARRIER};
static double lastJ[ARM_N] = {-1,-1,-1,-1,-1};
static double lastIncJ = -1.0;
static int  runnerUp = -1;
static int  expPtr = 0, nbrPtr = 0;
static int  lossCnt[ARM_N] = {0,0,0,0,0}; static bool retired[ARM_N] = {0,0,0,0,0};
static int  nbrLoss = 0; static bool nbrRetired = false;
static int  verifyArm = -1, prevInc = ARM_INC; static double verifyRefJ = -1.0;
static long long ctrlPeakPool = 0; static bool drainChecked = false;
static int  forceChal = -1;
static int  defMask = 0;
static int  wavFireK = -1; static long long wavFireTake = 0;
static long long engFrames = 0;
static inline double ctrlClamp01(double x){ return x < 0 ? 0 : (x > 1 ? 1 : x); }
static double ctrlLastNtp = -1.0;
static double ctrlIncNtp  = -1.0;
static inline double ctrlJ(double tok, double dt, double gapMean, bool haveGap){
if(dt <= 1e-9 || tok <= 0) return -2e300;
double tp  = tok / dt;
double ntp = (tpUB > tpBase) ? ctrlClamp01((tp - tpBase)/(tpUB - tpBase)) : 0.0;
ctrlLastNtp = ntp;
double exTdr = 0.0;
if(nAdmitted > 0) exTdr = max(0.0, (tdrSum/(double)nAdmitted - SLO1)/SLO1);
double exTpot = haveGap ? max(0.0, (gapMean - SLO2)/SLO2) : 0.0;
if(ctrlGapAllN > 0)
exTpot = max(exTpot, max(0.0, (ctrlGapAllSum/(double)ctrlGapAllN - SLO2)/SLO2));
double d  = sqrt(exTdr*exTdr + exTpot*exTpot);
double nc = distBase > 0 ? max(0.0, 1.0 - d/distBase) : (d == 0.0 ? 1.0 : 0.0);
return wTp*ntp + wC*nc;
}
static inline bool ctrlArmDefer(int arm, long long prefillInfl){
if(arm == ARM_INC || arm == ARM_GREEDY) return false;
if(wC <= 0.0 || distBase <= 0.0 || gapExposed <= 0) return false;
double exTdr = 0.0;
if(nAdmitted > 0) exTdr = max(0.0, (tdrSum/(double)nAdmitted - SLO1)/SLO1);
double curMean = ctrlGapAllN ? ctrlGapAllSum/(double)ctrlGapAllN : 0.0;
double exT = max(0.0, (curMean - SLO2)/SLO2);
double d = sqrt(exTdr*exTdr + exT*exT);
if(d > 0.5*distBase) return true;
if(prefillInfl <= 0) return false;
return d < distBase;
}
static inline bool ctrlArmSafe(int arm, long long pool, long long prefillInfl){
if(arm == ARM_INC || arm == ARM_GREEDY) return true;
if(wC <= 0.0 || distBase <= 0.0) return true;
double exTdr = 0.0;
if(nAdmitted > 0) exTdr = max(0.0, (tdrSum/(double)nAdmitted - SLO1)/SLO1);
double curMean = ctrlGapAllN ? ctrlGapAllSum/(double)ctrlGapAllN : 0.0;
double exT = max(0.0, (curMean - SLO2)/SLO2);
if(sqrt(exTdr*exTdr + exT*exT) >= distBase) return true;
long long m = (arm == ARM_BARRIER) ? pool : (arm == ARM_WAVE ? wavM : crsM);
if(m < 1) m = 1; if(m > pool) m = pool;
double cyc = cycOf((double)m, (double)max(1LL, pool));
if(arm == ARM_BARRIER) cyc *= 3.0;
double addN = 2.0*(double)pool;
double newMean = (ctrlGapAllSum + addN*cyc)/((double)ctrlGapAllN + addN);
double exT2 = max(0.0, (newMean - SLO2)/SLO2);
return sqrt(exTdr*exTdr + exT2*exT2) < distBase;
}
static inline void ctrlSeedWave(long long pool){
planWM();
long long ka = max(1, kAct);
if(planAffine){ wavW = planW; wavM = planM; }
else { wavW = max(1LL, ka); wavM = (pool + wavW - 1) / wavW; }
if(wavW > 8) wavW = 8; if(wavW < 1) wavW = 1; if(wavM < 1) wavM = 1;
if(!planAffine){ crsW = planW; crsM = planM; }
else { crsW = min<long long>(2, max(1LL, pool)); crsM = (pool + crsW - 1)/crsW; }
if(crsW > 8) crsW = 8; if(crsW < 1) crsW = 1; if(crsM < 1) crsM = 1;
}
static inline void ctrlCommit(int arm){
PROBE_HITA(PR_CTRL_COMMIT, arm != ARM_INC);
if(arm != ctrlInc){
prevInc = ctrlInc; verifyArm = arm;
verifyRefJ = lastJ[ctrlInc] >= -1e299 ? lastJ[ctrlInc] : -1.0;
ctrlInc = arm;
if(lastJ[arm] >= -1e299) lastIncJ = lastJ[arm];
for(int a = 0; a < ARM_N; a++)
if(lastJ[a] >= -1e299){ retired[a] = false; lossCnt[a] = 0; }
nbrLoss = 0; nbrRetired = false;
}
}
static inline int ctrlPickChallenger(){
if(forceChal >= 0){ int c = forceChal; forceChal = -1; return c; }
bool wantNbr = (expPtr++ & 1) != 0;
bool incParam = (ctrlInc == ARM_BARRIER || ctrlInc == ARM_WAVE || ctrlInc == ARM_CROSS);
if(wantNbr && incParam && !nbrRetired) return -2;
if(runnerUp >= 0 && runnerUp != ctrlInc && !retired[runnerUp]) return runnerUp;
if(incParam && !nbrRetired) return -2;
return -1;
}
static inline void ctrlSetNbr(){
nbrTrial = true; tBf = barBf; tW = wavW; tM = wavM;
if(ctrlInc == ARM_BARRIER){
tBf = (barBf + 1 + (nbrPtr % 2)) % 3;
} else {
long long W = (ctrlInc == ARM_WAVE) ? wavW : crsW;
long long M = (ctrlInc == ARM_WAVE) ? wavM : crsM;
switch(nbrPtr % 4){
case 0: W = min<long long>(8, W + 1); break;
case 1: W = max<long long>(1, W - 1); break;
case 2: M = max<long long>(1, (M*3)/2); break;
case 3: M = max<long long>(1, (M*2)/3); break;
}
tW = W; tM = M;
}
nbrPtr++;
}
static inline void ctrlOpenWindow(long long pool, long long prefillInfl){
ctrlWinOpen = true; winT0 = frameT; winTok0 = nTokens;
winPool0 = max(1LL, pool); winPoolMin = winPoolMax = winPool0;
winETasks = 0; winGapSum = 0.0; winGapN = 0; winDirty = false;
winRefGap = max(SLO2, ctrlGapAllN ? ctrlGapAllSum/(double)ctrlGapAllN : 0.0);
nbrTrial = false;
if(bracketIdx < 0) bracketIdx = 0;
bool ceilinged = ctrlIncNtp >= 0.97;
bool draining  = prefillInfl == 0 && 10*pool < 7*ctrlPeakPool;
bool canTrial  = pool >= 8 && nTokens >= 8*max(1LL, nAdmitted)
&& !ceilinged && !draining;
if(canTrial) while(bracketIdx < 5){
int a = bracketArms[bracketIdx];
if(a == ARM_CROSS && (K == 1 || planAffine == 1)){
bracketIdx++; continue;
}
if(a == ARM_GREEDY && engFrames == 0){
lastJ[a] = lastJ[ARM_INC];
defMask |= 1 << a;
bracketIdx++; continue;
}
if(a == ARM_WAVE || a == ARM_CROSS) ctrlSeedWave(pool);
if(ctrlArmDefer(a, prefillInfl)){
defMask |= 1 << a; bracketIdx++; continue; }
if(!ctrlArmSafe(a, pool, prefillInfl)){
lastJ[a] = -2e300; retired[a] = true; bracketIdx++; continue; }
break;
}
if(canTrial && bracketIdx < 5){
winArm = bracketArms[bracketIdx]; winKind = 1;
} else if(verifyArm >= 0){
winArm = ctrlInc; winKind = 3;
} else if(canTrial && (winSeq & 15) == 15 && ctrlInc != ARM_INC){
winArm = ARM_INC; winKind = 2;
} else if(canTrial && (winSeq & 7) == 7){
int c = -1;
for(int a = 1; a < ARM_N && c < 0; a++){
if(!(defMask & (1 << a)) || retired[a]) continue;
if(a == ARM_GREEDY && engFrames == 0) continue;
if(!ctrlArmDefer(a, prefillInfl)
&& ctrlArmSafe(a, pool, prefillInfl)){
c = a; defMask &= ~(1 << a);
}
}
if(c < 0) c = ctrlPickChallenger();
if(c == -2){ ctrlSetNbr(); winArm = ctrlInc; winKind = 2; }
else if(c >= 0 && !ctrlArmDefer(c, prefillInfl)
&& ctrlArmSafe(c, pool, prefillInfl)){
winArm = c; winKind = 2;
if(c == ARM_WAVE || c == ARM_CROSS) ctrlSeedWave(pool);
}
else { winArm = ctrlInc; winKind = 0; }
} else {
winArm = ctrlInc; winKind = 0;
}
winWarm = (winArm == winPrevArm) ? 0 : min(pool, (long long)
(stCount[S_DPRE_RUN]+stCount[S_UP_DEC]+stCount[S_WAIT_DPROC]
+stCount[S_DPROC_RUN]+stCount[S_DOWN_DEC]+stCount[S_WAIT_DPOST]
+stCount[S_DPOST_RUN]));
winPrevArm = winArm;
ctrlCur = winArm;
}
static int CTRLDBG = 0;
static const char* const armNm[ARM_N] = {"INC","GRDY","BARR","WAVE","CROSS"};
static inline void ctrlCloseWindow(long long pool){
ctrlWinOpen = false;
double J = -2e300;
bool guarded = winDirty || (2*winPoolMax > 3*winPoolMin);
if(!guarded){
double gm = winGapN ? winGapSum/(double)winGapN : 0.0;
J = ctrlJ((double)(nTokens - winTok0), frameT - winT0, gm, winGapN > 0);
guarded = (J <= -1e299);
}
winSeq++;
if(CTRLDBG)
fprintf(stderr, "CTRLW t=%.0f seq=%lld arm=%s%s kind=%d pool=%lld tok=%lld "
"dt=%.1f J=%.5f %s inc=%s\n", frameT, winSeq, armNm[winArm],
nbrTrial ? "*" : "", winKind, winPool0, nTokens - winTok0,
frameT - winT0, J <= -1e299 ? -1.0 : J,
guarded ? "GUARD" : "score", armNm[ctrlInc]);
if(guarded){
PROBE_HIT(PR_CTRL_GUARD);
ctrlCur = ctrlInc; nbrTrial = false; return;
}
PROBE_HITA(PR_CTRL_TRIAL, lastIncJ >= 0 && J > lastIncJ);
if(!nbrTrial) lastJ[winArm] = J;
if(winArm == ctrlInc && !nbrTrial){ lastIncJ = J; ctrlIncNtp = ctrlLastNtp; }
if(winKind == 1){
bracketIdx++;
while(bracketIdx < 5 && bracketArms[bracketIdx] == ARM_CROSS && K == 1)
bracketIdx++;
if(bracketIdx >= 5){
double jInc = lastJ[ARM_INC];
int best = ARM_INC;
for(int bi = 1; bi < 5; bi++){
int a = bracketArms[bi];
if(lastJ[a] <= -1e299) continue;
double marg = (a == ARM_GREEDY) ? 1.02 : 1.05;
if(lastJ[a] >= jInc*marg + 1e-12
&& lastJ[a] >= lastJ[best]*1.02 + 1e-12)
best = a;
}
int ru = -1;
for(int a = 0; a < ARM_N; a++){
if(a == best || lastJ[a] <= -1e299) continue;
if(ru < 0 || lastJ[a] > lastJ[ru]) ru = a;
}
runnerUp = ru;
ctrlCommit(best);
}
} else if(winKind == 3){
if(verifyRefJ >= 0 && J < 0.98*verifyRefJ){
ctrlInc = prevInc;
if(lastJ[ctrlInc] >= -1e299) lastIncJ = lastJ[ctrlInc];
PROBE_HITA(PR_CTRL_COMMIT, ctrlInc != ARM_INC);
}
verifyArm = -1;
} else if(winKind == 2){
double jInc = lastIncJ;
double marg = (nbrTrial || winArm == ARM_GREEDY || winArm == ARM_INC)
? 1.02 : 1.05;
if(jInc >= 0 && J > jInc*marg + 1e-12){
if(nbrTrial){
if(ctrlInc == ARM_BARRIER) barBf = tBf;
else if(ctrlInc == ARM_WAVE){ wavW = tW; wavM = tM; }
else if(ctrlInc == ARM_CROSS){ crsW = tW; crsM = tM; }
lastIncJ = J;
PROBE_HITA(PR_CTRL_COMMIT, ctrlInc != ARM_INC);
} else ctrlCommit(winArm);
} else {
if(nbrTrial){ if(++nbrLoss >= 2) nbrRetired = true; }
else if(winArm != ARM_INC
&& ++lossCnt[winArm] >= 2)
retired[winArm] = true;
}
} else {
if(!drainChecked && ctrlPeakPool > 0 && 10*pool < 7*ctrlPeakPool
&& ctrlInc != ARM_INC && ctrlInc != ARM_GREEDY){
drainChecked = true; forceChal = ARM_INC;
}
}
nbrTrial = false;
ctrlCur = ctrlInc;
}
static inline int ctrlStep(long long pool, bool pgFired, long long prefillInfl,
long long inflightDec){
ctrlLiveF = false;
if(!CTRL || REF_MODE) return ARM_INC;
if(pool > ctrlPeakPool) ctrlPeakPool = pool;
if(wTp < 0.25){
if(pool >= 4 && nTokens >= 32) PROBE_HIT(PR_CTRL_FENCE);
return ARM_INC;
}
if(!ctrlEntered){
if(pool >= 4 && nTokens >= 32) ctrlEntered = true;
else return ARM_INC;
}
ctrlLiveF = true;
if(CTRL_ARM > 0 && CTRL_ARM <= ARM_N){ ctrlCur = CTRL_ARM - 1; return ctrlCur; }
if(ctrlWinOpen && ctrlCur != ARM_INC && winRefGap > 0){
bool frz  = nTokens == winTok0 && inflightDec == 0 && !qDPre.empty()
&& frameT - winT0 > 2.0*winRefGap;
bool gaps = winGapN >= 4 && winGapSum > 2.0*winRefGap*(double)winGapN;
bool stal = frameT - winT0 > 4.0*winRefGap
&& nTokens - winTok0 < winPool0;
bool flip = (winKind == 1 || winKind == 2)
&& ctrlCur != ARM_GREEDY && ctrlArmDefer(ctrlCur, prefillInfl);
if(frz || gaps || stal || flip){
ctrlWinOpen = false; winSeq++; PROBE_HIT(PR_CTRL_GUARD);
int a = ctrlCur;
if(flip && !(frz || gaps || stal)){
defMask |= 1 << a;
if(winKind == 1) bracketIdx++;
} else if(winKind == 1){
lastJ[a] = -2e300; retired[a] = true; bracketIdx++;
} else if(winKind == 2){
if(nbrTrial){ nbrLoss += 2; nbrRetired = true; }
else if(a != ARM_INC){ lossCnt[a] += 2; retired[a] = true; }
} else if(ctrlInc != ARM_INC){
ctrlInc = ARM_INC; verifyArm = -1;
if(lastJ[ARM_INC] >= -1e299) lastIncJ = lastJ[ARM_INC];
PROBE_HITA(PR_CTRL_COMMIT, false);
}
nbrTrial = false; ctrlCur = ctrlInc;
}
}
if(ctrlWinOpen){
if(winWarm > 0){
if(nTokens - winTok0 >= winWarm){
winT0 = frameT; winTok0 = nTokens;
winPool0 = max(1LL, pool); winPoolMin = winPoolMax = winPool0;
winETasks = 0; winGapSum = 0.0; winGapN = 0;
winDirty = false; winWarm = 0;
} else if(pgFired) {   }
} else {
if(pgFired) winDirty = true;
if(pool < winPoolMin) winPoolMin = max(1LL, pool);
if(pool > winPoolMax) winPoolMax = pool;
long long tok  = nTokens - winTok0;
long long need = (winKind == 1 || winKind == 2) ? winPool0
: min(2*winPool0, max(winPool0, 128LL));
if(tok >= need || (winETasks >= 64 && tok >= winPool0))
ctrlCloseWindow(pool);
}
}
if(!ctrlWinOpen && pool >= 2) ctrlOpenWindow(pool, prefillInfl);
return ctrlWinOpen ? ctrlCur : ctrlInc;
}
static inline double remWork(int rid){
return (double)(numLayers - nextLs[rid]) / (double)numLayers * Cpproc.at((double)lin[rid]);
}
static inline int pickPProc(int k){
size_t bi = 0;
if(RSPT || PSPLIT){
for(size_t z=1; z<qPProc[k].size(); z++)
if(remWork(qPProc[k][z]) < remWork(qPProc[k][bi])) bi=z;
}
int rid = qPProc[k][bi];
qPProc[k].erase(qPProc[k].begin()+bi);
return rid;
}
static inline void emitPProc(int k, int rid){
int ls = nextLs[rid], le = numLayers;
if(PSPLIT && numLayers > 1){
bool contention;
if(THROT){
double rw = remWork(rid);
contention = false;
if(qDProc[k].empty()
&& nAdmitted > 0 && tdrSum >= SLO1 * (double)nAdmitted){
for(size_t z=0; z<qPProc[k].size() && !contention; z++)
if(2.0*remWork(qPProc[k][z]) < rw) contention = true;
for(size_t z=0; z<upPreV[k].size() && !contention; z++)
if(2.0*Cpproc.at((double)lin[upPreV[k][z]]) < rw) contention = true;
if(!contention && ppreRunRid >= 0 && remoteOf[ppreRunRid] == k
&& 2.0*Cpproc.at((double)lin[ppreRunRid]) < rw) contention = true;
if(!contention){
int u = -1;
if(SPT){ if(!qPPreS.empty() && !admitLPT) u = qPPreS.top().second; }
else if(!qPPre.empty()) u = qPPre.front();
if(u >= 0 && 2.0*Cpproc.at((double)lin[u]) < rw) contention = true;
}
}
} else {
contention = qPProc[k].size() >= 1
|| (stCount[S_WAIT_PPRE]+stCount[S_PPRE_RUN]+stCount[S_UP_PRE]) > 0;
}
if(contention){
double full = Cpproc.at((double)lin[rid]);
long long pieces = (long long)floor(PSPLIT_A * full / max(1e-9, S_cost));
if(pieces < 1) pieces = 1;
if(pieces > numLayers) pieces = numLayers;
int chunk = (int)((numLayers + pieces - 1) / pieces);
if(chunk < 1) chunk = 1;
if(ls + chunk < numLayers) le = ls + chunk;
if(THROT) PROBE_HITA(PR_PSPLIT_CUT, le < numLayers);
}
}
issuedWork[rid] = (double)(le-ls)/(double)numLayers * Cpproc.at((double)lin[rid]);
obuf.push_back('C'); oInt(k); OLIT(" P PROC "); oInt(ls); obuf.push_back(' '); oInt(le);
obuf.push_back(' '); oInt(k); obuf.push_back(' '); oInt(rid); obuf.push_back('\n');
setSt(rid,S_PPROC_RUN);
}
enum EAct { A_DPOST, A_DPRE, A_PPOST, A_PPRE };
int main(){
atexit(probeDump);
if(const char* s=getenv("ENGINE"))   ENGINE = atoi(s);
if(const char* s=getenv("ADMIT_W")) ADMIT_W = atoll(s);
if(const char* s=getenv("CPF"))      C_PREFILL_FIRST = atoi(s)!=0;
if(const char* s=getenv("REF"))      REF_MODE = atoi(s)!=0;
if(const char* s=getenv("COAL"))     COAL = atoi(s);
if(const char* s=getenv("EORD"))     EORD = s[0];
if(const char* s=getenv("MCAP"))     { MCAP = atoll(s); MCAP_MODE = 0; }
if(const char* s=getenv("MCAPMODE")) MCAP_MODE = atoi(s);
if(const char* s=getenv("SPT"))      SPT = atoi(s);
if(const char* s=getenv("AORD"))     AORD = atoi(s);
if(const char* s=getenv("WAVES"))    WAVES = max(1LL, atoll(s));
if(const char* s=getenv("LB"))       LB = atoi(s);
if(const char* s=getenv("PIPE"))     PIPE = atoi(s);
if(const char* s=getenv("HOLD"))     HOLD = atoi(s);
if(const char* s=getenv("ACOAL"))    ACOAL = atoi(s);
if(const char* s=getenv("ACOAL_LS")) ACOAL_LS = atof(s);
if(const char* s=getenv("ACOAL_ON")) ACOAL_ON = atof(s);
if(const char* s=getenv("ACOAL_OFF"))ACOAL_OFF= atof(s);
if(const char* s=getenv("ACOAL_E"))  ACOAL_E  = atof(s);
if(const char* s=getenv("ACOAL_G"))  ACOAL_G  = atof(s);
if(const char* s=getenv("WPIPE"))    WPIPE = atoi(s);
if(const char* s=getenv("RSPT"))     RSPT  = atoi(s);
if(const char* s=getenv("PSPT"))     PSPT  = atoi(s);
if(const char* s=getenv("TDRP"))     TDRP  = atoi(s);
if(const char* s=getenv("TDRP_BETA")) TDRP_BETA = atof(s);
if(const char* s=getenv("KUSE"))     KUSE  = atoi(s);
if(const char* s=getenv("PSPLIT"))   PSPLIT = atoi(s);
if(const char* s=getenv("PGUARD"))   PGUARD = atoi(s);
if(const char* s=getenv("PGUARD_L")) PGUARD_L = atof(s);
if(const char* s=getenv("V8DBG"))    V8DBG = atoi(s);
if(const char* s=getenv("PSPLIT_A")) PSPLIT_A = atof(s);
if(const char* s=getenv("THROT"))    THROT = atoi(s);
if(const char* s=getenv("THROT_F"))  THROT_F = atoll(s);
if(const char* s=getenv("THROT_Q"))  THROT_Q = atof(s);
if(const char* s=getenv("CTRL"))     CTRL = atoi(s);
if(const char* s=getenv("CTRL_ARM")) CTRL_ARM = atoi(s);
if(const char* s=getenv("CTRLDBG"))  CTRLDBG = atoi(s);
K=(int)RI(); S_cost=RD(); latency=RD(); bwGbps=RD(); bytesPerTok=RD(); numLayers=(int)RI();
SLO1=RD();SLO2=RD();tpUB=RD();tpBase=RD();distBase=RD();wTp=RD();wC=RD();
int N=(int)RI();
for(int i=0;i<N;i++){ double bs=RD(); double v[6]; for(int j=0;j<6;j++) v[j]=RD();
Curve* cs[6]={&Cppre,&Cpproc,&Cppost,&Cdpre,&Cdproc,&Cdpost};
for(int j=0;j<6;j++) if(v[j]>=0) cs[j]->pts.push_back({bs,v[j]}); }
Cppre.finalize();Cpproc.finalize();Cppost.finalize();Cdpre.finalize();Cdproc.finalize();Cdpost.finalize();
if(MCAP_MODE && wC > 0 && tpUB > tpBase){
auto X = [&](double n){ return latency + 8.0*n*bytesPerTok/(bwGbps*1e6); };
double bestS = -1; long long bestM = (long long)4e18;
for(long long m=1; m<=4096; m = (m<8? m+1 : (long long)(m*1.25)+1)){
double share = ceil((double)m/K);
double eRound  = 2*S_cost + Cdpre.at((double)m) + Cdpost.at((double)m);
double rRound  = S_cost + Cdproc.at(share);
double tpPred  = m / max(eRound, max(rRound*K/(double)K, max(X(m), X(share))));
double tpotPred= (S_cost+Cdpre.at((double)m)) + X(share) + (S_cost+Cdproc.at(share))
+ X((double)m) + (S_cost+Cdpost.at((double)m));
double ntp = (tpPred-tpBase)/(tpUB-tpBase); ntp = max(0.0, min(1.0, ntp));
double exc = max(0.0, (tpotPred-SLO2)/SLO2);
double nc  = distBase > 0 ? max(0.0, 1.0-exc/distBase) : (exc==0?1.0:0.0);
double sc  = wTp*ntp + wC*nc;
if(sc > bestS + 1e-12){ bestS = sc; bestM = m; }
}
MCAP = bestM;
}
if(AORD == 0) SPT = 0;
else if(AORD == 2) admitLPT = true;
else if(AORD == 3) admitLPT = (wTp > wC);
if(THROT_F <= 0) THROT_F = 2;
assert(THROT_F >= 1);
if(PSPLIT < 0) PSPLIT = (THROT && wC >= 0.45 && numLayers >= 4) ? 1 : 0;
mC.assign(K,0.0); actCnt.assign(K,0); upPreV.assign(K,{}); inflWavesK.assign(K,0);
loadCnt.assign(K,0); loadWork.assign(K,0.0); busyC.assign(K,0); qPProc.assign(K,deque<int>()); qDProc.assign(K,vector<int>());
obuf.reserve(1<<16); body.reserve(1<<16);
vector<int> dpostFlat; vector<char> finFlag;
for(;;){
if(!readTok()) break;
if(tok[0]=='E'&&tok[1]=='N'&&tok[2]=='D') break;
hashBytes(tok, strlen(tok));
frameT = strtod(tok, nullptr);
if(!haveT0){ mT0 = frameT; haveT0 = true; }
long long e=RI(); dpostFlat.clear();
for(long long i=0;i<e;i++){
if(!readTok()) return 0;
char t0=tok[0], t1=tok[1];
if(t0=='A'){ int rid=(int)RI(); long long L=RI(); ensureRid(rid);
lin[rid]=(int)L; arrTime[rid]=frameT; setSt(rid,S_WAIT_PPRE);
if(SPT){
double key = THROT ? pathCost((double)L) : (double)L;
if(admitLPT) key = -key;
qPPreS.push({key,rid}); }
else qPPre.push_back(rid);
} else if(t0=='T'){
readTok(); bool local=(tok[0]=='E'); int sIdx= local?-1:atoi(tok+1);
readTok(); char stage=tok[0];
int slen=readTok(); bool isPre=(slen==3); bool isProc=(!isPre&&tok[1]=='R');
if(stage=='P'){
if(isPre){ RI(); int rid=(int)RI(); double du=RD(); busyE=false;
mE+=S_cost+du; mTask++;
if(ppreRunRid==rid) ppreRunRid=-1;
if(rid<(int)st.size()&&st[rid]==S_PPRE_RUN){ setSt(rid,S_UP_PRE);
int rr=remoteOf[rid]; if(rr>=0&&rr<K) upPreV[rr].push_back(rid); }
} else if(isProc){ RI(); long long ple=RI(); int r=(int)RI(); int rid=(int)RI(); double du=RD();
{ int rr=(r>=0&&r<K)?r:sIdx; if(rr>=0&&rr<K){ mC[rr]+=S_cost+du; mTask++; } }
if(r>=0&&r<K) busyC[r]=0; else if(sIdx>=0) busyC[sIdx]=0;
if(rid<(int)st.size()&&st[rid]==S_PPROC_RUN){
int rr = (r>=0&&r<K)?r:sIdx;
if(rr>=0) loadWork[rr] = max(0.0, loadWork[rr]-(issuedWork[rid]+S_cost));
if((int)ple >= numLayers){ setSt(rid,S_DOWN_PRE); }
else { nextLs[rid]=(int)ple; setSt(rid,S_WAIT_PPROC);
if(rr>=0) qPProc[rr].push_back(rid); } }
} else { RI(); int rid=(int)RI(); double du=RD(); busyE=false;
mE+=S_cost+du; mTask++;
if(rid<(int)st.size()&&st[rid]==S_PPOST_RUN){ setSt(rid,S_WAIT_DPRE); qDPre.push_back(rid); nAdmitted++; actAdd(remoteOf[rid]); tdrSum += frameT - arrTime[rid]; } }
} else {
if(isPre){ RI(); long long m=RI();
for(long long j=0;j<m;j++){ int rid=(int)RI(); if(rid<(int)st.size()&&st[rid]==S_DPRE_RUN) setSt(rid,S_UP_DEC); }
{ double du=RD(); mE+=S_cost+du; mTask++; } busyE=false;
} else if(isProc){ int r=(int)RI(); long long m=RI();
for(long long j=0;j<m;j++){ int rid=(int)RI(); if(rid<(int)st.size()&&st[rid]==S_DPROC_RUN) setSt(rid,S_DOWN_DEC); }
{ double du=RD(); int rr=(r>=0&&r<K)?r:sIdx; if(rr>=0&&rr<K){ mC[rr]+=S_cost+du; mTask++; } }
if(r>=0&&r<K) busyC[r]=0; else if(sIdx>=0) busyC[sIdx]=0;
} else { RI(); long long m=RI();
for(long long j=0;j<m;j++) dpostFlat.push_back((int)RI());
{ double du=RD(); mE+=S_cost+du; mTask++; } busyE=false; }
}
} else if(t0=='X'){
readTok(); bool up=(tok[0]=='U'); int r=(int)RI();
double xsz=RD();
{ double xd = latency + 8.0*xsz/(bwGbps*1e6);
if(up){ mUp+=xd; mUpLat+=latency; mUpN++; }
else  { mDn+=xd; mDnLat+=latency; mDnN++; } }
readTok(); bool pre=(tok[0]=='P'); long long m=RI();
for(long long j=0;j<m;j++){ int rid=(int)RI(); if(rid>=(int)st.size()) continue;
if(up){ if(pre){ if(st[rid]==S_UP_PRE){setSt(rid,S_WAIT_PPROC); qPProc[r].push_back(rid);
int rr=remoteOf[rid]; if(rr>=0&&rr<K){ auto& v=upPreV[rr];
for(size_t z=0;z<v.size();z++) if(v[z]==rid){ v[z]=v.back(); v.pop_back(); break; } } } }
else   { if(st[rid]==S_UP_DEC){setSt(rid,S_WAIT_DPROC); qDProc[r].push_back(rid);} } }
else  { if(pre){ if(st[rid]==S_DOWN_PRE){setSt(rid,S_WAIT_PPOST); qPPost.push_back(rid);} }
else   { if(st[rid]==S_DOWN_DEC){setSt(rid,S_WAIT_DPOST); qDPost.push_back(rid);} } }
}
} else if(t0=='F'&&t1=='I'){ int rid=(int)RI();
if((int)finFlag.size()<=rid) finFlag.resize(rid+1,0); finFlag[rid]=1;
} else return 0;
}
for(int rid: dpostFlat){
if(rid>=(int)st.size()||st[rid]!=S_DPOST_RUN) continue;
waveDone(rid); nTokens++;
if(lastTokT[rid] >= 0.0){ double g = frameT - lastTokT[rid];
gapPush(g);
ctrlGapAllSum += g; ctrlGapAllN++;
if(ctrlWinOpen && winWarm == 0){ winGapSum += g; winGapN++; }
}
else gapExposed++;
lastTokT[rid] = frameT;
if(rid<(int)finFlag.size()&&finFlag[rid]){ setSt(rid,S_FIN); nFin++; actDel(remoteOf[rid]);
int r=remoteOf[rid]; if(r>=0) loadCnt[r]--; if(REF_MODE) refActive=-1;
gapExposed--;
} else { setSt(rid,S_WAIT_DPRE); qDPre.push_back(rid); }
}
meters();
{
double lk = max(occUp, occDn), other = max(occE, occC);
if(bottleneck==3 && latShare >= ACOAL_LS && lk >= other + ACOAL_ON) linkBound = true;
else if(lk < other - ACOAL_OFF || latShare < ACOAL_LS*0.6)          linkBound = false;
totFrames++; if(linkBound) armedFrames++;
}
body.clear(); obuf.swap(body); int nAssign=0;
if(!busyE){
planWM();
bool engineOn = ENGINE && !REF_MODE;
EAct order[4];
bool prefillFirst = (nAdmitted - nFin) < ADMIT_W;
long long inflightDec = stCount[S_UP_DEC]+stCount[S_WAIT_DPROC]
+ stCount[S_DPROC_RUN]+stCount[S_DOWN_DEC]+stCount[S_DPOST_RUN];
if(EORD=='A' || !prefillFirst){ order[0]=A_DPOST; order[1]=A_DPRE; order[2]=A_PPOST; order[3]=A_PPRE; }
else if(EORD=='B')            { order[0]=A_PPOST; order[1]=A_PPRE; order[2]=A_DPOST; order[3]=A_DPRE; }
else if(EORD=='C')            { order[0]=A_DPOST; order[1]=A_PPOST; order[2]=A_PPRE;  order[3]=A_DPRE; }
else if(inflightDec > 0)      { order[0]=A_DPOST; order[1]=A_PPOST; order[2]=A_PPRE;  order[3]=A_DPRE; }
else                          { order[0]=A_DPOST; order[1]=A_DPRE;  order[2]=A_PPOST; order[3]=A_PPRE; }
long long inbound = (COAL==0 || WPIPE>1) ? 0
: (COAL==1 ? stCount[S_DPROC_RUN]+stCount[S_DOWN_DEC]
: stCount[S_UP_DEC]+stCount[S_WAIT_DPROC]+stCount[S_DPROC_RUN]+stCount[S_DOWN_DEC]);
long long joinable = stCount[S_WAIT_PPRE]+stCount[S_PPRE_RUN]+stCount[S_UP_PRE]
+ stCount[S_WAIT_PPROC]+stCount[S_PPROC_RUN]+stCount[S_DOWN_PRE]
+ stCount[S_WAIT_PPOST]+stCount[S_PPOST_RUN]
+ stCount[S_UP_DEC]+stCount[S_WAIT_DPROC]+stCount[S_DPROC_RUN]
+ stCount[S_DOWN_DEC]+stCount[S_WAIT_DPOST]+stCount[S_DPOST_RUN];
long long pool = max(1LL, nAdmitted - nFin);
long long dpreTarget;
if(HOLD == 2)      dpreTarget = (pool + 1) / 2;
else if(HOLD == 3) dpreTarget = (pool * 3 + 3) / 4;
else if(HOLD == 5) dpreTarget = kneeSize(pool);
else if(HOLD == 4) dpreTarget = scoreTarget(pool);
else if(PIPE)      dpreTarget = waveSize(pool);
else               dpreTarget = (long long)4e18;
bool holdDPre = HOLD && !REF_MODE && joinable > 0
&& (long long)qDPre.size() < dpreTarget;
if(!HOLD && ACOAL && !REF_MODE && linkBound && joinable > 0
&& occE + ACOAL_E < occMax
&& (long long)qDPre.size() < kneeSize(pool)
&& linkGainOK((long long)qDPre.size(), kneeSize(pool)))
holdDPre = true;
if(!HOLD && ACOAL >= 2 && !REF_MODE && joinable > 0
&& (ACOAL >= 3 || bottleneck == 1)
&& (long long)qDPre.size() < eKnee(pool)
&& eGainOK((long long)qDPre.size(), eKnee(pool)))
holdDPre = true;
long long prefillInflight = stCount[S_WAIT_PPRE]+stCount[S_PPRE_RUN]+stCount[S_UP_PRE]
+ stCount[S_WAIT_PPROC]+stCount[S_PPROC_RUN]+stCount[S_DOWN_PRE]
+ stCount[S_WAIT_PPOST]+stCount[S_PPOST_RUN];
if(PGUARD && !REF_MODE && prefillInflight > 0
&& (PGUARD < 2 || wC > 0.0))
holdDPre = true;
long long upSeg = stCount[S_PPRE_RUN] + stCount[S_UP_PRE];
bool thrArmed = THROT && !REF_MODE && wTp < (CTRL ? 0.7 : 0.9)
&& nAdmitted > 0
&& tdrSum > THROT_Q * SLO1 * (double)nAdmitted
&& tdrSum - SLO1 * (double)nAdmitted
< distBase * SLO1 * (double)nAdmitted;
bool thrGate  = thrArmed && upSeg >= THROT_F;
bool pgFiredNow = false;
if(THROT && !REF_MODE && stCount[S_UP_PRE] > 0 && !qDPre.empty()
&& (thrArmed || wC >= 0.6)){
bool pgHold = thrArmed;
if(!pgHold){
if(pg2Since < 0) pg2Since = frameT;
pgHold = (gapExposed == 0)
|| (frameT - pg2Since < 0.90*SLO2 - tpotLive());
}
if(pgHold){
PROBE_HIT(PR_PG2_HOLD);
holdDPre = true; pgFiredNow = true;
assert(stCount[S_UP_PRE] > 0);
}
} else pg2Since = -1.0;
bool holdDPost = (!REF_MODE) && inbound > 0 && !qDPost.empty();
bool anyOther = !qPPost.empty() || (!(SPT?qPPreS.empty():qPPre.empty()) && !thrGate)
|| (!qDPre.empty() && !holdDPre);
if(holdDPost && !anyOther) holdDPost = false;
long long ctrlPool = nAdmitted - nFin;
int mArm = ctrlStep(ctrlPool, pgFiredNow, prefillInflight, inflightDec);
long long dpostTarget = 0;
bool pureDecode = false;
if(engineOn && mArm == ARM_INC){
long long prefillInflight = stCount[S_WAIT_PPRE]+stCount[S_PPRE_RUN]
+stCount[S_UP_PRE]+stCount[S_WAIT_PPROC]+stCount[S_PPROC_RUN]
+stCount[S_DOWN_PRE]+stCount[S_WAIT_PPOST]+stCount[S_PPOST_RUN];
pureDecode = (prefillInflight == 0)
&& (nTokens >= 8 * max(1LL, nAdmitted))
&& (10*(nAdmitted - nFin) >= 7*planPeakP)
&& (planAffine == 1 || K == 1);
}
if(engineOn && pureDecode){
engFrames++;
long long expectedMore = stCount[S_DPRE_RUN]+stCount[S_UP_DEC]
+stCount[S_WAIT_DPROC]+stCount[S_DPROC_RUN]+stCount[S_DOWN_DEC];
dpostTarget = min(planM, (long long)qDPost.size() + expectedMore);
holdDPre  = (inflightWaves >= planW);
bool dpreGateFull = ((long long)qDPre.size() >= planM) && !holdDPre;
holdDPost = !qDPost.empty()
&& (long long)qDPost.size() < dpostTarget
&& dpreGateFull;
}
int fireMode = 0;
if(mArm != ARM_INC){
long long pool2 = max(1LL, ctrlPool);
if(mArm == ARM_BARRIER){
int bf = nbrTrial ? tBf : barBf;
long long tgt = bf == 2 ? (pool2 + 1)/2
: bf == 1 ? (pool2*3 + 3)/4 : (long long)4e18;
if(joinable > 0 && (long long)qDPre.size() < tgt) holdDPre = true;
} else if(mArm == ARM_WAVE){
long long W = nbrTrial ? tW : wavW, M = nbrTrial ? tM : wavM;
if(W < 1) W = 1; if(M < 1) M = 1;
int cnt[9] = {0};
for(int rid : qDPre){ int r = remoteOf[rid];
if(r >= 0 && r < K && r < 9) cnt[r]++; }
wavFireK = -1; wavFireTake = 0;
for(int c = 0; c < K && c < 9; c++)
if(cnt[c] > 0 && inflWavesK[c] < W && cnt[c] > (int)wavFireTake){
wavFireK = c; wavFireTake = cnt[c]; }
if(wavFireTake > M) wavFireTake = M;
holdDPre = (wavFireK < 0);
long long expectedMore = stCount[S_DPRE_RUN]+stCount[S_UP_DEC]
+stCount[S_WAIT_DPROC]+stCount[S_DPROC_RUN]+stCount[S_DOWN_DEC];
dpostTarget = min(M, (long long)qDPost.size() + expectedMore);
bool gateFull = (wavFireK >= 0) && (wavFireTake >= M);
holdDPost = !qDPost.empty()
&& (long long)qDPost.size() < dpostTarget && gateFull;
fireMode = 1;
} else if(mArm == ARM_CROSS){
long long W = nbrTrial ? tW : crsW, M = nbrTrial ? tM : crsM;
if(W < 1) W = 1; if(M < 1) M = 1;
holdDPre = (inflightWaves >= W);
long long expectedMore = stCount[S_DPRE_RUN]+stCount[S_UP_DEC]
+stCount[S_WAIT_DPROC]+stCount[S_DPROC_RUN]+stCount[S_DOWN_DEC];
dpostTarget = min(M, (long long)qDPost.size() + expectedMore);
bool gateFull = ((long long)qDPre.size() >= M) && !holdDPre;
holdDPost = !qDPost.empty()
&& (long long)qDPost.size() < dpostTarget && gateFull;
fireMode = 2;
}
if(pgFiredNow) holdDPre = true;
bool any2 = !qPPost.empty()
|| (!(SPT?qPPreS.empty():qPPre.empty()) && !thrGate)
|| (!qDPre.empty() && !holdDPre);
if(holdDPost && !any2) holdDPost = false;
}
for(int oi=0; oi<4 && !busyE; oi++){
switch(order[oi]){
case A_DPOST:
if(pureDecode && !qDPost.empty() && holdDPost) PROBE_HIT(PR_E1_DPOST_HOLD);
if(!qDPost.empty() && !holdDPost){
size_t take = REF_MODE ? 1 : min<size_t>(qDPost.size(), (size_t)min<long long>(MCAP, (long long)qDPost.size()));
if(pureDecode) PROBE_HITA(PR_E1_DPOST_FIRE, (long long)take >= dpostTarget);
OLIT("E D POST -1 "); oInt((long long)take);
for(size_t z=0; z<take; z++){ int rid=qDPost[z]; obuf.push_back(' '); oInt(rid); setSt(rid,S_DPOST_RUN); }
obuf.push_back('\n');
qDPost.erase(qDPost.begin(), qDPost.begin()+take);
if(ctrlWinOpen) winETasks++;
busyE=true; nAssign++;
} break;
case A_DPRE:
if(pureDecode && !qDPre.empty() && holdDPre) PROBE_HIT(PR_E1_DPRE_HOLD);
if(!qDPre.empty() && !holdDPre){
if(fireMode == 1){
size_t take = (size_t)max(1LL, wavFireTake);
if(ctrlLiveF) PROBE_HIT(PR_ARM_WAVE);
OLIT("E D PRE -1 "); oInt((long long)take);
waveFire(wavFireK);
size_t used = 0; vector<int> keep; keep.reserve(qDPre.size());
for(int rid : qDPre){
if(remoteOf[rid] == wavFireK && used < take){
obuf.push_back(' '); oInt(rid);
setSt(rid,S_DPRE_RUN); waveAdd(rid); used++;
} else keep.push_back(rid);
}
obuf.push_back('\n'); qDPre.swap(keep);
if(ctrlWinOpen) winETasks++;
busyE=true; nAssign++; break;
}
if(fireMode == 2){
long long M = nbrTrial ? tM : crsM;
size_t take = min(qDPre.size(), (size_t)max(1LL, M));
if(ctrlLiveF) PROBE_HIT(PR_ARM_CROSS);
OLIT("E D PRE -1 "); oInt((long long)take);
waveFire();
for(size_t z=0; z<take; z++){ int rid=qDPre[z]; obuf.push_back(' '); oInt(rid); setSt(rid,S_DPRE_RUN); waveAdd(rid); }
obuf.push_back('\n');
qDPre.erase(qDPre.begin(), qDPre.begin()+take);
if(ctrlWinOpen) winETasks++;
busyE=true; nAssign++; break;
}
if(pureDecode){
size_t take;
if(planAffine){
int cnt[9] = {0};
for(int rid : qDPre) cnt[remoteOf[rid]]++;
int bc = 0;
for(int c = 1; c < K; c++) if(cnt[c] > cnt[bc]) bc = c;
take = min((size_t)cnt[bc], (size_t)max(1LL, planM));
if((long long)take >= planM) PROBE_HIT(PR_E1_DPRE_M);
else                         PROBE_HIT(PR_E1_DPRE_IDLE);
if(ctrlLiveF) PROBE_HIT(PR_ARM_INC);
OLIT("E D PRE -1 "); oInt((long long)take);
waveFire();
size_t used = 0; vector<int> keep; keep.reserve(qDPre.size());
for(int rid : qDPre){
if(remoteOf[rid] == bc && used < take){
obuf.push_back(' '); oInt(rid);
setSt(rid,S_DPRE_RUN); waveAdd(rid); used++;
} else keep.push_back(rid);
}
obuf.push_back('\n'); qDPre.swap(keep);
if(ctrlWinOpen) winETasks++;
busyE=true; nAssign++; break;
}
take = min(qDPre.size(), (size_t)max(1LL, planM));
if((long long)take >= planM) PROBE_HIT(PR_E1_DPRE_M);
else                         PROBE_HIT(PR_E1_DPRE_IDLE);
if(ctrlLiveF) PROBE_HIT(PR_ARM_INC);
OLIT("E D PRE -1 "); oInt((long long)take);
waveFire();
for(size_t z=0; z<take; z++){ int rid=qDPre[z]; obuf.push_back(' '); oInt(rid); setSt(rid,S_DPRE_RUN); waveAdd(rid); }
obuf.push_back('\n');
qDPre.erase(qDPre.begin(), qDPre.begin()+take);
if(ctrlWinOpen) winETasks++;
busyE=true; nAssign++; break;
}
if(WPIPE > 1 && !REF_MODE){
int W = min(WPIPE, K); int cnt[8+1]={0};
for(int rid : qDPre) cnt[cohortOf(rid)]++;
int bc=0; for(int c=1;c<W;c++) if(cnt[c]>cnt[bc]) bc=c;
long long cap = min<long long>(MCAP, tdrCap());
OLIT("E D PRE -1 "); oInt((long long)min<long long>(cnt[bc],cap));
long long used=0; vector<int> keep; keep.reserve(qDPre.size());
waveFire();
for(int rid : qDPre){
if(cohortOf(rid)==bc && used<cap){
obuf.push_back(' '); oInt(rid); setSt(rid,S_DPRE_RUN); used++; waveAdd(rid);
} else keep.push_back(rid);
}
obuf.push_back('\n'); qDPre.swap(keep);
busyE=true; nAssign++; break;
}
size_t take = qDPre.size();
if(WAVES > 1) take = (size_t)max(1LL, ((long long)take + WAVES - 1) / WAVES);
else { long long ws = waveSize(max(1LL, nAdmitted - nFin));
if(ws < (long long)take) take = (size_t)ws; }
take = min<size_t>(take, (size_t)min<long long>(MCAP, (long long)qDPre.size()));
take = min<size_t>(take, (size_t)max(1LL, tdrCap()));
if(REF_MODE) take = 1;
PROBE_HIT(PR_ENG0);
if(ctrlLiveF)
PROBE_HIT(mArm == ARM_GREEDY  ? PR_ARM_GREEDY :
mArm == ARM_BARRIER ? PR_ARM_BARRIER : PR_ARM_INC);
OLIT("E D PRE -1 "); oInt((long long)take);
waveFire();
for(size_t z=0; z<take; z++){ int rid=qDPre[z]; obuf.push_back(' '); oInt(rid); setSt(rid,S_DPRE_RUN); waveAdd(rid); }
obuf.push_back('\n');
qDPre.erase(qDPre.begin(), qDPre.begin()+take);
if(ctrlWinOpen) winETasks++;
busyE=true; nAssign++;
} break;
case A_PPOST:
if(!qPPost.empty()){
int rid;
if(PSPT){ size_t bi=0; for(size_t z=1;z<qPPost.size();z++)
if(lin[qPPost[z]]<lin[qPPost[bi]]) bi=z;
rid=qPPost[bi]; qPPost.erase(qPPost.begin()+bi); }
else    { rid=qPPost.front(); qPPost.pop_front(); }
OLIT("E P POST "); oInt(remoteOf[rid]); obuf.push_back(' '); oInt(rid); obuf.push_back('\n');
setSt(rid,S_PPOST_RUN); busyE=true; nAssign++;
} break;
case A_PPRE:
if(!(SPT?qPPreS.empty():qPPre.empty()) && !(REF_MODE && refActive>=0)){
if(thrGate){ PROBE_HIT(PR_THR_HOLD); assert(upSeg >= 1); break; }
if(THROT) PROBE_HIT(PR_THR_PASS);
int rid; if(SPT){ rid=qPPreS.top().second; qPPreS.pop(); }
else  { rid=qPPre.front(); qPPre.pop_front(); }
int r=pickRemote(rid); remoteOf[rid]=r; loadCnt[r]++;
loadWork[r] += Cpproc.at((double)lin[rid]) + S_cost;
if(REF_MODE) refActive=rid;
OLIT("E P PRE "); oInt(r); obuf.push_back(' '); oInt(rid); obuf.push_back('\n');
setSt(rid,S_PPRE_RUN); ppreRunRid=rid; busyE=true; nAssign++;
} break;
}
}
}
for(int k=0;k<K;k++){
if(busyC[k]) continue;
bool didP=false;
if(C_PREFILL_FIRST && !qPProc[k].empty()){
int rid = pickPProc(k);
emitPProc(k, rid);
busyC[k]=1; nAssign++; didP=true;
}
if(didP) continue;
if(!qDProc[k].empty()){
size_t take = REF_MODE ? 1 : qDProc[k].size();
obuf.push_back('C'); oInt(k); OLIT(" D PROC "); oInt(k); obuf.push_back(' '); oInt((long long)take);
for(size_t z=0; z<take; z++){ int rid=qDProc[k][z]; obuf.push_back(' '); oInt(rid); setSt(rid,S_DPROC_RUN); }
obuf.push_back('\n');
qDProc[k].erase(qDProc[k].begin(), qDProc[k].begin()+take);
busyC[k]=1; nAssign++;
} else if(!C_PREFILL_FIRST && !qPProc[k].empty()){
int rid = pickPProc(k);
emitPProc(k, rid);
busyC[k]=1; nAssign++;
}
}
obuf.swap(body); oInt(nAssign); obuf.push_back('\n'); obuf.append(body); flushOut();
}
if(V8DBG){
fprintf(stderr, "V8 occE=%.3f occC=%.3f occUP=%.3f occDN=%.3f latShare=%.3f "
"bottleneck=%s armed=%lld/%lld\n",
occE, occC, occUp, occDn, latShare,
bottleneck==1?"E":bottleneck==2?"REMOTE":bottleneck==3?"LINK":"none",
armedFrames, totFrames);
}
return 0;
}
