/* Use a private fixture table. The runtime reader assumes no table names. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sqlite_probe.inc"
#ifdef PROBE_SQLITE_ABI
#define SQLITE_FLOAT 2
double sqlite3_column_double(sqlite3_stmt*,int);
int sqlite3_column_count(sqlite3_stmt*);
int sqlite3_stmt_readonly(sqlite3_stmt*);
int sqlite3_stmt_busy(sqlite3_stmt*);
int sqlite3_reset(sqlite3_stmt*);
#endif
#include "../runtime/sensus_observations.h"
#define CHECK(x) do { if(!(x)){fprintf(stderr,"line %d: %s\n",__LINE__,#x);exit(1);} }while(0)

#include "../runtime/sensus_persistent.h"

static void expect(sqlite3 *db,int tick,M3FeatureSet cue,int result,int status){
    int actual=99;
    int got=mn_sensus_recall(db,tick,cue,.75,.1,.75,&actual);
    if(got!=result || actual!=status)fprintf(stderr,"tick %d got %d/%d\n",tick,got,actual);
    CHECK(got==result && actual==status);
}

/* Fixture source is independent of the reopened candidate cache. */
static int fixture_source(sqlite3 *db,sqlite3_int64 tick,void *ctx,
                          const MnSensusInput **out,size_t *n){
    (void)db;
    if(tick!=10 || !ctx)return 0;
    *out=ctx;
    *n=2;
    return 1;
}

static int binding_test(sqlite3 *db,const char *path,MnSensusInput *in,M3FeatureSet cue){
    CHECK(mn_sensus_publish(db,10,in,2));
    CHECK(!sqlite3_close(db));
    CHECK(!sqlite3_open(path,&db));
    const char *changes[]={
        "UPDATE mn_ss_obs SET v=7 WHERE id='b' AND pos=1",
        "UPDATE mn_ss_obs SET a=2 WHERE id='b' AND pos=1",
        "UPDATE mn_ss_obs SET seen=0 WHERE id='b' AND pos=1",
        "UPDATE mn_ss_obs SET c=0.25 WHERE id='b' AND pos=1",
        "UPDATE mn_ss_features SET f=5 WHERE id='b' AND pos=3",
        "UPDATE mn_ss_obs SET v=9 WHERE id='a'",
        "UPDATE mn_ss_obs SET pos=4 WHERE id='a'"
    };
    unsigned rejected=0,cleared=0;
    int status=99;
    CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,fixture_source,NULL)==-3 && status==99);
    for(size_t i=0;i<sizeof changes/sizeof changes[0];i++){
        CHECK(mn_ss_sql(db,"BEGIN") && mn_ss_sql(db,changes[i]) && sqlite3_changes(db)==1);
        int rc=mn_sensus_recall(db,10,cue,.75,.1,.75,&status);
        const int winners[]={1,1,1,1,0,-4,-4};
        const int conflicts[]={0,0,1,1,0,2,2};
        CHECK(rc==winners[i] && status==conflicts[i]);
        if(rc==1 && status==0)cleared++;
        CHECK(rc!=-3);
        status=99;
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,fixture_source,in)==-3 && status==99);
        rejected++;
        CHECK(mn_ss_sql(db,"ROLLBACK"));
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,fixture_source,in)==-4 && status==2);
    }
    CHECK(cleared==2 && rejected==7);
    CHECK(!sqlite3_close(db));
    printf("{\"unbound_clear_b\":%u,\"bound_rejected\":%u,\"restored_veto\":%u,\"missing_source_rejected\":1}\n",
           cleared,rejected,rejected);
    return 0;
}

int main(int argc,char **argv){
    sqlite3 *db=NULL,*writer=NULL;
    CHECK(argc==3 && !sqlite3_open(argv[2],&db));
    uint32_t ids[]={1,2,3,4};
    M3FeatureSet cue={ids,4};
    M3Observation items[]={{1,7,1,1},{1,8,1,.9}};
    MnSensusInput in[]={{{"a",{ids,3},1},items,1},{{"b",cue,1},items,2}};
    CHECK(mn_sensus_install(db));
    if(!strcmp(argv[1],"sensus_host_binding"))return binding_test(db,argv[2],in,cue);
    if(!strcmp(argv[1],"crash")){
        CHECK(mn_ss_sql(db,"BEGIN IMMEDIATE"));
        CHECK(mn_sensus_publish(db,40,in,2));
        expect(db,40,cue,-4,2);
        _Exit(47);
    }
    if(!strcmp(argv[1],"resume")){
        expect(db,40,cue,-3,99);
        expect(db,10,cue,-4,2);
        expect(db,20,cue,1,0);
        expect(db,30,cue,-3,99);
        CHECK(!sqlite3_close(db));
        puts("{\"process_restart\":true,\"replayed_frames\":2,\"rolled_back_absent\":true}");
        return 0;
    }
    CHECK(mn_ss_sql(db,"PRAGMA journal_mode=WAL"));
    CHECK(mn_sensus_publish(db,10,in,2));
    CHECK(!mn_sensus_publish(db,10,in,2) && !mn_sensus_publish(db,9,in,2));
    CHECK(!sqlite3_open(argv[2],&writer));
    CHECK(mn_ss_sql(db,"BEGIN"));
    expect(db,10,cue,-4,2);
    in[1].count=1;
    CHECK(mn_sensus_publish(writer,20,in,2));
    expect(db,20,cue,-3,99);
    expect(db,10,cue,-4,2);
    CHECK(mn_ss_sql(db,"COMMIT"));
    expect(db,20,cue,1,0);
    CHECK(!sqlite3_close(writer));
    CHECK(mn_ss_sql(db,"BEGIN"));
    CHECK(mn_sensus_publish(db,30,in,2));
    expect(db,30,cue,1,0);
    CHECK(mn_ss_sql(db,"ROLLBACK"));
    expect(db,30,cue,-3,99);
    in[1].count=2;
    items[1].confidence=2;
    CHECK(!mn_sensus_publish(db,30,in,2));
    expect(db,30,cue,-3,99);
    const char *damage[]={
        "DELETE FROM mn_ss_obs WHERE t=10 AND v=8",
        "DELETE FROM mn_ss_features WHERE t=10 AND id='b' AND pos=3",
        "DELETE FROM mn_ss_objects WHERE t=10 AND id='a'",
        "UPDATE mn_ss_obs SET c='bad' WHERE t=10",
        "UPDATE mn_ss_features SET f=0 WHERE t=10",
        "UPDATE mn_ss_frames SET n=1 WHERE t=10"
    };
    unsigned tested=0;
    for(size_t i=0;i<sizeof damage/sizeof damage[0];i++){
        CHECK(mn_ss_sql(db,"BEGIN") && mn_ss_sql(db,damage[i]));
        expect(db,10,cue,-3,99);
        CHECK(mn_ss_sql(db,"ROLLBACK"));
        expect(db,10,cue,-4,2);
        tested++;
    }
    CHECK(!sqlite3_close(db));
    printf("{\"pinned_reader\":true,\"writer_visible_after_commit\":true,\"corruptions_rejected\":%u,\"rollback_recoveries\":%u}\n",tested,tested);
    return 0;
}
