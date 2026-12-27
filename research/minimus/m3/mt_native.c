/* MT-N01 pure reference kernels: no provenance, goal or action authority. */
#include <stdint.h>
#include <stddef.h>
#include <math.h>
#include <string.h>

static int unit(double x){return isfinite(x)&&x>=0.&&x<=1.;}
static double clamp(double x){return fmax(0.,fmin(1.,x));}
static int units(const double *v,size_t n){size_t i;if(!v)return 0;for(i=0;i<n;i++)if(!unit(v[i]))return 0;return 1;}
/* Trace accessibility, detail accessibility, strength, retention, familiarity,
 * association strength, temporal confidence. Token counts from reference host. */
int mt_detail(const double *v,size_t n,uint32_t common,uint32_t cue_count,double *score,double *overlap,int *temporal,int *association){
    double o,b;if(n!=7||!units(v,n)||common>cue_count||!score||!overlap||!temporal||!association)return -1;
    o=cue_count?(double)common/cue_count:0.;b=.45*v[0]*v[1]+.30*v[2]*v[3]+.15*v[4]*v[5]+.10*o*v[5];
    *score=clamp(b+.35*o);*overlap=o;*temporal=v[6]>=.75?2:v[6]>=.40?1:0;*association=v[5]>=.75?2:v[5]>=.40?1:0;return 0;
}
/* SourceMonitoringCues declaration order. Output: lived,told,read,imagined,inferred,dreamed.
 * selected=-1 unknown; certainty 0 low,1 moderate,2 high,3 very high.
 * reason bits: 1 weak winner,2 narrow margin,4 competing source,8 clear. */
int mt_source(const double *v,size_t n,double *s,int *order,int *selected,int *certainty,int *reasons,double *margin){
    int i,j,k,b,flags=0;double top,m;static const int tie[]={3,5,4,1,2,0};
    if(n!=16||!units(v,n)||!s||!order||!selected||!certainty||!reasons||!margin)return -1;
    s[0]=clamp(.16*v[0]+.22*v[1]+.10*v[2]+.08*v[3]+.10*v[4]+.10*v[5]+.08*v[6]+.06*v[7]+.06*v[11]-.12*v[8]-.12*v[9]-.10*v[10]-.08*v[13]-.05*v[12]-.05*v[14]-.12*v[15]);
    s[1]=clamp(.30*v[12]+.15*v[0]+.12*v[5]+.10*v[7]+.08*v[4]+.08*v[11]+.05*v[10]-.08*v[1]-.04*v[13]);
    s[2]=clamp(.34*v[13]+.14*v[5]+.10*v[7]+.10*v[4]+.08*v[0]+.08*v[11]+.05*v[9]-.08*v[12]-.08*v[1]);
    s[3]=clamp(.34*v[8]+.18*v[9]+.10*v[1]+.08*v[0]+.08*v[5]+.06*v[10]-.08*v[2]-.06*v[3]);
    s[4]=clamp(.40*v[14]+.14*v[4]+.12*v[11]+.08*v[0]+.06*v[5]-.12*v[1]);
    s[5]=clamp(.46*v[15]+.12*v[1]+.08*v[5]+.08*v[8]-.12*v[2]-.12*v[3]-.06*v[4]);
    for(i=0;i<6;i++)order[i]=i;
    for(i=0;i<5;i++){b=i;for(j=i+1;j<6;j++){int a=order[j],z=order[b];if(s[a]>s[z]||(s[a]==s[z]&&tie[a]>tie[z]))b=j;}k=order[i];order[i]=order[b];order[b]=k;}
    top=s[order[0]];m=top-s[order[1]];*margin=m;
    if(top<.42)flags|=1;
    if(m<.07)flags|=2;
    if(v[10]>=.75&&m<.18)flags|=4;
    *selected=flags?-1:order[0];*reasons=flags?flags:8;
    *certainty=flags?0:top>=.78&&m>=.24?3:top>=.64&&m>=.14?2:top>=.50&&m>=.08?1:0;return 0;
}
/* Target action codes in API order: read work study inspect diary tea cook eat rest sleep tend prepare gather_fuel draw_water preserve.
 * Reason 0 none,1 appetite_satisfied,2 last_observed_supply_not_low,3 recently_observed_unavailable,
 * 4 currently_unavailable,5 awaiting_observed_replenishment. No state mutation. */
static int flag(int v){return v==0||v==1;}
static int has(const char *s,const char *needle){return s&&strstr(s,needle)!=NULL;}
int mt_defer(int action,const char *narrative,const char *latest_store,int room_is_garden,int destination_is_room,int feasible,
             int garden_known,int garden_offers,int64_t garden_elapsed,int prior_known,int prior_offers,int64_t prior_elapsed,
             const char *observed,int recheck_count){
    const char *cue=NULL;int blocked;
    if(action<0||action>=15||!narrative||!flag(room_is_garden)||!flag(destination_is_room)||!flag(feasible)||!flag(garden_known)||!flag(garden_offers)||garden_elapsed<0||!flag(prior_known)||!flag(prior_offers)||prior_elapsed<0||recheck_count<0)return -1;
    if((action==6||action==7)&&!has(narrative,"I am painfully hungry.")&&!has(narrative,"I could do with something to eat."))return 1;
    if(action==10)cue="edible provisions are running low";else if(action==12)cue="fuel is running low";else if(action==13)cue="water is running low";
    if(cue){if(latest_store&&*latest_store&&!has(latest_store,cue))return 2;if(!room_is_garden&&garden_known&&!garden_offers&&garden_elapsed<100)return 3;}
    if(destination_is_room)return feasible?0:4;
    if(prior_known&&(action==5||action==14)&&!prior_offers){
        blocked=action==5?(has(observed,"I can see Kettle.")&&has(observed,"I can see that my tea is running low.")):has(observed,"I can see Stove.");
        if(has(observed,"I can see Stores shelf.")&&blocked&&!recheck_count)return 5;
    }
    if(prior_known&&!prior_offers&&prior_elapsed<100)return 3;
    return 0;
}
int mt_pressure(double existing,double importance,double *out){if(!out||!isfinite(existing)||existing<0||existing>.065||!unit(importance))return -1;*out=fmin(.065,existing+.065*importance);return 0;}
