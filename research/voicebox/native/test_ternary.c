#include "ternary.h"
#include <assert.h>
#include <stdio.h>
#include <time.h>
#define N 4096u
static int8_t w[N],x[N]; static uint8_t p[(N+4)/5];
static uint32_t state=1978;
static uint32_t rng(void){state^=state<<13;state^=state>>17;state^=state<<5;return state;}
int main(void){
    size_t n,i,k; int32_t got=0,want; uint8_t bad=243; int8_t one=1;
    volatile int32_t sink=0; clock_t start;
    for(k=0;k<10000;++k){
        n=1+rng()%N; want=0;
        for(i=0;i<n;++i){w[i]=(int8_t)((int)(rng()%3)-1);x[i]=(int8_t)((int)(rng()%256)-128);want+=(int32_t)w[i]*x[i];}
        assert(vb_tpack(w,n,p,sizeof p)==0);
        assert(vb_tdot(p,vb_tbytes(n),x,n,&got)==0 && got==want);
    }
    assert(vb_tdot(&bad,1,&one,1,&got)<0);
    bad=3; assert(vb_tdot(&bad,1,&one,1,&got)<0);
    assert(vb_tdot(p,0,x,N,&got)<0);
    assert(vb_tpack(w,N,p,0)<0);
    w[0]=2; assert(vb_tpack(w,N,p,sizeof p)<0); w[0]=1;
    assert(vb_tpack(w,N,p,sizeof p)==0);
    start=clock();
    for(k=0;k<100000;++k){assert(vb_tdot(p,vb_tbytes(N),x,N,&got)==0);sink=got;}
    printf("10000 exact comparisons; 5 negative controls; %lu packed bytes for %u weights; %.3f CPU seconds for 409600000 weights; sink %d\n",(unsigned long)vb_tbytes(N),N,(double)(clock()-start)/CLOCKS_PER_SEC,(int)sink);
    return 0;
}
