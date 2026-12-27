/* Exercise the actual host decoder and native Affectus step with synthetic
 * envelopes. Decimal formatting below belongs only to the fixture writer. */
#include <limits.h>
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
#ifdef PROBE_SQLITE_ABI
#define SQLITE_OPEN_READWRITE 2
#define SQLITE_OPEN_SHAREDCACHE 0x00020000
int sqlite3_open_v2(const char*,sqlite3**,int,const char*);
#define SQLITE_TXN_NONE 0
#define SQLITE_TXN_READ 1
#define SQLITE_TXN_WRITE 2
int sqlite3_txn_state(sqlite3*,const char*);
int sqlite3_stricmp(const char*,const char*);
int sqlite3_get_autocommit(sqlite3*);
char *sqlite3_mprintf(const char*,...);
#endif
/* Fixture implementation of the host metadata accessor. */
static int get(sqlite3 *db,const char *key,char **out){
    sqlite3_stmt *q=NULL;
    CHECK(!sqlite3_prepare_v2(db,"SELECT value FROM main.meta WHERE key=?1",-1,&q,NULL) && TEXT(1,key));
    int rc=sqlite3_step(q);
    CHECK(rc==SQLITE_ROW || rc==SQLITE_DONE);
    *out=rc==SQLITE_ROW?sqlite3_mprintf("%s",col_text(q,0)):NULL;
    CHECK(rc==SQLITE_DONE || *out);
    CHECK(!sqlite3_finalize(q));
    return 0;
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
                raw=co_weather_format(db,&bad,78); /* Inject corruption past the writer guard. */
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

static int write_test(sqlite3 *db){
    M3Weather live, restored;
    sqlite3_int64 cursor;
    unsigned emitted=0;
    CHECK(co_weather_seed(&live));
    CHECK(!m3_weather_step(&live,1,NULL,0,NULL));
    for(int i=0;i<6;i++){
        M3Weather bad=live;
        cursor=1;
        if(i==0)cursor=0;
        if(i==1)cursor=-1;
        if(i==2)bad.tick=0;
        if(i==3)bad.seq=(uint64_t)INT64_MAX+1;
        if(i==4)bad.seq=UINT64_MAX;
        if(i==5)bad.count=0;
        char *raw=co_weather_encode(db,&bad,cursor);
        if(raw){
            emitted++;
            CHECK(!co_weather_decode(db,raw,&restored,&cursor));
            sqlite3_free(raw);
        }
    }
    for(int tick=2;tick<=8;tick++)CHECK(!m3_weather_step(&live,tick,NULL,0,NULL));
    live.tick=INT64_MAX;
    live.seq=INT64_MAX;
    char *raw=co_weather_encode(db,&live,INT64_MAX);
    CHECK(raw && co_weather_decode(db,raw,&restored,&cursor));
    CHECK(restored.tick==INT64_MAX && restored.seq==INT64_MAX && cursor==INT64_MAX);
    sqlite3_free(raw);
    CHECK(!sqlite3_close(db));
    if(emitted)fprintf(stderr,"wrote %u unreadable checkpoints\n",emitted);
    CHECK(!emitted);
    puts("{\"invalid_writes_blocked\":6,\"max_counters_preserved\":3}");
    return 0;
}

static int disk_test(const char *path,int save){
    sqlite3 *db=NULL;
    sqlite3_stmt *q=NULL;
    M3Weather live, restored;
    M3WeatherDriver d={1,.5};
    M3WeatherReceipt a,b;
    CHECK(!sqlite3_open(path,&db) && co_weather_seed(&live));
    for(int t=1;t<=8;t++)CHECK(!m3_weather_step(&live,t,&d,1,&a));
    if(save){
        char *raw=co_weather_encode(db,&live,78);
        CHECK(raw && !sqlite3_prepare_v2(db,"CREATE TABLE snapshot(body TEXT NOT NULL)",-1,&q,NULL));
        CHECK(sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
        CHECK(!sqlite3_prepare_v2(db,"INSERT INTO snapshot VALUES(?1)",-1,&q,NULL) && TEXT(1,raw));
        CHECK(sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
        sqlite3_free(raw);
    }else{
        CHECK(!sqlite3_prepare_v2(db,"SELECT body FROM snapshot",-1,&q,NULL));
        CHECK(sqlite3_step(q)==SQLITE_ROW && decode(db,col_text(q,0),&restored));
        CHECK(sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
        for(int t=9;t<=24;t++){
            d.kind=t%8;
            CHECK(!m3_weather_step(&live,t,&d,1,&a));
            CHECK(!m3_weather_step(&restored,t,&d,1,&b));
            CHECK(a.kind==b.kind && a.magnitude==b.magnitude &&
                  a.sensitivity==b.sensitivity && !memcmp(a.after,b.after,sizeof a.after));
            char *x=co_weather_encode(db,&live,70+t), *y=co_weather_encode(db,&restored,70+t);
            CHECK(x && y && !strcmp(x,y));
            sqlite3_free(x);sqlite3_free(y);
        }
        puts("{\"matched_receipts\":16,\"matched_snapshots\":16,\"cursor\":78}");
    }
    CHECK(!sqlite3_close(db));
    return 0;
}

static int domain_test(sqlite3 *db,int edges){
    M3Weather live, recovered;
    CHECK(co_weather_seed(&live));
    for(int tick=1;tick<=2;tick++)CHECK(!m3_weather_step(&live,tick,NULL,0,NULL));
    unsigned emitted=0, unreadable=0;
    for(int i=0;i<9;i++){
        M3Weather bad=live;
        if(i==0)bad.state[0]=bad.traj[1][0]=1.01;
        if(i==1)bad.sens[0]=-.01;
        if(i==2)bad.sens[7]=1.01;
        if(i==3)bad.traj[0][3]=-1.01;
        if(i==4)bad.rng.index=625;
        if(i==5)memset(bad.rng.mt,0,sizeof bad.rng.mt);
        if(i==6){
            memset(bad.rng.mt,0,sizeof bad.rng.mt);
            bad.rng.mt[0]=1;
        }
        if(i==7)bad.traj[1][0]=nextafter(live.state[0],1.);
        if(i==8)bad.rng.cached=2;
        char *raw=co_weather_encode(db,&bad,78);
        if(raw){
            emitted++;
            if(!decode(db,raw,&recovered))unreadable++;
            sqlite3_free(raw);
        }
    }
    if(emitted)fprintf(stderr,"emitted %u invalid states, %u unreadable\n",emitted,unreadable);
    CHECK(!emitted);
    for(int i=0;i<2;i++){
        live.state[0]=live.traj[1][0]=i?1.:-1.;
        live.sens[0]=(double)i;
        live.rng.index=i?624:0;
        if(edges){
            live.rng.cached=1;
            live.rng.cache=i?-.625:.625;
        }
        char *raw=co_weather_encode(db,&live,78);
        CHECK(raw && decode(db,raw,&recovered));
        char *again=co_weather_encode(db,&recovered,78);
        CHECK(again && !strcmp(raw,again));
        sqlite3_free(raw);sqlite3_free(again);
        if(edges){
            M3Weather direct=live;
            CHECK(!m3_weather_step(&direct,3,NULL,0,NULL));
            CHECK(!m3_weather_step(&recovered,3,NULL,0,NULL));
            CHECK(!memcmp(direct.state,recovered.state,sizeof direct.state));
            CHECK(direct.rng.cached==recovered.rng.cached && direct.rng.cache==recovered.rng.cache);
        }
    }
    CHECK(!sqlite3_close(db));
    if(edges)puts("{\"cached_successors\":2}");
    else puts("{\"invalid_states_blocked\":9,\"boundary_roundtrips\":2}");
    return 0;
}

static int decimal_test(sqlite3 *db,int tiny){
    M3Weather live, restored;
    CHECK(co_weather_seed(&live));
    CHECK(!m3_weather_step(&live,1,NULL,0,NULL));
    if(tiny){
        for(int sign=-1;sign<=1;sign+=2){
            live.opp[0]=sign*nextafter(0.,1.);
            live.rng.cached=1;
            live.rng.cache=-live.opp[0];
            char *snapshot=co_weather_encode(db,&live,78);
            CHECK(snapshot && decode(db,snapshot,&restored));
            CHECK(restored.opp[0]==live.opp[0] && restored.rng.cache==live.rng.cache);
            sqlite3_free(snapshot);
        }
        CHECK(!sqlite3_close(db));
        puts("{\"subnormal_roundtrips\":2}");
        return 0;
    }
    char *raw=co_weather_encode(db,&live,78);
    CHECK(raw);
    const char *paths[]={"$.sensitivity[0]","$.opponent[7]","$.rng_state[2]"};
    const char *bad[]={"0x1p-1"," 0.5","+0.5",".5","00.5","1.","1e-9999","-1e-9999","1e","nan","0.5junk"};
    const char *good[]={"0","-0","0.5","5E-1","0.05e+1"};
    unsigned accepted=0, rejected=0, valid=0;
    for(size_t i=0;i<sizeof paths/sizeof paths[0];i++){
        for(int positive=0;positive<2;positive++){
            size_t n=positive?sizeof good/sizeof good[0]:sizeof bad/sizeof bad[0];
            for(size_t j=0;j<n;j++){
                sqlite3_stmt *q=NULL;
                CHECK(!sqlite3_prepare_v2(db,"SELECT json_set(?1,?2,?3)",-1,&q,NULL));
                CHECK(TEXT(1,raw) && TEXT(2,paths[i]) && TEXT(3,positive?good[j]:bad[j]));
                CHECK(sqlite3_step(q)==SQLITE_ROW && col_text(q,0));
                int ok=decode(db,col_text(q,0),&restored);
                if(positive){
                    CHECK(ok);
                    double value=i==0?restored.sens[0]:i==1?restored.opp[7]:restored.rng.cache;
                    CHECK(value==(j<2?0.:.5));
                    valid++;
                }else if(ok)accepted++;
                else rejected++;
                sqlite3_finalize(q);
            }
        }
    }
    sqlite3_free(raw);
    CHECK(!sqlite3_close(db));
    if(accepted)fprintf(stderr,"accepted %u invalid numeric strings of %u\n",accepted,accepted+rejected);
    CHECK(!accepted);
    printf("{\"rejected\":%u,\"valid\":%u}\n",rejected,valid);
    return 0;
}

static int duplicate_test(sqlite3 *db,int reorder){
    M3Weather live, restored;
    sqlite3_stmt *q=NULL;
    CHECK(co_weather_seed(&live));
    CHECK(!m3_weather_step(&live,1,NULL,0,NULL));
    char *raw=co_weather_encode(db,&live,78);
    CHECK(raw && decode(db,raw,&restored));
    if(reorder){
        /* Move the first field to the end without reformatting numbers. */
        const char *comma=strchr(raw,',');
        CHECK(comma);
        size_t n=strlen(raw);
        char *moved=malloc(n+1);
        CHECK(moved);
        snprintf(moved,n+1,"{%.*s,%.*s}",(int)(n-(comma-raw)-2),comma+1,
                 (int)(comma-raw-1),raw+1);
        CHECK(decode(db,moved,&restored));
        char *again=co_weather_encode(db,&restored,78);
        CHECK(again && !strcmp(raw,again));
        sqlite3_free(again);
        free(moved);
        puts("{\"reordered_roundtrips\":1}");
    }else{
        unsigned accepted=0, changed=0, tested=0;
        /* Append a conflicting value for each field. Also try a leading
         * cursor override, an identical cursor and an escaped key alias. */
        CHECK(!sqlite3_prepare_v2(db,
            "SELECT substr(?1,1,length(?1)-1)||','||json_quote(key)||':null}' FROM json_each(?1)"
            " UNION ALL SELECT '{\"cursor\":79,'||substr(?1,2)"
            " UNION ALL SELECT '{\"cursor\":78,'||substr(?1,2)"
            " UNION ALL SELECT '{\"cu\\u0072sor\":79,'||substr(?1,2)",-1,&q,NULL) && TEXT(1,raw));
        int rc;
        while((rc=sqlite3_step(q))==SQLITE_ROW){
            sqlite3_int64 cursor=77;
            M3Weather out;
            unsigned char before[sizeof out];
            CHECK(co_weather_seed(&out));
            memcpy(before,&out,sizeof out);
            CHECK(col_text(q,0));
            accepted+=co_weather_decode(db,col_text(q,0),&out,&cursor);
            changed+=cursor!=77 || memcmp(before,&out,sizeof out)!=0;
            tested++;
        }
        CHECK(rc==SQLITE_DONE && !sqlite3_finalize(q) && tested==14);
        if(accepted)fprintf(stderr,"accepted %u of %u duplicates, changed %u outputs\n",accepted,tested,changed);
        CHECK(!accepted && !changed);
        CHECK(decode(db,raw,&restored));
        printf("{\"rejected\":%u,\"changed_outputs\":%u,\"valid_retry\":1}\n",tested,changed);
    }
    sqlite3_free(raw);
    CHECK(!sqlite3_close(db));
    return 0;
}

static void receipt_sql(sqlite3 *db,const char *sql){
    sqlite3_stmt *q=NULL;
    CHECK(!sqlite3_prepare_v2(db,sql,-1,&q,NULL));
    CHECK(sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
}

static int receipt_test(sqlite3 *db,int shadow){
    double mod[4];
    int active;
    M3Weather live;
    sqlite3_stmt *q=NULL;
    receipt_sql(db,"CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT)");
    receipt_sql(db,EVENT_DDL);
    CHECK(co_weather_modulation(db,mod,&active) && !active);
    CHECK(co_weather_seed(&live) && !m3_weather_step(&live,1,NULL,0,NULL));
    char *raw=co_weather_encode(db,&live,78);
    CHECK(raw && !sqlite3_prepare_v2(db,"INSERT INTO meta VALUES('" CO_WEATHER_META "',?1)",-1,&q,NULL));
    CHECK(TEXT(1,raw) && sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
    sqlite3_free(raw);
    if(shadow){
        receipt_sql(db,"CREATE TEMP TABLE minimus_affectus_events(weather_tick,waking_tick)");
        receipt_sql(db,"INSERT INTO temp.minimus_affectus_events VALUES(1,78)");
        CHECK(!co_weather_modulation(db,mod,&active) && !active);
        receipt_sql(db,"DELETE FROM temp.minimus_affectus_events");
        receipt_sql(db,"INSERT INTO main.minimus_affectus_events VALUES(1,78,'a','b','c','[]','{}')");
        CHECK(co_weather_modulation(db,mod,&active) && active);
        puts("{\"shadow_ignored\":2}");
    }else{
        const char *changes[]={
            "INSERT INTO main.minimus_affectus_events VALUES(0,79,'x','y','z','[]','{}')",
            "DELETE FROM main.minimus_affectus_events",
            "UPDATE main.minimus_affectus_events SET waking_tick=77",
            "UPDATE main.minimus_affectus_events SET waking_tick=79",
            "UPDATE main.minimus_affectus_events SET weather_tick=2",
            "INSERT INTO main.minimus_affectus_events VALUES(2,79,'d','e','f','[]','{}')"
        };
        receipt_sql(db,"INSERT INTO main.minimus_affectus_events VALUES(1,78,'a','b','c','[]','{}')");
        unsigned accepted=0;
        for(unsigned i=0;i<6;i++){
            receipt_sql(db,"BEGIN");
            receipt_sql(db,changes[i]);
            if(co_weather_modulation(db,mod,&active) || active)accepted++;
            receipt_sql(db,"ROLLBACK");
            CHECK(co_weather_modulation(db,mod,&active) && active);
        }
        if(accepted)fprintf(stderr,"accepted %u of 6 inconsistent receipts\n",accepted);
        CHECK(!accepted);
        puts("{\"rejected\":6,\"rollback_recoveries\":6,\"inactive_default\":1}");
    }
    CHECK(!sqlite3_close(db));
    return 0;
}

static int history_test(sqlite3 *db,const char *name){
    M3Weather live;
    double mod[4];
    int active,accepted=0,recovered=0;
    const int brief=!strcmp(name,"weather_short");
    const int origin=!strcmp(name,"weather_origin");
    const int seam=!strcmp(name,"weather_seam");
    const int audit=!strcmp(name,"weather_audit");
    const int expected=seam || audit ? 2 : brief ? 7 : origin ? 5 : 18;
    char sql[256];
    sqlite3_stmt *q=NULL;
    receipt_sql(db,"CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT)");
    receipt_sql(db,EVENT_DDL);
    CHECK(co_weather_seed(&live));
    for(int t=1;t<=12;t++){
        CHECK(!m3_weather_step(&live,t,NULL,0,NULL));
        snprintf(sql,sizeof sql,"INSERT INTO main.minimus_affectus_events "
                 "VALUES(%d,%d,'m%d','e%d','s%d','[]','{}')",t,t*10,t,t,t);
        receipt_sql(db,sql);
        if(seam || audit ? t!=12 : brief ? t>7 : (t!=8 && t!=12))continue;
        char *raw=co_weather_encode(db,&live,t*10);
        CHECK(raw && !sqlite3_prepare_v2(db,"REPLACE INTO meta VALUES('" CO_WEATHER_META "',?1)",-1,&q,NULL));
        CHECK(TEXT(1,raw) && sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
        sqlite3_free(raw);
        CHECK(co_weather_modulation(db,mod,&active) && active);
        int mutations=seam || audit ? 2 : brief ? 1 : origin ? (t==8 ? 1 : 4) : 9;
        for(int i=1;i<=mutations;i++){
            receipt_sql(db,"BEGIN");
            if(seam || audit){
                int tick=seam ? 4 : 2;
                if(i==1)snprintf(sql,sizeof sql,"DELETE FROM main.minimus_affectus_events WHERE weather_tick=%d",tick);
                else snprintf(sql,sizeof sql,"UPDATE main.minimus_affectus_events SET waking_tick=%d WHERE weather_tick=%d",tick*10+15,tick);
            }else if(brief || origin){
                const char *changes[]={
                    "INSERT INTO main.minimus_affectus_events VALUES(0,1,'m0','e0','s0','[]','{}')",
                    "DELETE FROM main.minimus_affectus_events WHERE weather_tick=1",
                    "UPDATE main.minimus_affectus_events SET waking_tick=-1 WHERE weather_tick=1",
                    "UPDATE main.minimus_affectus_events SET waking_tick=25 WHERE weather_tick=1"
                };
                snprintf(sql,sizeof sql,"%s",changes[i-1]);
            }else if(i<=7)
                snprintf(sql,sizeof sql,"DELETE FROM main.minimus_affectus_events WHERE weather_tick=%d",t-i);
            else
                snprintf(sql,sizeof sql,"UPDATE main.minimus_affectus_events SET waking_tick=%d WHERE weather_tick=%d",
                         i==8 ? t*10-15 : 0,t-3);
            receipt_sql(db,sql);
            if(audit ? co_weather_history_valid(db,&live,t*10) : (co_weather_modulation(db,mod,&active) || active))accepted++;
            receipt_sql(db,"ROLLBACK");
            CHECK(co_weather_modulation(db,mod,&active) && active);
            recovered++;
            if(audit)CHECK(co_weather_history_valid(db,&live,t*10));
        }
    }
    if(accepted)fprintf(stderr,"accepted %d of %d damaged histories\n",accepted,recovered);
    CHECK(!accepted && recovered==expected);
    printf("{\"rejected\":%d,\"rollback_recoveries\":%d}\n",recovered-accepted,recovered);
    CHECK(!sqlite3_close(db));
    return 0;
}

static int disk_history(const char *phase,const char *path){
    sqlite3 *db=NULL;
    M3Weather live;
    sqlite3_stmt *q=NULL;
    char sql[256];
    CHECK(!sqlite3_open(path,&db));
    double probe[4];
    int enabled=1;
    CHECK(!co_weather_restart_modulation(db,probe,&enabled) && !enabled);
    receipt_sql(db,"BEGIN");
    if(!strcmp(phase,"seed")){
        receipt_sql(db,"CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT)");
        receipt_sql(db,EVENT_DDL);
        CHECK(!co_weather_restart_modulation(db,probe,&enabled) && !enabled);
        CHECK(co_weather_seed(&live));
        for(int t=1;t<=12;t++){
            CHECK(!m3_weather_step(&live,t,NULL,0,NULL));
            snprintf(sql,sizeof sql,"INSERT INTO main.minimus_affectus_events "
                     "VALUES(%d,%d,'m%d','e%d','s%d','[]','{}')",t,t*10,t,t,t);
            receipt_sql(db,sql);
            if(t!=12)continue;
            char *raw=co_weather_encode(db,&live,t*10);
            CHECK(raw && !sqlite3_prepare_v2(db,"REPLACE INTO meta VALUES('" CO_WEATHER_META "',?1)",-1,&q,NULL));
            CHECK(TEXT(1,raw) && sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
            sqlite3_free(raw);
        }
    }else{
        int active=0;
        double mod[4];
        CHECK(co_weather_modulation(db,mod,&active) && active);
        int damaged=!strcmp(phase,"reverse") || !strcmp(phase,"check_history");
        int ok=co_weather_restart_modulation(db,mod,&active);
        if(damaged){
            CHECK(!ok && !active && mod[0]==1 && mod[1]==0 && mod[2]==0 && mod[3]==1);
        }else CHECK(ok && active);
        if(!strcmp(phase,"reverse")){
            receipt_sql(db,"INSERT INTO main.minimus_affectus_events VALUES(2,35,'m2','e2','s2','[]','{}')");
        }else if(!damaged){
            receipt_sql(db,"DELETE FROM main.minimus_affectus_events WHERE weather_tick=2");
            CHECK(!co_weather_validate_local(db,mod,&active) && !active);
        }else{
            receipt_sql(db,"UPDATE main.minimus_affectus_events SET waking_tick=20 WHERE weather_tick=2");
            CHECK(co_weather_validate_local(db,mod,&active) && active);
            CHECK(!co_weather_restart_modulation(db,mod,&active) && !active);
            puts("{\"reopens\":4,\"rollback_preserved\":1,\"bounded_misses\":2,\"restart_rejections\":2,\"repair_recovered\":1}");
        }
    }
    receipt_sql(db,!strcmp(phase,"rollback")?"ROLLBACK":"COMMIT");
    CHECK(!sqlite3_close(db));
    return 0;
}

static int snapshot_test(const char *path,int dirty){
    sqlite3 *reader=NULL,*writer=NULL;
    sqlite3_stmt *q=NULL;
    double before[4],mod[4];
    int active;
    int flags=SQLITE_OPEN_READWRITE | (dirty ? SQLITE_OPEN_SHAREDCACHE : 0);
    CHECK(!sqlite3_open_v2(path,&reader,flags,NULL));
    CHECK(!sqlite3_prepare_v2(reader,"PRAGMA journal_mode=WAL",-1,&q,NULL));
    CHECK(sqlite3_step(q)==SQLITE_ROW && eq(q,0,"wal"));
    CHECK(!sqlite3_finalize(q));
    CHECK(!sqlite3_open_v2(path,&writer,flags,NULL));
    if(dirty){
        receipt_sql(writer,"DELETE FROM main.minimus_affectus_events WHERE weather_tick=2");
        receipt_sql(writer,"BEGIN IMMEDIATE");
        receipt_sql(writer,"INSERT INTO main.minimus_affectus_events VALUES(2,20,'m2','e2','s2','[]','{}')");
        receipt_sql(reader,"PRAGMA read_uncommitted=ON");
        receipt_sql(reader,"BEGIN");
        CHECK(co_weather_read_modulation(reader,mod,&active,1) && active);
        CHECK(!co_weather_restart_modulation(reader,mod,&active) && !active);
        CHECK(mod[0]==1 && mod[1]==0 && mod[2]==0 && mod[3]==1);
        receipt_sql(reader,"ROLLBACK");
        receipt_sql(writer,"ROLLBACK");
        receipt_sql(reader,"PRAGMA read_uncommitted=OFF");
        receipt_sql(reader,"BEGIN");
        CHECK(!co_weather_restart_modulation(reader,mod,&active) && !active);
        receipt_sql(reader,"COMMIT");
        receipt_sql(writer,"INSERT INTO main.minimus_affectus_events VALUES(2,20,'m2','e2','s2','[]','{}')");
        receipt_sql(reader,"BEGIN");
        CHECK(co_weather_restart_modulation(reader,mod,&active) && active);
        receipt_sql(reader,"COMMIT");
        CHECK(co_weather_modulation(reader,before,&active) && active);
        for(int i=0;i<4;i++)CHECK(mod[i]==before[i]);
        puts("{\"uncommitted_repair_rejected\":1,\"safe_retry\":1}");
    }else{
        receipt_sql(reader,"BEGIN");
        CHECK(co_weather_restart_modulation(reader,before,&active) && active);
        receipt_sql(writer,"BEGIN IMMEDIATE");
        receipt_sql(writer,"DELETE FROM main.minimus_affectus_events WHERE weather_tick=2");
        receipt_sql(writer,"COMMIT");
        CHECK(co_weather_restart_modulation(reader,mod,&active) && active);
        for(int i=0;i<4;i++)CHECK(mod[i]==before[i]);
        receipt_sql(reader,"COMMIT");
        receipt_sql(reader,"BEGIN");
        CHECK(!co_weather_restart_modulation(reader,mod,&active) && !active);
        CHECK(mod[0]==1 && mod[1]==0 && mod[2]==0 && mod[3]==1);
        receipt_sql(writer,"INSERT INTO main.minimus_affectus_events VALUES(2,20,'m2','e2','s2','[]','{}')");
        CHECK(!co_weather_restart_modulation(reader,mod,&active) && !active);
        receipt_sql(reader,"COMMIT");
        receipt_sql(reader,"BEGIN");
        CHECK(co_weather_restart_modulation(reader,mod,&active) && active);
        for(int i=0;i<4;i++)CHECK(mod[i]==before[i]);
        receipt_sql(reader,"COMMIT");
        puts("{\"pinned_views\":2,\"fresh_rejection\":1,\"recovered_channels\":4}");
    }
    CHECK(!sqlite3_close(writer) && !sqlite3_close(reader));
    return 0;
}

static int local_restart_test(const char *path){
    sqlite3 *db=NULL;
    int active;
    double original[4],mod[4];
    const char *repair="INSERT INTO main.minimus_affectus_events VALUES(2,20,'m2','e2','s2','[]','{}')";
    CHECK(!sqlite3_open(path,&db));
    receipt_sql(db,"BEGIN");
    CHECK(co_weather_restart_modulation(db,original,&active) && active);
    receipt_sql(db,"COMMIT");
    receipt_sql(db,"DELETE FROM main.minimus_affectus_events WHERE weather_tick=2");
    for(int nested=0;nested<2;nested++){
        receipt_sql(db,"BEGIN");
        if(nested)receipt_sql(db,"SAVEPOINT repair");
        receipt_sql(db,repair);
        if(nested)receipt_sql(db,"RELEASE repair");
        CHECK(co_weather_validate_local(db,mod,&active) && active);
        CHECK(!co_weather_restart_modulation(db,mod,&active) && !active);
        CHECK(mod[0]==1 && mod[1]==0 && mod[2]==0 && mod[3]==1);
        receipt_sql(db,"ROLLBACK");
        receipt_sql(db,"BEGIN");
        CHECK(!co_weather_restart_modulation(db,mod,&active) && !active);
        receipt_sql(db,"COMMIT");
    }
    receipt_sql(db,repair);
    CHECK(!sqlite3_close(db));
    CHECK(!sqlite3_open(path,&db));
    receipt_sql(db,"BEGIN");
    CHECK(co_weather_restart_modulation(db,mod,&active) && active);
    for(int i=0;i<4;i++)CHECK(original[i]==mod[i]);
    receipt_sql(db,"COMMIT");
    CHECK(!sqlite3_close(db));
    puts("{\"local_validations\":2,\"restart_rejections\":2,\"rollback_gaps\":2,\"reopened_channels\":4}");
    return 0;
}

static int storage_test(const char *path,int temp){
    sqlite3 *db=NULL;
    double baseline[4],mod[4];
    int active;
    CHECK(!sqlite3_open(path,&db));
    receipt_sql(db,"BEGIN");
    CHECK(co_weather_restart_modulation(db,baseline,&active) && active);
    if(temp){
        receipt_sql(db,"CREATE TEMP TABLE meta(key,value)");
        receipt_sql(db,"INSERT INTO temp.meta VALUES('" CO_WEATHER_META "','{}')");
        CHECK(sqlite3_txn_state(db,"temp")==SQLITE_TXN_WRITE);
        CHECK(sqlite3_txn_state(db,"main")==SQLITE_TXN_READ);
        CHECK(co_weather_restart_modulation(db,mod,&active) && active);
        for(int i=0;i<4;i++)CHECK(mod[i]==baseline[i]);
        receipt_sql(db,"UPDATE main.meta SET value=value");
        CHECK(sqlite3_txn_state(db,"main")==SQLITE_TXN_WRITE);
        CHECK(!co_weather_restart_modulation(db,mod,&active) && !active);
        receipt_sql(db,"ROLLBACK");
        puts("{\"temp_channels_preserved\":4,\"main_upgrade_blocked\":1}");
    }else{
        receipt_sql(db,"COMMIT");
        const char *changes[]={
            "UPDATE main.meta SET value=value||char(0)||'trailing'",
            "UPDATE main.meta SET value=cast(value as blob)"
        };
        unsigned accepted=0;
        for(int i=0;i<2;i++){
            receipt_sql(db,"BEGIN");
            receipt_sql(db,changes[i]);
            receipt_sql(db,"COMMIT");
            receipt_sql(db,"BEGIN");
            char *prefix=NULL;
            CHECK(!get(db,CO_WEATHER_META,&prefix) && prefix);
            M3Weather w;
            sqlite3_int64 cursor;
            CHECK(co_weather_decode(db,prefix,&w,&cursor));
            sqlite3_free(prefix);
            if(co_weather_restart_modulation(db,mod,&active) || active)accepted++;
            else CHECK(mod[0]==1 && mod[1]==0 && mod[2]==0 && mod[3]==1);
            receipt_sql(db,"COMMIT");
            receipt_sql(db,"UPDATE main.meta SET value=CASE WHEN typeof(value)='blob' "
                           "THEN cast(value as text) ELSE substr(value,1,length(value)) END");
            receipt_sql(db,"BEGIN");
            CHECK(co_weather_restart_modulation(db,mod,&active) && active);
            for(int j=0;j<4;j++)CHECK(mod[j]==baseline[j]);
            receipt_sql(db,"COMMIT");
        }
        if(accepted)fprintf(stderr,"accepted %u invalid stored checkpoints\n",accepted);
        CHECK(!accepted);
        puts("{\"invalid_rejected\":2,\"legacy_decodable\":2,\"recovered\":2}");
    }
    CHECK(!sqlite3_close(db));
    return 0;
}

static int meta_test(const char *path,int alias){
    sqlite3 *db=NULL;
    double baseline[4],mod[4];
    int active,accepted=0,restored=0;
    CHECK(!sqlite3_open(path,&db));
    CHECK(co_weather_modulation(db,baseline,&active) && active);
    const char *changes[]={
        "INSERT INTO main.meta SELECT * FROM original",
        "UPDATE main.meta SET value=NULL",
        "DELETE FROM main.meta",
        "UPDATE main.meta SET key=upper(key)",
        "UPDATE main.meta SET key=key||' '"
    };
    for(int i=alias?3:0;i<(alias?5:3);i++){
        receipt_sql(db,"ALTER TABLE main.meta RENAME TO original");
        receipt_sql(db,i==4 ? "CREATE TABLE main.meta(key TEXT COLLATE RTRIM,value TEXT)" :
                              "CREATE TABLE main.meta(key TEXT COLLATE NOCASE,value TEXT)");
        receipt_sql(db,"INSERT INTO main.meta SELECT * FROM original");
        receipt_sql(db,changes[i]);
        receipt_sql(db,"BEGIN");
        if(i==2)receipt_sql(db,"DELETE FROM main.minimus_affectus_events");
        int ok=co_weather_modulation(db,mod,&active);
        if(ok!=(i==2) || active)accepted++;
        else CHECK(mod[0]==1 && mod[1]==0 && mod[2]==0 && mod[3]==1);
        if(co_weather_restart_modulation(db,mod,&active) || active)accepted++;
        receipt_sql(db,"ROLLBACK");
        receipt_sql(db,"DROP TABLE main.meta");
        receipt_sql(db,"ALTER TABLE main.original RENAME TO meta");
        receipt_sql(db,"BEGIN");
        CHECK(co_weather_restart_modulation(db,mod,&active) && active);
        for(int j=0;j<4;j++)CHECK(mod[j]==baseline[j]);
        restored++;
        receipt_sql(db,"COMMIT");
    }
    if(accepted)fprintf(stderr,"%d unexpected metadata decisions\n",accepted);
    CHECK(!accepted && !sqlite3_close(db));
    printf("{\"restart_rejections\":%d,\"inactive_defaults\":%d,\"restored\":%d}\n",
           restored,!alias,restored);
    return 0;
}

static int orphan_test(const char *path){
    sqlite3 *db=NULL;
    M3Weather state;
    sqlite3_int64 cursor;
    int initial,active,accepted=0;
    double mod[4];
    CHECK(!sqlite3_open(path,&db));
    receipt_sql(db,"BEGIN");
    CHECK(co_weather_prepare_advance(db,130,0,NULL,&state,&cursor,&initial)==1);
    CHECK(state.tick==12 && cursor==120 && !initial);
    CHECK(co_weather_prepare_advance(db,120,0,NULL,&state,&cursor,&initial)==-1);
    receipt_sql(db,"DELETE FROM main.meta");
    for(int i=0;i<2;i++){
        if(i)receipt_sql(db,"DELETE FROM main.minimus_affectus_events WHERE weather_tick<>12");
        if(co_weather_modulation(db,mod,&active) || active)accepted++;
        if(co_weather_prepare_advance(db,130,0,NULL,&state,&cursor,&initial)!=-1)accepted++;
        if(co_weather_prepare_advance(db,130,1,NULL,&state,&cursor,&initial)!=-1)accepted++;
        if(co_weather_prepare_advance(db,130,0,"world",&state,&cursor,&initial)!=-1)accepted++;
    }
    receipt_sql(db,"DROP TABLE main.minimus_affectus_events");
    CHECK(co_weather_modulation(db,mod,&active) && !active);
    CHECK(co_weather_prepare_advance(db,130,0,NULL,&state,&cursor,&initial)==0);
    CHECK(co_weather_prepare_advance(db,130,1,NULL,&state,&cursor,&initial)==1 && !initial);
    CHECK(co_weather_prepare_advance(db,130,0,"world",&state,&cursor,&initial)==1 && initial);
    receipt_sql(db,"ROLLBACK");
    CHECK(co_weather_modulation(db,mod,&active) && active);
    CHECK(!sqlite3_close(db));
    if(accepted)fprintf(stderr,"%d orphan decisions passed\n",accepted);
    CHECK(!accepted);
    puts("{\"orphan_rejections\":8,\"first_use_controls\":4,\"rollback_recovered\":1,\"stale_wake_rejected\":1}");
    return 0;
}

static int view_test(const char *path,int orphan){
    sqlite3 *db=NULL;
    M3Weather state;
    sqlite3_int64 cursor;
    int active,initial,accepted=0;
    double mod[4],base[4];
    CHECK(!sqlite3_open(path,&db));
    receipt_sql(db,"BEGIN");
    CHECK(co_weather_restart_modulation(db,base,&active) && active);
    receipt_sql(db,"COMMIT");
    receipt_sql(db,"CREATE TEMP TABLE minimus_affectus_events(weather_tick,waking_tick)");
    receipt_sql(db,"CREATE TEMP TABLE backup AS SELECT * FROM main.meta");
    for(int i=0;i<2;i++){
        receipt_sql(db,"BEGIN");
        if(orphan)receipt_sql(db,"DELETE FROM main.meta");
        if(!orphan || i){
            receipt_sql(db,"ALTER TABLE main.minimus_affectus_events RENAME TO stored");
            if(orphan){
                receipt_sql(db,"CREATE VIEW main.minimus_affectus_events AS SELECT * FROM main.stored WHERE 0");
            }else{
                receipt_sql(db,i ? "DELETE FROM main.stored WHERE weather_tick=12" :
                                   "DELETE FROM main.stored WHERE weather_tick=2");
                receipt_sql(db,i ?
                    "CREATE VIEW main.minimus_affectus_events AS SELECT weather_tick,waking_tick FROM main.stored UNION ALL SELECT 12,120" :
                    "CREATE VIEW main.minimus_affectus_events AS SELECT weather_tick,waking_tick FROM main.stored UNION ALL SELECT 2,20");
            }
        }
        receipt_sql(db,"COMMIT");
        receipt_sql(db,"BEGIN");
        if(co_weather_modulation(db,mod,&active) || active)accepted++;
        if(co_weather_restart_modulation(db,mod,&active) || active)accepted++;
        if(co_weather_prepare_advance(db,130,0,NULL,&state,&cursor,&initial)!=-1)accepted++;
        receipt_sql(db,"COMMIT");
        if(!orphan || i){
            receipt_sql(db,"DROP VIEW main.minimus_affectus_events");
            receipt_sql(db,"ALTER TABLE main.stored RENAME TO minimus_affectus_events");
        }
        if(!orphan){
            receipt_sql(db,i ?
                "INSERT INTO main.minimus_affectus_events VALUES(12,120,'m12','e12','s12','[]','{}')" :
                "INSERT INTO main.minimus_affectus_events VALUES(2,20,'m2','e2','s2','[]','{}')");
        }else receipt_sql(db,"INSERT INTO main.meta SELECT * FROM temp.backup");
        receipt_sql(db,"BEGIN");
        CHECK(co_weather_restart_modulation(db,mod,&active) && active);
        for(int j=0;j<4;j++)CHECK(base[j]==mod[j]);
        receipt_sql(db,"COMMIT");
    }
    if(accepted)fprintf(stderr,"accepted %d of 6 decisions\n",accepted);
    CHECK(!accepted && !sqlite3_close(db));
    puts("{\"rejected\":6,\"restored\":2}");
    return 0;
}

static int derived_meta_test(const char *path,int generated){
    sqlite3 *db=NULL;
    double base[4],mod[4];
    M3Weather state;
    sqlite3_int64 cursor;
    int active,initial,accepted=0;
    CHECK(!sqlite3_open(path,&db));
    CHECK(co_weather_modulation(db,base,&active) && active);
    receipt_sql(db,"BEGIN");
    receipt_sql(db,"CREATE TABLE saved AS SELECT * FROM main.meta");
    receipt_sql(db,"DELETE FROM main.meta");
    receipt_sql(db,"ALTER TABLE main.meta RENAME TO original");
    if(generated){
        receipt_sql(db,"CREATE TABLE main.meta(key TEXT PRIMARY KEY,body TEXT,"
                       "value TEXT GENERATED ALWAYS AS (body) VIRTUAL)");
        receipt_sql(db,"INSERT INTO main.meta(key,body) SELECT key,value FROM saved");
    }else{
        receipt_sql(db,"CREATE VIEW main.meta AS SELECT key,value FROM saved");
    }
    receipt_sql(db,"COMMIT");
    receipt_sql(db,"BEGIN");
    if(co_weather_modulation(db,mod,&active) || active)accepted++;
    if(co_weather_restart_modulation(db,mod,&active) || active)accepted++;
    if(co_weather_prepare_advance(db,130,0,NULL,&state,&cursor,&initial)!=-1)accepted++;
    receipt_sql(db,"COMMIT");
    receipt_sql(db,generated?"DROP TABLE main.meta":"DROP VIEW main.meta");
    receipt_sql(db,"ALTER TABLE main.original RENAME TO meta");
    receipt_sql(db,"INSERT INTO main.meta SELECT * FROM saved");
    receipt_sql(db,"BEGIN");
    CHECK(co_weather_restart_modulation(db,mod,&active) && active);
    for(int j=0;j<4;j++)CHECK(mod[j]==base[j]);
    CHECK(co_weather_prepare_advance(db,130,0,NULL,&state,&cursor,&initial)==1 && cursor==120);
    receipt_sql(db,"COMMIT");
    CHECK(!sqlite3_close(db));
    if(accepted)fprintf(stderr,"accepted %d derived checkpoint decisions\n",accepted);
    CHECK(!accepted);
    puts("{\"rejected\":3,\"channels_restored\":4,\"advance_retry\":1}");
    return 0;
}

int main(int argc,char **argv){
    sqlite3 *db=NULL;
    M3Weather live,recovered;
    M3WeatherDriver driver={0,.5};
    M3WeatherReceipt a,b;
    if(argc==3 && !strcmp(argv[1],"weather_restart_snapshot"))return snapshot_test(argv[2],0);
    if(argc==3 && !strcmp(argv[1],"weather_meta_shape"))return meta_test(argv[2],0);
    if(argc==3 && !strcmp(argv[1],"weather_orphan_view"))return view_test(argv[2],1);
    if(argc==3 && !strcmp(argv[1],"weather_meta_view"))return derived_meta_test(argv[2],0);
    if(argc==3 && !strcmp(argv[1],"weather_meta_generated"))return derived_meta_test(argv[2],1);
    if(argc==3 && !strcmp(argv[1],"weather_receipt_view"))return view_test(argv[2],0);
    if(argc==3 && !strcmp(argv[1],"weather_orphan"))return orphan_test(argv[2]);
    if(argc==3 && !strcmp(argv[1],"weather_meta_alias"))return meta_test(argv[2],1);
    if(argc==3 && !strcmp(argv[1],"weather_restart_temp"))return storage_test(argv[2],1);
    if(argc==3 && !strcmp(argv[1],"weather_storage"))return storage_test(argv[2],0);
    if(argc==3 && !strcmp(argv[1],"weather_restart_local"))return local_restart_test(argv[2]);
    if(argc==3 && !strcmp(argv[1],"weather_restart_dirty"))return snapshot_test(argv[2],1);
    if(argc==3 && (!strcmp(argv[1],"seed") || !strcmp(argv[1],"rollback") ||
       !strcmp(argv[1],"commit") || !strcmp(argv[1],"reverse") || !strcmp(argv[1],"check_history")))
        return disk_history(argv[1],argv[2]);
    if(argc==3 && !strcmp(argv[1],"interrupt")){
        sqlite3_stmt *q=NULL;
        CHECK(!sqlite3_open(argv[2],&db));
        CHECK(!sqlite3_prepare_v2(db,"BEGIN IMMEDIATE",-1,&q,NULL));
        CHECK(sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
        CHECK(!sqlite3_prepare_v2(db,"UPDATE snapshot SET body='{}'",-1,&q,NULL));
        CHECK(sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
        CHECK(!sqlite3_prepare_v2(db,"SELECT body FROM snapshot",-1,&q,NULL));
        CHECK(sqlite3_step(q)==SQLITE_ROW && eq(q,0,"{}"));
        _Exit(0); /* Deliberately omit commit and close in this child. */
    }
    if(argc==3 && !strcmp(argv[1],"save"))return disk_test(argv[2],1);
    if(argc==3 && !strcmp(argv[1],"reopen"))return disk_test(argv[2],0);
    CHECK(!sqlite3_open(":memory:",&db));
    if(argc==2 && !strcmp(argv[1],"weather_domains"))return domain_test(db,0);
    if(argc==2 && !strcmp(argv[1],"weather_decimal"))return decimal_test(db,0);
    if(argc==2 && !strcmp(argv[1],"weather_duplicate"))return duplicate_test(db,0);
    if(argc==2 && !strcmp(argv[1],"weather_receipt"))return receipt_test(db,0);
    if(argc==2 && (!strcmp(argv[1],"weather_gap") || !strcmp(argv[1],"weather_short") ||
                   !strcmp(argv[1],"weather_origin") || !strcmp(argv[1],"weather_seam") ||
                   !strcmp(argv[1],"weather_audit")))return history_test(db,argv[1]);
    if(argc==2 && !strcmp(argv[1],"weather_shadow"))return receipt_test(db,1);
    if(argc==2 && !strcmp(argv[1],"weather_order"))return duplicate_test(db,1);
    if(argc==2 && !strcmp(argv[1],"weather_subnormal"))return decimal_test(db,1);
    if(argc==2 && !strcmp(argv[1],"weather_edges"))return domain_test(db,1);
    if(argc==2 && !strcmp(argv[1],"weather_write"))return write_test(db);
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
    bad=co_weather_format(db,&damaged,78); /* Exercise decoder independently. */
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
