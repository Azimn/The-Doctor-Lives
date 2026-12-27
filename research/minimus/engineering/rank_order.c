/* Feed MN-N02 omission causes to MN-N03 by identity, across all row orders. */
#include "../m3/mn_reconstruct.c"
#include <stdio.h>
#define REQUIRE(expr) do { if (!(expr)) { fprintf(stderr, "failed line %d: %s\n", __LINE__, #expr); exit(1); } } while (0)

/* Separate translation unit, as in the host. */
int mn_p6_detail(double,double,double,double,double,int,int,int,int,double *);

enum { NDETAIL = 5 };
/* Expected order from pinned recollection.py: score descending, trace
 * ascending, detail ID descending. Trace must outrank the ID zeta. */
static const MnInput source[NDETAIL] = {
    {"gamma", 0,1,1,{1,1,0,0,0,1,1}},
    {"beta",  0,1,1,{1,1,0,0,0,1,1}},
    {"zeta",  1,1,1,{1,1,0,0,0,1,1}},
    {"low",   1,1,2,{0,0,0,0,0,1,1}},
    {"miss",  1,0,2,{0,0,0,0,0,1,1}}
};

static unsigned permutations, trials, updates;
static void check_order(const unsigned order[], unsigned capacity) {
    const double quality[] = {.6,.7,.8,.8,.7,.6};
    MnInput in[NDETAIL];
    MnOutput out[NDETAIL];
    uint32_t selected[NDETAIL], count;
    double confidence;
    int vivid, flags;
    for (unsigned i=0; i<NDETAIL; ++i) in[i]=source[order[i]];
    REQUIRE(mn_rank(in,NDETAIL,quality,2,capacity,.5,out,selected,
                    &count,&confidence,&vivid,&flags)==0);
    REQUIRE(count==capacity && flags==0 && isfinite(confidence));
    for (unsigned i=0; i<count; ++i) {
        REQUIRE(selected[i]<NDETAIL);
        const MnInput *winner=&in[selected[i]];
        REQUIRE(winner->trace==source[i].trace && !strcmp(winner->id,source[i].id));
    }
    for (unsigned i=0; i<NDETAIL; ++i) {
        const unsigned id=order[i];
        const unsigned cause=id<capacity ? 0 : id<3 ? 1 : id==3 ? 3 : 2;
        REQUIRE(out[i].rank==id && out[i].cause==cause);
        for (int axis=0; axis<3; ++axis) {
            double next=-1.;
            int changed=mn_p6_detail(1.,axis?.20:.05,axis?.10:.12,1.,.35,
                                     1,1,(int)out[i].cause,axis,&next);
            const int expected=cause>=2 || (cause==1 && axis==0);
            REQUIRE(changed==expected);
            REQUIRE(fabs(next-(expected ? (axis?.90:.88) : 1.))<1e-12);
            updates+=(unsigned)changed;
        }
    }
    ++trials;
}

static void permute(unsigned order[], unsigned depth, unsigned used) {
    if (depth==NDETAIL) {
        for (unsigned cap=1; cap<=3; ++cap) check_order(order,cap);
        ++permutations;
        return;
    }
    for (unsigned i=0; i<NDETAIL; ++i) {
        if (used & (1u<<i)) continue;
        order[depth]=i;
        permute(order,depth+1,used | (1u<<i));
    }
}

int main(int argc, char **argv) {
    unsigned order[NDETAIL];
    if (argc!=2 || strcmp(argv[1],"rank_order")) return 2;
    permute(order,0,0);
    REQUIRE(permutations==120 && trials==360 && updates==2520);
    printf("{\"permutations\":%u,\"rank_trials\":%u,\"axis_checks\":%u,"
           "\"changed_axes\":%u}\n",permutations,trials,trials*NDETAIL*3,updates);
    return 0;
}
