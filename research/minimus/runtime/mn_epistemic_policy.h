/* Bounded epistemic decision port from doctor_lives/mnemosyne_pilot.py,
 * reference 5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0.
 * This kernel selects a cognitive opportunity, never a motor action or
 * memory ID. Caller must independently establish source-qualified uncertainty. */
#ifndef MINIMUS_MN_EPISTEMIC_POLICY_H
#define MINIMUS_MN_EPISTEMIC_POLICY_H
#include <math.h>
enum MnEpAction { MN_EP_CONTINUE, MN_EP_ASK, MN_EP_DEFER, MN_EP_RECALL };
typedef struct {double raw[4],normalized[4],pressure,curiosity,fatigue;enum MnEpAction action;} MnEpDecision;
static double mn_ep_bound(double v){return fmax(0.,fmin(1.,v));}
static int mn_ep_decide(int candidate,double uncertainty,double importance,double curiosity_felt,double fatigue_felt,double explore,double persist,double cost,int cooldown,MnEpDecision *out){
 double v[]={uncertainty,importance,curiosity_felt,fatigue_felt,explore,persist,cost},sum=0.;
 int i;
 if(!out||(candidate!=0&&candidate!=1)||(cooldown!=0&&cooldown!=1))return 0;
 for(i=0;i<7;i++)if(!isfinite(v[i])||v[i]<0.||v[i]>1.)return 0;
 out->pressure=candidate?mn_ep_bound(uncertainty)*mn_ep_bound(importance):0.;
 out->curiosity=mn_ep_bound((curiosity_felt-.5)/.45);
 out->fatigue=mn_ep_bound((fatigue_felt-.5)/.45);
 out->raw[MN_EP_CONTINUE]=.35+.35*persist;
 out->raw[MN_EP_ASK]=.16+.20*out->pressure*(1.-out->curiosity);
 out->raw[MN_EP_DEFER]=.07+.50*out->fatigue;
 out->raw[MN_EP_RECALL]=candidate&&!cooldown?fmax(0.,.12+.72*out->pressure+.12*out->curiosity+.10*explore-cost-.50*out->fatigue):0.;
 out->action=MN_EP_CONTINUE;
 for(i=0;i<4;i++){sum+=out->raw[i];if(out->raw[i]>out->raw[out->action])out->action=(enum MnEpAction)i;}
 for(i=0;i<4;i++)out->normalized[i]=out->raw[i]/sum;
 return 1;
}
#endif
