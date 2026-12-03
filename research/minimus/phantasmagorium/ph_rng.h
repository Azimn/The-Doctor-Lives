#ifndef MINIMUS_PH_RNG_H
#define MINIMUS_PH_RNG_H
#include <stdint.h>
typedef struct { uint32_t w[624], index; } PhRng;
int ph_rng_seed(PhRng *s,uint64_t seed);
#endif
