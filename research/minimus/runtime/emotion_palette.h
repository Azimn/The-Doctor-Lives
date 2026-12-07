/* Experimental affect palette, same ordered appraisal and need coefficients
 * as ANIMUS. No independent storage, language, or motor authority. */
#ifndef MINIMUS_EMOTION_PALETTE_H
#define MINIMUS_EMOTION_PALETTE_H
#include <math.h>
#include <stdlib.h>
#include <string.h>
static int emotion_palette_enabled(void){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_EMOTION_PALETTE");
 return mode&&!strcmp(mode,"1");
}
static int emotion_profile(const double a[12], double out[14]){
 int i;
 if(!a||!out)return 0;
 for(i=0;i<12;i++)if(!isfinite(a[i])||a[i]<-1.||a[i]>1.)return 0;
 const double vp=fmax(0.,a[0]);
 const double vn=fmax(0.,-a[0]);
 const double ap=fmax(0.,a[1]);
 const double an=fmax(0.,-a[1]);
 const double sp=fmax(0.,a[2]);
 const double np=fmax(0.,a[5]);
 const double nn=fmax(0.,-a[5]);
 const double achp=fmax(0.,a[6]);
 const double achn=fmax(0.,-a[6]);
 const double iso=fmax(0.,a[7]);
 const double th=fmax(0.,a[8]);
 const double ip=fmax(0.,a[9]);
 const double cn=fmax(0.,-a[10]);
 const double ctlp=fmax(0.,a[10]);
 const double cp=fmax(0.,a[11]);
 const double coercion=fmin(1.,fmax(0.,fmax(0.,a[3])-a[4]));
 out[0]=fmin(vp,ap); /* joy */
 out[1]=fmin(vn,fmax(an,iso)); /* sorrow */
 out[2]=th; /* fear */
 out[3]=fmin(vn,fmax(coercion,cn)); /* anger */
 out[4]=fmin(vp,achp); /* pride */
 out[5]=fmin(vn,achn); /* disappointment */
 out[6]=fmin(fmin(vp,ip),sp); /* affection */
 out[7]=iso; /* loneliness */
 out[8]=fmin(np,fmax(cp,vp)); /* fascination */
 out[9]=fmin(np,ap); /* surprise */
 out[10]=fmin(fmin(fmin(vp,ctlp),fmax(0.0,1.0-ap)),fmax(0.0,1.0-th)); /* relief */
 out[11]=fmin(nn,fmax(0.0,1.0-ap)); /* boredom */
 out[12]=fmin(vn,fmax(achn,cn)); /* frustration */
 out[13]=fmin(fmin(vp,fmax(0.0,1.0-ap)),fmax(0.0,1.0-th)); /* contentment */
 return 1;
}
static double emotion_need_delta(const char *key,const double out[14]){
 static const char *keys[6]={"fatigue","affiliation","competence","autonomy","curiosity","continuity"};
 static const double w[14][6]={
  {0,-.012,-.012,0,.012,-.008}, /* joy */
  {.012,.025,.012,0,-.020,.016}, /* sorrow */
  {.020,0,0,.010,-.020,.030}, /* fear */
  {.020,0,0,.035,-.012,.010}, /* anger */
  {0,0,-.035,-.010,.015,-.010}, /* pride */
  {0,0,.030,0,-.015,.010}, /* disappointment */
  {0,-.035,0,0,0,-.015}, /* affection */
  {.008,.040,0,0,-.008,.008}, /* loneliness */
  {0,0,-.010,0,.040,0}, /* fascination */
  {.012,0,0,0,.030,.005}, /* surprise */
  {-.020,0,0,-.010,0,-.025}, /* relief */
  {0,0,0,0,.030,0}, /* boredom */
  {.018,0,.025,.018,-.010,.010}, /* frustration */
  {-.015,-.015,-.012,0,0,-.010}, /* contentment */
 };
 int i,j;double sum=0.;
 for(j=0;j<6;j++)if(!strcmp(key,keys[j])){
  for(i=0;i<14;i++)sum+=out[i]*w[i][j];
  return fmax(-.06,fmin(.06,sum));
 }
 return 0.;
}
#endif
