#include "affectus_geometry.h"
#include <math.h>
#include <string.h>

static int valid_cues(const uint32_t *c, size_t n) {
    size_t i;
    if (!n || n > AG_CUES || !c) return 0;
    for (i = 0; i < n; ++i)
        if (!c[i] || (i && c[i] <= c[i-1])) return 0;
    return 1;
}
static int valid_history(const AGEpisode *h, size_t n, int64_t now) {
    size_t i, j;
    if (now < 0 || n > AG_HISTORY || (n && !h)) return 0;
    for (i = 0; i < n; ++i) {
        if (!h[i].receipt || h[i].tick < 0 || h[i].tick >= now ||
            (i && (h[i].receipt <= h[i-1].receipt || h[i].tick < h[i-1].tick)) ||
            !valid_cues(h[i].cues, h[i].n) ||
            (h[i].observed_outcome != 0 && h[i].observed_outcome != 1) ||
            !isfinite(h[i].outcome) || fabs(h[i].outcome) > 1) return 0;
        for (j = 0; j < AG_DIM; ++j)
            if (!isfinite(h[i].state[j]) || fabs(h[i].state[j]) > 1) return 0;
    }
    return 1;
}
static double similarity(const uint32_t *a, size_t n, const uint32_t *b, size_t m) {
    size_t i = 0, j = 0, same = 0;
    while (i < n && j < m) {
        if (a[i] == b[j]) { ++same; ++i; ++j; }
        else if (a[i] < b[j]) ++i;
        else ++j;
    }
    return (double)same / (double)(n + m - same);
}
int ag_predict(const AGEpisode *h, size_t n, int64_t now,
               const uint32_t *c, size_t nc, AGPrediction *out) {
    AGPrediction p = {0, 0, 0};
    double mass = 0, sum = 0, w;
    size_t i;
    if (!out || !valid_cues(c, nc) || !valid_history(h, n, now)) return -1;
    for (i = 0; i < n; ++i) {
        if (!h[i].observed_outcome) continue;
        w = similarity(c, nc, h[i].cues, h[i].n);
        if (w < .5) continue;
        w *= w;
        mass += w; sum += w * h[i].outcome; ++p.support;
    }
    if (mass > 0) {
        p.expected = sum / mass;
        p.confidence = mass / (mass + 2.0);
    }
    *out = p;
    return 0;
}
static double distance(const double *a, const double *b) {
    double sum = 0, d;
    size_t j;
    for (j = 0; j < AG_DIM; ++j) { d = a[j]-b[j]; sum += d*d; }
    return sqrt(sum / AG_DIM);
}
int ag_clusters(const AGEpisode *h, size_t n, int64_t now,
                double radius, AGCluster *out, size_t capacity, size_t *count) {
    AGCluster local[AG_CLUSTERS];
    size_t used = 0, i, j, k, best;
    double d, nearest;
    if (!out || !count || !capacity || capacity > AG_CLUSTERS ||
        !isfinite(radius) || radius <= 0 || radius > 2 ||
        !valid_history(h, n, now)) return -1;
    memset(local, 0, sizeof local);
    for (i = 0; i < n; ++i) {
        best = used; nearest = radius;
        for (k = 0; k < used; ++k) {
            d = distance(h[i].state, local[k].centroid);
            if (d <= radius && (best == used || d < nearest)) { best = k; nearest = d; }
        }
        if (best == used) {
            if (used == capacity) return -2;
            ++used;
        }
        ++local[best].support;
        for (j = 0; j < AG_DIM; ++j)
            local[best].centroid[j] += (h[i].state[j] - local[best].centroid[j]) /
                                       (double)local[best].support;
    }
    memcpy(out, local, used * sizeof *out); *count = used;
    return 0;
}
int ag_pressure(const AGPrediction *p, double gain, double *out) {
    if (!p || !out || !isfinite(gain) || gain < 0 || gain > .25 ||
        !isfinite(p->expected) || fabs(p->expected) > 1 ||
        !isfinite(p->confidence) || p->confidence < 0 || p->confidence > 1) return -1;
    *out = gain * p->confidence * p->expected;
    return 0;
}
