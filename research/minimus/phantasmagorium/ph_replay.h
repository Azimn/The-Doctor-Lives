#ifndef MINIMUS_PH_REPLAY_H
#define MINIMUS_PH_REPLAY_H
#include <stddef.h>
#include "ph_rng.h"
int ph_recipe_order(PhRng *,const char *const *,uint32_t,int,uint32_t *,size_t,uint32_t *);

/* Optional research view of PH-N02. Tags are host reactivation counts
 * aligned with labels. Zero evidence preserves the donor order. Each
 * theme's marginal weight falls with use. No extra random draws. */
static inline int ph_replay_order(PhRng *rng,const char *const *labels,uint32_t n,
    int extra,const uint8_t *tags,size_t tag_count,uint32_t budget,
    uint32_t *out,size_t capacity,uint32_t *raw){
    uint32_t used[512]={0};
    int active=0;
    if(n>512 || tag_count!=n || (n && !tags) || budget>512)return -1;
    for(uint32_t i=0;i<n;i++)active|=tags[i];
    int len=ph_recipe_order(rng,labels,n,extra,out,capacity,raw);
    if(len<=0 || !active)return len;
    for(uint32_t i=0;i<budget && i<(uint32_t)len;i++){
        if(out[i]==UINT32_MAX)continue;
        uint32_t best=i,score=0;
        for(uint32_t j=i;j<(uint32_t)len;j++){
            if(out[j]==UINT32_MAX)continue;
            uint32_t a=out[j]/4/n,b=out[j]/4%n;
            uint32_t gain=((1u+tags[a])*1024u)/(1+used[a]);
            if(a!=b)gain+=((1u+tags[b])*1024u)/(1+used[b]);
            if(gain>score){best=j;score=gain;}
        }
        uint32_t pick=out[best],a=pick/4/n,b=pick/4%n;
        /* Stable extraction skips the donor's fictional correspondence. */
        for(uint32_t j=best;j>i;){
            uint32_t prev=j-1;
            if(out[prev]==UINT32_MAX)prev--;
            out[j]=out[prev];
            j=prev;
        }
        out[i]=pick;
        used[a]++;
        if(b!=a)used[b]++;
    }
    return len;
}
#endif
