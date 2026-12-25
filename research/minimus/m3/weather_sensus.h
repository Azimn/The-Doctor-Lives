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
#endif
