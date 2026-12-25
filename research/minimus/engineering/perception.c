/* Independent Affectus and Sensus fallback. No Tower or memory dependencies. */
#include "../m3/weather_sensus.c"
#define REQUIRE(x) do { if (!(x)) { fprintf(stderr,"failed line %d\n",__LINE__); exit(1); } } while (0)

static void identity(void) {
    const uint32_t original[] = {1,2,3,4}, changed[] = {1,2,3,5};
    double s[2];
    REQUIRE(!m3_similarity(original,4,original,4,&s[0]));
    REQUIRE(!m3_similarity(original,4,changed,4,&s[1]));
    REQUIRE(s[0] == 1. && s[1] == .6);
    REQUIRE(m3_identity(s,2,.75,.1) == 0);
    double reversed[] = {s[1],s[0]};
    REQUIRE(m3_identity(reversed,2,.75,.1) == 1);
    s[0] = s[1];
    REQUIRE(m3_identity(s,2,.5,.1) == -2);
    REQUIRE(m3_identity(NULL,0,.5,.1) == -1);
    puts("{\"identity_checks\":7}");
}

static void conflict(void) {
    uint32_t values[] = {1,2};
    double conf[] = {.75,.75};
    int seen[] = {1,1};
    REQUIRE(m3_conflict(values,seen,conf,2,.75) == 2);
    seen[1] = 0;
    REQUIRE(m3_conflict(values,seen,conf,2,.75) == 1);
    seen[1] = 1;
    conf[1] = nextafter(.75,0.);
    REQUIRE(m3_conflict(values,seen,conf,2,.75) == 1);
    values[1] = values[0];
    REQUIRE(m3_conflict(values,seen,conf,2,.75) == 0);
    puts("{\"conflict_checks\":4}");
}

static void rollback(void) {
    Weather w = {0}, before;
    /* The first twist discards the low 31 bits of word zero. Keep the
     * degenerate single-low-word state as a late rollback control. */
    w.rng.mt[0] = 1234;
    w.rng.index = 624;
    for (unsigned i=0; i<8; ++i) w.sens[i]=1.;
    Driver drivers[] = {{0,.5},{1,.5}};
    Receipt receipts[2], saved[2];
    memset(receipts,0xa5,sizeof receipts);
    memcpy(saved,receipts,sizeof receipts);
    memcpy(&before,&w,sizeof w);
    REQUIRE(m3_weather_step(&w,1,drivers,2,receipts) == -1);
    REQUIRE(!memcmp(&w,&before,sizeof w));
    REQUIRE(!memcmp(receipts,saved,sizeof receipts));
    w.rng.mt[0]=UINT32_C(0x80000000);
    memcpy(&before,&w,sizeof w);
    drivers[1].magnitude=NAN;
    REQUIRE(m3_weather_step(&w,1,drivers,2,receipts) == -1);
    REQUIRE(!memcmp(&w,&before,sizeof w));
    REQUIRE(!memcmp(receipts,saved,sizeof receipts));
    drivers[1].magnitude=.5;
    REQUIRE(!m3_weather_step(&w,1,drivers,2,receipts));
    REQUIRE(w.seq==2 && w.tick==1 && w.count==1);
    memcpy(saved,receipts,sizeof receipts);
    drivers[0].magnitude=-.75;
    memcpy(&before,&w,sizeof w);
    REQUIRE(m3_weather_step(&w,1,drivers,2,receipts) == -1);
    REQUIRE(!memcmp(&w,&before,sizeof w));
    REQUIRE(!memcmp(receipts,saved,sizeof receipts));
    puts("{\"atomicity_checks\":11}");
}

int main(int argc,char **argv) {
    if (argc != 2) return 2;
    if (!strcmp(argv[1],"identity")) identity();
    else if (!strcmp(argv[1],"conflict")) conflict();
    else if (!strcmp(argv[1],"rollback")) rollback();
    else return 2;
    return 0;
}
