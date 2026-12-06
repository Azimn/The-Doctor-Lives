#include "affectus_geometry.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
static void history(AGEpisode *h, int sign, unsigned trial) {
    size_t i, j;
    memset(h, 0, 6*sizeof *h);
    for (i=0;i<6;++i) {
        h[i].receipt=i+1; h[i].tick=(int64_t)i;
        h[i].n=2; h[i].cues[0]=1; h[i].cues[1]=2+(uint32_t)(i%2);
        h[i].observed_outcome=1; h[i].outcome=sign*(.60+.01*trial);
        for (j=0;j<AG_DIM;++j) h[i].state[j]=sign*(.7-.01*(double)(i+j));
    }
}
int main(void) {
    AGEpisode good[6], bad[6], both[12], copy[6];
    uint32_t cue[]={1,2}, novel[]={99}, heldout[]={1,2,42};
    AGPrediction a,b,z,r,unknown,transfer,sentinel={99,99,99};
    AGCluster clusters[AG_CLUSTERS]; size_t n, i, trials=0;
    double x,y,w;
    for (i=0;i<20;++i) {
        history(good,1,(unsigned)i); history(bad,-1,(unsigned)i);
        memcpy(copy,good,sizeof good);
        assert(!ag_predict(good,6,12,cue,2,&a));
        assert(!ag_predict(bad,6,12,cue,2,&b));
        assert(!ag_predict(NULL,0,12,cue,2,&z));
        assert(!ag_pressure(&a,.25,&x) && !ag_pressure(&b,.25,&y));
        assert(!ag_pressure(&z,.25,&w) && w==0);
        assert(x>0 && y<0 && fabs(x+y)<1e-12);
        assert(!ag_pressure(&a,0,&w) && w==0);
        assert(!ag_predict(copy,6,12,cue,2,&r));
        assert(r.expected==a.expected && r.confidence==a.confidence && r.support==a.support);
        assert(!ag_predict(good,6,12,novel,1,&unknown) && unknown.support==0);
        assert(!ag_predict(good,6,12,heldout,3,&transfer) && transfer.expected>0);
        assert(!memcmp(copy,good,sizeof good)); ++trials;
    }
    memcpy(both,good,sizeof good); memcpy(both+6,bad,sizeof bad);
    for(i=6;i<12;++i){both[i].receipt=i+1;both[i].tick=(int64_t)i;}
    assert(!ag_clusters(both,12,13,.2,clusters,AG_CLUSTERS,&n));
    assert(n==2 && clusters[0].support==6 && clusters[1].support==6);
    n=99; assert(ag_clusters(both,12,13,.2,clusters,1,&n)==-2 && n==99);
    assert(ag_predict(good,6,5,cue,2,&sentinel)==-1 && sentinel.expected==99);
    good[1].receipt=good[0].receipt;
    assert(ag_predict(good,6,12,cue,2,&sentinel)==-1);
    history(good,1,0); good[0].state[0]=NAN;
    assert(ag_predict(good,6,12,cue,2,&sentinel)==-1);
    history(good,1,0); good[0].observed_outcome=0;
    assert(!ag_predict(good,6,12,cue,2,&a) && a.support==2);
    assert(ag_pressure(&a,.26,&w)==-1);
    printf("%zu matched history/ablation/restoration/transfer controls; 2 unlabeled clusters; malformed, future, duplicate, capacity and unobserved controls passed\n",trials);
    printf("episode=%zu bytes, bounded caller history=%zu bytes, cluster=%zu bytes\n",sizeof(AGEpisode),sizeof(AGEpisode)*AG_HISTORY,sizeof(AGCluster));
    return 0;
}
