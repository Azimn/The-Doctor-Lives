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

static int shape_test(sqlite3 *db,int window){
    M3Weather live,restored;
    M3WeatherDriver d[]={{0,.5},{0,.5},{1,.5}};
    M3WeatherReceipt r[3],s[3];
    CHECK(co_weather_seed(&live));
    CHECK(!m3_weather_step(&live,1,d,3,r));
    CHECK(!m3_weather_step(&live,2,NULL,0,NULL));
    char *raw=co_weather_encode(db,&live,78);
    CHECK(raw && decode(db,raw,&restored));
    CHECK(fabs(restored.sens[0]-.8157)<1e-12 && restored.seq==3);
    const char *paths[]={"$.state","$.sensitivity","$.opponent","$.trajectory[0]","$.trajectory[1]"};
    unsigned accepted=0;
    if(!window){
        for(unsigned i=0;i<sizeof paths/sizeof paths[0];i++){
            sqlite3_stmt *q=NULL;
            CHECK(!sqlite3_prepare_v2(db,"SELECT json_set(?1,?2,json_group_object(key,value))"
                " FROM json_each(?1,?2)",-1,&q,NULL) && TEXT(1,raw) && TEXT(2,paths[i]));
            CHECK(sqlite3_step(q)==SQLITE_ROW && col_text(q,0));
            M3Weather scratch;
            if(decode(db,col_text(q,0),&scratch)){
                fprintf(stderr,"accepted object at %s\n",paths[i]);
                accepted++;
            }
            sqlite3_finalize(q);
        }
    }
    sqlite3_free(raw);
    double idle=restored.sens[0];
    for(int tick=3;tick<=(window?12:3);tick++){
        CHECK(!m3_weather_step(&live,tick,d,3,r));
        CHECK(!m3_weather_step(&restored,tick,d,3,s));
        for(int i=0;i<3;i++) CHECK(r[i].kind==s[i].kind && r[i].magnitude==s[i].magnitude &&
            r[i].sensitivity==s[i].sensitivity &&
            !memcmp(r[i].after,s[i].after,sizeof r[i].after));
        char *x=co_weather_encode(db,&live,78), *y=co_weather_encode(db,&restored,78);
        CHECK(x && y && !strcmp(x,y));
        if(window){
            CHECK(decode(db,y,&restored));
            CHECK(restored.count==(unsigned)(tick<8?tick:8));
        }
        sqlite3_free(x);sqlite3_free(y);
    }
    CHECK(!sqlite3_close(db));
    CHECK(!accepted);
    if(window) puts("{\"restarts\":11,\"matched_receipts\":30}");
    else printf(
         "{\"objects_rejected\":5,\"matched_receipts\":3,\"idle_sensitivity\":%.4f}\n",idle);
    return 0;
}

static int tail_test(sqlite3 *db){
    M3Weather live, restored;
    M3WeatherDriver d={1,.5};
    M3WeatherReceipt receipt;
    unsigned accepted=0, tested=0, valid=0;
    CHECK(co_weather_seed(&live));
    for(int tick=1;tick<=9;tick++){
        CHECK(!m3_weather_step(&live,tick,&d,1,&receipt));
        if(tick!=1 && tick!=8 && tick!=9)continue;
        char *raw=co_weather_encode(db,&live,78);
        CHECK(raw && decode(db,raw,&restored));
        sqlite3_free(raw);
        valid++;
        for(unsigned axis=0;axis<4;axis++){
            for(int side=0;side<2;side++){
                M3Weather bad=live;
                double *v=side?bad.state:bad.traj[bad.count-1];
                v[axis]=nextafter(v[axis],v[axis]>0?-1.:1.);
                raw=co_weather_encode(db,&bad,78);
                CHECK(raw);
                accepted+=decode(db,raw,&restored);
                tested++;
                sqlite3_free(raw);
            }
        }
    }
    CHECK(!sqlite3_close(db));
    if(accepted)fprintf(stderr,"accepted %u of %u inconsistent checkpoints\n",accepted,tested);
    CHECK(!accepted);
    printf("{\"rejected\":%u,\"valid\":%u}\n",tested,valid);
    return 0;
}

static int counter_test(sqlite3 *db){
    M3Weather live, restored;
    sqlite3_int64 cursor;
    CHECK(co_weather_seed(&live));
    CHECK(!m3_weather_step(&live,1,NULL,0,NULL));
    char *raw=co_weather_encode(db,&live,78);
    CHECK(raw && decode(db,raw,&restored));
    const char *paths[]={"$.cursor","$.last_tick","$.event_seq"};
    for(unsigned i=0;i<3;i++){
        sqlite3_stmt *q=NULL;
        CHECK(!sqlite3_prepare_v2(db,"SELECT json_set(?1,?2,json('9223372036854775808'))",
                                  -1,&q,NULL) && TEXT(1,raw) && TEXT(2,paths[i]));
        CHECK(sqlite3_step(q)==SQLITE_ROW && col_text(q,0));
        CHECK(!co_weather_decode(db,col_text(q,0),&restored,&cursor));
        sqlite3_finalize(q);
    }
    sqlite3_free(raw);
    CHECK(!sqlite3_close(db));
    puts("{\"overflow_rejected\":3,\"idle_controls\":1}");
    return 0;
}

static int atomic_test(sqlite3 *db){
    M3Weather live, next;
    M3WeatherDriver d={1,.5};
    M3WeatherReceipt receipt;
    unsigned changed=0, rejected=0;
    CHECK(co_weather_seed(&live));
    CHECK(!m3_weather_step(&live,1,&d,1,&receipt));
    next=live;
    CHECK(!m3_weather_step(&next,2,&d,1,&receipt));
    char *raw=co_weather_encode(db,&next,78);
    CHECK(raw);
    const char *paths[]={"$.schema","$.state","$.trajectory[1]","$.rng_state[1][623]"};
    for(unsigned i=0;i<sizeof paths/sizeof paths[0];i++){
        sqlite3_stmt *q=NULL;
        M3Weather out=live;
        unsigned char before[sizeof out];
        sqlite3_int64 cursor=77;
        memcpy(before,&out,sizeof out);
        CHECK(!sqlite3_prepare_v2(db,"SELECT json_set(?1,?2,NULL)",-1,&q,NULL)
              && TEXT(1,raw) && TEXT(2,paths[i]));
        CHECK(sqlite3_step(q)==SQLITE_ROW && col_text(q,0));
        CHECK(!co_weather_decode(db,col_text(q,0),&out,&cursor));
        rejected++;
        if(cursor!=77 || memcmp(before,&out,sizeof out))changed++;
        sqlite3_finalize(q);
        CHECK(co_weather_decode(db,raw,&out,&cursor) && cursor==78);
        char *retry=co_weather_encode(db,&out,cursor);
        CHECK(retry && !strcmp(raw,retry));
        sqlite3_free(retry);
    }
    sqlite3_free(raw);
    CHECK(!sqlite3_close(db));
    if(changed)fprintf(stderr,"rejected checkpoints changed outputs in %u of %u cases\n",changed,rejected);
    CHECK(!changed);
    printf("{\"rejected\":%u,\"changed_outputs\":%u,\"valid_retries\":%u}\n",rejected,changed,rejected);
    return 0;
}

int main(int argc,char **argv){
    sqlite3 *db=NULL;
    M3Weather live,recovered;
    M3WeatherDriver driver={0,.5};
    M3WeatherReceipt a,b;
    CHECK(!sqlite3_open(":memory:",&db));
    if(argc==2 && !strcmp(argv[1],"weather_atomic"))return atomic_test(db);
    if(argc==2 && !strcmp(argv[1],"weather_tail"))return tail_test(db);
    if(argc==2 && !strcmp(argv[1],"weather_counters"))return counter_test(db);
    if(argc==2 && !strcmp(argv[1],"weather_shape"))return shape_test(db,0);
    if(argc==2 && !strcmp(argv[1],"weather_window"))return shape_test(db,1);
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
