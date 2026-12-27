#ifndef MINIMUS_TOWER_WEATHER_DRIVERS_H
#define MINIMUS_TOWER_WEATHER_DRIVERS_H
#include "../m3/weather_sensus.h"
#include <math.h>
#include <string.h>
/* Trusted source projection, never an admission/authorization endpoint.
 * Exact reviewed Tower driver magnitudes and order. A failed activity is
 * an observation in the original receipt contract, not an action.
 * Caller must authenticate the original receipt and exact owned memory.
 * On invalid input, return -1 without modifying output. */
static inline int tower_weather_social(int actor,double valence,M3WeatherDriver *out){
 if(!out||(actor!=0&&actor!=1)||!isfinite(valence)||fabs(valence)>1.||(!actor&&valence!=0.))return -1;
 if(!actor||valence==0.)return 0;
 out->kind=3;out->magnitude=valence;return 1;
}
static inline int tower_weather_drivers(const char *kind,const char *operation,
 const char *text,int actor,double valence,M3WeatherDriver out[2]){
 M3WeatherDriver local[2];int n=0;
 if(!kind||!operation||!text||!*text||!out||(actor!=0&&actor!=1)||
    !isfinite(valence)||fabs(valence)>1.||(!actor&&valence!=0.))return -1;
 if(!strcmp(kind,"action")){
  if(!*operation)return -1;
  if(!strcmp(operation,"sleep")||!strcmp(operation,"rest")){
   local[n].kind=7;local[n++].magnitude=!strcmp(operation,"sleep")?.8:.45;
  }else{local[n].kind=1;local[n++].magnitude=!strcmp(operation,"doctor_move")?.2:.6;}
 }else if(!strcmp(kind,"observation")){
  if(*operation)return -1;
  if(!strcmp(text,"I could not complete my intended activity.")){
   local[n].kind=2;local[n++].magnitude=.6;
  }
 }else return -1;
 {int social=tower_weather_social(actor,valence,local+n);if(social<0)return -1;n+=social;}
 if(n)memcpy(out,local,(size_t)n*sizeof *out);
 return n;
}
#endif
