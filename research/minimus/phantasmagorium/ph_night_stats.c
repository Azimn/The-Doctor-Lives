/* Undertow v2 v0.5 recall/impact stream, independent of scene construction.
 * Uses the existing native CPython-compatible MT19937. No action authority. */
#include <math.h>
#include <stdint.h>
#include "ph_rng.h"
int ph_rng_random(PhRng *,double *);

/* Cheng gamma sampler for the two fixed shapes (>1). */
static int gamma_shape(PhRng *rng,double alpha,double *out){
 double a=sqrt(2.*alpha-1.), b=alpha-log(4.), c=alpha+a;
 double u,v,x,z,r,u2;unsigned tries;
 for(tries=0;tries<100000u;tries++){
  if(ph_rng_random(rng,&u))return -1;
  if(!(u>1e-7&&u<.9999999))continue;
  if(ph_rng_random(rng,&u2))return -1;
  u2=1.-u2;v=log(u/(1.-u))/a;x=alpha*exp(v);
  z=u*u*u2;r=b+c*v-x;
  if(r+(1.+log(4.5))-4.5*z>=0.||r>=log(z)){*out=x;return 0;}
 }
 return -1;
}
int ph_night_stats(uint64_t seed,int bizarre,double *recall,double *impact){
 PhRng rng;double x,y,u;
 if(!recall||!impact||(bizarre!=0&&bizarre!=1)||ph_rng_seed(&rng,seed^UINT64_C(0xFEED)))return -1;
 if(gamma_shape(&rng,2.3,&x)||gamma_shape(&rng,2.8,&y)||ph_rng_random(&rng,&u))return -1;
 *recall=nearbyint((x/(x+y))*10000.)/10000.;
 *impact=nearbyint(fmin(1.,.12+.18*bizarre+.7*u)*10000.)/10000.;
 return 0;
}
