// Codeforces 2251A - Edge-Cloud Collaborative Scheduling
// Tier 0/1: protocol-exact FSM + "do it now, merge what is mergeable" greedy.
#include <bits/stdc++.h>
#include <unistd.h>
using namespace std;

/* ------------------------------------------------------------------ *
 *  Fast interactive I/O.
 *  NOTE: we use read(2) directly, never fread(): fread blocks until the
 *  full request is satisfied, which deadlocks against an interactor.
 * ------------------------------------------------------------------ */
static char ibuf[1 << 16];
static int  ipos = 0, ilen = 0;

static inline int gc() {
    if (ipos == ilen) {
        ssize_t r = read(0, ibuf, sizeof(ibuf));
        if (r <= 0) { ilen = ipos = 0; return -1; }
        ilen = (int)r; ipos = 0;
    }
    return (unsigned char)ibuf[ipos++];
}
static char tok[64];
static inline int readTok() {              // 0 == EOF
    int c = gc();
    while (c != -1 && c <= ' ') c = gc();
    if (c == -1) return 0;
    int n = 0;
    while (c != -1 && c > ' ') { if (n < 63) tok[n++] = (char)c; c = gc(); }
    tok[n] = 0;
    return n;
}
// Per statement: on EOF just exit(0); the verdict is the interactor's business.
static inline long long RI() { if (!readTok()) exit(0); return strtoll(tok, nullptr, 10); }
static inline double    RD() { if (!readTok()) exit(0); return strtod(tok, nullptr); }

static string obuf, body;   // file-scope: capacity is retained across frames
static inline void oInt(long long v) {
    char b[24]; int n = 0;
    if (v < 0) { obuf.push_back('-'); v = -v; }
    if (!v) b[n++] = '0';
    while (v) { b[n++] = char('0' + v % 10); v /= 10; }
    while (n) obuf.push_back(b[--n]);
}
static inline void oStr(const char* s, size_t n) { obuf.append(s, n); }
#define OLIT(lit) oStr(lit, sizeof(lit) - 1)
static inline void flushOut() {
    size_t off = 0;
    while (off < obuf.size()) {
        ssize_t w = write(1, obuf.data() + off, obuf.size() - off);
        if (w <= 0) break;
        off += (size_t)w;
    }
    obuf.clear();
}

/* ------------------------------------------------------------------ *
 *  Task-time table (stored now, exploited from Tier 2 onward)
 * ------------------------------------------------------------------ */
struct Curve {                              // piecewise-linear in batch_size
    vector<pair<double,double>> pts;        // (batch_size, ms), sorted, no -1
    void finalize() { sort(pts.begin(), pts.end()); }
    double at(double x) const {
        if (pts.empty()) return 0.0;                       // never happens (guaranteed)
        if (x <= pts.front().first)  return pts.front().second;
        if (x >= pts.back().first)   return pts.back().second;
        int lo = 0, hi = (int)pts.size() - 1;
        while (hi - lo > 1) { int mid = (lo + hi) >> 1; (pts[mid].first <= x ? lo : hi) = mid; }
        double x0 = pts[lo].first, y0 = pts[lo].second;
        double x1 = pts[hi].first, y1 = pts[hi].second;
        if (x1 == x0) return y0;
        return y0 + (y1 - y0) * (x - x0) / (x1 - x0);
    }
};
static Curve Cppre, Cpproc, Cppost, Cdpre, Cdproc, Cdpost;

/* ------------------------------------------------------------------ *
 *  Per-request finite state machine.  Every unfinished request lives in
 *  exactly one of these states; each "WAIT_*" state has a matching queue,
 *  every other state means "an event will come back for it".  That
 *  invariant is what makes the stuck state impossible.
 * ------------------------------------------------------------------ */
enum St : uint8_t {
    S_NONE = 0,
    S_WAIT_PPRE, S_PPRE_RUN, S_UP_PRE,
    S_WAIT_PPROC, S_PPROC_RUN, S_DOWN_PRE,
    S_WAIT_PPOST, S_PPOST_RUN,
    S_WAIT_DPRE, S_DPRE_RUN, S_UP_DEC,
    S_WAIT_DPROC, S_DPROC_RUN, S_DOWN_DEC,
    S_WAIT_DPOST, S_DPOST_RUN,
    S_FIN
};

static int    K = 1, numLayers = 1;
static double S_cost = 1, latency = 1, bwGbps = 1, bytesPerTok = 1;
static double SLO1, SLO2, tpUB, tpBase, distBase, wTp, wC;

static vector<uint8_t> st;          // St per rid
static vector<int>     lin;         // L_in per rid
static vector<int>     remoteOf;    // fixed remote per rid
static vector<int>     loadCnt;     // live requests per remote (for balancing)
static vector<char>    busyC;
static bool            busyE = false;

static deque<int>          qPPre, qPPost;
static vector<deque<int>>  qPProc;
static vector<int>         qDPre, qDPost;
static vector<vector<int>> qDProc;

static inline void ensureRid(int rid) {
    if ((int)st.size() <= rid) {
        size_t n = (size_t)rid + 1;
        st.resize(n, S_NONE); lin.resize(n, 1); remoteOf.resize(n, -1);
    }
}
static inline int pickRemote() {            // least-loaded, ties -> lowest index
    int best = 0;
    for (int i = 1; i < K; i++) if (loadCnt[i] < loadCnt[best]) best = i;
    return best;
}

int main() {
    K          = (int)RI();
    S_cost     = RD();
    latency    = RD();
    bwGbps     = RD();
    bytesPerTok= RD();
    numLayers  = (int)RI();

    SLO1 = RD(); SLO2 = RD(); tpUB = RD(); tpBase = RD();
    distBase = RD(); wTp = RD(); wC = RD();

    int N = (int)RI();
    for (int i = 0; i < N; i++) {
        double bs   = RD();
        double v[6]; for (int j = 0; j < 6; j++) v[j] = RD();
        Curve* cs[6] = { &Cppre, &Cpproc, &Cppost, &Cdpre, &Cdproc, &Cdpost };
        for (int j = 0; j < 6; j++) if (v[j] >= 0) cs[j]->pts.push_back({bs, v[j]});
    }
    Cppre.finalize(); Cpproc.finalize(); Cppost.finalize();
    Cdpre.finalize(); Cdproc.finalize(); Cdpost.finalize();

    loadCnt.assign(K, 0);
    busyC.assign(K, 0);
    qPProc.assign(K, deque<int>());
    qDProc.assign(K, vector<int>());

    obuf.reserve(1 << 16); body.reserve(1 << 16);
    st.reserve(4096); lin.reserve(4096); remoteOf.reserve(4096);
    qDPre.reserve(4096); qDPost.reserve(4096);

    vector<int> dpostFlat;      // members of every D POST that completed this frame
    vector<char> finFlag;       // sticky FIN marker, indexed by rid

    for (;;) {
        if (!readTok()) break;                       // EOF -> exit 0
        if (tok[0] == 'E' && tok[1] == 'N' && tok[2] == 'D') break;
        // tok is the frame timestamp; we never need its numeric value.
        long long e = RI();

        dpostFlat.clear();

        for (long long i = 0; i < e; i++) {
            if (!readTok()) return 0;
            char t0 = tok[0], t1 = tok[1];

            if (t0 == 'A') {                                   // ARR <rid> <Lin>
                int rid = (int)RI(); long long L = RI();
                ensureRid(rid);
                st[rid] = S_WAIT_PPRE; lin[rid] = (int)L;
                qPPre.push_back(rid);
            } else if (t0 == 'T') {                            // TDN <server> <P|D> <PRE|PROC|POST> ...
                readTok();                                     // server: E | Ck
                bool local = (tok[0] == 'E');
                int  sIdx  = local ? -1 : atoi(tok + 1);
                readTok(); char stage = tok[0];                // 'P' or 'D'
                int slen = readTok();                          // PRE(3) / PROC(4) / POST(4)
                bool isPre  = (slen == 3);
                bool isProc = (!isPre && tok[1] == 'R');

                if (stage == 'P') {
                    if (isPre) {                               // P PRE <remote> <rid> <dur>
                        RI(); int rid = (int)RI(); RD();
                        busyE = false;
                        if (rid < (int)st.size() && st[rid] == S_PPRE_RUN) st[rid] = S_UP_PRE;
                    } else if (isProc) {                       // P PROC <ls> <le> <remote> <rid> <dur>
                        RI(); RI(); int r = (int)RI(); int rid = (int)RI(); RD();
                        if (r >= 0 && r < K) busyC[r] = 0; else if (sIdx >= 0) busyC[sIdx] = 0;
                        if (rid < (int)st.size() && st[rid] == S_PPROC_RUN) st[rid] = S_DOWN_PRE;
                    } else {                                   // P POST <remote> <rid> <dur>
                        RI(); int rid = (int)RI(); RD();
                        busyE = false;
                        if (rid < (int)st.size() && st[rid] == S_PPOST_RUN) {
                            st[rid] = S_WAIT_DPRE; qDPre.push_back(rid);
                        }
                    }
                } else {                                       // D ...
                    if (isPre) {                               // D PRE -1 <m> <rid...> <dur>
                        RI(); long long m = RI();
                        for (long long j = 0; j < m; j++) {
                            int rid = (int)RI();
                            if (rid < (int)st.size() && st[rid] == S_DPRE_RUN) st[rid] = S_UP_DEC;
                        }
                        RD(); busyE = false;
                    } else if (isProc) {                       // D PROC <remote> <m> <rid...> <dur>
                        int r = (int)RI(); long long m = RI();
                        for (long long j = 0; j < m; j++) {
                            int rid = (int)RI();
                            if (rid < (int)st.size() && st[rid] == S_DPROC_RUN) st[rid] = S_DOWN_DEC;
                        }
                        RD();
                        if (r >= 0 && r < K) busyC[r] = 0; else if (sIdx >= 0) busyC[sIdx] = 0;
                    } else {                                   // D POST -1 <m> <rid...> <dur>
                        RI(); long long m = RI();
                        for (long long j = 0; j < m; j++) dpostFlat.push_back((int)RI());
                        RD(); busyE = false;
                    }
                }
            } else if (t0 == 'X') {                            // XDN <UP|DOWN> <remote> <size> <PRE|DEC> <m> <rid...>
                readTok(); bool up = (tok[0] == 'U');
                int r = (int)RI(); RI();                       // remote, size
                readTok(); bool pre = (tok[0] == 'P');
                long long m = RI();
                for (long long j = 0; j < m; j++) {
                    int rid = (int)RI();
                    if (rid >= (int)st.size()) continue;
                    if (up) {
                        if (pre) { if (st[rid] == S_UP_PRE) { st[rid] = S_WAIT_PPROC; qPProc[r].push_back(rid); } }
                        else     { if (st[rid] == S_UP_DEC) { st[rid] = S_WAIT_DPROC; qDProc[r].push_back(rid); } }
                    } else {
                        if (pre) { if (st[rid] == S_DOWN_PRE) { st[rid] = S_WAIT_PPOST; qPPost.push_back(rid); } }
                        else     { if (st[rid] == S_DOWN_DEC) { st[rid] = S_WAIT_DPOST; qDPost.push_back(rid); } }
                    }
                }
            } else if (t0 == 'F' && t1 == 'I') {               // FIN <rid>
                int rid = (int)RI();
                if ((int)finFlag.size() <= rid) finFlag.resize(rid + 1, 0);
                finFlag[rid] = 1;
            } else {
                // Unknown line: cannot happen per statement. Bail out cleanly.
                return 0;
            }
        }

        // FIN may be printed before or after its D POST TDN inside the frame,
        // so reconcile only once the whole frame has been read.
        for (int rid : dpostFlat) {
            if (rid >= (int)st.size() || st[rid] != S_DPOST_RUN) continue;
            bool fin = (rid < (int)finFlag.size() && finFlag[rid]);
            if (fin) {
                st[rid] = S_FIN;
                int r = remoteOf[rid];
                if (r >= 0) loadCnt[r]--;
            } else {
                st[rid] = S_WAIT_DPRE;
                qDPre.push_back(rid);
            }
        }

        /* ---------------- Tier 1 greedy ----------------
           Local machine can run exactly one task kind per frame.
           Order: D POST (emit tokens) > D PRE (start next round)
                > P POST (finish admission) > P PRE (admit).
           Remote k: D PROC (merged across D PRE batches) > P PROC (full range).
           Never wait to build a bigger batch: there is no self-wake. ------- */
        body.clear();
        obuf.swap(body);            // build assignments in `body` (no per-frame alloc)
        int nAssign = 0;

        if (!busyE) {
            if (!qDPost.empty()) {
                OLIT("E D POST -1 "); oInt((long long)qDPost.size());
                for (int rid : qDPost) { obuf.push_back(' '); oInt(rid); st[rid] = S_DPOST_RUN; }
                obuf.push_back('\n'); qDPost.clear(); busyE = true; nAssign++;
            } else if (!qDPre.empty()) {
                OLIT("E D PRE -1 "); oInt((long long)qDPre.size());
                for (int rid : qDPre) { obuf.push_back(' '); oInt(rid); st[rid] = S_DPRE_RUN; }
                obuf.push_back('\n'); qDPre.clear(); busyE = true; nAssign++;
            } else if (!qPPost.empty()) {
                int rid = qPPost.front(); qPPost.pop_front();
                OLIT("E P POST "); oInt(remoteOf[rid]); obuf.push_back(' '); oInt(rid);
                obuf.push_back('\n'); st[rid] = S_PPOST_RUN; busyE = true; nAssign++;
            } else if (!qPPre.empty()) {
                int rid = qPPre.front(); qPPre.pop_front();
                int r = pickRemote();
                remoteOf[rid] = r; loadCnt[r]++;
                OLIT("E P PRE "); oInt(r); obuf.push_back(' '); oInt(rid);
                obuf.push_back('\n'); st[rid] = S_PPRE_RUN; busyE = true; nAssign++;
            }
        }

        for (int k = 0; k < K; k++) {
            if (busyC[k]) continue;
            if (!qDProc[k].empty()) {
                obuf.push_back('C'); oInt(k); OLIT(" D PROC "); oInt(k);
                obuf.push_back(' '); oInt((long long)qDProc[k].size());
                for (int rid : qDProc[k]) { obuf.push_back(' '); oInt(rid); st[rid] = S_DPROC_RUN; }
                obuf.push_back('\n'); qDProc[k].clear(); busyC[k] = 1; nAssign++;
            } else if (!qPProc[k].empty()) {
                int rid = qPProc[k].front(); qPProc[k].pop_front();
                obuf.push_back('C'); oInt(k); OLIT(" P PROC 0 "); oInt(numLayers);
                obuf.push_back(' '); oInt(k); obuf.push_back(' '); oInt(rid);
                obuf.push_back('\n'); st[rid] = S_PPROC_RUN; busyC[k] = 1; nAssign++;
            }
        }

        obuf.swap(body);            // `body` now holds the assignment lines
        oInt(nAssign); obuf.push_back('\n');
        obuf.append(body);
        flushOut();
    }
    return 0;
}
