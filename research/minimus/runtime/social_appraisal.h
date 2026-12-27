/* Same bounded latent social appraisal as ANIMUS. No factual inference. */
#ifndef MINIMUS_SOCIAL_APPRAISAL_H
#define MINIMUS_SOCIAL_APPRAISAL_H
#include <math.h>
static int social_arousal(double arousal,double trust,double irritation,double *out){
 if(!out||!isfinite(arousal)||!isfinite(trust)||!isfinite(irritation)||
    arousal< -1.||arousal>1.||trust<0.||trust>1.||irritation<0.||irritation>1.)return 0;
 *out=fmin(1.,arousal+.4*fmax(0.,.5-trust)+.1*irritation);
 return 1;
}
#endif
