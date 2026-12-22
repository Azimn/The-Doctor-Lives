/* Standalone native donor parity driver. Reads numeric cases from stdin. */
#include <stdio.h>
#include "mn_epistemic_policy.h"
int main(void){
 int candidate,cooldown,rc,i;double u,imp,c,f,e,p,cost;MnEpDecision out;
 while((rc=scanf("%d %lf %lf %lf %lf %lf %lf %lf %d",&candidate,&u,&imp,&c,&f,&e,&p,&cost,&cooldown))==9){
  if(!mn_ep_decide(candidate,u,imp,c,f,e,p,cost,cooldown,&out)){puts("invalid");continue;}
  printf("%d %.17g %.17g %.17g",(int)out.action,out.pressure,out.curiosity,out.fatigue);
  for(i=0;i<4;i++)printf(" %.17g",out.raw[i]);
  for(i=0;i<4;i++)printf(" %.17g",out.normalized[i]);
  putchar('\n');
 }
 return rc==EOF?0:1;
}
