#ifndef MINIMUS_WEATHER_SENSUS_H
#define MINIMUS_WEATHER_SENSUS_H
#include <stdint.h>
#include <stddef.h>
typedef struct {uint32_t mt[624],index; int cached; double cache;} M3WeatherRng;
typedef struct {double state[4],sens[8],opp[8],traj[8][4]; uint32_t count; int64_t tick; uint64_t seq; M3WeatherRng rng;} M3Weather;
typedef struct {int kind; double magnitude;} M3WeatherDriver;
typedef struct {double magnitude,sensitivity,after[4]; int kind;} M3WeatherReceipt;
int m3_weather_step(M3Weather *w,int64_t tick,const M3WeatherDriver *drivers,size_t n,M3WeatherReceipt *out);
int m3_weather_read(const M3Weather *w,double *levels,char *directions,double *mod,double *confidence);
/* Sorted, unique, nonzero feature IDs. Caller supplies up to 64 eligible
 * candidates in object ID order. Each set holds at most 256 IDs.
 * Returns candidate index, -1 new, -2 ambiguous or -3 invalid input. */
typedef struct { const uint32_t *ids; size_t count; } M3FeatureSet;
int m3_match_features(M3FeatureSet cue, const M3FeatureSet *prior, size_t count,
                      double threshold, double margin);
/* Host supplies eligibility from its existing expiry and exclusion rules.
 * Rows must have unique, strictly increasing lexicographic object IDs.
 * Returns the original row index or the same negative codes as above.
 * Only eligible rows need feature storage. At most 64 rows per batch. */
typedef struct {
    const char *object_id;
    M3FeatureSet features;
    int eligible;
} M3IdentityRow;
int m3_match_eligible(M3FeatureSet cue, const M3IdentityRow *rows, size_t count,
                      double threshold, double margin);
/* One attribute per group. Supply cue and prior observations together.
 * A matched row can have several independently checked attributes. */
typedef struct {
    const uint32_t *values;
    const int *observed;
    const double *confidence;
    size_t count;
} M3AttributeEvidence;
typedef struct {
    const M3AttributeEvidence *groups;
    size_t count;
} M3RowEvidence;

/* Same result as m3_match_eligible, plus -4 if its winner is vetoed.
 * No runner is promoted. On success conflict reports 0 clear, 1 uncertain
 * or 2 vetoed. Negative results other than -4 leave conflict untouched.
 * Evidence is indexed by original row. Only the winner's groups are read. */
int m3_match_checked(M3FeatureSet cue, const M3IdentityRow *rows, size_t count,
                     double threshold, double margin, const M3RowEvidence *evidence,
                     double confidence_threshold, int *conflict);
/* For hosts that load evidence separately. Supply exactly one record per
 * eligible object, in any order. Use an explicit empty record for no groups.
 * Missing, extra, excluded or duplicate IDs return -3 without writing conflict.
 * The winner and veto semantics are those of m3_match_checked. */
typedef struct {
    const char *object_id;
    M3RowEvidence evidence;
} M3ObjectEvidence;
int m3_match_by_id(M3FeatureSet cue, const M3IdentityRow *rows, size_t count,
                   double threshold, double margin, const M3ObjectEvidence *records,
                   size_t record_count, double confidence_threshold, int *conflict);
/* One object's cue and prior observations, in any order. Attribute IDs
 * and value IDs are nonzero. Values are compared only within an attribute. */
typedef struct {
    uint32_t attribute, value;
    int observed;
    double confidence;
} M3Observation;

#define M3_OBSERVATION_LIMIT 256
typedef struct {
    M3AttributeEvidence groups[M3_OBSERVATION_LIMIT];
    uint32_t values[M3_OBSERVATION_LIMIT];
    int observed[M3_OBSERVATION_LIMIT];
    double confidence[M3_OBSERVATION_LIMIT];
} M3EvidenceBuffer;

/* Build one record for m3_match_by_id. The record borrows the ID and
 * buffer until matching finishes. Use a separate buffer per active record.
 * Returns 0 on success or -3 without modifying either output on error. */
int m3_group_observations(const char *object_id, const M3Observation *items,
                          size_t count, M3EvidenceBuffer *buffer, M3ObjectEvidence *out);
#endif
