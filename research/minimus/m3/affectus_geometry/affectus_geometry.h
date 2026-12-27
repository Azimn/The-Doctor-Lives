#ifndef MINIMUS_AFFECTUS_GEOMETRY_H
#define MINIMUS_AFFECTUS_GEOMETRY_H
#include <stddef.h>
#include <stdint.h>
#define AG_DIM 7
#define AG_CUES 16
#define AG_HISTORY 256
#define AG_CLUSTERS 32
/* Caller-owned projection of already authenticated, same-subject episodes.
 * receipt is an ordered canonical ID, not a new authority. */
typedef struct {
    uint64_t receipt;
    int64_t tick;
    uint32_t cues[AG_CUES];
    size_t n;
    double state[AG_DIM];
    double outcome;
    int observed_outcome;
} AGEpisode;
typedef struct { double expected, confidence; size_t support; } AGPrediction;
typedef struct { double centroid[AG_DIM]; size_t support; } AGCluster;
/* All states normalized to [-1,1]: first four original weather dimensions
 * in donor order, then agency, uncertainty, and novelty appraisals. */
int ag_predict(const AGEpisode *history, size_t n, int64_t now,
               const uint32_t *cues, size_t nc, AGPrediction *out);
int ag_clusters(const AGEpisode *history, size_t n, int64_t now,
                double radius, AGCluster *out, size_t capacity, size_t *count);
int ag_pressure(const AGPrediction *p, double gain, double *out);
#endif
