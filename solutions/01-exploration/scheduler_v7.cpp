// CF 2251A - Edge-Cloud Collaborative Scheduling.  v2: admission-aware greedy.
#include <bits/stdc++.h>
#include <unistd.h>
using namespace std;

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

static vector<uint8_t> st; static vector<int> lin, remoteOf, loadCnt;
static vector<double> loadWork;   // queued prefill_proc ms still owed to each remote
static vector<char> busyC; static bool busyE=false;
static deque<int> qPPost;
static priority_queue<pair<int,int>, vector<pair<int,int>>, greater<pair<int,int>>> qPPreS; // SPT
static deque<int> qPPre; static vector<deque<int>> qPProc;
static vector<int> qDPre,qDPost; static vector<vector<int>> qDProc;
static long long nAdmitted=0, nFin=0;
static vector<double> arrTime;
static double tdrSum=0.0, frameT=0.0, t0=-1.0, eBusy=0.0;
static double UTHRESH = 0.85;
static long long stCount[20];
static inline void setSt(int rid, uint8_t ns){ stCount[st[rid]]--; st[rid]=ns; stCount[ns]++; }

/* ---- tunables (env only; defaults are what gets submitted) ---- */
static long long ADMIT_W = (long long)4e18;   // prefill-first while (admitted-finished) < W
static bool  C_PREFILL_FIRST = true;          // remote: P PROC before D PROC
static bool  REF_MODE = false;                // one-request-at-a-time reference
static int   refActive = -1;
static int   COAL = 1;                        // 0 off, 1 wait for D PROC/DOWN, 2 wait for whole wave
static char  EORD = 'B';                      // A=decode-first B=prefill-first C=token,prefill,round
static long long MCAP = (long long)4e18;      // max decode group size
static int   SPT = 1;                         // admit smallest L_in first (minimises mean TDR)
static long long WAVES = 1;                   // split the ready pool into W pipelined D PRE waves
static int   MCAP_MODE = 0;                   // batch caps measured HARMFUL under load: queueing
                                              // makes TPOT ~ P*(2S+dpre(m)+dpost(m))/m, i.e. it FALLS
                                              // as m grows.  Kept only as an experiment switch.

static inline void ensureRid(int rid){
    if((int)st.size()<=rid){ size_t n=(size_t)rid+1; st.resize(n,S_NONE); lin.resize(n,1); remoteOf.resize(n,-1); arrTime.resize(n,0.0);} }
static int HOLD = 1;   // 1 = do not fire an under-sized D PRE while members are still inbound
static int PIPE = 0;   // table-derived wave split: measured HARMFUL (it multiplies the
                       // per-group link latency).  Kept as an experiment switch only.   // 1 = derive the pipeline wave count from the task-time table
static int LB = 1;   // 1 = balance predicted remote WORK, 0 = balance request count
static inline int pickRemote(int rid){
    int b=0;
    if(LB){ for(int i=1;i<K;i++) if(loadWork[i] < loadWork[b]) b=i; }
    else  { for(int i=1;i<K;i++) if(loadCnt[i]  < loadCnt[b])  b=i; }
    (void)rid; return b;
}

/* ------------------------------------------------------------------ *
 *  Pipeline width.
 *  One giant decode group makes E and the remotes strictly alternate: E
 *  idles for the whole remote+link round trip.  Splitting the ready pool
 *  into W waves lets E work on wave i+1 while wave i is away, at the cost
 *  of paying S (and the sub-linear table) W times instead of once.
 *  With pool P split W ways (m = P/W) the steady-state cycle is
 *      C = max( W*E_work(m),  E_work(m)+roundtrip(m),  W*(S+dproc(m/K)) )
 *  and throughput is P/C.  Maximise over W -- purely from the table, no
 *  measurement, and it degenerates to W=1 (take everything) whenever the
 *  round trip is small next to E's own work.
 * ------------------------------------------------------------------ */
/* ------------------------------------------------------------------ *
 *  Score-aware batch target.
 *  Holding turns the decode loop into a synchronised barrier, and under a
 *  barrier there is no queueing -- so the model below is EXACT rather than
 *  a proxy: a group of m cycles once per cycle(m), giving tpot = cycle(m)
 *  and tp = m/cycle(m).  Every constant it needs (SLO1/SLO2, tp_base,
 *  tp_UB, dist_base, w_tp, w_c) is handed to us on the scoring line, and
 *  the TDR excess is measured live, so we can maximise the judge's own
 *  formula instead of guessing.  Throughput-weighted tests get a large m
 *  (batch hard); latency-weighted tests get m=1 (stay work-conserving).
 * ------------------------------------------------------------------ */
static long long cachedTarget = 1, cachedKey = -1;
static long long kneeTarget = 1, kneeKey = -1;

/* Knee of the per-token cost curve.
   cyc(m,P) = time for the whole pool P to emit one token each, using groups of m.
   Holding only pays if the group we would fire now is materially worse than the
   best achievable size; the smallest m within 10% of the optimum is that point.
   Uses ONLY the task-time table and the transfer formula -- no scoring constants,
   so it behaves the same whether a test is throughput- or latency-weighted, and
   it degenerates to "fire immediately" whenever the cost curve is already flat. */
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
        double groups= ceil(P/mm);                      // groups per full sweep of the pool
        double eW    = groups * (2*S_cost + Cdpre.at(mm) + Cdpost.at(mm));
        double rW    = groups * (S_cost + Cdproc.at(share));          // per remote
        double upW   = groups * (K*latency + 8.0*mm*bytesPerTok/(bwGbps*1e6));
        double dnW   = upW;                                            // symmetric
        double lat1  = 2*S_cost + Cdpre.at(mm) + Cdpost.at(mm)
                     + X(share) + S_cost + Cdproc.at(share) + X(mm);   // one group's own round trip
        double cyc   = max(max(eW, rW), max(max(upW, dnW), lat1));     // time for every request to emit 1 token
        double tp    = P / cyc;
        double ntp   = (tpUB > tpBase) ? (tp - tpBase)/(tpUB - tpBase) : 0.0;
        ntp = max(0.0, min(1.0, ntp));
        double exTpot= max(0.0, (cyc - SLO2)/SLO2);
        double d     = sqrt(exTdr*exTdr + exTpot*exTpot);
        double nc    = distBase > 0 ? max(0.0, 1.0 - d/distBase) : (d==0.0 ? 1.0 : 0.0);
        // Both components clamp, so ties are common (e.g. every candidate scores
        // 0 on a hopeless axis).  Break them on the *unclamped* quantities so we
        // never pick an m that is dominated on both axes.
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

enum EAct { A_DPOST, A_DPRE, A_PPOST, A_PPRE };

int main(){
    if(const char* s=getenv("ADMIT_W")) ADMIT_W = atoll(s);
    if(const char* s=getenv("CPF"))      C_PREFILL_FIRST = atoi(s)!=0;
    if(const char* s=getenv("REF"))      REF_MODE = atoi(s)!=0;
    if(const char* s=getenv("COAL"))     COAL = atoi(s);
    if(const char* s=getenv("EORD"))     EORD = s[0];
    if(const char* s=getenv("MCAP"))     { MCAP = atoll(s); MCAP_MODE = 0; }
    if(const char* s=getenv("MCAPMODE")) MCAP_MODE = atoi(s);
    if(const char* s=getenv("SPT"))      SPT = atoi(s);
    if(const char* s=getenv("WAVES"))    WAVES = max(1LL, atoll(s));
    if(const char* s=getenv("LB"))       LB = atoi(s);
    if(const char* s=getenv("PIPE"))     PIPE = atoi(s);
    if(const char* s=getenv("HOLD"))     HOLD = atoi(s);
    if(const char* s=getenv("UTH"))      UTHRESH = atof(s);

    K=(int)RI(); S_cost=RD(); latency=RD(); bwGbps=RD(); bytesPerTok=RD(); numLayers=(int)RI();
    SLO1=RD();SLO2=RD();tpUB=RD();tpBase=RD();distBase=RD();wTp=RD();wC=RD();
    int N=(int)RI();
    for(int i=0;i<N;i++){ double bs=RD(); double v[6]; for(int j=0;j<6;j++) v[j]=RD();
        Curve* cs[6]={&Cppre,&Cpproc,&Cppost,&Cdpre,&Cdproc,&Cdpost};
        for(int j=0;j<6;j++) if(v[j]>=0) cs[j]->pts.push_back({bs,v[j]}); }
    Cppre.finalize();Cpproc.finalize();Cppost.finalize();Cdpre.finalize();Cdproc.finalize();Cdpost.finalize();

    if(MCAP_MODE && wC > 0 && tpUB > tpBase){
        // Every scoring parameter is handed to us at startup, so pick the decode
        // group size that maximises the *actual* score function rather than a proxy.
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
    loadCnt.assign(K,0); loadWork.assign(K,0.0); busyC.assign(K,0); qPProc.assign(K,deque<int>()); qDProc.assign(K,vector<int>());
    obuf.reserve(1<<16); body.reserve(1<<16);
    vector<int> dpostFlat; vector<char> finFlag;

    for(;;){
        if(!readTok()) break;
        if(tok[0]=='E'&&tok[1]=='N'&&tok[2]=='D') break;
        frameT = strtod(tok, nullptr);
        if(t0 < 0) t0 = frameT;
        long long e=RI(); dpostFlat.clear();
        for(long long i=0;i<e;i++){
            if(!readTok()) return 0;
            char t0=tok[0], t1=tok[1];
            if(t0=='A'){ int rid=(int)RI(); long long L=RI(); ensureRid(rid);
                lin[rid]=(int)L; arrTime[rid]=frameT; setSt(rid,S_WAIT_PPRE);
                if(SPT) qPPreS.push({(int)L,rid}); else qPPre.push_back(rid);
            } else if(t0=='T'){
                readTok(); bool local=(tok[0]=='E'); int sIdx= local?-1:atoi(tok+1);
                readTok(); char stage=tok[0];
                int slen=readTok(); bool isPre=(slen==3); bool isProc=(!isPre&&tok[1]=='R');
                if(stage=='P'){
                    if(isPre){ RI(); int rid=(int)RI(); eBusy += S_cost + RD(); busyE=false;
                        if(rid<(int)st.size()&&st[rid]==S_PPRE_RUN) setSt(rid,S_UP_PRE);
                    } else if(isProc){ RI();RI(); int r=(int)RI(); int rid=(int)RI(); RD();
                        if(r>=0&&r<K) busyC[r]=0; else if(sIdx>=0) busyC[sIdx]=0;
                        if(rid<(int)st.size()&&st[rid]==S_PPROC_RUN){ setSt(rid,S_DOWN_PRE);
                            int rr = (r>=0&&r<K)?r:sIdx; if(rr>=0) loadWork[rr] = max(0.0, loadWork[rr]-(Cpproc.at((double)lin[rid])+S_cost)); }
                    } else { RI(); int rid=(int)RI(); eBusy += S_cost + RD(); busyE=false;
                        if(rid<(int)st.size()&&st[rid]==S_PPOST_RUN){ setSt(rid,S_WAIT_DPRE); qDPre.push_back(rid); nAdmitted++; tdrSum += frameT - arrTime[rid]; } }
                } else {
                    if(isPre){ RI(); long long m=RI();
                        for(long long j=0;j<m;j++){ int rid=(int)RI(); if(rid<(int)st.size()&&st[rid]==S_DPRE_RUN) setSt(rid,S_UP_DEC); }
                        eBusy += S_cost + RD(); busyE=false;
                    } else if(isProc){ int r=(int)RI(); long long m=RI();
                        for(long long j=0;j<m;j++){ int rid=(int)RI(); if(rid<(int)st.size()&&st[rid]==S_DPROC_RUN) setSt(rid,S_DOWN_DEC); }
                        RD(); if(r>=0&&r<K) busyC[r]=0; else if(sIdx>=0) busyC[sIdx]=0;
                    } else { RI(); long long m=RI();
                        for(long long j=0;j<m;j++) dpostFlat.push_back((int)RI());
                        eBusy += S_cost + RD(); busyE=false; }
                }
            } else if(t0=='X'){
                readTok(); bool up=(tok[0]=='U'); int r=(int)RI(); RI();
                readTok(); bool pre=(tok[0]=='P'); long long m=RI();
                for(long long j=0;j<m;j++){ int rid=(int)RI(); if(rid>=(int)st.size()) continue;
                    if(up){ if(pre){ if(st[rid]==S_UP_PRE){setSt(rid,S_WAIT_PPROC); qPProc[r].push_back(rid);} }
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
            if(rid<(int)finFlag.size()&&finFlag[rid]){ setSt(rid,S_FIN); nFin++;
                int r=remoteOf[rid]; if(r>=0) loadCnt[r]--; if(REF_MODE) refActive=-1;
            } else { setSt(rid,S_WAIT_DPRE); qDPre.push_back(rid); }
        }

        body.clear(); obuf.swap(body); int nAssign=0;

        // ---- local machine ----
        if(!busyE){
            EAct order[4];
            bool prefillFirst = (nAdmitted - nFin) < ADMIT_W;
            // 'D' (default): prefill outranks D PRE *only while the decode pipeline
            // still has work in flight.  That keeps admission running (so batches grow
            // -> no low-throughput fixed point) yet starts the next decode wave the
            // moment the pipeline would otherwise drain (-> no exposed round-trip
            // bubble at the end, which is what cost us test #21).
            long long inflightDec = stCount[S_UP_DEC]+stCount[S_WAIT_DPROC]
                                  + stCount[S_DPROC_RUN]+stCount[S_DOWN_DEC]+stCount[S_DPOST_RUN];
            if(EORD=='A' || !prefillFirst){ order[0]=A_DPOST; order[1]=A_DPRE; order[2]=A_PPOST; order[3]=A_PPRE; }
            else if(EORD=='B')            { order[0]=A_PPOST; order[1]=A_PPRE; order[2]=A_DPOST; order[3]=A_DPRE; }
            else if(EORD=='C')            { order[0]=A_DPOST; order[1]=A_PPOST; order[2]=A_PPRE;  order[3]=A_DPRE; }
            else if(inflightDec > 0)      { order[0]=A_DPOST; order[1]=A_PPOST; order[2]=A_PPRE;  order[3]=A_DPRE; }
            else                          { order[0]=A_DPOST; order[1]=A_DPRE;  order[2]=A_PPOST; order[3]=A_PPRE; }
            // Coalescing: hold D POST while more members of this wave are still
            // inbound.  Safe: those states each guarantee a future event, so E
            // idling here can never create the stuck state.
            long long inbound = (COAL==0) ? 0
                : (COAL==1 ? stCount[S_DPROC_RUN]+stCount[S_DOWN_DEC]
                           : stCount[S_UP_DEC]+stCount[S_WAIT_DPROC]+stCount[S_DPROC_RUN]+stCount[S_DOWN_DEC]);

            // A work-conserving greedy is WRONG here: every group pays S once and
            // one link latency per direction *regardless of size*, so firing a
            // 1-member D PRE while 40 more members are seconds away burns the link.
            // Hold while (a) somebody can still join -- which also guarantees a
            // future event, so this can never reach the stuck state -- and
            // (b) the group is still below the table-derived efficient size.
            long long joinable = stCount[S_WAIT_PPRE]+stCount[S_PPRE_RUN]+stCount[S_UP_PRE]
                               + stCount[S_WAIT_PPROC]+stCount[S_PPROC_RUN]+stCount[S_DOWN_PRE]
                               + stCount[S_WAIT_PPOST]+stCount[S_PPOST_RUN]
                               + stCount[S_UP_DEC]+stCount[S_WAIT_DPROC]+stCount[S_DPROC_RUN]
                               + stCount[S_DOWN_DEC]+stCount[S_WAIT_DPOST]+stCount[S_DPOST_RUN];
            long long pool = max(1LL, nAdmitted - nFin);
            long long dpreTarget;
            if(HOLD == 2)      dpreTarget = (pool + 1) / 2;      // fire at 50% of the pool
            else if(HOLD == 3) dpreTarget = (pool * 3 + 3) / 4;  // fire at 75%
            else if(HOLD == 7){
                /* Bounded-wait batching.
                   Measured: E is under 85% busy on every real test, so the cost of
                   holding is NOT idle E -- it is straggler synchronisation.  A strict
                   barrier makes the cycle equal the SLOWEST member's whole round trip
                   (one test's tpot blew up 7.6x).  So wait only for members that are
                   already within one transfer / one E-task of joining, never for ones
                   still a remote round trip away.  That keeps the fixed-cost
                   amortisation (the group still forms) while capping the wait. */
                dpreTarget = (long long)4e18;
            }
            else if(HOLD == 6){
                /* Never idle the bottleneck.
                   Batching a decode group buys a cheaper per-token cost on
                   E / link / remote, and pays for it with idle time on E.
                   That trade is worth taking only when E is NOT the constraint,
                   and we can measure that exactly rather than guess: every TDN
                   echoes dur, and a task occupies its machine for S + dur, so
                   eBusy is E's true busy time over the elapsed span.
                     E saturated  -> fire immediately (identical to the best
                                     scoring version so far),
                     E has slack  -> hold and batch hard.
                   Before any measurement exists we default to firing, so the
                   warm-up behaves like the known-good version. */
                double el = frameT - t0;
                double util = (el > 0.0) ? eBusy / el : 1.0;
                dpreTarget = (util < UTHRESH) ? (long long)4e18 : 1;
            }
            else if(HOLD == 5) dpreTarget = kneeSize(pool);
            else if(HOLD == 4) dpreTarget = scoreTarget(pool);
            else if(PIPE)      dpreTarget = waveSize(pool);
            else               dpreTarget = (long long)4e18;     // strict: hold while anyone can join
            // members that can still join qDPre, restricted for HOLD==7 to those
            // one transfer or one local task away (bounded wait)
            long long nearJoin = stCount[S_DOWN_PRE]+stCount[S_WAIT_PPOST]+stCount[S_PPOST_RUN]
                               + stCount[S_DOWN_DEC]+stCount[S_WAIT_DPOST]+stCount[S_DPOST_RUN];
            long long joinSet = (HOLD == 7) ? nearJoin : joinable;
            bool holdDPre = HOLD && !REF_MODE && joinSet > 0
                            && (long long)qDPre.size() < dpreTarget;
            bool holdDPost = (!REF_MODE) && inbound > 0 && !qDPost.empty();
            // only work that is actually allowed to run counts as "something else"
            bool anyOther = !qPPost.empty() || !(SPT?qPPreS.empty():qPPre.empty())
                            || (!qDPre.empty() && !holdDPre);
            if(holdDPost && !anyOther) holdDPost = false;   // else E would sit idle on ready tokens
            for(int oi=0; oi<4 && !busyE; oi++){
                switch(order[oi]){
                case A_DPOST:
                    if(!qDPost.empty() && !holdDPost){
                        size_t take = REF_MODE ? 1 : min<size_t>(qDPost.size(), (size_t)min<long long>(MCAP, (long long)qDPost.size()));
                        OLIT("E D POST -1 "); oInt((long long)take);
                        for(size_t z=0; z<take; z++){ int rid=qDPost[z]; obuf.push_back(' '); oInt(rid); setSt(rid,S_DPOST_RUN); }
                        obuf.push_back('\n');
                        qDPost.erase(qDPost.begin(), qDPost.begin()+take);
                        busyE=true; nAssign++;
                    } break;
                case A_DPRE:
                    if(!qDPre.empty() && !holdDPre){
                        size_t take = qDPre.size();
                        if(WAVES > 1) take = (size_t)max(1LL, ((long long)take + WAVES - 1) / WAVES);
                        else { long long ws = waveSize(max(1LL, nAdmitted - nFin));
                               if(ws < (long long)take) take = (size_t)ws; }
                        take = min<size_t>(take, (size_t)min<long long>(MCAP, (long long)qDPre.size()));
                        if(REF_MODE) take = 1;
                        OLIT("E D PRE -1 "); oInt((long long)take);
                        for(size_t z=0; z<take; z++){ int rid=qDPre[z]; obuf.push_back(' '); oInt(rid); setSt(rid,S_DPRE_RUN); }
                        obuf.push_back('\n');
                        qDPre.erase(qDPre.begin(), qDPre.begin()+take);
                        busyE=true; nAssign++;
                    } break;
                case A_PPOST:
                    if(!qPPost.empty()){
                        int rid=qPPost.front(); qPPost.pop_front();
                        OLIT("E P POST "); oInt(remoteOf[rid]); obuf.push_back(' '); oInt(rid); obuf.push_back('\n');
                        setSt(rid,S_PPOST_RUN); busyE=true; nAssign++;
                    } break;
                case A_PPRE:
                    if(!(SPT?qPPreS.empty():qPPre.empty()) && !(REF_MODE && refActive>=0)){
                        int rid; if(SPT){ rid=qPPreS.top().second; qPPreS.pop(); }
                                 else  { rid=qPPre.front(); qPPre.pop_front(); }
                        int r=pickRemote(rid); remoteOf[rid]=r; loadCnt[r]++;
                        loadWork[r] += Cpproc.at((double)lin[rid]) + S_cost;
                        if(REF_MODE) refActive=rid;
                        OLIT("E P PRE "); oInt(r); obuf.push_back(' '); oInt(rid); obuf.push_back('\n');
                        setSt(rid,S_PPRE_RUN); busyE=true; nAssign++;
                    } break;
                }
            }
        }
        // ---- remotes ----
        for(int k=0;k<K;k++){
            if(busyC[k]) continue;
            bool didP=false;
            if(C_PREFILL_FIRST && !qPProc[k].empty()){
                int rid=qPProc[k].front(); qPProc[k].pop_front();
                obuf.push_back('C'); oInt(k); OLIT(" P PROC 0 "); oInt(numLayers);
                obuf.push_back(' '); oInt(k); obuf.push_back(' '); oInt(rid); obuf.push_back('\n');
                setSt(rid,S_PPROC_RUN); busyC[k]=1; nAssign++; didP=true;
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
                int rid=qPProc[k].front(); qPProc[k].pop_front();
                obuf.push_back('C'); oInt(k); OLIT(" P PROC 0 "); oInt(numLayers);
                obuf.push_back(' '); oInt(k); obuf.push_back(' '); oInt(rid); obuf.push_back('\n');
                setSt(rid,S_PPROC_RUN); busyC[k]=1; nAssign++;
            }
        }
        obuf.swap(body); oInt(nAssign); obuf.push_back('\n'); obuf.append(body); flushOut();
    }
    return 0;
}
