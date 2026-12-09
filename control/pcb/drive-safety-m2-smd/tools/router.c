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

#define MAXW 3
#define MAXNET 160
static int NX, NY, SZ, NWC;
static double G, CLR, EPS, WIRE, WIRE_GAP, VIA_D;
static double WC[MAXW];
static int32_t *hard[MAXW], *hardtop;
static uint8_t *novia;
static uint64_t *mask[2];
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
    int nf; int fence[8][4];         /* rectangles this net may not enter (copper side) */
    Disk stamp, probe;
} Net;
static Net nets[MAXNET]; static int NN;
static Disk via_hard, via_stamp, via_probe, top_stamp, ONE;
#define NDIR 120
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

static inline void stamp_disk(int layer, int c, const Disk *d, uint64_t bit, int set) {
    int cx = c % NX, cy = c / NX; uint64_t *m = mask[layer];
    for (int k = 0; k < d->n; k++) {
        int x = cx + d->dx[k], y = cy + d->dy[k];
        if (x < 0 || y < 0 || x >= NX || y >= NY) continue;
        if (set) m[y * NX + x] |= bit; else m[y * NX + x] &= ~bit;
    }
}
static void stamp_net(Net *n, int set) {
    uint64_t bit = 1ULL << n->id;
    for (int k = 0; k < n->np; k++) {
        int u = n->path[k]; if (u < 0) continue;
        int layer = u / SZ, c = u % SZ;
        stamp_disk(layer, c, layer ? &top_stamp : &n->stamp, bit, set);
        if (k + 1 < n->np && n->path[k + 1] >= 0 && n->path[k + 1] / SZ == layer) {      /* a straight run to the next node */
            int c2 = n->path[k + 1] % SZ, x0 = c % NX, y0 = c / NX, dx = c2 % NX - x0, dy = c2 / NX - y0;
            int st = abs(dx) > abs(dy) ? abs(dx) : abs(dy);
            for (int s = 1; s < st; s++)
                stamp_disk(layer, (y0 + (int)lround((double)dy * s / st)) * NX + x0 + (int)lround((double)dx * s / st), layer ? &top_stamp : &n->stamp, bit, set);
        }
        if (k + 1 < n->np && n->path[k + 1] >= 0 && n->path[k + 1] / SZ != layer) {      /* a link hole */
            stamp_disk(0, c, &via_stamp, bit, set); stamp_disk(1, c, &via_stamp, bit, set);
        }
    }
}
static inline int others(int layer, int c, uint64_t bit) { return __builtin_popcountll(mask[layer][c] & ~bit); }
static inline int probe(int layer, int c, const Disk *d, uint64_t bit) {
    if (d->n <= 1) return others(layer, c, bit);
    int cx = c % NX, cy = c / NX, best = 0;
    for (int k = 0; k < d->n; k++) {
        int x = cx + d->dx[k], y = cy + d->dy[k];
        if (x < 0 || y < 0 || x >= NX || y >= NY) continue;
        int v = others(layer, y * NX + x, bit); if (v > best) best = v;
    }
    return best;
}
/* 0 = blocked, 1 = fine, 2 = fine only as a narrow track */
static inline int hard_ok(Net *n, int layer, int c) {
    if (n->nf && !layer) { int x = c % NX, y = c / NX; for (int k = 0; k < n->nf; k++) if (x >= n->fence[k][0] && y >= n->fence[k][1] && x <= n->fence[k][2] && y <= n->fence[k][3]) return 0; }
    if (layer) { int v = hardtop[c]; return v == 0 || v == n->id; }
    int v = hard[n->wc][c]; if (v == 0 || v == n->id) return 1;
    if (n->wc) { v = hard[0][c]; if (v == 0 || v == n->id) return 2; }
    return 0;
}
static int via_ok(Net *n, int c) {
    if (novia[c]) return 0;
    int cx = c % NX, cy = c / NX;
    for (int k = 0; k < via_hard.n; k++) {
        int x = cx + via_hard.dx[k], y = cy + via_hard.dy[k];
        if (x < 0 || y < 0 || x >= NX || y >= NY) return 0;
        int j = y * NX + x, v = hard[0][j]; if (v != 0 && v != n->id) return 0;
        v = hardtop[j]; if (v != 0 && v != n->id) return 0;
    }
    return 1;
}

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

static int astar(Net *n, int *src, int nsrc, int target, int *out, int *nout, int hardmode) {
    uint64_t bit = 1ULL << n->id; curgen++; hn = 0;
    for (int k = 0; k < nsrc; k++) { int u = src[k]; if (gen[u] == curgen) continue; gen[u] = curgen; dist[u] = 0; prev[u] = -1; hpush(hfun(u % SZ, target), u); }
    while (hn) {
        HN h = hpop(); int u = h.u; double d = dist[u];
        if (h.f > d + hfun(u % SZ, target) + 1e-6) continue;
        if (u == target) { int k = 0; for (int v = u; v >= 0; v = prev[v]) out[k++] = v >= 2 * SZ ? v - SZ : v; *nout = k; return 1; }
        int layer = u / SZ, c = u % SZ, ux = c % NX, uy = c / NX;
        if (layer == 1 && !n->bendy) {             /* at a link's first hole: try every wire length in every direction */
            for (int k = 0; k < NDIR; k++) {
                int li = 0;
                for (int s = 1; li < NLEN; s++) {
                    int x = ux + (int)lround(s * rux[k]), y = uy + (int)lround(s * ruy[k]);
                    if (x < 0 || y < 0 || x >= NX || y >= NY) break;
                    int j = y * NX + x;
                    if (!hard_ok(n, 1, j) || others(1, j, bit)) break;
                    while (li < NLEN && jstep[li] < s) li++;
                    if (li < NLEN && jstep[li] == s) {
                        int tx = ux + jdx[k][li], ty = uy + jdy[k][li];
                        if (jok[k][li] && tx >= 0 && ty >= 0 && tx < NX && ty < NY) {
                            int t = ty * NX + tx;
                            if (via_ok(n, t) && hard_ok(n, 0, t) && hard_ok(n, 1, t) && !probe(0, t, &via_probe, bit) && !probe(1, t, &via_probe, bit)) {
                                int v = t + 2 * SZ; double nd = d + 10.0 * TOP_MULT * LEN[li] / G;
                                if (gen[v] != curgen || nd < dist[v] - 1e-9) { gen[v] = curgen; dist[v] = nd; prev[v] = u; hpush(nd + hfun(t, target), v); }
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
            int K = probe(layer, j, layer ? &ONE : &n->probe, bit);
            if (hardmode && K) continue;
            double step = (k < 4 ? 10.0 : 14.0) * (layer ? TOP_MULT : 1.0);
            double cost = step * (1.0 + hist[layer][j]) * (1.0 + PRES * K) + (ok == 2 ? NECK : 0);
            int v = j + layer * SZ; double nd = d + cost;
            if (gen[v] != curgen || nd < dist[v] - 1e-9) { gen[v] = curgen; dist[v] = nd; prev[v] = u; hpush(nd + hfun(j, target), v); }
        }
        if (via_ok(n, c) && hard_ok(n, 0, c) && hard_ok(n, 1, c)) {      /* a hole: down to a wire from copper, or back up from its far end */
            int K = probe(0, c, &via_probe, bit), K2 = probe(1, c, &via_probe, bit); if (K2 > K) K = K2;
            if (!(hardmode && K)) {
                int v = layer ? c : c + SZ; double nd = d + VIA_COST * (1.0 + hist[0][c]) + 300.0 * PRES * K;
                if (gen[v] != curgen || nd < dist[v] - 1e-9) { gen[v] = curgen; dist[v] = nd; prev[v] = u; hpush(nd + hfun(c, target), v); }
            }
        }
    }
    return 0;
}

static int *tmp, *srcbuf;
static int *own[64], nown[64], capown[64];      /* copper cells already laid, by net id */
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
            if (getenv("ROUTER_DEBUG")) for (int w = 0; w < 2; w++) { int t = w ? n->term[0] : n->term[best]; uint64_t bit = 1ULL << n->id; int R = (int)(7.0 / G), c0 = 0, c1 = 0, c2 = 0, c3 = 0, c4 = 0, all = 0;
                for (int dy = -R; dy <= R; dy++) for (int dx = -R; dx <= R; dx++) { int x = t % NX + dx, y = t / NX + dy; if (x < 0 || y < 0 || x >= NX || y >= NY) continue; int j = y * NX + x;
                    int a0 = via_ok(n, j), a1 = hard_ok(n, 0, j), a2 = hard_ok(n, 1, j), a3 = !probe(0, j, &via_probe, bit), a4 = !probe(1, j, &via_probe, bit);
                    c0 += a0; c1 += !!a1; c2 += a2; c3 += a3; c4 += a4; if (a0 && a1 && a2 && a3 && a4) { all++; if (all < 6) fprintf(stderr, "    hole ok at %.1f,%.1f\n", x * G, y * G); } }
                fprintf(stderr, "    debug %s near %s: via_ok %d hard0 %d hardtop %d probe0 %d probe1 %d all %d\n", n->name, w ? "start" : "target", c0, c1, c2, c3, c4, all); }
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
    uint64_t bit = 1ULL << n->id; int c = 0;
    for (int k = 0; k < n->np; k++) {
        int u = n->path[k]; if (u < 0) continue; int layer = u / SZ, cell = u % SZ;
        int K = probe(layer, cell, layer ? &ONE : &n->probe, bit);
        if (k + 1 < n->np && n->path[k + 1] >= 0 && n->path[k + 1] / SZ != layer) {
            int a = probe(0, cell, &via_probe, bit), b = probe(1, cell, &via_probe, bit); if (a > K) K = a; if (b > K) K = b;
        }
        if (K) { c++; if (addhist) hist[layer][cell] += hinc; }
    }
    return c;
}

/* ---- smoothing: pull each routed path taut, keeping holes, junctions and narrowed stretches where they are ---- */
static uint8_t *fixedpt;
static int line_ok(Net *n, int layer, int a, int b) {
    uint64_t bit = 1ULL << n->id;
    int x0 = a % NX, y0 = a / NX; double dx = b % NX - x0, dy = b / NX - y0; int st = 2 * (int)ceil(hypot(dx, dy)); if (st < 1) st = 1;
    for (int s = 0; s <= st; s++) {
        double x = x0 + dx * s / st, y = y0 + dy * s / st;
        int xs[2] = {(int)floor(x + 1e-9), (int)ceil(x - 1e-9)}, ys[2] = {(int)floor(y + 1e-9), (int)ceil(y - 1e-9)};
        for (int i = 0; i < 2; i++) for (int j = 0; j < 2; j++) {
            int c = ys[j] * NX + xs[i];
            if (hard_ok(n, layer, c) != 1 || probe(layer, c, layer ? &ONE : &n->probe, bit)) return 0;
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
        for (int l = 0; l < 2; l++) memset(mask[l], 0, sizeof(uint64_t) * SZ);
        for (int i = 0; i < NN; i++) stamp_net(&nets[i], 1);
    }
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
    for (int l = 0; l < 2; l++) { mask[l] = calloc(SZ, sizeof(uint64_t)); hist[l] = calloc(SZ, sizeof(float)); }
    fscanf(f, "%d", &NN);
    ONE = mkdisk(0.0);
    for (int i = 0; i < NN; i++) {
        Net *n = &nets[i]; fscanf(f, "%63s %d %d %d %d %d", n->name, &n->id, &n->wc, &n->ordered, &n->bendy, &n->nt);
        n->term = malloc(sizeof(int) * n->nt); for (int k = 0; k < n->nt; k++) fscanf(f, "%d", &n->term[k]);
        fscanf(f, "%d", &n->nf); for (int k = 0; k < n->nf; k++) fscanf(f, "%d %d %d %d", &n->fence[k][0], &n->fence[k][1], &n->fence[k][2], &n->fence[k][3]);
        n->cap = 4096; n->path = malloc(sizeof(int) * n->cap); n->np = 0;
        n->stamp = mkdisk(WC[n->wc] / 2 + CLR + WC[0] / 2 + EPS);
        n->probe = n->wc ? mkdisk((WC[n->wc] - WC[0]) / 2) : ONE;
    }
    fclose(f);
    via_hard = mkdisk(VIA_D / 2 - WC[0] / 2 + G); via_probe = via_hard;
    via_stamp = mkdisk(VIA_D / 2 + CLR + WC[0] / 2 + EPS);
    top_stamp = mkdisk(WIRE / 2 + WIRE_GAP + WIRE / 2 + EPS);
    for (int i = 0; i < NLEN; i++) jstep[i] = (int)lround(LEN[i] / G);
    for (int k = 0; k < NDIR; k++) {
        double a = 2 * M_PI * k / NDIR; rux[k] = cos(a); ruy[k] = sin(a);
        for (int i = 0; i < NLEN; i++) {
            jdx[k][i] = (int)lround(LEN[i] / G * rux[k]); jdy[k][i] = (int)lround(LEN[i] / G * ruy[k]);
            jok[k][i] = fabs(hypot(jdx[k][i], jdy[k][i]) * G - LEN[i]) <= 0.15;        /* the hole has that much slack */
        }
    }
    dist = malloc(sizeof(double) * 3 * SZ); prev = malloc(sizeof(int) * 3 * SZ); gen = calloc(3 * SZ, sizeof(int));
    hcap = 1 << 20; heap = malloc(sizeof(HN) * hcap); tmp = malloc(sizeof(int) * 2 * SZ); srcbuf = malloc(sizeof(int) * 2 * SZ);
    int total = 0, lastfailed = 0, settle = iters * 2 / 3;
    for (int it = 0; it < iters; it++) {
        PRES = it == 0 ? 0.0 : p0 * pow(pgrow, it - 1); if (PRES > 1e6) PRES = 1e6;
        int failed = 0;
        for (int i = 0; i < NN; i++) {
            Net *n = &nets[i];
            if (it > settle && conflicts(n, 0, 0) == 0 && n->np > 0) continue;   /* late on, leave clean nets alone */
            stamp_net(n, 0); failed += route_net(n, 0); stamp_net(n, 1);
        }
        total = 0; for (int i = 0; i < NN; i++) total += conflicts(&nets[i], 1, hinc);
        fprintf(stderr, "iter %d pres %.2f conflicts %d failed %d\n", it, PRES, total, failed);
        lastfailed = failed;
        if (total == 0) break;
    }
    if (iters == 0) {                              /* plain mode: one pass in the given order, nothing may overlap */
        for (int i = 0; i < NN; i++) { int fl = route_net(&nets[i], 1); stamp_net(&nets[i], 1); add_own(&nets[i]); if (fl) fprintf(stderr, "UNROUTED %s: %d connections\n", nets[i].name, fl); }
    } else if (total) {                            /* last resort: reroute the offenders with hard blocking */
        for (int i = 0; i < NN; i++) if (conflicts(&nets[i], 0, 0)) { stamp_net(&nets[i], 0); nets[i].np = -1; }
        for (int i = 0; i < NN; i++) if (nets[i].np < 0) { int fl = route_net(&nets[i], 1); stamp_net(&nets[i], 1); if (fl) fprintf(stderr, "UNROUTED %s: %d connections\n", nets[i].name, fl); }
    }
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
