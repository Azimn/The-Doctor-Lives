/* MN-N03: bounded P6 arithmetic participant. No provenance or write authority. */
#include <math.h>
#include <stddef.h>
static int unit(double x){return isfinite(x)&&x>=0.0&&x<=1.0;}
static int flag(int x){return x==0||x==1;}
/* Exact P6 bounded strengthening/loss, on validated typed inputs. */
int mn_p6_delta(double current,double bound,double cap,double drive,int loss,double *out){
 if(!out||!unit(current)||!unit(bound)||!unit(cap)||!unit(drive)||!flag(loss))return -1;
 *out=fmin(cap,fmax(0.0,loss?current-bound:bound-current)*0.25*drive);
 return 0;
}
/* Context: reactivation,prediction error,emotion,goal relevance.
 * Thresholds: reactivation,prediction error,emotion.
 * Caller must authenticate upstream chain. Reason bits in original order. */
int mn_p6_eligibility(const double *c,const double *p,int enabled,int conscious,int moderate,int blended,int single,int rehearsal,unsigned *reasons,double *drive){
 size_t i;unsigned r=0;
 if(!c||!p||!reasons||!drive||!flag(enabled)||!flag(conscious)||!flag(moderate)||!flag(blended)||!flag(single)||!flag(rehearsal))return -1;
 for(i=0;i<4;i++)if(!unit(c[i]))return -1;
 for(i=0;i<3;i++)if(!unit(p[i])||p[i]==0.0)return -1;
 if(!enabled)r|=1u;
 if(!conscious)r|=2u;
 if(!moderate)r|=4u;
 if(blended)r|=8u;
 if(!single)r|=16u;
 if(c[0]<p[0])r|=32u;
 if(!(c[1]>=p[1]||c[2]>=p[2]||rehearsal))r|=64u;
 *reasons=r;*drive=r?0.0:fmin(1.0,0.45*c[0]+0.25*c[1]+0.15*c[2]+0.15*c[3]+(rehearsal?0.10:0.0));
 return 0;
}
/* P6B allows all exact omissions; P6C excludes capacity-only omissions.
 * cause: 0 not omitted, 1 capacity, 2 cue mismatch, 3 below threshold.
 * field: 0 accessibility, 1 temporal confidence, 2 association strength. */
int mn_p6_detail(double current,double floor,double cap,double drive,double threshold,int eligible,int enabled,int cause,int field,double *next){
 double loss;
 if(!next||!flag(eligible)||!flag(enabled)||cause<0||cause>3||field<0||field>2||!unit(threshold)||mn_p6_delta(current,floor,cap,drive,1,&loss))return -1;
 *next=current;
 if(!eligible||!enabled||!cause||(field!=0&&cause==1)||drive<threshold||loss<=0.0)return 0;
 *next=fmax(0.0,current-loss);return 1;
}
