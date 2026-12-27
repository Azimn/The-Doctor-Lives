/* Recovered from Azimn/Pretorius b4bc05fe32f9ae5b1fa23f106723d6eb6f55cde9
 * PersonaConsole_v4/memory/affect_curve.c blob 082217750480a5c74708a950aaa5d0aeb29c91ac
 * Only linkage and names changed in the three recovered functions.
 * The trait amplifier depends on the legacy schema and is not ported here. */
#ifndef MINIMUS_RECOVERED_AFFECT_CURVE_H
#define MINIMUS_RECOVERED_AFFECT_CURVE_H
#include <stdint.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
static inline int legacy_affect_clampi(int v, int lo, int hi){
    return v < lo ? lo : (v > hi ? hi : v);
}

static inline int16_t legacy_affect_decay(int16_t current, int16_t salience, int base_rate_per_mille){
    /* salience-weighted decay: high salience -> slow decay.
     * decay_factor = base_rate × (1 - salience/1000)^2, in per-mille units.
     * current * (1000 - decay_factor) / 1000 */
    int abs_current = current < 0 ? -current : current;
    if (abs_current == 0) return 0;

    int inv_sal = 1000 - legacy_affect_clampi(salience, 0, 1000);  /* 0..1000 */
    /* nonlinear: inv_sal squared keeps high-salience items sticky. */
    int sq = (inv_sal * inv_sal) / 1000;             /* 0..1000 */
    int decay = (legacy_affect_clampi(base_rate_per_mille, 0, 1000) * sq) / 1000;
    int keep  = 1000 - decay;

    int next = (current * keep) / 1000;
    /* zero-bias: clamp near-zero to exact zero to avoid asymptotic drift */
    if (next > -2 && next < 2) next = 0;
    return (int16_t)legacy_affect_clampi(next, -1000, 1000);
}

static inline int16_t legacy_affect_hysteresis_apply(int16_t current, int delta){
    /* same-sign deltas: full force at low magnitude, mild damping near saturation.
     * opposite-sign deltas: attenuated by current magnitude (resistance to reversal). */
    int abs_current = current < 0 ? -current : current;
    int same_sign   = (current >= 0 && delta >= 0) || (current <= 0 && delta <= 0);

    int effective;
    if (same_sign){
        /* damping factor: 1.0 at magnitude 0, ~0.3 at magnitude 1000 */
        int damp = 1000 - (abs_current * 700) / 1000;     /* 300..1000 */
        effective = (delta * damp) / 1000;
    } else {
        /* reversal resistance: scales with current magnitude */
        int resist = (abs_current * 600) / 1000;          /* 0..600 */
        int weakened = (delta * (1000 - resist)) / 1000;
        effective = weakened;
    }
    int next = current + effective;
    return (int16_t)legacy_affect_clampi(next, -1000, 1000);
}

static inline int legacy_affect_habituate(int raw_magnitude, int consecutive_hits, int gap_turns){
    if (gap_turns > 0){
        /* gap since last event -> reset habituation */
        consecutive_hits = 0;
    }
    int eff = raw_magnitude;
    int n = consecutive_hits;
    while (n > 0 && eff > 1){
        eff = (eff + 1) / 2;   /* halve, rounding up */
        --n;
    }
    return legacy_affect_clampi(eff, 0, 255);
}


static inline int recovered_affect_enabled(void){
 const char *mode=getenv("PRETORIUS_RECOVERED_AFFECT_CURVE");
 return mode&&!strcmp(mode,"1");
}
/* Boundary adapter: express the existing actual need relative to its
 * existing rest target. Quantization is only for the emotional increment,
 * not a replacement of the canonical need value or normal homeostasis. */
static inline int affect_milli(double x){
 return (int)(x<0.?-floor(-x*1000.+.5):floor(x*1000.+.5));
}
static inline double recovered_affect_delta(double actual,double target,double delta){
 int16_t current=(int16_t)affect_milli(actual-target);
 return (legacy_affect_hysteresis_apply(current,affect_milli(delta))-current)/1000.;
}
#endif
