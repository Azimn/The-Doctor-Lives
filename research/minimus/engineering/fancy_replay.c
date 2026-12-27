#include "../phantasmagorium/ph_replay.h"
#include <stdio.h>
#include <string.h>
#define CHECK(x) do{if(!(x))return __LINE__;}while(0)
int main(void){
    const char *labels[]={"lake","bird","oak","rain","glass","cloud","star","hill"};
    int hits[2]={0},coverage[2]={0};
    for(unsigned seed=0;seed<256;seed++){
        uint8_t tags[8]={0},zero[8]={0};
        unsigned target=seed%8;
        tags[target]=2;
        PhRng a,b,c;
        uint32_t pool[2][512],plain[512],raw,r,s;
        CHECK(!ph_rng_seed(&a,seed));
        b=c=a;
        CHECK(ph_replay_order(&b,labels,8,1,tags,7,4,plain,512,&r)<0);
        CHECK(!memcmp(&a,&b,sizeof a));
        int len=ph_recipe_order(&a,labels,8,1,pool[0],512,&raw);
        CHECK(len==257);
        CHECK(ph_replay_order(&b,labels,8,1,tags,8,4,pool[1],512,&r)==len);
        CHECK(ph_replay_order(&c,labels,8,1,zero,8,4,plain,512,&s)==len);
        CHECK(raw==r && raw==s && !memcmp(plain,pool[0],len*sizeof *plain));
        CHECK(!memcmp(&a,&b,sizeof a) && !memcmp(&a,&c,sizeof a));
        for(int mode=0;mode<2;mode++){
            int seen[8]={0},ids[256]={0};
            for(int i=0;i<len;i++){
                uint32_t id=pool[mode][i];
                CHECK((id==UINT32_MAX)==(pool[0][i]==UINT32_MAX));
                if(id==UINT32_MAX)continue;
                CHECK(id<256 && !ids[id]++);
                if(i<4){
                    unsigned u=id/32,v=id/4%8;
                    hits[mode]+=u==target || v==target;
                    seen[u]=seen[v]=1;
                }
            }
            for(int j=0;j<8;j++)coverage[mode]+=seen[j];
        }
    }
    CHECK(hits[1]>hits[0] && coverage[1]>coverage[0]);
    printf("{\"seeds\":256,\"budget\":4,\"baseline_hits\":%d,\"tagged_hits\":%d,"
           "\"baseline_theme_sum\":%d,\"tagged_theme_sum\":%d,\"rng_mismatches\":0}\n",
           hits[0],hits[1],coverage[0],coverage[1]);
    return 0;
}
