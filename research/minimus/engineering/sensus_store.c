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

static void execute(sqlite3 *db,const char *sql){
    sqlite3_stmt *q=NULL;
    CHECK(!sqlite3_prepare_v2(db,sql,-1,&q,NULL));
    CHECK(sqlite3_step(q)==SQLITE_DONE && !sqlite3_finalize(q));
}
static int read_rows(sqlite3 *db,const char *sql,const char *id,
                     M3EvidenceBuffer *buf,M3ObjectEvidence *out){
    sqlite3_stmt *q=NULL;
    CHECK(!sqlite3_prepare_v2(db,sql,-1,&q,NULL));
    int result=mn_sensus_read_observations(q,id,buf,out);
    CHECK(!sqlite3_finalize(q));
    return result;
}
int main(int argc,char **argv){
    CHECK(argc==3);
    sqlite3 *db=NULL;
    CHECK(!sqlite3_open(argv[2],&db));
    execute(db,"CREATE TABLE observations(owner,attr,val,seen,confidence)");
    execute(db,"INSERT INTO observations VALUES ('a',1,7,1,1),('b',1,7,1,.8),"
               "('a',1,7,1,.8),('b',1,8,1,.9)");
    const uint32_t ids[]={1,2,3,4};
    M3FeatureSet cue={ids,4}, partial={ids,3};
    M3IdentityRow rows[]={{"a",cue,1},{"b",partial,1}};
    M3EvidenceBuffer buffers[2];
    M3ObjectEvidence records[2];
    const char *a="SELECT * FROM observations WHERE owner='a'";
    const char *b="SELECT * FROM observations WHERE owner='b' ORDER BY rowid DESC";
    int status=-1;
    for(int pass=0;pass<2;pass++){
        CHECK(!read_rows(db,b,"b",buffers,records));
        CHECK(!read_rows(db,a,"a",buffers+1,records+1));
        CHECK(!sqlite3_close(db));
        rows[0].features=cue;rows[1].features=partial;
        CHECK(m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status)==0 && status==0);
        rows[0].features=partial;rows[1].features=cue;
        CHECK(m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status)==-4 && status==2);
        CHECK(!sqlite3_open(argv[2],&db));
    }
    CHECK(read_rows(db,"SELECT * FROM observations ORDER BY rowid","a",buffers,records)==-3);
    CHECK(read_rows(db,"SELECT * FROM observations WHERE 0","b",buffers,records)==-3);
    CHECK(m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status)==-4 && status==2);
    if(!strcmp(argv[1],"sensus_batch")){
        const char *ordered="SELECT * FROM observations ORDER BY owner COLLATE BINARY,rowid";
        const char *queries[]={ordered,ordered,b,a,
            "SELECT * FROM observations ORDER BY owner DESC",
            "SELECT * FROM observations ORDER BY rowid",
            "SELECT * FROM observations UNION ALL SELECT 'c',1,7,1,1",
            "SELECT * FROM observations WHERE owner='a' UNION ALL SELECT 'b',1,7,1,1.5",
            "SELECT 'a',1,7,1,1 UNION ALL SELECT 'b',1,abs(-9223372036854775808),1,1",
            a,ordered,ordered,ordered};
        const int expected[]={-4,0,-3,-3,-3,-3,-3,-3,-3,0,-3,-2,-1};
        const unsigned total=sizeof expected/sizeof expected[0];
        for(unsigned i=0;i<total;i++){
            sqlite3_stmt *q=NULL;
            CHECK(!sqlite3_prepare_v2(db,queries[i],-1,&q,NULL));
            rows[0].features=i==0 || i==12 ? partial : cue;
            rows[1].features=i==0 || i==11 ? cue : partial;
            const uint32_t other[]={8,9};
            if(i==12)rows[0].features=rows[1].features=(M3FeatureSet){other,2};
            rows[1].eligible=i!=9 && i!=10;
            status=99;
            int rc=mn_sensus_match_snapshot(q,cue,rows,2,.9,.1,.75,&status);
            if(rc!=expected[i])fprintf(stderr,"case %u got %d\n",i,rc);
            CHECK(rc==expected[i]);
            CHECK(status==(rc==-4 ? 2 : rc>=0 ? 0 : 99));
            CHECK(sqlite3_finalize(q)==(i==8 ? 1 : 0));
        }
        printf("{\"scenarios\":%u,\"invalid_rejected\":8,\"clear\":2,\"veto\":1,\"ambiguous\":1,\"novel\":1}\n",total);
    }else if(!strcmp(argv[1],"sensus_interrupt")){
        sqlite3_stmt *q=NULL;
        const char *sql="SELECT 'b',1,7,1,1 UNION ALL SELECT 'b',1,abs(-9223372036854775808),1,1";
        CHECK(!sqlite3_prepare_v2(db,sql,-1,&q,NULL));
        CHECK(sqlite3_step(q)==SQLITE_ROW && sqlite3_step(q)==1);
        CHECK(sqlite3_reset(q)==1);
        CHECK(mn_sensus_read_observations(q,"b",buffers,records)==-3);
        CHECK(sqlite3_finalize(q)==1);
        CHECK(m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status)==-4 && status==2);
        CHECK(!read_rows(db,b,"b",buffers,records));
        CHECK(m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status)==-4 && status==2);
        puts("{\"late_error_rejected\":1,\"veto_preserved\":1,\"retry\":1}");
    }else if(!strcmp(argv[1],"sensus_partial")){
        const char *queries[]={
            "SELECT * FROM observations WHERE owner='b' ORDER BY rowid",
            "SELECT * FROM observations WHERE owner='b' ORDER BY rowid DESC"
        };
        unsigned accepted=0, lost=0;
        for(unsigned i=0;i<2;i++){
            sqlite3_stmt *q=NULL;
            CHECK(!sqlite3_prepare_v2(db,queries[i],-1,&q,NULL));
            CHECK(sqlite3_step(q)==SQLITE_ROW);
            int rc=mn_sensus_read_observations(q,"b",buffers,records);
            CHECK(rc==-3 || rc==0);
            accepted+=rc==0;
            int match=m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status);
            lost+=match==1 && status==0;
            if(rc==-3){
                CHECK(match==-4 && status==2);
                CHECK(sqlite3_stmt_busy(q) && sqlite3_column_int(q,2)==(i?8:7));
            }
            CHECK(!sqlite3_reset(q));
            CHECK(!mn_sensus_read_observations(q,"b",buffers,records));
            CHECK(m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status)==-4 && status==2);
            CHECK(!sqlite3_finalize(q));
        }
        if(accepted)fprintf(stderr,"accepted %u partial reads, lost %u vetoes\n",accepted,lost);
        CHECK(!accepted && !lost);
        puts("{\"partial_rejected\":2,\"vetoes_lost\":0,\"reset_retries\":2}");
    }else if(!strcmp(argv[1],"sensus_schema")){
        sqlite3_stmt *q=NULL;
        const char *query="SELECT * FROM observations WHERE owner='b'";
        CHECK(!sqlite3_prepare_v2(db,query,-1,&q,NULL));
        CHECK(sqlite3_column_count(q)==5);
        execute(db,"BEGIN");
        execute(db,"ALTER TABLE observations ADD COLUMN excluded INTEGER DEFAULT 0");
        execute(db,"DELETE FROM observations WHERE owner='b' AND val=8");
        int rc=mn_sensus_read_observations(q,"b",buffers,records);
        CHECK(sqlite3_column_count(q)==6);
        int match=m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status);
        if(rc!=-3)fprintf(stderr,"changed projection rc=%d match=%d status=%d\n",rc,match,status);
        CHECK(rc==-3 && match==-4 && status==2);
        CHECK(!sqlite3_finalize(q));
        execute(db,"ROLLBACK");
        CHECK(!read_rows(db,query,"b",buffers,records));
        CHECK(m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status)==-4 && status==2);
        puts("{\"changed_projection_rejected\":1,\"prior_veto_preserved\":1,\"rollback_retry\":1}");
    }else if(!strcmp(argv[1],"sensus_limit")){
        const char *sql="WITH RECURSIVE seq(i) AS (VALUES(1) UNION ALL "
                        "SELECT i+1 FROM seq WHERE i<257) "
                        "SELECT 'b',1,CASE WHEN i=256 THEN 8 ELSE 7 END,1,1 FROM seq";
        char bounded[256];
        snprintf(bounded,sizeof bounded,"%s WHERE i<=256",sql);
        CHECK(!read_rows(db,bounded,"b",buffers,records));
        CHECK(records[0].evidence.groups[0].count==M3_OBSERVATION_LIMIT);
        CHECK(m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status)==-4 && status==2);
        CHECK(read_rows(db,sql,"b",buffers,records)==-3);
        CHECK(m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status)==-4 && status==2);
        puts("{\"at_limit\":256,\"overflow_rejected\":1,\"prior_veto_preserved\":1}");
    }else if(!strcmp(argv[1],"sensus_types")){
        const char *bad[]={"1,1,1,'0.8'","1,1,4294967297,1","1,4294967297,1,1",
                           "1.5,1,1,1","1,1,1,NULL","1,1,1,1.01"};
        for(size_t i=0;i<sizeof bad/sizeof bad[0];i++){
            char sql[128];
            snprintf(sql,sizeof sql,"SELECT 'b',%s",bad[i]);
            CHECK(read_rows(db,sql,"b",buffers,records)==-3);
        }
        CHECK(m3_match_by_id(cue,rows,2,.75,.1,records,2,.75,&status)==-4 && status==2);
        puts("{\"rejected\":6,\"prior_veto_preserved\":1}");
    }else puts("{\"clear\":2,\"vetoes\":2,\"rejected_queries\":2,\"prior_veto_preserved\":1}");
    CHECK(!sqlite3_close(db));
    return 0;
}
