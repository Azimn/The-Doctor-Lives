/* Exercise the actual host decoder and native Affectus step with synthetic
 * envelopes. Decimal formatting below belongs only to the fixture writer. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "../m3/weather_sensus.h"
#include "../phantasmagorium/ph_rng.h"
#include "sqlite_probe.inc"
#define eq(q,i,s) (col_text(q,i) && !strcmp(col_text(q,i),s))
#define CHECK(e) do { if (!(e)) {fprintf(stderr,"failed line %d: %s\n",__LINE__,#e);exit(1);} } while (0)
static int sd_double(double v,char *out){
    int written=snprintf(out,64,"%.17g",v);
    return written>0 && written<64;
}
#include "weather_host.inc"

static int decode(sqlite3 *db,const char *raw,M3Weather *w){
    sqlite3_int64 cursor=-1;
    return co_weather_decode(db,raw,w,&cursor) && cursor==78;
}

int main(void){
    sqlite3 *db=NULL;
    M3Weather live,recovered;
    M3WeatherDriver driver={0,.5};
    M3WeatherReceipt a,b;
    CHECK(!sqlite3_open(":memory:",&db));
    CHECK(co_weather_seed(&live));
    /* Four Gaussian draws per tick consume eight MT words. */
    for(int tick=1;tick<=78;++tick){
        driver.kind=tick%8;
        CHECK(!m3_weather_step(&live,tick,&driver,1,&a));
    }
    CHECK(live.rng.index==624);
    char *raw=co_weather_encode(db,&live,78);
    CHECK(raw && decode(db,raw,&recovered));
    char *bad;
    M3Weather damaged=live, scratch;
    memset(damaged.rng.mt,0,sizeof damaged.rng.mt);
    damaged.rng.mt[0]=1234;
    bad=co_weather_encode(db,&damaged,78);
    CHECK(bad);
    int accepted=decode(db,bad,&scratch);
    if(accepted)fprintf(stderr,"degenerate restore accepted, next step rc=%d\n",
                        m3_weather_step(&scratch,79,&driver,1,&b));
    sqlite3_free(bad);
    const char *mutations[]={
        "json_set(?1,'$.rng_state[1][624]',0.5)",
        "json_set(?1,'$.rng_state[1][624]',null)",
        "json_set(?1,'$.rng_state[1][3]',json('true'))",
        "json_set(?1,'$.rng_state[0]',4294967299)",
        "json_set(?1,'$.seed',4294969138)",
        "json_set(?1,'$.event_seq','78')",
        "json_set(?1,'$.rng_state[3]',0)"
    };
    for(unsigned i=0;i<sizeof mutations/sizeof mutations[0];++i){
        sqlite3_stmt *q=NULL;
        char sql[160];
        snprintf(sql,sizeof sql,"SELECT %s",mutations[i]);
        CHECK(!sqlite3_prepare_v2(db,sql,-1,&q,NULL) && TEXT(1,raw));
        CHECK(sqlite3_step(q)==SQLITE_ROW && col_text(q,0));
        if(decode(db,col_text(q,0),&scratch)){
            ++accepted;
            fprintf(stderr,"accepted mutation %u\n",i);
        }
        sqlite3_finalize(q);
    }
    sqlite3_free(raw);
    for(int tick=79;tick<=158;++tick){
        driver.kind=tick%8;
        CHECK(!m3_weather_step(&live,tick,&driver,1,&a));
        CHECK(!m3_weather_step(&recovered,tick,&driver,1,&b));
        CHECK(a.kind==b.kind && a.magnitude==b.magnitude && a.sensitivity==b.sensitivity &&
              !memcmp(a.after,b.after,sizeof a.after));
        char *x=co_weather_encode(db,&live,tick), *y=co_weather_encode(db,&recovered,tick);
        CHECK(x && y && !strcmp(x,y));
        sqlite3_free(x);
        sqlite3_free(y);
    }
    CHECK(!sqlite3_close(db));
    CHECK(!accepted);
    puts("{\"malformed_rejected\":8,\"matched_ticks\":80,\"matched_receipts\":80}");
    return 0;
}
