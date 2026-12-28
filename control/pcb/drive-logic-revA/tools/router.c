/* Single-layer grid router with wire links, by negotiated congestion (PathFinder).
 *
 * Layer 0 is the copper side. Layer 1 is not copper: a pair of nodes on it is a wire link between two holes.
 * A link is one straight wire whose length is one of the preformed jumper lengths given in router.in,
 * so the search jumps from hole to hole instead of walking on layer 1. Inside the search a third layer
 * marks the far end of a link, so that a link cannot be chained onto another without touching copper.
 * make_pcb.py writes the obstacle maps and the net list, runs this, and turns the paths into tracks.
 *
 *   router <dir>      reads <dir>/router.in and the .bin maps, writes <dir>/router.out
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <math.h>

/* one bit a net: more than 63 nets need the 128-bit integer gcc and clang have on 64-bit machines */
typedef unsigned __int128 M128;
static inline int pop128(M128 v) { return __builtin_popcountll((unsigned long long)v) + __builtin_popcountll((unsigned long long)(v >> 64)); }
#define MAXW 3
#define MAXNET 160
static int NX, NY, SZ, NWC;
static double G, CLR, EPS, WIRE, WIRE_GAP, VIA_D;
static double WC[MAXW];
static int32_t *hard[MAXW], *hardtop;
static uint8_t *novia;
/* who else is too near: mask[0..NWC-1] for a track centre of each width, then a link hole against copper, a wire
   on the plain side, and a link hole against those wires. One look-up each, instead of a disk of them. */
#define MV (MAXW)
#define MT (MAXW + 1)
#define MVT (MAXW + 2)
static M128 *mask[MAXW + 3];
static int32_t *viah;
static float *hist[2];

typedef struct { int n; int *dx, *dy; } Disk;
static Disk mkdisk(double r) {
    Disk d; int R = (int)(r / G) + 1; d.n = 0;
    d.dx = malloc(sizeof(int) * (2 * R + 1) * (2 * R + 1)); d.dy = malloc(sizeof(int) * (2 * R + 1) * (2 * R + 1));
    for (int y = -R; y <= R; y++) for (int x = -R; x <= R; x++)
        if ((x * G) * (x * G) + (y * G) * (y * G) <= r * r + 1e-9) { d.dx[d.n] = x; d.dy[d.n] = y; d.n++; }
    return d;
}

typedef struct {
    char name[64]; int id, wc, nt, ordered, bendy; int *term;   /* bendy: links are hand-cut wire of any shape */
    int *path; int np, cap;          /* node list; -1 separates connections */
    int nf; int fence[12][4];         /* rectangles this net may not enter (copper side) */
} Net;
static Net nets[MAXNET]; static int NN;
static Disk via_hard;
#ifndef NDIR
#define NDIR 120
#endif
#define MAXLEN 24
static int NLEN; static double LEN[MAXLEN];
static int jdx[NDIR][MAXLEN], jdy[NDIR][MAXLEN], jok[NDIR][MAXLEN], jstep[MAXLEN];
static double rux[NDIR], ruy[NDIR];

static int32_t *readi32(const char *dir, const char *f) {
    char p[1024]; snprintf(p, sizeof p, "%s/%s", dir, f);
    FILE *fp = fopen(p, "rb"); if (!fp) { perror(p); exit(1); }
    int32_t *a = malloc(sizeof(int32_t) * SZ);
    if (fread(a, sizeof(int32_t), SZ, fp) != (size_t)SZ) { fprintf(stderr, "short read %s\n", p); exit(1); }
    fclose(fp); return a;
}

static inline void stamp_disk(int m_, int c, const Disk *d, M128 bit, int set) {
    int cx = c % NX, cy = c / NX; M128 *m = mask[m_];
    for (int k = 0; k < d->n; k++) {
        int x = cx + d->dx[k], y = cy + d->dy[k];
        if (x < 0 || y < 0 || x >= NX || y >= NY) continue;
        if (set) m[y * NX + x] |= bit; else m[y * NX + x] &= ~bit;
    }
}
static Disk trk[MAXW][MAXW + 1], hol[MAXW + 3], wir[2];      /* [width laid][width asked; last = hole] */
static void stamp_cell(Net *n, int layer, int c, M128 bit, int set) {
    if (layer) { stamp_disk(MT, c, &wir[0], bit, set); stamp_disk(MVT, c, &wir[1], bit, set); return; }
    for (int k = 0; k < NWC; k++) stamp_disk(k, c, &trk[n->wc][k], bit, set);
    stamp_disk(MV, c, &trk[n->wc][MAXW], bit, set);
}
static void stamp_net(Net *n, int set) {
    M128 bit = (M128)1 << n->id;
    for (int k = 0; k < n->np; k++) {
        int u = n->path[k]; if (u < 0) continue;
        int layer = u / SZ, c = u % SZ;
        stamp_cell(n, layer, c, bit, set);
        if (k + 1 < n->np && n->path[k + 1] >= 0 && n->path[k + 1] / SZ == layer) {      /* a straight run to the next node */
            int c2 = n->path[k + 1] % SZ, x0 = c % NX, y0 = c / NX, dx = c2 % NX - x0, dy = c2 / NX - y0;
            int st = abs(dx) > abs(dy) ? abs(dx) : abs(dy);
            for (int s = 1; s < st; s++)
                stamp_cell(n, layer, (y0 + (int)lround((double)dy * s / st)) * NX + x0 + (int)lround((double)dx * s / st), bit, set);
        }
        if (k + 1 < n->np && n->path[k + 1] >= 0 && n->path[k + 1] / SZ != layer)        /* a link hole */
            { for (int j = 0; j < NWC; j++) stamp_disk(j, c, &hol[j], bit, set); stamp_disk(MV, c, &hol[MV], bit, set); stamp_disk(MT, c, &hol[0], bit, set); stamp_disk(MVT, c, &hol[MV], bit, set); }
    }
}
static inline int others(int m_, int c, M128 bit) { return pop128(mask[m_][c] & ~bit); }
/* layer 0 asked for a track of the net's width, layer 1 for a wire */
static inline int probe_t(Net *n, int layer, int c, M128 bit) { return others(layer ? MT : n->wc, c, bit); }
static inline int probe_v(int c, M128 bit) { int a = others(MV, c, bit), b = others(MVT, c, bit); return a > b ? a : b; }
/* 0 = blocked, 1 = fine, 2 = fine only as a narrow track */
static inline int hard_ok(Net *n, int layer, int c) {
    if (n->nf && !layer) { int x = c % NX, y = c / NX; for (int k = 0; k < n->nf; k++) if (x >= n->fence[k][0] && y >= n->fence[k][1] && x <= n->fence[k][2] && y <= n->fence[k][3]) return 0; }
    if (layer) { int v = hardtop[c]; return v == 0 || v == n->id; }
    int v = hard[n->wc][c]; if (v == 0 || v == n->id) return 1;
    if (n->wc) { v = hard[0][c]; if (v == 0 || v == n->id) return 2; }
    return 0;
}
/* what a link hole at each cell would touch: 0 nothing, a net's own copper, or -1. Worked out once. */
static void make_viah(void) {
    viah = malloc(sizeof(int32_t) * SZ);
    for (int c = 0; c < SZ; c++) {
        int r = novia[c] ? -1 : 0, cx = c % NX, cy = c / NX;
        for (int k = 0; k < via_hard.n && r >= 0; k++) {
            int x = cx + via_hard.dx[k], y = cy + via_hard.dy[k];
            if (x < 0 || y < 0 || x >= NX || y >= NY) { r = -1; break; }
            int v[2] = {hard[0][y * NX + x], hardtop[y * NX + x]};
            for (int i = 0; i < 2; i++) if (v[i]) { if (v[i] < 0 || (r && r != v[i])) r = -1; else r = v[i]; if (r < 0) break; }
        }
        viah[c] = r;
    }
}
static inline int via_ok(Net *n, int c) { return viah[c] == 0 || viah[c] == n->id; }

/* ---- A* ---- */
static double *dist; static int *prev, *gen, curgen; static uint8_t *intree; static int *treegen;
typedef struct { double f; int u; } HN;
static HN *heap; static int hn, hcap;
static void hpush(double f, int u) {
    if (hn == hcap) { hcap *= 2; heap = realloc(heap, sizeof(HN) * hcap); }
    int i = hn++; while (i > 0) { int p = (i - 1) / 2; if (heap[p].f <= f) break; heap[i] = heap[p]; i = p; }
    heap[i].f = f; heap[i].u = u;
}
static HN hpop(void) {
    HN top = heap[0], last = heap[--hn]; int i = 0;
    for (;;) { int a = 2 * i + 1; if (a >= hn) break; if (a + 1 < hn && heap[a + 1].f < heap[a].f) a++;
        if (heap[a].f >= last.f) break; heap[i] = heap[a]; i = a; }
    heap[i] = last; return top;
}
static double PRES, VIA_COST = 3000, TOP_MULT = 3, NECK = 20;
static const int DX[8] = {1, -1, 0, 0, 1, 1, -1, -1}, DY[8] = {0, 0, 1, -1, 1, -1, 1, -1};
static inline double hfun(int c, int t) { int dx = abs(c % NX - t % NX), dy = abs(c / NX - t / NX); int mx = dx > dy ? dx : dy, mn = dx < dy ? dx : dy; return 10.0 * mx + 4.0 * mn; }

static M128 DEAR; static int DEAR_X = 5;                    /* nets that cost more to cross, in one try of the local search */
static int multi, bx0, by0, bx1, by1, *tgtgen, tgtcur;       /* rip-up mode: any cell of a set is the target */
static inline double hh(int c, int t) {
    if (!multi) return hfun(c, t);
    int x = c % NX, y = c / NX, dx = x < bx0 ? bx0 - x : x > bx1 ? x - bx1 : 0, dy = y < by0 ? by0 - y : y > by1 ? y - by1 : 0;
    int mx = dx > dy ? dx : dy, mn = dx < dy ? dx : dy; return 10.0 * mx + 4.0 * mn;
}
static int astar(Net *n, int *src, int nsrc, int target, int *out, int *nout, int hardmode) {
    M128 bit = (M128)1 << n->id; curgen++; hn = 0;
    for (int k = 0; k < nsrc; k++) { int u = src[k]; if (gen[u] == curgen) continue; gen[u] = curgen; dist[u] = 0; prev[u] = -1; hpush(hh(u % SZ, target), u); }
    while (hn) {
        HN h = hpop(); int u = h.u; double d = dist[u];
        if (h.f > d + hh(u % SZ, target) + 1e-6) continue;
        if (multi ? (u < SZ && tgtgen[u] == tgtcur) : u == target) { int k = 0; for (int v = u; v >= 0; v = prev[v]) out[k++] = v >= 2 * SZ ? v - SZ : v; *nout = k; return 1; }
        int layer = u / SZ, c = u % SZ, ux = c % NX, uy = c / NX;
        if (layer == 1 && !n->bendy) {             /* at a link's first hole: try every wire length in every direction */
            for (int k = 0; k < NDIR; k++) {
                int li = 0, wk = 0;                 /* rip-up mode may cross another net's wire or hole, at a price */
                for (int s = 1; li < NLEN; s++) {
                    int x = ux + (int)lround(s * rux[k]), y = uy + (int)lround(s * ruy[k]);
                    if (x < 0 || y < 0 || x >= NX || y >= NY) break;
                    int j = y * NX + x;
                    if (!hard_ok(n, 1, j)) break;
                    if (others(MT, j, bit)) { if (hardmode || !multi) break; wk = 1; }
                    while (li < NLEN && jstep[li] < s) li++;
                    if (li < NLEN && jstep[li] == s) {
                        int tx = ux + jdx[k][li], ty = uy + jdy[k][li];
                        if (jok[k][li] && tx >= 0 && ty >= 0 && tx < NX && ty < NY) {
                            int t = ty * NX + tx;
                            if (via_ok(n, t) && hard_ok(n, 0, t) && hard_ok(n, 1, t) && (!probe_v(t, bit) || (multi && !hardmode))) {
                                int v = t + 2 * SZ; double nd = d + 10.0 * TOP_MULT * LEN[li] / G + 80.0 * PRES * (probe_v(t, bit) + wk);
                                if (gen[v] != curgen || nd < dist[v] - 1e-9) { gen[v] = curgen; dist[v] = nd; prev[v] = u; hpush(nd + hh(t, target), v); }
                            }
                        }
                    }
                }
            }
            continue;
        }
        if (layer < 2) for (int k = 0; k < 8; k++) {
            int x = ux + DX[k], y = uy + DY[k]; if (x < 0 || y < 0 || x >= NX || y >= NY) continue;
            int j = y * NX + x, ok = hard_ok(n, layer, j); if (!ok) continue;
            if (k >= 4 && (!hard_ok(n, layer, uy * NX + x) || !hard_ok(n, layer, y * NX + ux))) continue;
            int K = probe_t(n, layer, j, bit);
            if (hardmode && K) continue;
            if (K && multi) K += DEAR_X * pop128(mask[layer ? MT : n->wc][j] & ~bit & DEAR);
            double step = (k < 4 ? 10.0 : 14.0) * (layer ? TOP_MULT : 1.0);
            double cost = step * (1.0 + hist[layer][j]) * (1.0 + PRES * K) + (ok == 2 ? NECK : 0);
            int v = j + layer * SZ; double nd = d + cost;
            if (gen[v] != curgen || nd < dist[v] - 1e-9) { gen[v] = curgen; dist[v] = nd; prev[v] = u; hpush(nd + hh(j, target), v); }
        }
        if (!(multi && !layer && ((ux | uy) & 1)) && via_ok(n, c) && hard_ok(n, 0, c) && hard_ok(n, 1, c)) {      /* the local search starts links on every other grid point, for speed */      /* a hole: down to a wire from copper, or back up from its far end */
            int K = probe_v(c, bit);
            if (!(hardmode && K)) {
                int v = layer ? c : c + SZ; double nd = d + VIA_COST * (1.0 + hist[0][c]) + (multi ? 80.0 : 300.0) * PRES * K;
                if (gen[v] != curgen || nd < dist[v] - 1e-9) { gen[v] = curgen; dist[v] = nd; prev[v] = u; hpush(nd + hh(c, target), v); }
            }
        }
    }
    return 0;
}

static int *tmp, *srcbuf;
static int *own[128], nown[128], capown[128];      /* copper cells already laid, by net id */
static void add_own(Net *n) {
    for (int k = 0; k < n->np; k++) { int u = n->path[k]; if (u < 0 || u >= SZ) continue;
        if (nown[n->id] == capown[n->id]) { capown[n->id] = capown[n->id] ? capown[n->id] * 2 : 4096; own[n->id] = realloc(own[n->id], sizeof(int) * capown[n->id]); }
        own[n->id][nown[n->id]++] = u; }
}
static int route_net(Net *n, int hardmode) {
    if (n->np < 0) n->np = 0; n->np = 0; int failed = 0;
    int *done = calloc(n->nt, sizeof(int)); done[0] = 1;
    int nsrc = 0; srcbuf[nsrc++] = n->term[0];
    for (int r = 1; r < n->nt; r++) {
        int best = -1; double bd = 1e18;
        if (n->ordered) best = r;
        else for (int t = 0; t < n->nt; t++) if (!done[t])
            for (int k = 0; k < n->nt; k++) if (done[k] == 1) {
                double dx = n->term[t] % NX - n->term[k] % NX, dy = n->term[t] / NX - n->term[k] / NX, dd = dx * dx + dy * dy;
                if (dd < bd) { bd = dd; best = t; }
            }
        int cnt = 0, tee = n->term[best] < 0;      /* a terminal of -1: join the net's existing copper wherever it is nearest */
        if (tee ? !(r > 0 && nown[n->id] && astar(n, own[n->id], nown[n->id], n->term[r - 1], tmp, &cnt, hardmode))
                : !astar(n, srcbuf, nsrc, n->term[best], tmp, &cnt, hardmode)) {
            if (tee) { fprintf(stderr, "  blocked: %s tee\n", n->name); done[best] = 2; failed++; continue; }
            if (hardmode) fprintf(stderr, "  blocked: %s at %.1f,%.1f (hard %d, start %.1f,%.1f hard %d)\n", n->name, (n->term[best] % NX) * G, (n->term[best] / NX) * G,
                                  hard_ok(n, 0, n->term[best]), (n->term[0] % NX) * G, (n->term[0] / NX) * G, hard_ok(n, 0, n->term[0]));
            if (getenv("ROUTER_DEBUG") && !hardmode) fprintf(stderr, "   no way: %s to %.1f,%.1f\n", n->name, (n->term[best] % NX) * G, (n->term[best] / NX) * G);
            done[best] = 2; failed++; continue; }
        done[best] = 1;
        if (n->np + cnt + 1 > n->cap) { n->cap = (n->np + cnt + 1) * 2; n->path = realloc(n->path, sizeof(int) * n->cap); }
        for (int k = cnt - 1; k >= 0; k--) {
            n->path[n->np++] = tmp[k];              /* a later branch may leave from copper or a hole, not from the middle of a wire */
            if (tmp[k] < SZ || k == 0 || k == cnt - 1 || tmp[k - 1] < SZ || tmp[k + 1] < SZ) srcbuf[nsrc++] = tmp[k];
        }
        n->path[n->np++] = -1;
    }
    free(done); return failed;
}
static int conflicts(Net *n, int addhist, double hinc) {
    M128 bit = (M128)1 << n->id; int c = 0;
    for (int k = 0; k < n->np; k++) {
        int u = n->path[k]; if (u < 0) continue; int layer = u / SZ, cell = u % SZ;
        int K = probe_t(n, layer, cell, bit);
        if (k + 1 < n->np && n->path[k + 1] >= 0 && n->path[k + 1] / SZ != layer) {
            int a = probe_v(cell, bit); if (a > K) K = a;
        }
        if (K) { c++; if (addhist) hist[layer][cell] += hinc; }
    }
    return c;
}

/* ---- smoothing: pull each routed path taut, keeping holes, junctions and narrowed stretches where they are ---- */
static uint8_t *fixedpt;
static int line_ok(Net *n, int layer, int a, int b) {
    M128 bit = (M128)1 << n->id;
    int x0 = a % NX, y0 = a / NX; double dx = b % NX - x0, dy = b / NX - y0; int st = 2 * (int)ceil(hypot(dx, dy)); if (st < 1) st = 1;
    for (int s = 0; s <= st; s++) {
        double x = x0 + dx * s / st, y = y0 + dy * s / st;
        int xs[2] = {(int)floor(x + 1e-9), (int)ceil(x - 1e-9)}, ys[2] = {(int)floor(y + 1e-9), (int)ceil(y - 1e-9)};
        for (int i = 0; i < 2; i++) for (int j = 0; j < 2; j++) {
            int c = ys[j] * NX + xs[i];
            if (hard_ok(n, layer, c) != 1 || probe_t(n, layer, c, bit)) return 0;
        }
    }
    return 1;
}
static void smooth_net(Net *n) {
    int *q = n->path, m = n->np, o = 0, i = 0;
    while (i < m) {
        if (q[i] < 0) { q[o++] = -1; i++; continue; }
        int e = i; while (e + 1 < m && q[e + 1] >= 0) e++;          /* connection i..e */
        int a = i; q[o++] = q[a];
        while (a < e) {
            int best = a + 1, fails = 0, layer = q[a] / SZ;
            if (q[a + 1] / SZ == layer && (layer == 0 || n->bendy))
                for (int j = a + 2; j <= e; j++) {
                    if (q[j] / SZ != layer || fixedpt[q[j - 1]]) break;
                    if (line_ok(n, layer, q[a] % SZ, q[j] % SZ)) { best = j; fails = 0; } else if (++fails > 80) break;
                }
            q[o++] = q[best]; a = best;
        }
        i = e + 1;
    }
    n->np = o;
}
static void smooth_all(void) {
    fixedpt = calloc(2 * SZ, 1);
    for (int i = 0; i < NN; i++) { Net *n = &nets[i];
        for (int k = 0; k < n->np; k++) if (n->path[k] >= 0 && (k == 0 || n->path[k - 1] < 0 || k + 1 == n->np || n->path[k + 1] < 0)) fixedpt[n->path[k]] = 1; }
    for (int pass = 0; pass < 3; pass++) {
        for (int i = 0; i < NN; i++) { smooth_net(&nets[i]); stamp_net(&nets[i], 1); }
        for (int l = 0; l < MAXW + 3; l++) memset(mask[l], 0, sizeof(M128) * SZ);
        for (int i = 0; i < NN; i++) stamp_net(&nets[i], 1);
    }
}

/* ---- rip-up and reroute: starts from the plain pass, with whatever it could not reach left open. An open piece is
   routed at a price per crossing of another net's copper; what it crosses is taken up and queued again. Each time
   a spot is fought over it gets dearer. The copper on the board is free of conflicts after every step. ---- */
typedef struct { int id, wc, np, cap, *path, npad, pad[64], rips; char name[64]; } RNet;
static RNet rn[128]; static int *cellof, *cellgen, cgen, uf[16384];
static int fnd(int a) { while (uf[a] != a) a = uf[a] = uf[uf[a]]; return a; }
static Net as_net(RNet *r) { Net n; memset(&n, 0, sizeof n); n.id = r->id; n.wc = r->wc; n.path = r->path; n.np = r->np; return n; }
static void rstamp(RNet *r, int set) { Net n = as_net(r); stamp_net(&n, set); }
static int segs(RNet *r, int *st, int *en) { int k = 0, i = 0; while (i < r->np) { if (r->path[i] < 0) { i++; continue; } st[k] = i; while (i < r->np && r->path[i] >= 0) i++; en[k++] = i; } return k; }
static void rkeep(RNet *r, int *st, int *en, int ns, char *drop) {
    int o = 0; for (int s = 0; s < ns; s++) if (!drop[s]) { for (int i = st[s]; i < en[s]; i++) r->path[o++] = r->path[i]; r->path[o++] = -1; } r->np = o; }
/* union of pads and pieces; pads are items 0.., pieces follow. Returns the number of separate groups that hold a pad. */
static int groups(RNet *r, int *st, int *en, int *nsp) {
    static char drop[12000]; int ns;
    for (;;) {                                   /* pieces that end in mid-air go */
        ns = segs(r, st, en); cgen++; int any = 0;
        static int *cnt; if (!cnt) cnt = calloc(SZ, sizeof(int));
        for (int s = 0; s < ns; s++) for (int i = st[s]; i < en[s]; i++) if (r->path[i] < SZ) cnt[r->path[i]] = 0;
        for (int p = 0; p < r->npad; p++) cnt[r->pad[p]] = 0;
        for (int s = 0; s < ns; s++) for (int i = st[s]; i < en[s]; i++) if (r->path[i] < SZ) cnt[r->path[i]]++;
        for (int p = 0; p < r->npad; p++) cnt[r->pad[p]] += 2;
        for (int s = 0; s < ns; s++) { drop[s] = en[s] - st[s] < 2 || cnt[r->path[st[s]]] < 2 || cnt[r->path[en[s] - 1]] < 2; if (drop[s]) { any = 1; break; } drop[s] = 0; }
        if (!any) break;
        for (int s = 0, f = 0; s < ns; s++) { if (f) drop[s] = 0; else if (drop[s]) f = 1; }
        rkeep(r, st, en, ns, drop);
    }
    for (int i = 0; i < r->npad + ns; i++) uf[i] = i;
    for (int p = 0; p < r->npad; p++) { int c = r->pad[p]; if (cellgen[c] == cgen) uf[fnd(p)] = fnd(cellof[c]); else { cellgen[c] = cgen; cellof[c] = p; } }
    for (int s = 0; s < ns; s++) for (int i = st[s]; i < en[s]; i++) { int c = r->path[i]; if (c >= SZ) continue;
        if (cellgen[c] == cgen) uf[fnd(r->npad + s)] = fnd(cellof[c]); else { cellgen[c] = cgen; cellof[c] = r->npad + s; } }
    int g = 0; for (int p = 0; p < r->npad; p++) { int f = 1; for (int q = 0; q < p; q++) if (fnd(q) == fnd(p)) f = 0; g += f; }
    *nsp = ns; return g;
}
#define G_MM 0.2
static double rcost(RNet *r) {                    /* length in grid steps x 10, plus the holes */
    double c = 0; for (int i = 0; i + 1 < r->np; i++) { int a = r->path[i], b = r->path[i + 1]; if (a < 0 || b < 0) continue;
        if (a / SZ != b / SZ) { c += VIA_COST; continue; } int x = abs(a % SZ % NX - b % SZ % NX), y = abs(a % SZ / NX - b % SZ / NX), m = x < y ? x : y, M = x > y ? x : y; c += (10.0 * M + 4.0 * m) * (a / SZ ? TOP_MULT : 1); }
    /* one wire to a hole: two links of one net end in separate holes at least 2.4 mm apart, joined by copper */
    static int ho[4000]; int nh = 0; for (int i = 0; i + 1 < r->np && nh < 4000; i++) { int a = r->path[i], b = r->path[i + 1]; if (a >= 0 && b >= 0 && a / SZ != b / SZ) ho[nh++] = a % SZ; }
    for (int i = 0; i < nh; i++) for (int j = 0; j < i; j++) { double x = (ho[i] % NX - ho[j] % NX) * G_MM, y = (ho[i] / NX - ho[j] / NX) * G_MM; if (x * x + y * y < 2.4 * 2.4 - 1e-6) c += 3 * VIA_COST; }
    return c; }
/* join the group of one pad to the nearest other group. 1 = done, 0 = no way */
static int rjoin(RNet *r, Net *proto, int hardmode, int pick) {
    static int st[12000], en[12000]; int ns, g = groups(r, st, en, &ns); if (g < 2) return 1;
    int root = fnd(pick % r->npad), nsrc = 0; tgtcur++; bx0 = by0 = 1 << 20; bx1 = by1 = -1;
    #define TG(c) { int c_ = (c); tgtgen[c_] = tgtcur; int x = c_ % NX, y = c_ / NX; if (x < bx0) bx0 = x; if (x > bx1) bx1 = x; if (y < by0) by0 = y; if (y > by1) by1 = y; }
    for (int p = 0; p < r->npad; p++) if (fnd(p) == root) srcbuf[nsrc++] = r->pad[p]; else TG(r->pad[p])
    for (int s = 0; s < ns; s++) { int in = fnd(r->npad + s) == root; for (int i = st[s]; i < en[s]; i++) if (r->path[i] < SZ) { if (in) srcbuf[nsrc++] = r->path[i]; else TG(r->path[i]) } }
    int cnt = 0; multi = 1; int ok = astar(proto, srcbuf, nsrc, 0, tmp, &cnt, hardmode); multi = 0; if (!ok) return 0;
    if (r->np + cnt + 2 > r->cap) { r->cap = 2 * (r->np + cnt + 2); r->path = realloc(r->path, sizeof(int) * r->cap); }
    for (int k = cnt - 1; k >= 0; k--) r->path[r->np++] = tmp[k]; r->path[r->np++] = -1; return 1;
}
#include <time.h>
/* join whatever can be joined without touching another net, from any side. Returns the groups left. */
static int rfill(RNet *r, Net *proto) {
    static int st[12000], en[12000]; int ns, g; PRES = 0;
    again: g = groups(r, st, en, &ns); if (g < 2) return g;
    int root[64], n = 0; for (int p = 0; p < r->npad; p++) { int first = 1; for (int q = 0; q < p; q++) if (fnd(q) == fnd(p)) first = 0; if (first) root[n++] = p; }
    for (int i = 0; i < n; i++) if (rjoin(r, proto, 1, root[i])) goto again;
    return g;
}
/* ---- local search: from a finished board with a few connections open. One try: join one open piece at a price per
   crossing, take up what it crosses, lay those again without touching anything, and go on for a few rounds. Keep the
   result if no more connections are open than before, else put everything back. ---- */
static int st_[12000], en_[12000];
static int ngr(RNet *r) { int ns; return groups(r, st_, en_, &ns); }
static double frnd(void) { return rand() / (double)RAND_MAX; }
static M128 along_wire(int a, int b) {            /* every net whose hole or wire is too near the wire from a to b */
    int x0 = a % NX, y0 = a / NX, dx = b % NX - x0, dy = b / NX - y0, st = abs(dx) > abs(dy) ? abs(dx) : abs(dy); M128 m = 0;
    for (int s = 1; s < st; s++) m |= mask[MT][(y0 + (int)lround((double)dy * s / st)) * NX + x0 + (int)lround((double)dx * s / st)];
    return m;
}
static M128 crossed(RNet *r) {
    M128 bit = (M128)1 << r->id, hit = 0;
    for (int k = 0; k < r->np; k++) { int v = r->path[k]; if (v < 0) continue; int l = v / SZ, ce = v % SZ; M128 m = mask[l ? MT : r->wc][ce];
        if (k + 1 < r->np && r->path[k + 1] >= 0 && r->path[k + 1] / SZ != l) m |= mask[MV][ce] | mask[MVT][ce];
        if (l && k + 1 < r->np && r->path[k + 1] >= SZ) m |= along_wire(ce, r->path[k + 1] % SZ);
        hit |= m & ~bit; }
    return hit;
}
static void cut_by(RNet *o, M128 bit) {           /* take up the pieces of o that are too near the net of this bit */
    static char drop[12000]; int ns = segs(o, st_, en_), any = 0; rstamp(o, 0);
    for (int s = 0; s < ns; s++) { drop[s] = 0; for (int i = st_[s]; i < en_[s] && !drop[s]; i++) { int v = o->path[i], l = v / SZ, ce = v % SZ;
        M128 m = mask[l ? MT : o->wc][ce]; if ((i + 1 < en_[s] && o->path[i + 1] / SZ != l) || (i > st_[s] && o->path[i - 1] / SZ != l)) m |= mask[MV][ce] | mask[MVT][ce];
        if (l && i + 1 < en_[s] && o->path[i + 1] >= SZ) m |= along_wire(ce, o->path[i + 1] % SZ);
        if (m & bit) { drop[s] = 1; any = 1; } } }
    if (!any) memset(drop, 1, ns);
    rkeep(o, st_, en_, ns, drop); ngr(o); rstamp(o, 1);
}
static int lns(int *ids, int ni, Net *proto, double secs, int open) {
    double t0 = clock() / (double)CLOCKS_PER_SEC; int tries = 0, kept = 0; static RNet back[128]; double via0 = VIA_COST;
    for (int l = 0; l < 2; l++) memset(hist[l], 0, sizeof(float) * SZ);
    open = 0; for (int i = 0; i < ni; i++) open += ngr(&rn[ids[i]]) - 1;
    /* an unfinished board may hold copper that no longer fits: take it up. A finished one has passed DRC */
    if (open || getenv("ROUTER_CLEAN")) for (int i = 0; i < ni; i++) { M128 h = crossed(&rn[ids[i]]); for (int j = 0; j < 128; j++) if (h >> j & 1 && j != ids[i]) { fprintf(stderr, "start: %s is in the way of %s\n", rn[ids[i]].name, rn[j].name); cut_by(&rn[j], (M128)1 << ids[i]); } }
    open = 0; for (int i = 0; i < ni; i++) open += ngr(&rn[ids[i]]) - 1;
    double cost = 0; for (int i = 0; i < ni; i++) cost += rcost(&rn[ids[i]]);
    static RNet top_[128]; double ctop = 1e18;       /* the best board seen; the walk may leave it for a slightly dearer one */
    #define KEEP_TOP() { ctop = cost; for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]], *b = &top_[ids[i]]; b->path = realloc(b->path, 4 * (r->np + 1)); memcpy(b->path, r->path, 4 * r->np); b->np = r->np; } }
    if (open == 0) KEEP_TOP()
    while (clock() / (double)CLOCKS_PER_SEC - t0 < secs) {
        tries++; double slack = open ? cost * 0.03 : 2.5 * via0 * pow(frnd(), 3) * (1 - (clock() / (double)CLOCKS_PER_SEC - t0) / secs) - 1; M128 touched = 0; int cur = open, lev = 0, levels = 3 + rand() % 10;
        double pen = 1.5 * pow(12, frnd()); VIA_COST = via0 * (0.4 + 1.4 * frnd()); DEAR = 0;
        for (int i = 0; i < ni; i++) if (frnd() < 0.3) DEAR |= (M128)1 << ids[i];
        #define TOUCH(r_) if (!(touched >> (r_)->id & 1)) { touched |= (M128)1 << (r_)->id; RNet *b_ = &back[(r_)->id]; b_->path = realloc(b_->path, 4 * ((r_)->np + 1)); memcpy(b_->path, (r_)->path, 4 * (r_)->np); b_->np = (r_)->np; }
        if (open == 0) {                          /* everything is joined: lay a net with links, or any net, once more and keep what is cheaper */
            int withl[128], nw = 0; for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]]; for (int k = 0; k < r->np; k++) if (r->path[k] >= SZ) { withl[nw++] = ids[i]; break; } }
            RNet *r = &rn[nw && frnd() < 0.8 ? withl[rand() % nw] : ids[rand() % ni]]; TOUCH(r) rstamp(r, 0);
            static char drop[12000]; int ns = segs(r, st_, en_), all = frnd() < 0.3;
            for (int s = 0; s < ns; s++) { drop[s] = all; for (int k = st_[s]; k < en_[s]; k++) if (r->path[k] >= SZ && frnd() < 0.5) drop[s] = 1; }
            rkeep(r, st_, en_, ns, drop); ngr(r); rstamp(r, 1); VIA_COST = via0 * (1 + 2 * frnd());
        }
        for (; lev < levels; lev++) {
            int cand[128], nc = 0; for (int i = 0; i < ni; i++) if (ngr(&rn[ids[i]]) > 1) { cand[nc++] = ids[i]; if (touched >> ids[i] & 1) cand[nc++] = ids[i]; }
            if (!nc) { cur = 0; break; }
            RNet *r = &rn[cand[rand() % nc]]; TOUCH(r)
            rstamp(r, 0); PRES = pen; if (!rjoin(r, &proto[r->id], 0, rand())) { rstamp(r, 1); continue; }
            M128 hit = crossed(r); rstamp(r, 1); int cutn[128], n = 0;
            for (int j = 0; j < 128; j++) if (hit >> j & 1) { TOUCH(&rn[j]) cut_by(&rn[j], (M128)1 << r->id); cutn[n++] = j; }
            for (int i = n - 1; i > 0; i--) { int j = rand() % (i + 1), t = cutn[i]; cutn[i] = cutn[j]; cutn[j] = t; }
            for (int i = 0; i < n; i++) { RNet *o = &rn[cutn[i]]; rstamp(o, 0); rfill(o, &proto[o->id]); rstamp(o, 1); }
            for (int i = 0; i < ni; i++) if (!(hit >> ids[i] & 1) && ngr(&rn[ids[i]]) > 1) { RNet *o = &rn[ids[i]]; TOUCH(o) rstamp(o, 0); rfill(o, &proto[o->id]); rstamp(o, 1); }
            cur = 0; for (int i = 0; i < ni; i++) cur += ngr(&rn[ids[i]]) - 1;
            if (cur < open || cur == 0 || cur > open + 3) break;
        }
        VIA_COST = via0; double c = 0; for (int i = 0; i < ni; i++) c += rcost(&rn[ids[i]]);
        if (cur < open || (cur == open && c < cost + slack)) { if (cur < open) fprintf(stderr, "lns %.0f s: %d open after %d tries (%.0f)\n", clock() / (double)CLOCKS_PER_SEC - t0, cur, tries, c); open = cur; cost = c; kept++; if (!open && cost < ctop - 1) KEEP_TOP() }
        else { for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]]; if (touched >> r->id & 1) rstamp(r, 0); }
            for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]]; if (touched >> r->id & 1) { RNet *b = &back[r->id]; if (b->np > r->cap) { r->cap = b->np + 4096; r->path = realloc(r->path, 4 * r->cap); } memcpy(r->path, b->path, 4 * b->np); r->np = b->np; rstamp(r, 1); } } }
    }
    if (open == 0) for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]], *b = &top_[ids[i]]; if (b->np > r->cap) { r->cap = b->np + 4096; r->path = realloc(r->path, 4 * r->cap); } memcpy(r->path, b->path, 4 * b->np); r->np = b->np; }
    if (open == 0) { for (int l = 0; l < MAXW + 3; l++) memset(mask[l], 0, sizeof(M128) * SZ); for (int i = 0; i < ni; i++) rstamp(&rn[ids[i]], 1); }
    DEAR = 0; fprintf(stderr, "lns done: %d open, %d tries, %d kept\n", open, tries, kept); return open;
}
static void ripup(double secs, const char *dir) {
    static int ids[128], q[1 << 20], inq[128]; int ni = 0, qh = 0, qt = 0; static Net proto[128]; static int st[12000], en[12000]; int ns;
    char p[1024]; snprintf(p, sizeof p, "%s/pads.txt", dir); FILE *f = fopen(p, "r"); int id, wc, c; char nm[64];
    tgtgen = calloc(SZ, sizeof(int)); cellof = calloc(SZ, sizeof(int)); cellgen = calloc(SZ, sizeof(int));
    while (fscanf(f, "%63s %d %d %d", nm, &id, &wc, &c) == 4) { RNet *r = &rn[id]; if (!r->id) { r->id = id; r->wc = wc; strcpy(r->name, nm); ids[ni++] = id; r->cap = 4096; r->path = malloc(4 * 4096); } r->pad[r->npad++] = c; }
    fclose(f);
    int fence = getenv("ROUTER_FENCE") != NULL;
    for (int i = 0; i < NN; i++) { RNet *r = &rn[nets[i].id]; int need = r->np + 2 * nets[i].np + 2; if (need > r->cap) { r->cap = need * 2; r->path = realloc(r->path, 4 * r->cap); }
        if (!getenv("ROUTER_SCRATCH")) { int *a = nets[i].path, m = nets[i].np, start = 1;
            for (int k = 0; k < m; k++) {          /* a branch that leaves from a link hole starts on the wire's side: begin it on the copper */
                if (start && a[k] >= SZ) { if (k + 1 < m && a[k + 1] == a[k] - SZ) { start = 0; continue; } r->path[r->np++] = a[k] - SZ; }
                start = a[k] < 0; r->path[r->np++] = a[k]; }
            r->path[r->np++] = -1; }
        if (getenv("ROUTER_LOAD")) r->np = 0;
        proto[r->id] = nets[i]; if (!fence) proto[r->id].nf = 0; nets[i].np = 0; }
    if (getenv("ROUTER_LOAD")) {                   /* carry on from the state an earlier run left */
        FILE *g = fopen(getenv("ROUTER_LOAD"), "r"); int id, m; if (!g) { perror("ROUTER_LOAD"); exit(1); }
        while (fscanf(g, "%63s %d", nm, &m) == 2) { RNet *r = NULL; for (int i = 0; i < ni; i++) if (!strcmp(rn[ids[i]].name, nm)) r = &rn[ids[i]];
            int *a = malloc(4 * (m + 1)); for (int k = 0; k < m; k++) fscanf(g, "%d", &a[k]);
            if (r) { r->path = a; r->np = m; r->cap = m + 1; } }
        fclose(g);
        for (int i = 0; i < ni; i++) {             /* a part may have moved since: pieces that now touch another net's pad go */
            RNet *r = &rn[ids[i]]; Net *n = &proto[r->id]; int ns0 = segs(r, st, en); static char drop[12000]; int gone = 0;
            for (int s = 0; s < ns0; s++) { drop[s] = 0; for (int k = st[s]; k < en[s] && !drop[s]; k++) { int l = r->path[k] / SZ, c = r->path[k] % SZ;
                if (!hard_ok(n, l, c) || ((k + 1 < en[s] && r->path[k + 1] / SZ != l) && !via_ok(n, c))) { drop[s] = 1; gone++; } } }
            if (gone) { fprintf(stderr, "loaded: %d pieces of %s no longer fit\n", gone, r->name); rkeep(r, st, en, ns0, drop); }
        }
    }
    for (int l = 0; l < MAXW + 3; l++) memset(mask[l], 0, sizeof(M128) * SZ);
    for (int l = 0; l < 2; l++) memset(hist[l], 0, sizeof(float) * SZ);
    for (int i = 0; i < ni; i++) { groups(&rn[ids[i]], st, en, &ns); rstamp(&rn[ids[i]], 1); }
    srand(getenv("ROUTER_SEED") ? atoi(getenv("ROUTER_SEED")) : 1);
    double pen = getenv("ROUTER_PEN") ? atof(getenv("ROUTER_PEN")) : 5, hinc = getenv("ROUTER_RHINC") ? atof(getenv("ROUTER_RHINC")) : 0.3;
    for (int i = ni - 1; i > 0; i--) { int j = rand() % (i + 1), t = ids[i]; ids[i] = ids[j]; ids[j] = t; }
    for (int i = 0; i < ni; i++) if (groups(&rn[ids[i]], st, en, &ns) > 1) { q[qt++] = ids[i]; inq[ids[i]] = 1; }
    static RNet bestn[128]; int best = 1 << 30, steps = 0, improving = 0; double t0 = clock() / (double)CLOCKS_PER_SEC, tl = 0;
    #define SAVE() for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]], *b = &bestn[ids[i]]; b->path = realloc(b->path, 4 * (r->np + 1)); memcpy(b->path, r->path, 4 * r->np); b->np = r->np; }
    int rounds = getenv("ROUTER_ROUNDS") ? atoi(getenv("ROUTER_ROUNDS")) : 3, gbest = 1 << 30; static RNet keepn[128];
    if (getenv("ROUTER_LOAD")) { gbest = 0; for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]], *b = &keepn[ids[i]]; gbest += groups(r, st, en, &ns) - 1; b->path = malloc(4 * (r->np + 1)); memcpy(b->path, r->path, 4 * r->np); b->np = r->np; } }
    for (int rd = 0; rd < rounds; rd++) {
    if (rd) {                                     /* start again from the best finished board, with the memory of old fights wiped */
        for (int l = 0; l < 2; l++) memset(hist[l], 0, sizeof(float) * SZ);
        for (int l = 0; l < MAXW + 3; l++) memset(mask[l], 0, sizeof(M128) * SZ);
        qh = qt = 0; best = 1 << 30; memset(inq, 0, sizeof inq);
        for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]], *b = &keepn[ids[i]]; memcpy(r->path, b->path, 4 * b->np); r->np = b->np; rstamp(r, 1); }
        for (int i = 0; i < ni; i++) if (groups(&rn[ids[i]], st, en, &ns) > 1) { q[qt++] = ids[i]; inq[ids[i]] = 1; }
    }
    while (qh < qt && qt < (1 << 20) - 200) {
        double t = clock() / (double)CLOCKS_PER_SEC - t0; if (t > secs * (rd + 1) / rounds) break;
        int u = q[qh++]; inq[u] = 0; RNet *r = &rn[u]; M128 bit = (M128)1 << u; steps++;
        rstamp(r, 0); int from = 0; PRES = pen; int ok = rjoin(r, &proto[u], 0, rand());
        if (!ok) fprintf(stderr, "rip: no way for %s\n", r->name);
        Net nn = as_net(r); M128 hit = 0; 
        for (int k = 0; k < r->np; k++) { int v = r->path[k]; if (v < 0) continue; int l = v / SZ, ce = v % SZ; M128 m = mask[l ? MT : r->wc][ce] & ~bit;
            if (k + 1 < r->np && r->path[k + 1] >= 0 && r->path[k + 1] / SZ != l) m |= (mask[MV][ce] | mask[MVT][ce]) & ~bit;
            if (m) { hist[l][ce] += hinc; hit |= m; } }
        rstamp(r, 1); r->rips++;
        for (int j = 0; j < 128; j++) if (hit >> j & 1) { RNet *o = &rn[j]; static char drop[12000]; ns = segs(o, st, en); int any = 0; rstamp(o, 0);
            for (int s = 0; s < ns; s++) { drop[s] = 0; for (int i = st[s]; i < en[s] && !drop[s]; i++) { int v = o->path[i], l = v / SZ, ce = v % SZ;
                M128 m = mask[l ? MT : o->wc][ce]; if (i + 1 < en[s] && o->path[i + 1] / SZ != l) m |= mask[MV][ce] | mask[MVT][ce]; if (i > st[s] && o->path[i - 1] / SZ != l) m |= mask[MV][ce] | mask[MVT][ce];
                if (m & bit) { drop[s] = 1; any = 1; hist[l][ce] += hinc; } } }
            if (!any) memset(drop, 1, ns);
            rkeep(o, st, en, ns, drop); int g = groups(o, st, en, &ns); rstamp(o, 1);
            if (g > 1 && !inq[j]) { q[qt++] = j; inq[j] = 1; } }
        if (groups(r, st, en, &ns) > 1 && ok && !inq[u]) { q[qt++] = u; inq[u] = 1; }
        int open = 0; for (int i = qh; i < qt; i++) open += groups(&rn[q[i]], st, en, &ns) - 1;
        if (open < best) { best = open; SAVE() }
        if (t - tl > 5) { tl = t; fprintf(stderr, "rip %.0f s: %d steps, open %d, best %d\n", t, steps, open, best); }
    }
    if (qh >= qt) SAVE()
    for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]], *b = &bestn[ids[i]]; if (b->path) { r->path = realloc(r->path, 4 * (b->np + 4096)); r->cap = b->np + 4096; memcpy(r->path, b->path, 4 * b->np); r->np = b->np; } }
    fprintf(stderr, "rip done: %d steps, open %d, %.0f s\n", steps, best == 1 << 30 ? 0 : best, clock() / (double)CLOCKS_PER_SEC - t0);
    /* every net again, whole, with everything else in place: keep it where it comes out shorter or with fewer links */
    for (int l = 0; l < 2; l++) memset(hist[l], 0, sizeof(float) * SZ);
    for (int l = 0; l < MAXW + 3; l++) memset(mask[l], 0, sizeof(M128) * SZ);
    for (int i = 0; i < ni; i++) rstamp(&rn[ids[i]], 1);
    for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]]; if (groups(r, st, en, &ns) > 1) { rstamp(r, 0); rfill(r, &proto[r->id]); rstamp(r, 1); } }
    int left = 0; for (int i = 0; i < ni; i++) left += groups(&rn[ids[i]], st, en, &ns) - 1;
    fprintf(stderr, "round %d: open %d\n", rd, left);
    if (left <= gbest) { gbest = left; for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]], *b = &keepn[ids[i]]; b->path = realloc(b->path, 4 * (r->np + 1)); memcpy(b->path, r->path, 4 * r->np); b->np = r->np; } }
    if (left == 0) break;
    }
    for (int l = 0; l < 2; l++) memset(hist[l], 0, sizeof(float) * SZ);
    for (int l = 0; l < MAXW + 3; l++) memset(mask[l], 0, sizeof(M128) * SZ);
    for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]], *b = &keepn[ids[i]]; r->path = realloc(r->path, 4 * (b->np + 4096)); r->cap = b->np + 4096; memcpy(r->path, b->path, 4 * b->np); r->np = b->np; rstamp(r, 1); }
    if (getenv("ROUTER_LNS")) lns(ids, ni, proto, atof(getenv("ROUTER_LNS")), gbest);
    for (int l = 0; l < 2; l++) memset(hist[l], 0, sizeof(float) * SZ);
    double before = 0, after = 0; for (int i = 0; i < ni; i++) before += rcost(&rn[ids[i]]);
    for (int pass = 0; pass < (getenv("ROUTER_POLISH") ? atoi(getenv("ROUTER_POLISH")) : 3); pass++) for (int i = 0; i < ni; i++) {
        RNet *r = &rn[ids[i]]; int *old = malloc(4 * (r->np + 1)), on = r->np, g0 = groups(r, st, en, &ns); on = r->np; memcpy(old, r->path, 4 * on); double c0 = rcost(r);
        rstamp(r, 0); r->np = 0; int g = rfill(r, &proto[r->id]);
        if (g > g0 || (g == g0 && rcost(r) >= c0 - 1)) { r->np = on; memcpy(r->path, old, 4 * on); }
        free(old); rstamp(r, 1); }
    for (int i = 0; i < ni; i++) after += rcost(&rn[ids[i]]);
    { int o = 0; for (int i = 0; i < ni; i++) o += groups(&rn[ids[i]], st, en, &ns) - 1; fprintf(stderr, "polish: %.0f to %.0f, open %d\n", before, after, o); }
    if (getenv("ROUTER_SAVE")) { FILE *g = fopen(getenv("ROUTER_SAVE"), "w"); for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]]; fprintf(g, "%s %d", r->name, r->np); for (int k = 0; k < r->np; k++) fprintf(g, " %d", r->path[k]); fprintf(g, "\n"); } fclose(g); }
    for (int i = 0; i < ni; i++) { RNet *r = &rn[ids[i]]; int g = groups(r, st, en, &ns); if (g > 1) { fprintf(stderr, "UNROUTED %s: %d connections\n", r->name, g - 1);
            for (int p = 0; p < r->npad; p++) { int first = 1; for (int k = 0; k < p; k++) if (fnd(k) == fnd(p)) first = 0; if (first) fprintf(stderr, "   piece of %s at %.1f,%.1f\n", r->name, r->pad[p] % NX * G, r->pad[p] / NX * G); } }
        for (int k = NN - 1; k >= 0; k--) if (nets[k].id == r->id) { nets[k].path = r->path; nets[k].np = r->np; break; } }
}

int main(int argc, char **argv) {
    const char *dir = argv[1]; char p[1024]; snprintf(p, sizeof p, "%s/%s", dir, argc > 2 ? argv[2] : "router.in");
    FILE *f = fopen(p, "r"); if (!f) { perror(p); return 1; }
    int iters; double hinc, p0, pgrow;
    fscanf(f, "%d %d %lf %lf %lf %lf %lf %lf", &NX, &NY, &G, &CLR, &EPS, &WIRE, &WIRE_GAP, &VIA_D);
    fscanf(f, "%d %lf %lf %lf %lf", &iters, &p0, &pgrow, &hinc, &VIA_COST);
    fscanf(f, "%d", &NLEN); for (int k = 0; k < NLEN; k++) fscanf(f, "%lf", &LEN[k]);      /* wire link lengths, ascending */
    fscanf(f, "%d", &NWC); for (int k = 0; k < NWC; k++) fscanf(f, "%lf", &WC[k]);
    SZ = NX * NY;
    for (int k = 0; k < NWC; k++) { char nm[32]; snprintf(nm, sizeof nm, "hard%d.bin", k); hard[k] = readi32(dir, nm); }
    hardtop = readi32(dir, "hardtop.bin");
    { int32_t *nv = readi32(dir, "novia.bin"); novia = malloc(SZ); for (int i = 0; i < SZ; i++) novia[i] = nv[i] != 0; free(nv); }
    for (int l = 0; l < MAXW + 3; l++) mask[l] = calloc(SZ, sizeof(M128));
    for (int l = 0; l < 2; l++) hist[l] = calloc(SZ, sizeof(float));
    fscanf(f, "%d", &NN);
    for (int i = 0; i < NN; i++) {
        Net *n = &nets[i]; fscanf(f, "%63s %d %d %d %d %d", n->name, &n->id, &n->wc, &n->ordered, &n->bendy, &n->nt);
        n->term = malloc(sizeof(int) * n->nt); for (int k = 0; k < n->nt; k++) fscanf(f, "%d", &n->term[k]);
        fscanf(f, "%d", &n->nf); for (int k = 0; k < n->nf; k++) fscanf(f, "%d %d %d %d", &n->fence[k][0], &n->fence[k][1], &n->fence[k][2], &n->fence[k][3]);
        n->cap = 4096; n->path = malloc(sizeof(int) * n->cap); n->np = 0;
    }
    fclose(f);
    via_hard = mkdisk(VIA_D / 2 - WC[0] / 2 + G);
    for (int i = 0; i < NWC; i++) {
        for (int k = 0; k < NWC; k++) trk[i][k] = mkdisk(WC[i] / 2 + CLR + WC[k] / 2 + EPS);
        trk[i][MAXW] = mkdisk(WC[i] / 2 + CLR + VIA_D / 2 + EPS + G / 2);
        hol[i] = mkdisk(VIA_D / 2 + CLR + WC[i] / 2 + EPS);
    }
    hol[MV] = mkdisk(VIA_D + CLR + EPS);
    wir[0] = mkdisk(WIRE + WIRE_GAP + EPS); wir[1] = mkdisk(WIRE / 2 + WIRE_GAP + VIA_D / 2 + EPS);
    make_viah();
    for (int i = 0; i < NLEN; i++) jstep[i] = (int)lround(LEN[i] / G);
    for (int k = 0; k < NDIR; k++) {
        double a = 2 * M_PI * k / NDIR; rux[k] = cos(a); ruy[k] = sin(a);
        for (int i = 0; i < NLEN; i++) {
            jdx[k][i] = (int)lround(LEN[i] / G * rux[k]); jdy[k][i] = (int)lround(LEN[i] / G * ruy[k]);
            jok[k][i] = fabs(hypot(jdx[k][i], jdy[k][i]) * G - LEN[i]) <= 0.15;        /* the hole has that much slack */
        }
    }
    dist = malloc(sizeof(double) * 3 * SZ); prev = malloc(sizeof(int) * 3 * SZ); gen = calloc(3 * SZ, sizeof(int));
    hcap = 1 << 20; heap = malloc(sizeof(HN) * hcap); tmp = malloc(sizeof(int) * 2 * SZ); srcbuf = malloc(sizeof(int) * 6 * SZ);
    int total = 0, lastfailed = 0, settle = 0;
    for (int it = 0; it < iters; it++) {
        PRES = it == 0 ? 0.0 : p0 * pow(pgrow, it - 1); if (PRES > 1e6) PRES = 1e6;
        int failed = 0;
        for (int i = 0; i < NN; i++) {
            Net *n = &nets[i];
            if (it > 2 && conflicts(n, 0, 0) == 0 && n->np > 0) continue;   /* after the first passes, leave clean nets alone */
            stamp_net(n, 0); failed += route_net(n, 0); stamp_net(n, 1);
        }
        total = 0; for (int i = 0; i < NN; i++) total += conflicts(&nets[i], 1, hinc);
        if (getenv("ROUTER_DEBUG") && total) { fprintf(stderr, "   in conflict:"); for (int i = 0; i < NN; i++) { int c = conflicts(&nets[i], 0, 0); if (c) fprintf(stderr, " %s:%d", nets[i].name, c); } fprintf(stderr, "\n"); }
        if (getenv("ROUTER_PAIRS") && total) for (int i = 0; i < NN; i++) {            /* who is in whose way, and where */
            static int cnt[128], at[128]; memset(cnt, 0, sizeof cnt); Net *n = &nets[i];
            for (int k = 0; k < n->np; k++) { int u = n->path[k]; if (u < 0) continue; M128 m = mask[u / SZ ? MT : n->wc][u % SZ] & ~((M128)1 << n->id);
                if (k + 1 < n->np && n->path[k + 1] >= 0 && n->path[k + 1] / SZ != u / SZ) m |= (mask[MV][u % SZ] | mask[MVT][u % SZ]) & ~((M128)1 << n->id);
                for (int j = 0; m; j++, m >>= 1) if (m & 1) { cnt[j]++; at[j] = u % SZ; } }
            for (int j = 0; j < NN; j++) if (nets[j].id > n->id && cnt[nets[j].id]) fprintf(stderr, "   pair %s x %s: %d at %.1f,%.1f\n", n->name, nets[j].name, cnt[nets[j].id], at[nets[j].id] % NX * G, at[nets[j].id] / NX * G); }
        fprintf(stderr, "iter %d pres %.2f conflicts %d failed %d\n", it, PRES, total, failed);
        lastfailed = failed;
        if (total == 0) break;
    }
    if (iters == 0 && getenv("ROUTER_LOAD")) ;      /* a finished routing is loaded in ripup() */
    else if (iters == 0) {                         /* plain mode: one pass in the given order, nothing may overlap */
        for (int i = 0; i < NN; i++) { int fl = route_net(&nets[i], 1); stamp_net(&nets[i], 1); add_own(&nets[i]); if (fl) fprintf(stderr, "UNROUTED %s: %d connections\n", nets[i].name, fl); }
    } else if (total && !getenv("ROUTER_RAW")) {                            /* last resort: reroute the offenders with hard blocking */
        for (int i = 0; i < NN; i++) if (conflicts(&nets[i], 0, 0)) { stamp_net(&nets[i], 0); nets[i].np = -1; }
        for (int i = 0; i < NN; i++) if (nets[i].np < 0) { int fl = route_net(&nets[i], 1); stamp_net(&nets[i], 1); if (fl) fprintf(stderr, "UNROUTED %s: %d connections\n", nets[i].name, fl); }
    }
    if (getenv("ROUTER_RIPUP")) ripup(atof(getenv("ROUTER_RIPUP")), dir);
    if (iters == 0 && !getenv("ROUTER_NOSMOOTH")) smooth_all();
    if (lastfailed) fprintf(stderr, "UNROUTED connections blocked by pads: %d\n", lastfailed);
    snprintf(p, sizeof p, "%s/%s", dir, argc > 3 ? argv[3] : "router.out"); f = fopen(p, "w");
    for (int i = 0; i < NN; i++) {
        Net *n = &nets[i]; fprintf(f, "NET %s %d\n", n->name, i);
        for (int k = 0; k < n->np; k++) { if (n->path[k] < 0) fprintf(f, "\n"); else fprintf(f, "%d ", n->path[k]); }
        fprintf(f, "END\n");
    }
    fclose(f); return 0;
}
