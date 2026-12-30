/* Use a private fixture table. The runtime reader assumes no table names. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sqlite_probe.inc"
#ifdef PROBE_SQLITE_ABI
#define SQLITE_OPEN_READWRITE 2
#define SQLITE_OPEN_SHAREDCACHE 0x00020000
int sqlite3_open_v2(const char*,sqlite3**,int,const char*);
int sqlite3_get_autocommit(sqlite3*);
int sqlite3_db_cacheflush(sqlite3*);
int sqlite3_total_changes(sqlite3*);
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
        status=99;
        int rc=mn_sensus_recall(db,10,cue,.75,.1,.75,&status);
        const int winners[]={1,1,1,1,0,-4,-3};
        const int conflicts[]={0,0,1,1,0,2,99};
        CHECK(rc==winners[i] && status==conflicts[i]);
        if(rc==1 && status==0)cleared++;
        CHECK((rc==-3)==(i==6));
        status=99;
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,fixture_source,in)==-3 && status==99);
        rejected++;
        CHECK(mn_ss_sql(db,"ROLLBACK"));
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,fixture_source,in)==-4 && status==2);
    }
    CHECK(cleared==2 && rejected==7);
    CHECK(!sqlite3_close(db));
    printf("{\"unbound_clear_b\":%u,\"bound_rejected\":%u,\"restored_veto\":%u,\"missing_source_rejected\":1,\"unbound_position_rejected\":1}\n",
           cleared,rejected,rejected);
    return 0;
}

static void check_tx(sqlite3 *db,int host,int frame){
    sqlite3_stmt *q=NULL;
    CHECK(!sqlite3_prepare_v2(db,"SELECT (SELECT count(*) FROM host_note WHERE id=42),"
        "(SELECT count(*) FROM mn_ss_frames),(SELECT count(*) FROM mn_ss_objects),"
        "(SELECT count(*) FROM mn_ss_features),(SELECT count(*) FROM mn_ss_obs)",-1,&q,NULL));
    CHECK(sqlite3_step(q)==SQLITE_ROW);
    CHECK(sqlite3_column_int(q,0)==host && sqlite3_column_int(q,1)==frame &&
          sqlite3_column_int(q,2)==2*frame && sqlite3_column_int(q,3)==7*frame &&
          sqlite3_column_int(q,4)==3*frame);
    CHECK(sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
}

/* Test-only authorization flag independent of the Sensus cache. */
static int receipt_fixture(sqlite3 *db,sqlite3_int64 tick,void *ctx,
                           const MnSensusInput **out,size_t *n){
    sqlite3_stmt *q=NULL;
    CHECK(!sqlite3_get_autocommit(db));
    CHECK(!sqlite3_prepare_v2(db,"SELECT active FROM main.receipt WHERE t=?",-1,&q,NULL));
    CHECK(!sqlite3_bind_int64(q,1,tick));
    int active=sqlite3_step(q)==SQLITE_ROW && sqlite3_column_int(q,0)==1;
    CHECK(!sqlite3_finalize(q));
    /* Even populated outputs must be ignored on refusal. */
    *out=ctx;
    *n=2;
    return active;
}

typedef struct { sqlite3 *peer; MnSensusInput *rows; int revoked; } ReceiptRace;

static int racing_source(sqlite3 *db,sqlite3_int64 tick,void *ctx,
                         const MnSensusInput **out,size_t *n){
    ReceiptRace *race=ctx;
    int active=receipt_fixture(db,tick,race->rows,out,n);
    if(active && !race->revoked){
        CHECK(mn_ss_sql(race->peer,"UPDATE receipt SET active=0 WHERE t=10 AND active=1"));
        CHECK(sqlite3_changes(race->peer)==1 && sqlite3_get_autocommit(race->peer));
        race->revoked=1;
    }
    return active;
}

/* Independent fixture receipt selects one of two stable projections. */
typedef struct {
    const MnSensusInput *original,*changed;
    int reads,last;
} DriftSource;

static int drift_source(sqlite3 *db,sqlite3_int64 tick,void *ctx,
                        const MnSensusInput **out,size_t *n){
    DriftSource *s=ctx;
    sqlite3_stmt *q=NULL;
    CHECK(!sqlite3_prepare_v2(db,"SELECT v FROM main.receipt WHERE t=? AND active=1",-1,&q,NULL));
    CHECK(!sqlite3_bind_int64(q,1,tick));
    CHECK(sqlite3_step(q)==SQLITE_ROW && sqlite3_column_type(q,0)==SQLITE_INTEGER);
    s->last=sqlite3_column_int(q,0);
    CHECK(s->last==7 || s->last==8);
    CHECK(sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
    s->reads++;
    *out=s->last==8?s->original:s->changed;
    *n=2;
    return 1;
}

typedef struct { MnSensusInput *rows; M3Observation buf[3]; size_t capacity; } ReceiptBuffer;

static int project_fixture(sqlite3 *db,sqlite3_int64 tick,void *ctx,
                           const MnSensusInput **out,size_t *n){
    ReceiptBuffer *s=ctx;
    sqlite3_stmt *q=NULL;
    CHECK(!sqlite3_prepare_v2(db,"SELECT id,a,v,seen,c,pos FROM main.acquired "
          "WHERE t=? ORDER BY id COLLATE BINARY,pos",-1,&q,NULL));
    CHECK(!sqlite3_bind_int64(q,1,tick));
    int ok=mn_sensus_project_receipts(q,s->rows,2,s->buf,s->capacity);
    CHECK(!sqlite3_finalize(q));
    if(!ok)return 0;
    *out=s->rows;
    *n=2;
    return 1;
}

typedef struct { ReceiptBuffer obs; uint32_t ids[7]; size_t capacity; } FeatureSource;

static int feature_fixture(sqlite3 *db,sqlite3_int64 tick,void *ctx,
                           const MnSensusInput **out,size_t *n){
    FeatureSource *src=ctx;
    sqlite3_stmt *q=NULL;
    CHECK(!sqlite3_prepare_v2(db,"SELECT id,pos,f FROM main.interned "
          "WHERE t=? ORDER BY id COLLATE BINARY,pos",-1,&q,NULL));
    CHECK(!sqlite3_bind_int64(q,1,tick));
    int ok=mn_sensus_project_features(q,src->obs.rows,2,src->ids,src->capacity);
    CHECK(!sqlite3_finalize(q));
    return ok && project_fixture(db,tick,&src->obs,out,n);
}

typedef struct { FeatureSource features; char names[8]; size_t capacity; } ObjectSource;

static int object_fixture(sqlite3 *db,sqlite3_int64 tick,void *ctx,
                          const MnSensusInput **out,size_t *n){
    ObjectSource *src=ctx;
    sqlite3_stmt *q=NULL;
    CHECK(!sqlite3_prepare_v2(db,"SELECT id,nf,no,eligible FROM main.manifest "
          "WHERE t=? ORDER BY id COLLATE BINARY",-1,&q,NULL));
    CHECK(!sqlite3_bind_int64(q,1,tick));
    int ok=mn_sensus_project_objects(q,src->features.obs.rows,2,src->names,src->capacity);
    CHECK(!sqlite3_finalize(q));
    return ok && feature_fixture(db,tick,&src->features,out,n);
}

int main(int argc,char **argv){
    sqlite3 *db=NULL,*writer=NULL;
    CHECK(argc==3 && !sqlite3_open(argv[2],&db));
    uint32_t ids[]={1,2,3,4};
    M3FeatureSet cue={ids,4};
    M3Observation items[]={{1,7,1,1},{1,8,1,.9}};
    MnSensusInput in[]={{{"a",{ids,3},1},items,1},{{"b",cue,1},items,2}};
    CHECK(mn_sensus_install(db));
    if(!strcmp(argv[1],"sensus_position_restart")){
        CHECK(mn_sensus_publish(db,10,in,2));
        CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
        expect(db,10,cue,-4,2);
        const char *faults[]={
            "UPDATE mn_ss_obs SET pos=4 WHERE t=10 AND id='b' AND pos=1",
            "UPDATE mn_ss_obs SET pos=-1 WHERE t=10 AND id='b' AND pos=0",
            "UPDATE mn_ss_obs SET pos=0.5 WHERE t=10 AND id='b' AND pos=0"};
        for(size_t k=0;k<sizeof faults/sizeof *faults;k++){
            CHECK(mn_ss_sql(db,"BEGIN") && mn_ss_sql(db,faults[k]));
            int before=sqlite3_total_changes(db);
            expect(db,10,cue,-3,99);
            CHECK(before==sqlite3_total_changes(db));
            CHECK(mn_ss_sql(db,"ROLLBACK"));
            expect(db,10,cue,-4,2);
        }
        CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
        expect(db,10,cue,-4,2);
        CHECK(!sqlite3_close(db));
        puts("{\"position_refusals\":3,\"recall_writes\":0,\"rollback_restored\":true,\"reopened_conflict\":2}");
        return 0;
    }
    int rebuild=!strcmp(argv[1],"sensus_receipt_rebuild");
    int batch=!strcmp(argv[1],"sensus_recovery_batch");
    int cursor=!strcmp(argv[1],"sensus_recovery_cursor");
    int identity=!strcmp(argv[1],"sensus_recovery_identity");
    int content=!strcmp(argv[1],"sensus_recovery_content");
    int cp=!strncmp(argv[1],"cp_",3);
    if(content || identity || cp || cursor || batch || rebuild || !strcmp(argv[1],"sensus_frame_receipts")){
        MnSensusInput rows[3];
        char names[6];
        uint32_t features[9];
        M3Observation observations[4];
        MnSensusReceipts src={
            "SELECT t,n,active FROM main.headers WHERE requested=?1",
            "SELECT id,nf,no,eligible FROM main.manifest WHERE t=?1 ORDER BY id",
            "SELECT id,pos,f FROM main.interned WHERE t=?1 ORDER BY id,pos",
            "SELECT id,a,v,seen,c,pos FROM main.acquired WHERE t=?1 ORDER BY id,pos",
            rows,3,names,sizeof names,features,9,observations,4};
        if(cp && strcmp(argv[1],"cp_seed")){
            const sqlite3_int64 ticks[]={10,20};
            const char *sql="SELECT t FROM main.headers WHERE t<=?1 ORDER BY t";
            MnSensusCheckpointFrame frames[2];
            MnSensusReceipts readers[2];
            MnSensusInput saved[2][3];
            char ids[2][6];
            uint32_t keys[2][9];
            M3Observation obs[2][4];
            for(int k=0;k<2;k++){
                readers[k]=(MnSensusReceipts){
                    "SELECT t,n,active FROM main.cp_headers WHERE requested=?1",
                    "SELECT id,nf,no,eligible FROM main.cp_manifest WHERE t=?1 ORDER BY id",
                    "SELECT id,pos,f FROM main.cp_interned WHERE t=?1 ORDER BY id,pos",
                    "SELECT id,a,v,seen,c,pos FROM main.cp_acquired WHERE t=?1 ORDER BY id,pos",
                    saved[k],3,ids[k],6,keys[k],9,obs[k],4};
            }
            expect(db,10,cue,0,0);
            if(!strcmp(argv[1],"cp_controls")){
                const char *faults[]={
                    "DELETE FROM cp_headers WHERE requested=20",
                    "UPDATE cp_headers SET t=10 WHERE requested=20",
                    "UPDATE cp_acquired SET v=12 WHERE t=20 AND id='a'",
                    "CREATE TEMP TRIGGER drift AFTER INSERT ON main.mn_ss_frames WHEN NEW.t=20 "
                    "BEGIN DELETE FROM cp_headers WHERE requested=10; END",
                    "CREATE TEMP TRIGGER drift AFTER INSERT ON main.mn_ss_frames WHEN NEW.t=20 "
                    "BEGIN UPDATE cp_acquired SET v=12 WHERE t=10; END"};
                for(size_t k=0;k<sizeof faults/sizeof *faults;k++){
                    CHECK(mn_ss_sql(db,"BEGIN IMMEDIATE"));
                    CHECK(mn_ss_sql(db,faults[k]));
                    int before=sqlite3_total_changes(db);
                    CHECK(!mn_sensus_recover_persisted(db,sql,ticks,2,&src,readers,frames,2));
                    CHECK(k>=3 ? sqlite3_total_changes(db)>before : sqlite3_total_changes(db)==before);
                    expect(db,20,cue,-3,99);
                    CHECK(mn_ss_sql(db,"ROLLBACK"));
                }
                puts("{\"preflight_refusals\":3,\"late_revocation_rollback\":true,\"late_content_rollback\":true}");
            }else{
                int verify=!strcmp(argv[1],"cp_verify");
                CHECK(verify || !strcmp(argv[1],"cp_restore"));
                if(!verify)expect(db,20,cue,-3,99);
                int before=sqlite3_total_changes(db);
                CHECK(mn_sensus_recover_persisted(db,sql,ticks,2,&src,readers,frames,2));
                int writes=sqlite3_total_changes(db)-before;
                CHECK(verify ? writes==0 : writes>0);
                expect(db,20,cue,-4,2);
                printf("{\"%s\":%d}\n",verify?"replay_writes":"restore_writes",writes);
            }
            CHECK(!sqlite3_close(db));
            return 0;
        }
        CHECK(mn_ss_sql(db,"CREATE TABLE headers(requested,t,n,active);"
            "INSERT INTO headers VALUES(10,10,1,1),(20,20,3,1);"
            "CREATE TABLE manifest(t,id,nf,no,eligible);"
            "INSERT INTO manifest VALUES(10,'b',4,1,1),(20,'a',3,1,1),(20,'b',4,2,1),(20,'c',2,1,1);"
            "CREATE TABLE interned(t,id,pos,f); INSERT INTO interned VALUES"
            "(10,'b',0,1),(10,'b',1,2),(10,'b',2,3),(10,'b',3,4),"
            "(20,'a',0,1),(20,'a',1,2),(20,'a',2,3),(20,'c',0,5),(20,'c',1,6);"
            "INSERT INTO interned SELECT 20,id,pos,f FROM interned WHERE t=10;"
            "CREATE TABLE acquired(t,id,a,v,seen,c,pos); INSERT INTO acquired VALUES"
            "(10,'b',1,7,1,1,0),(20,'a',1,7,1,1,0),(20,'b',1,7,1,1,0),"
            "(20,'b',1,8,1,0.9,1),(20,'c',1,9,1,1,0)"));
        CHECK(mn_sensus_publish_bound(db,10,mn_sensus_frame_receipts,&src));
        if(cp){
            CHECK(mn_ss_sql(db,"BEGIN; CREATE TABLE cp_headers AS SELECT * FROM headers;"
                "CREATE TABLE cp_manifest AS SELECT * FROM manifest;"
                "CREATE TABLE cp_interned AS SELECT * FROM interned;"
                "CREATE TABLE cp_acquired AS SELECT * FROM acquired; COMMIT"));
            CHECK(!sqlite3_close(db));
            return 0;
        }
        if(content || identity || cursor){
            sqlite3_int64 buf[3];
            const char *sql="SELECT t FROM main.authorized WHERE t<=?1 ORDER BY t";
            CHECK(mn_ss_sql(db,"CREATE TABLE authorized(t); INSERT INTO authorized VALUES(10),(20),(30),(40);"
                "INSERT INTO headers VALUES(30,30,1,1);"
                "INSERT INTO manifest SELECT 30,id,nf,no,eligible FROM manifest WHERE t=10;"
                "INSERT INTO interned SELECT 30,id,pos,f FROM interned WHERE t=10;"
                "INSERT INTO acquired SELECT 30,id,a,v,seen,c,pos FROM acquired WHERE t=10"));
            int before=sqlite3_total_changes(db);
            if(content){
                const sqlite3_int64 ticks[]={10,20,30};
                MnSensusCheckpointFrame frames[3];
                MnSensusInput saved[3][3];
                char ids[3][6];
                uint32_t keys[3][9];
                M3Observation obs[3][4];
                CHECK(mn_ss_sql(db,"BEGIN"));
                for(int k=0;k<3;k++){
                    MnSensusReceipts snapshot={
                        src.header,src.objects,src.features,src.observations,
                        saved[k],3,ids[k],6,keys[k],9,obs[k],4};
                    frames[k].tick=ticks[k];
                    CHECK(mn_sensus_frame_receipts(db,ticks[k],&snapshot,&frames[k].rows,&frames[k].count));
                }
                CHECK(mn_ss_sql(db,"COMMIT; UPDATE acquired SET v=11 WHERE t=30; SAVEPOINT baseline"));
                CHECK(mn_sensus_recover_identity(db,sql,ticks,3,&src));
                CHECK(mn_ss_sql(db,"ROLLBACK TO baseline; RELEASE baseline"));
                before=sqlite3_total_changes(db);
                CHECK(!mn_sensus_recover_content(db,sql,ticks,3,&src,frames));
                CHECK(before==sqlite3_total_changes(db));
                CHECK(mn_ss_sql(db,"UPDATE acquired SET v=7,c=0.8 WHERE t=30"));
                before=sqlite3_total_changes(db);
                CHECK(!mn_sensus_recover_content(db,sql,ticks,3,&src,frames));
                CHECK(before==sqlite3_total_changes(db));
                CHECK(mn_ss_sql(db,"UPDATE acquired SET c=1 WHERE t=30;"
                    "CREATE TEMP TRIGGER drift AFTER INSERT ON main.mn_ss_frames WHEN NEW.t=20 "
                    "BEGIN UPDATE acquired SET v=11 WHERE t=30; END"));
                before=sqlite3_total_changes(db);
                CHECK(!mn_sensus_recover_content(db,sql,ticks,3,&src,frames));
                CHECK(sqlite3_total_changes(db)>before);
                expect(db,20,cue,-3,99);
                expect(db,30,cue,-3,99);
                CHECK(mn_ss_sql(db,"DROP TRIGGER temp.drift"));
                CHECK(mn_sensus_recover_content(db,sql,ticks,3,&src,frames));
                CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
                before=sqlite3_total_changes(db);
                CHECK(mn_sensus_recover_content(db,sql,ticks,3,&src,frames));
                CHECK(before==sqlite3_total_changes(db));
                expect(db,10,cue,0,0);
                expect(db,20,cue,-4,2);
                expect(db,30,cue,0,0);
                CHECK(!sqlite3_close(db));
                puts("{\"identity_accepted_change\":true,\"preflight_refusals\":2,\"refusal_writes\":0,\"late_change_rollback\":true,\"reopened\":3,\"replay_writes\":0}");
                return 0;
            }
            if(identity){
                const sqlite3_int64 checkpoint[]={10,20,30};
                /* Give the substitute a complete valid receipt. */
                CHECK(mn_ss_sql(db,"INSERT INTO headers VALUES(21,21,1,1);"
                    "INSERT INTO manifest SELECT 21,id,nf,no,eligible FROM manifest WHERE t=10;"
                    "INSERT INTO interned SELECT 21,id,pos,f FROM interned WHERE t=10;"
                    "INSERT INTO acquired SELECT 21,id,a,v,seen,c,pos FROM acquired WHERE t=10;"
                    "UPDATE authorized SET t=21 WHERE t=20; SAVEPOINT baseline"));
                CHECK(mn_sensus_recover_cursor(db,sql,10,30,3,buf,3,&src));
                expect(db,21,cue,0,0);
                CHECK(mn_ss_sql(db,"ROLLBACK TO baseline; RELEASE baseline"));
                before=sqlite3_total_changes(db);
                CHECK(!mn_sensus_recover_identity(db,sql,checkpoint,3,&src));
                CHECK(before==sqlite3_total_changes(db));
                expect(db,21,cue,-3,99);
                CHECK(mn_ss_sql(db,"UPDATE authorized SET t=20 WHERE t=21;"
                    "CREATE TEMP TRIGGER swap AFTER INSERT ON main.mn_ss_frames WHEN NEW.t=30 "
                    "BEGIN UPDATE authorized SET t=21 WHERE t=20; END"));
                CHECK(!mn_sensus_recover_identity(db,sql,checkpoint,3,&src));
                expect(db,20,cue,-3,99);
                expect(db,30,cue,-3,99);
                CHECK(mn_ss_sql(db,"DROP TRIGGER temp.swap"));
                CHECK(mn_sensus_recover_identity(db,sql,checkpoint,3,&src));
                CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
                before=sqlite3_total_changes(db);
                CHECK(mn_sensus_recover_identity(db,sql,checkpoint,3,&src));
                CHECK(before==sqlite3_total_changes(db));
                expect(db,10,cue,0,0);
                expect(db,20,cue,-4,2);
                expect(db,21,cue,-3,99);
                expect(db,30,cue,0,0);
                CHECK(!sqlite3_close(db));
                puts("{\"cursor_accepted_swap\":true,\"checkpoint_rejected_swap\":true,\"refusal_writes\":0,\"late_swap_rollback\":true,\"reopened\":3,\"replay_writes\":0}");
                return 0;
            }
            CHECK(!mn_sensus_recover_cursor(db,sql,10,30,3,buf,2,&src));
            CHECK(!mn_sensus_recover_cursor(db,sql,10,35,3,buf,3,&src));
            CHECK(!mn_sensus_recover_cursor(db,sql,10,30,2,buf,3,&src));
            CHECK(!mn_sensus_recover_cursor(db,"SELECT 10 UNION ALL SELECT 10 UNION ALL SELECT ?1",10,30,3,buf,3,&src));
            CHECK(!mn_sensus_recover_cursor(db,"SELECT 10 UNION ALL SELECT ?1",10,30,3,buf,3,&src));
            CHECK(!mn_sensus_recover_cursor(db,"SELECT 10 UNION ALL SELECT 20.0 UNION ALL SELECT ?1",10,30,3,buf,3,&src));
            CHECK(before==sqlite3_total_changes(db));
            CHECK(mn_ss_sql(db,"CREATE TEMP TRIGGER drift AFTER INSERT ON main.mn_ss_frames WHEN NEW.t=30 "
                "BEGIN UPDATE authorized SET t=21 WHERE t=20; END"));
            CHECK(!mn_sensus_recover_cursor(db,sql,10,30,3,buf,3,&src));
            CHECK(sqlite3_total_changes(db)>before);
            expect(db,20,cue,-3,99);
            expect(db,30,cue,-3,99);
            CHECK(mn_ss_sql(db,"DROP TRIGGER temp.drift"));
            CHECK(mn_sensus_recover_cursor(db,sql,10,30,3,buf,3,&src));
            CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
            before=sqlite3_total_changes(db);
            CHECK(mn_sensus_recover_cursor(db,sql,10,30,3,buf,3,&src));
            CHECK(before==sqlite3_total_changes(db));
            expect(db,10,cue,0,0);
            expect(db,20,cue,-4,2);
            expect(db,30,cue,0,0);
            expect(db,40,cue,-3,99);
            CHECK(!sqlite3_close(db));
            puts("{\"preflight_refusals\":6,\"drift_rollback\":true,\"recovered\":2,\"reopened\":3,\"replay_writes\":0}");
            return 0;
        }
        if(batch){
            const sqlite3_int64 ticks[]={10,20,30},duplicate[]={10,20,20},reverse[]={20,10};
            CHECK(mn_ss_sql(db,"INSERT INTO headers VALUES(30,30,1,0);"
                "INSERT INTO manifest SELECT 30,id,nf,no,eligible FROM manifest WHERE t=10;"
                "INSERT INTO interned SELECT 30,id,pos,f FROM interned WHERE t=10;"
                "INSERT INTO acquired SELECT 30,id,a,v,seen,c,pos FROM acquired WHERE t=10;"
                "BEGIN IMMEDIATE; CREATE TABLE host_marker(id INTEGER); INSERT INTO host_marker VALUES(1)"));
            CHECK(!mn_sensus_recover_batch(db,duplicate,3,&src));
            CHECK(!mn_sensus_recover_batch(db,reverse,2,&src));
            int before=sqlite3_total_changes(db);
            CHECK(!mn_sensus_recover_batch(db,ticks,3,&src));
            CHECK(sqlite3_total_changes(db)>before && !sqlite3_get_autocommit(db));
            expect(db,10,cue,0,0);
            expect(db,20,cue,-3,99);
            expect(db,30,cue,-3,99);
            CHECK(mn_ss_sql(db,"UPDATE host_marker SET id=2 WHERE id=1"));
            CHECK(sqlite3_changes(db)==1);
            CHECK(mn_ss_sql(db,"UPDATE headers SET active=1 WHERE requested=30;"
                "CREATE TEMP TRIGGER invalidate AFTER INSERT ON main.mn_ss_frames WHEN NEW.t=30 "
                "BEGIN UPDATE headers SET active=0 WHERE requested=20; END"));
            CHECK(!mn_sensus_recover_batch(db,ticks,3,&src));
            expect(db,20,cue,-3,99);
            expect(db,30,cue,-3,99);
            CHECK(mn_ss_sql(db,"DROP TRIGGER temp.invalidate"));
            CHECK(mn_sensus_recover_batch(db,ticks,3,&src));
            CHECK(mn_ss_sql(db,"COMMIT"));
            CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
            before=sqlite3_total_changes(db);
            CHECK(mn_sensus_recover_batch(db,ticks,3,&src));
            CHECK(sqlite3_total_changes(db)==before);
            expect(db,10,cue,0,0);
            expect(db,20,cue,-4,2);
            expect(db,30,cue,0,0);
            CHECK(!sqlite3_close(db));
            puts("{\"rollback_cases\":2,\"ordering_refusals\":2,\"host_write_preserved\":true,\"recovered\":2,\"reopened\":3,\"replay_writes\":0}");
            return 0;
        }
        if(rebuild){
            CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
            const char *faults[]={
                "UPDATE headers SET active=0 WHERE requested=20",
                "UPDATE headers SET t=10 WHERE requested=20",
                "INSERT INTO mn_ss_features VALUES(20,'a',0,1)"
            };
            for(size_t i=0;i<3;i++){
                CHECK(mn_ss_sql(db,"BEGIN") && mn_ss_sql(db,faults[i]));
                int before=sqlite3_total_changes(db);
                CHECK(mn_sensus_recover_receipts(db,20,&src)==MN_SS_REFUSED);
                CHECK(sqlite3_total_changes(db)==before);
                CHECK(mn_ss_sql(db,"ROLLBACK"));
            }
            CHECK(mn_sensus_recover_receipts(db,20,&src)==MN_SS_REBUILT);
            CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
            int before=sqlite3_total_changes(db);
            CHECK(mn_sensus_recover_receipts(db,20,&src)==MN_SS_VERIFIED);
            CHECK(sqlite3_total_changes(db)==before);
            CHECK(mn_ss_sql(db,"BEGIN; UPDATE mn_ss_obs SET v=7 WHERE t=20 AND pos=1"));
            CHECK(sqlite3_changes(db)==1);
            before=sqlite3_total_changes(db);
            CHECK(mn_sensus_recover_receipts(db,20,&src)==MN_SS_REFUSED);
            CHECK(sqlite3_total_changes(db)==before && mn_ss_sql(db,"ROLLBACK"));
            int conflict=99;
            CHECK(mn_sensus_recall_bound(db,20,cue,.75,.1,.75,&conflict,mn_sensus_frame_receipts,&src)==-4 && conflict==2);
            expect(db,10,cue,0,0);
            CHECK(!sqlite3_close(db));
            puts("{\"rebuilt\":1,\"verified_without_writes\":1,\"refused_without_writes\":4,\"earlier_match\":0,\"reopened_conflict\":2}");
            return 0;
        }
        src.row_capacity=2;
        CHECK(!mn_sensus_publish_bound(db,20,mn_sensus_frame_receipts,&src));
        src.row_capacity=3;
        CHECK(mn_sensus_publish_bound(db,20,mn_sensus_frame_receipts,&src));
        CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
        memset(rows,0,sizeof rows);
        memset(names,0,sizeof names);
        memset(features,0,sizeof features);
        memset(observations,0,sizeof observations);
        int status=99;
        CHECK(mn_sensus_recall_bound(db,20,cue,.75,.1,.75,&status,mn_sensus_frame_receipts,&src)==-4 && status==2);
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,mn_sensus_frame_receipts,&src)==0 && status==0);
        const char *faults[]={"UPDATE headers SET t=10","UPDATE headers SET active=0",
            "UPDATE headers SET n=2","UPDATE headers SET n='3'",
            "INSERT INTO headers VALUES(20,20,3,1)"};
        unsigned rejected=0;
        for(size_t i=0;i<sizeof faults/sizeof *faults;i++){
            CHECK(mn_ss_sql(db,"BEGIN") && mn_ss_sql(db,faults[i]));
            status=99;
            CHECK(mn_sensus_recall_bound(db,20,cue,.75,.1,.75,&status,mn_sensus_frame_receipts,&src)==-3 && status==99);
            CHECK(mn_ss_sql(db,"ROLLBACK"));
            rejected++;
        }
        CHECK(mn_sensus_recall_bound(db,20,cue,.75,.1,.75,&status,mn_sensus_frame_receipts,&src)==-4 && status==2);
        CHECK(!sqlite3_close(db));
        printf("{\"header_faults_rejected\":%u,\"short_buffer_blocked\":true,\"single_match\":0,\"three_object_conflict\":2,\"rollback_restored\":true}\n",rejected);
        return 0;
    }
    if(!strcmp(argv[1],"sensus_object_receipts")){
        ObjectSource src={0};
        src.features.obs.rows=in;
        src.features.obs.capacity=3;
        src.features.capacity=7;
        src.capacity=3;
        memset(in,0,sizeof in);
        CHECK(mn_ss_sql(db,"CREATE TABLE acquired(t,id,a,v,seen,c,pos);"
              "CREATE TABLE host_note(id INTEGER PRIMARY KEY);"
              "INSERT INTO acquired VALUES(10,'b',1,8,1,0.9,1),(10,'a',1,7,1,1,0),(10,'b',1,7,1,1,0);"
              "CREATE TABLE interned(t,id,pos,f); INSERT INTO interned VALUES"
              "(10,'b',3,4),(10,'a',2,3),(10,'a',1,2),(10,'b',0,1),"
              "(10,'a',0,1),(10,'b',2,3),(10,'b',1,2),(11,'b',3,9)"));
        CHECK(mn_ss_sql(db,"CREATE TABLE manifest(t,id,nf,no,eligible);"
              "INSERT INTO manifest VALUES(10,'b',4,2,1),(10,'a',3,1,1),(11,'c',1,1,1)"));
        CHECK(!mn_sensus_publish_bound(db,10,object_fixture,&src));
        src.capacity=sizeof src.names;
        const char *faults[]={
            "UPDATE manifest SET id='b'||char(0)||'x' WHERE id='b'",
            "UPDATE manifest SET id='a' WHERE id='b'",
            "UPDATE manifest SET nf=257 WHERE id='b'",
            "UPDATE manifest SET no=0 WHERE id='b'",
            "UPDATE manifest SET nf='4' WHERE id='b'",
            "UPDATE manifest SET eligible=0 WHERE id='b'",
            "DELETE FROM manifest WHERE id='b'",
            "INSERT INTO manifest VALUES(10,'c',1,1,1)"
        };
        size_t rejected=0;
        for(size_t i=0;i<sizeof faults/sizeof *faults;i++){
            CHECK(mn_ss_sql(db,"BEGIN") && mn_ss_sql(db,faults[i]));
            CHECK(!mn_sensus_publish_bound(db,10,object_fixture,&src));
            CHECK(!in[0].row.object_id && !in[1].row.object_id);
            check_tx(db,0,0);
            CHECK(mn_ss_sql(db,"ROLLBACK"));
            rejected++;
        }
        CHECK(mn_sensus_publish_bound(db,10,object_fixture,&src));
        CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
        memset(in,0,sizeof in);
        memset(src.names,0,sizeof src.names);
        memset(src.features.ids,0,sizeof src.features.ids);
        memset(src.features.obs.buf,0,sizeof src.features.obs.buf);
        int status=99;
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,object_fixture,&src)==-4 && status==2);
        CHECK(mn_ss_sql(db,"UPDATE manifest SET no=1 WHERE id='b'"));
        status=99;
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,object_fixture,&src)==-3 && status==99);
        CHECK(!sqlite3_close(db));
        printf("{\"invalid_manifests\":%u,\"short_buffer_rejected\":true,\"reopened_conflict\":2,\"count_change_blocked\":true}\n",(unsigned)rejected);
        return 0;
    }
    if(!strcmp(argv[1],"sensus_feature_receipts")){
        FeatureSource src={0};
        src.obs.rows=in;
        src.obs.capacity=3;
        src.capacity=6;
        in[0].items=in[1].items=NULL;
        in[0].row.features.ids=in[1].row.features.ids=NULL;
        CHECK(mn_ss_sql(db,"CREATE TABLE acquired(t,id,a,v,seen,c,pos);"
              "CREATE TABLE host_note(id INTEGER PRIMARY KEY);"
              "INSERT INTO acquired VALUES(10,'b',1,8,1,0.9,1),(10,'a',1,7,1,1,0),(10,'b',1,7,1,1,0);"
              "CREATE TABLE interned(t,id,pos,f); INSERT INTO interned VALUES"
              "(10,'b',3,4),(10,'a',2,3),(10,'a',1,2),(10,'b',0,1),"
              "(10,'a',0,1),(10,'b',2,3),(10,'b',1,2),(11,'b',3,9)"));
        CHECK(!mn_sensus_publish_bound(db,10,feature_fixture,&src));
        src.capacity=7;
        const char *faults[]={
            "UPDATE interned SET f=3 WHERE pos=3",
            "UPDATE interned SET pos=4 WHERE pos=3",
            "INSERT INTO interned VALUES(10,'c',0,1)",
            "UPDATE interned SET f='4' WHERE pos=3",
            "UPDATE interned SET f=4294967296 WHERE pos=3",
            "DELETE FROM interned WHERE pos=3",
            "UPDATE interned SET f=0 WHERE pos=0"
        };
        size_t rejected=0;
        for(size_t i=0;i<sizeof faults/sizeof *faults;i++){
            CHECK(mn_ss_sql(db,"BEGIN") && mn_ss_sql(db,faults[i]));
            CHECK(!mn_sensus_publish_bound(db,10,feature_fixture,&src));
            CHECK(!in[0].row.features.ids && !in[1].row.features.ids);
            check_tx(db,0,0);
            CHECK(mn_ss_sql(db,"ROLLBACK"));
            rejected++;
        }
        CHECK(mn_sensus_publish_bound(db,10,feature_fixture,&src));
        CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
        memset(src.ids,0,sizeof src.ids);
        memset(src.obs.buf,0,sizeof src.obs.buf);
        in[0].items=in[1].items=NULL;
        in[0].row.features.ids=in[1].row.features.ids=NULL;
        int status=99;
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,feature_fixture,&src)==-4 && status==2);
        CHECK(mn_ss_sql(db,"UPDATE interned SET f=5 WHERE t=10 AND pos=3"));
        status=99;
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,feature_fixture,&src)==-3 && status==99);
        CHECK(!sqlite3_close(db));
        printf("{\"invalid_sets_rejected\":%u,\"short_buffer_rejected\":true,\"reopened_conflict\":2,\"feature_change_blocked\":true}\n",(unsigned)rejected);
        return 0;
    }
    if(!strcmp(argv[1],"sensus_receipt_projection")){
        ReceiptBuffer src={0};
        src.rows=in;
        in[0].items=in[1].items=NULL;
        CHECK(mn_ss_sql(db,"CREATE TABLE acquired(t,id,a,v,seen,c,pos);"
              "CREATE TABLE host_note(id INTEGER PRIMARY KEY);"
              "INSERT INTO acquired VALUES(10,'b',1,8,1,0.9,1),(10,'a',1,7,1,1,0),"
              "(10,'b',1,7,1,1,0),(11,'a',1,9,1,1,0)"));
        src.capacity=2;
        CHECK(!mn_sensus_publish_bound(db,10,project_fixture,&src));
        src.capacity=3;
        const char *faults[]={
            "DELETE FROM acquired WHERE pos=1",
            "UPDATE acquired SET pos=2 WHERE pos=1",
            "UPDATE acquired SET pos='1' WHERE pos=1",
            "UPDATE acquired SET v='8' WHERE pos=1",
            "UPDATE acquired SET c=1.1 WHERE pos=1",
            "UPDATE acquired SET id='c' WHERE pos=1",
            "INSERT INTO acquired SELECT * FROM acquired WHERE pos=1"
        };
        size_t rejected=0;
        for(size_t i=0;i<sizeof faults/sizeof *faults;i++){
            CHECK(mn_ss_sql(db,"BEGIN") && mn_ss_sql(db,faults[i]));
            CHECK(!mn_sensus_publish_bound(db,10,project_fixture,&src));
            CHECK(!in[0].items && !in[1].items);
            check_tx(db,0,0);
            CHECK(mn_ss_sql(db,"ROLLBACK"));
            rejected++;
        }
        CHECK(mn_sensus_publish_bound(db,10,project_fixture,&src));
        CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
        memset(src.buf,0,sizeof src.buf);
        in[0].items=in[1].items=NULL;
        int status=99;
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,project_fixture,&src)==-4 && status==2);
        CHECK(mn_ss_sql(db,"UPDATE acquired SET v=7 WHERE pos=1"));
        status=99;
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,project_fixture,&src)==-3 && status==99);
        CHECK(!mn_sensus_publish_bound(db,12,project_fixture,&src));
        CHECK(!sqlite3_close(db));
        printf("{\"invalid_receipts_rejected\":%u,\"short_buffer_rejected\":true,\"reopened_conflict\":2,\"changed_source_blocked\":true}\n",(unsigned)rejected);
        return 0;
    }
    if(!strcmp(argv[1],"sensus_source_drift")){
        M3Observation alt[]={items[0],items[1]};
        alt[1].value=7;
        MnSensusInput changed[]={in[0],in[1]};
        changed[1].items=alt;
        DriftSource src={in,changed,0,0};
        CHECK(mn_ss_sql(db,"CREATE TABLE receipt(t INTEGER PRIMARY KEY,active INTEGER,v INTEGER);"
            "INSERT INTO receipt VALUES(10,1,8); CREATE TABLE host_note(id INTEGER PRIMARY KEY);"
            "CREATE TEMP TRIGGER drift AFTER INSERT ON main.mn_ss_frames BEGIN "
            "UPDATE receipt SET v=7 WHERE t=NEW.t; END;"
            "BEGIN IMMEDIATE; INSERT INTO host_note VALUES(42)"));
        CHECK(!mn_sensus_publish_bound(db,10,drift_source,&src));
        CHECK(src.reads==2 && src.last==7 && !sqlite3_get_autocommit(db));
        check_tx(db,1,0);
        CHECK(mn_ss_sql(db,"DROP TRIGGER temp.drift"));
        CHECK(mn_sensus_publish_bound(db,10,drift_source,&src));
        CHECK(src.reads==4 && src.last==8);
        CHECK(mn_ss_sql(db,"COMMIT"));
        CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
        check_tx(db,1,1);
        int status=99;
        CHECK(mn_ss_sql(db,"BEGIN; UPDATE receipt SET v=7"));
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,drift_source,&src)==-3);
        CHECK(status==99 && src.last==7);
        CHECK(mn_ss_sql(db,"ROLLBACK"));
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,drift_source,&src)==-4);
        CHECK(status==2 && src.last==8);
        CHECK(!sqlite3_close(db));
        puts("{\"active_drift_rejected\":true,\"partial_rows\":0,\"host_write_preserved\":true,\"retry_committed\":true,\"changed_recall_blocked\":true,\"restored_conflict\":2}");
        return 0;
    }
    if(!strcmp(argv[1],"sensus_revocation_race")){
        CHECK(mn_ss_sql(db,"PRAGMA journal_mode=WAL; CREATE TABLE receipt(t INTEGER PRIMARY KEY,active INTEGER);"
                           "INSERT INTO receipt VALUES(10,1); CREATE TABLE host_note(id INTEGER PRIMARY KEY)"));
        CHECK(!sqlite3_open(argv[2],&writer));
        ReceiptRace race={writer,in,0};
        CHECK(!mn_sensus_publish_bound(db,10,racing_source,&race));
        CHECK(race.revoked && sqlite3_get_autocommit(db));
        CHECK(!mn_sensus_publish_bound(db,10,receipt_fixture,in));
        check_tx(writer,0,0);
        CHECK(mn_ss_sql(writer,"UPDATE receipt SET active=1 WHERE t=10"));
        CHECK(mn_ss_sql(db,"CREATE TEMP TRIGGER revoke AFTER INSERT ON main.mn_ss_frames "
                           "BEGIN UPDATE receipt SET active=0 WHERE t=NEW.t; END"));
        CHECK(!mn_sensus_publish_bound(db,10,receipt_fixture,in));
        check_tx(writer,0,0);
        CHECK(mn_ss_sql(db,"DROP TRIGGER temp.revoke"));
        CHECK(mn_sensus_publish_bound(db,10,receipt_fixture,in));
        check_tx(writer,0,1);
        CHECK(!sqlite3_close(writer) && !sqlite3_close(db));
        CHECK(!sqlite3_open(argv[2],&db));
        int status=99;
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,receipt_fixture,in)==-4 && status==2);
        CHECK(!sqlite3_close(db));
        puts("{\"peer_revocation_blocked\":true,\"inactive_retry_blocked\":true,\"trigger_revocation_blocked\":true,\"partial_rows\":0,\"reopened_conflict\":2}");
        return 0;
    }
    if(!strcmp(argv[1],"sensus_bound_publish")){
        int status=99;
        CHECK(mn_ss_sql(db,"CREATE TABLE receipt(t INTEGER PRIMARY KEY,active INTEGER);"
                           "CREATE TABLE host_note(id INTEGER PRIMARY KEY)"));
        CHECK(!mn_sensus_publish_bound(db,10,receipt_fixture,in));
        CHECK(mn_ss_sql(db,"INSERT INTO receipt VALUES(10,0)"));
        CHECK(!mn_sensus_publish_bound(db,10,receipt_fixture,in));
        CHECK(mn_ss_sql(db,"UPDATE receipt SET active=1; PRAGMA read_uncommitted=ON"));
        CHECK(!mn_sensus_publish_bound(db,10,receipt_fixture,in));
        CHECK(mn_ss_sql(db,"PRAGMA read_uncommitted=OFF"));
        check_tx(db,0,0);
        CHECK(mn_ss_sql(db,"BEGIN IMMEDIATE"));
        CHECK(mn_sensus_publish_bound(db,10,receipt_fixture,in));
        check_tx(db,0,1);
        CHECK(mn_ss_sql(db,"ROLLBACK"));
        check_tx(db,0,0);
        CHECK(mn_sensus_publish_bound(db,10,receipt_fixture,in));
        CHECK(!sqlite3_close(db) && !sqlite3_open(argv[2],&db));
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,receipt_fixture,in)==-4 && status==2);
        CHECK(mn_ss_sql(db,"UPDATE receipt SET active=0"));
        status=99;
        CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&status,receipt_fixture,in)==-3 && status==99);
        CHECK(!sqlite3_close(db));
        puts("{\"publication_refusals\":3,\"host_rollback\":true,\"same_tick_retry\":true,\"reopened_conflict\":2,\"revoked_recall_blocked\":true}");
        return 0;
    }
    if(!strcmp(argv[1],"wal_intact")){
        expect(db,10,cue,-4,2);
        expect(db,20,cue,1,0);
        CHECK(!mn_sensus_publish(db,20,in,2));
        expect(db,20,cue,1,0);
        CHECK(!sqlite3_close(db));
        return 0;
    }
    int tail=!strcmp(argv[1],"sensus_wal_tail");
    if(tail || !strcmp(argv[1],"sensus_wal_crash")){
        CHECK(mn_ss_sql(db,"CREATE TABLE host_note(id INTEGER PRIMARY KEY);"
                           "PRAGMA journal_mode=WAL; PRAGMA wal_autocheckpoint=0"));
        CHECK(mn_sensus_publish(db,10,in,2));
        CHECK(mn_ss_sql(db,"BEGIN IMMEDIATE"));
        in[1].count=1;
        CHECK(mn_sensus_publish(db,20,in,2));
        expect(db,20,cue,1,0);
        if(tail){
            CHECK(mn_ss_sql(db,"COMMIT"));
            _Exit(49);
        }
        CHECK(!sqlite3_db_cacheflush(db));
        _Exit(48);
    }
    if(!strcmp(argv[1],"wal_base")){
        check_tx(db,0,0);
        CHECK(!sqlite3_close(db));
        return 0;
    }
    if(!strcmp(argv[1],"wal_resume")){
        check_tx(db,0,1);
        expect(db,10,cue,-4,2);
        expect(db,20,cue,-3,99);
        /* Retry with conflicting evidence instead of the abandoned clear frame. */
        CHECK(mn_sensus_publish(db,20,in,2));
        CHECK(!sqlite3_close(db));
        CHECK(!sqlite3_open(argv[2],&db));
        expect(db,10,cue,-4,2);
        expect(db,20,cue,-4,2);
        CHECK(!sqlite3_close(db));
        puts("{\"committed_recovered\":1,\"pending_absent\":true,\"retry_conflict\":2}");
        return 0;
    }
    if(!strcmp(argv[1],"sensus_stale_writer")){
        CHECK(mn_ss_sql(db,"PRAGMA journal_mode=WAL"));
        CHECK(mn_sensus_publish(db,10,in,2));
        CHECK(!sqlite3_open(argv[2],&writer));
        CHECK(mn_ss_sql(db,"BEGIN"));
        expect(db,10,cue,-4,2);
        in[1].count=1;
        CHECK(mn_sensus_publish(writer,20,in,2));
        expect(writer,20,cue,1,0);
        in[1].count=2;
        int before=sqlite3_total_changes(db);
        CHECK(!mn_sensus_publish(db,30,in,2));
        CHECK(!sqlite3_get_autocommit(db) && sqlite3_total_changes(db)==before);
        expect(db,10,cue,-4,2);
        expect(db,20,cue,-3,99);
        expect(writer,30,cue,-3,99);
        CHECK(mn_ss_sql(db,"ROLLBACK; BEGIN IMMEDIATE"));
        expect(db,20,cue,1,0);
        /* A fresh writer still cannot replace the peer's clear result. */
        CHECK(!mn_sensus_publish(db,20,in,2));
        expect(db,20,cue,1,0);
        CHECK(mn_sensus_publish(db,30,in,2));
        expect(db,30,cue,-4,2);
        expect(writer,30,cue,-3,99);
        CHECK(mn_ss_sql(db,"COMMIT"));
        expect(writer,30,cue,-4,2);
        CHECK(!sqlite3_close(writer) && !sqlite3_close(db));
        CHECK(!sqlite3_open(argv[2],&db));
        expect(db,10,cue,-4,2);
        expect(db,20,cue,1,0);
        expect(db,30,cue,-4,2);
        CHECK(!sqlite3_close(db));
        puts("{\"stale_write_changes\":0,\"snapshot_preserved\":true,\"peer_overwrite_rejected\":true,\"fresh_retry_committed\":true,\"reopened_frames\":3}");
        return 0;
    }
    if(!strcmp(argv[1],"sensus_busy_release")){
        sqlite3 *peer=NULL;
        CHECK(mn_ss_sql(db,"PRAGMA journal_mode=DELETE; CREATE TABLE host_note(id INTEGER PRIMARY KEY)"));
        CHECK(!sqlite3_open(argv[2],&peer));
        for(int reserved=0;reserved<=1;reserved++){
            CHECK(mn_ss_sql(peer,reserved?"BEGIN IMMEDIATE":"BEGIN"));
            check_tx(peer,0,0);
            int before=sqlite3_total_changes(db);
            CHECK(!mn_sensus_publish(db,10,in,2));
            /* A reader blocks commit after all 13 inserts, a writer blocks the first. */
            CHECK(sqlite3_total_changes(db)-before==(reserved?0:13));
            CHECK(sqlite3_get_autocommit(db));
            check_tx(db,0,0);
            check_tx(peer,0,0);
            CHECK(mn_ss_sql(peer,"ROLLBACK"));
        }
        CHECK(mn_sensus_publish(db,10,in,2));
        check_tx(peer,0,1);
        CHECK(!sqlite3_close(peer) && !sqlite3_close(db));
        CHECK(!sqlite3_open(argv[2],&db));
        expect(db,10,cue,-4,2);
        CHECK(!sqlite3_close(db));
        puts("{\"reader_blocked_inserts_rolled_back\":13,\"writer_blocked_inserts\":0,\"transactions_left_open\":0,\"same_tick_retry\":true,\"reopened_conflict\":2}");
        return 0;
    }
    if(!strcmp(argv[1],"sensus_nested_recovery")){
        CHECK(mn_ss_sql(db,"CREATE TABLE host_note(id INTEGER PRIMARY KEY)"));
        for(int commit=0;commit<=1;commit++){
            CHECK(!sqlite3_open(argv[2],&writer));
            CHECK(mn_ss_sql(db,"BEGIN IMMEDIATE; INSERT INTO host_note VALUES(42);"
                "CREATE TEMP TRIGGER change_value AFTER INSERT ON main.mn_ss_obs "
                "WHEN NEW.pos=1 BEGIN UPDATE mn_ss_obs SET v=7 WHERE t=NEW.t AND pos=1; END"));
            CHECK(!mn_sensus_publish(db,10,in,2));
            check_tx(db,1,0);
            check_tx(writer,0,0);
            CHECK(mn_ss_sql(db,"DROP TRIGGER temp.change_value"));
            CHECK(mn_sensus_publish(db,10,in,2));
            check_tx(db,1,1);
            expect(db,10,cue,-4,2);
            check_tx(writer,0,0);
            CHECK(mn_ss_sql(db,commit?"COMMIT":"ROLLBACK"));
            check_tx(writer,commit,commit);
            CHECK(!sqlite3_close(writer) && !sqlite3_close(db));
            CHECK(!sqlite3_open(argv[2],&db));
            check_tx(db,commit,commit);
            expect(db,10,cue,commit?-4:-3,commit?2:99);
        }
        CHECK(!sqlite3_close(db));
        puts("{\"host_writes_preserved\":2,\"premature_visibility\":0,\"same_tick_retries\":2,\"rollback_empty\":true,\"committed_conflict\":2}");
        return 0;
    }
    int after=!strcmp(argv[1],"sensus_after_delete");
    if(after || !strcmp(argv[1],"sensus_skipped_observation")){
        const char *edits[]={
            "DELETE FROM mn_ss_obs WHERE t=NEW.t AND id='b' AND pos=1",
            "UPDATE mn_ss_obs SET v=7 WHERE t=NEW.t AND id='b' AND pos=1",
            "UPDATE mn_ss_objects SET nf=2 WHERE t=NEW.t AND id='a'"
        };
        const char *targets[]={"mn_ss_obs","mn_ss_features","mn_ss_objects"};
        for(int i=0;i<3;i++){
            char sql[256];
            sqlite3_stmt *q=NULL;
            int tick=10+i;
            if(after)snprintf(sql,sizeof sql,"CREATE TEMP TRIGGER skip_row AFTER INSERT ON main.mn_ss_obs "
                     "WHEN NEW.id='b' AND NEW.pos=1 BEGIN %s; END",edits[i]);
            else snprintf(sql,sizeof sql,"CREATE TEMP TRIGGER skip_row BEFORE INSERT ON main.%s "
                     "WHEN NEW.id='b'%s BEGIN SELECT RAISE(IGNORE); END",
                     targets[i],i==2?"":" AND NEW.pos=1");
            CHECK(mn_ss_sql(db,sql));
            CHECK(!mn_sensus_publish(db,tick,in,2));
            CHECK(!sqlite3_prepare_v2(db,"SELECT 1 FROM main.mn_ss_frames WHERE t=?1 "
                  "UNION ALL SELECT 1 FROM main.mn_ss_objects WHERE t=?1 "
                  "UNION ALL SELECT 1 FROM main.mn_ss_features WHERE t=?1 "
                  "UNION ALL SELECT 1 FROM main.mn_ss_obs WHERE t=?1",-1,&q,NULL));
            CHECK(!sqlite3_bind_int64(q,1,tick) && sqlite3_step(q)==SQLITE_DONE);
            CHECK(!sqlite3_finalize(q));
            CHECK(mn_ss_sql(db,"DROP TRIGGER temp.skip_row"));
            CHECK(mn_sensus_publish(db,tick,in,2));
        }
        CHECK(!sqlite3_close(db));
        CHECK(!sqlite3_open(argv[2],&db));
        for(int t=10;t<13;t++)expect(db,t,cue,-4,2);
        CHECK(!sqlite3_close(db));
        if(after)puts("{\"deletion_rejected\":1,\"value_edit_rejected\":1,\"metadata_edit_rejected\":1,\"partial_rows\":0,\"same_tick_retries\":3,\"reopened_vetoes\":3}");
        else puts("{\"skips_rejected\":3,\"partial_rows\":0,\"same_tick_retries\":3,\"reopened_vetoes\":3}");
        return 0;
    }
    if(!strcmp(argv[1],"sensus_dirty_frame")){
        int flags=SQLITE_OPEN_READWRITE|SQLITE_OPEN_SHAREDCACHE;
        CHECK(!sqlite3_close(db));
        CHECK(!sqlite3_open_v2(argv[2],&db,flags,NULL));
        CHECK(!sqlite3_open_v2(argv[2],&writer,flags,NULL));
        for(int edit=0;edit<2;edit++){
            sqlite3_stmt *q=NULL;
            int plain=99,bound=99;
            if(edit)CHECK(mn_sensus_publish(writer,10,in,2));
            CHECK(mn_ss_sql(writer,"BEGIN IMMEDIATE"));
            if(edit)CHECK(mn_ss_sql(writer,"UPDATE main.mn_ss_obs SET v=7 WHERE id='b' AND pos=1"));
            else CHECK(mn_sensus_publish(writer,10,in,2));
            CHECK(mn_ss_sql(db,"PRAGMA read_uncommitted=ON"));
            CHECK(!sqlite3_prepare_v2(db,"SELECT v FROM main.mn_ss_obs WHERE t=10 AND id='b' AND pos=1",-1,&q,NULL));
            CHECK(sqlite3_step(q)==SQLITE_ROW && sqlite3_column_int(q,0)==(edit?7:8));
            CHECK(!sqlite3_finalize(q));
            int a=mn_sensus_recall(db,10,cue,.75,.1,.75,&plain);
            int b=mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&bound,fixture_source,in);
            if(a!=-3 || b!=-3)fprintf(stderr,"edit=%d plain=%d/%d bound=%d/%d\n",edit,a,plain,b,bound);
            CHECK(a==-3 && b==-3 && plain==99 && bound==99);
            CHECK(mn_ss_sql(writer,"ROLLBACK"));
            CHECK(mn_ss_sql(db,"PRAGMA read_uncommitted=OFF"));
            expect(db,10,cue,edit?-4:-3,edit?2:99);
            if(edit)CHECK(mn_sensus_recall_bound(db,10,cue,.75,.1,.75,&bound,fixture_source,in)==-4 && bound==2);
        }
        CHECK(!sqlite3_close(writer) && !sqlite3_close(db));
        puts("{\"dirty_values_visible\":2,\"recalls_blocked\":4,\"rollback_absent\":true,\"restored_conflict\":2}");
        return 0;
    }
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
