#include <stdio.h>
#include "mn_reconstruct.c"
#include "mn_epistemic_policy.h"
#include "overlap.h"
int main(int argc,char **argv){
    MnEpDecision d;
    if(argc<3||argc>66)return 1;
    if(!mn_ep_decide(1,.9,.9,.8,.2,.7,.2,.05,0,&d)||d.action!=MN_EP_RECALL)return 2;
    MnInput in[64]; MnOutput out[64];
    double q[]={.8,.8,.8},conf; uint32_t pick[64],num; int vivid,flags;
    for(int i=0;i<argc-2;i++){
        in[i]=(MnInput){argv[i+2],0,0,0,{.6,1.,.6,1.,.5,1.,1.}};
        if(!mn_overlap(argv[1],in[i].id,strlen(in[i].id),&in[i].common,&in[i].cues))return 3;
    }
    if(mn_rank(in,argc-2,q,1,1,.53,out,pick,&num,&conf,&vivid,&flags))return 4;
    if(num)puts(in[pick[0]].id);
    return 0;
}
