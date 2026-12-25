/* Standalone adapter for the host's actual detail step and MN-N02 ranker. */
#include <stdio.h>
#include <string.h>
#include <math.h>
#include "../m3/mn_reconstruct.c"
#ifdef PROBE_SQLITE_ABI
/* Runtime-only Linux images without development headers. */
typedef struct sqlite3 sqlite3;
typedef struct sqlite3_stmt sqlite3_stmt;
typedef struct sqlite3_str sqlite3_str;
typedef long long sqlite3_int64;
#define SQLITE_OK 0
#define SQLITE_ROW 100
#define SQLITE_DONE 101
#define SQLITE_INTEGER 1
#define SQLITE_TEXT 3
#define SQLITE_NULL 5
int sqlite3_open(const char*,sqlite3**);
int sqlite3_close(sqlite3*);
int sqlite3_prepare_v2(sqlite3*,const char*,int,sqlite3_stmt**,const char**);
int sqlite3_step(sqlite3_stmt*);
int sqlite3_finalize(sqlite3_stmt*);
int sqlite3_column_int(sqlite3_stmt*,int);
sqlite3_int64 sqlite3_column_int64(sqlite3_stmt*,int);
int sqlite3_column_type(sqlite3_stmt*,int);
int sqlite3_column_bytes(sqlite3_stmt*,int);
const unsigned char *sqlite3_column_text(sqlite3_stmt*,int);
int sqlite3_bind_text(sqlite3_stmt*,int,const char*,int,void(*)(void*));
sqlite3_str *sqlite3_str_new(sqlite3*);
void sqlite3_str_appendf(sqlite3_str*,const char*,...);
void sqlite3_str_appendchar(sqlite3_str*,int,char);
void sqlite3_str_appendall(sqlite3_str*,const char*);
char *sqlite3_str_finish(sqlite3_str*);
void sqlite3_free(void*);
#else
#include <sqlite3.h>
#endif
#define TEXT(i,s) (sqlite3_bind_text(q,i,s,-1,NULL)==SQLITE_OK)
#define col_text(q,i) ((const char*)sqlite3_column_text(q,i))
int mn_p6_detail(double,double,double,double,double,int,int,int,int,double*);
#include "detail_step.inc"
#define CHECK(e) do { if (!(e)) {fprintf(stderr,"failed line %d: %s\n",__LINE__,#e);exit(1);} } while (0)
#define ORIGIN "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
#define EP(slot,flag) ",\"episode_time\":{\"slot\":" slot ",\"allow_generalization\":" flag ",\"origin_sha256\":\"" ORIGIN "\"}"
#define TWO "{\"detail_metrics\":[{\"omission_cause\":0},{\"omission_cause\":0}]"
static const double ctx[]={1.,1.,1.};

static void replay(sqlite3 *db, MnTrace *trace, unsigned step) {
    const double quality[]={.7,.7,.7};
    MnInput in[]={{"detail-0",0,1,1,{1,1,1,1,1,1,1}},
                  {"detail-1",0,1,1,{1,1,0,0,0,1,1}}};
    MnOutput out[2];
    uint32_t selected[2],count,capacity=step<2?1:2;
    double confidence;
    int vivid,flags;
    char p4[512], *audit=NULL;
    MnTrace next;
    for(unsigned k=0;k<2;++k){
        in[k].v[1]=trace->detail[k][0];
        in[k].v[6]=trace->detail[k][1];
        in[k].v[5]=trace->detail[k][2];
    }
    CHECK(!mn_rank(in,2,quality,1,capacity,.5,out,selected,&count,&confidence,&vivid,&flags));
    CHECK(count==capacity && selected[0]==0 && out[1].cause==(capacity==1?1u:0u));
    int n=snprintf(p4,sizeof p4,"{\"detail_metrics\":[{\"omission_cause\":%u},{\"omission_cause\":%u}]" EP("1","1") "}",out[0].cause,out[1].cause);
    CHECK(n>0 && (size_t)n<sizeof p4);
    CHECK(mn_detail_step(db,p4,trace,ctx,&next,&audit) && audit);
    sqlite3_free(audit);
    CHECK(next.episode_slot==1 && !strcmp(next.episode_origin,ORIGIN));
    CHECK(fabs(next.detail[1][0]-(step==0?.88:.76))<1e-12);
    CHECK(next.detail[1][1]==1. && next.detail[1][2]==1.);
    CHECK(next.detail[0][0]==1.);
    *trace=next;
}

int main(int argc,char **argv){
    sqlite3 *db=NULL;
    MnTrace state={0};
    CHECK(argc==2 && !sqlite3_open(":memory:",&db));
    for(int i=0;i<MN_DETAIL_MAX;++i)for(int j=0;j<3;++j)state.detail[i][j]=1.;
    if(!strcmp(argv[1],"resume")){
        CHECK(scanf("%la %la %la %d %64s",&state.detail[1][0],&state.detail[1][1],&state.detail[1][2],
                    &state.episode_slot,state.episode_origin)==5);
    }else{
        replay(db,&state,0);
        replay(db,&state,1);
    }
    if(!strcmp(argv[1],"pause")){
        printf("%a %a %a %d %s\n",state.detail[1][0],state.detail[1][1],state.detail[1][2],state.episode_slot,state.episode_origin);
    }else{
        replay(db,&state,2);
        replay(db,&state,3);
        double retained=state.detail[1][1];
        MnTrace plain={0}, ordinary;
        char *plain_audit=NULL;
        CHECK(mn_detail_step(db,TWO "}",&plain,ctx,&ordinary,&plain_audit));
        sqlite3_free(plain_audit);
        const char *bad[]={TWO EP("1","true") "}",TWO EP("true","1") "}",
            TWO ",\"episode_time\":null}",TWO EP("1","4294967297") "}",TWO "}",TWO EP("4294967297","1") "}",TWO EP("1","2") "}",
            TWO EP("1","\"1\"") "}",TWO EP("1","0.5") "}",
            "{\"detail_metrics\":[{\"omission_cause\":0},{\"omission_cause\":4294967296}]" EP("1","1") "}"};
        unsigned accepted=0;
        for(size_t i=0;i<sizeof bad/sizeof bad[0];++i){
            MnTrace next;char *audit=NULL;
            if(mn_detail_step(db,bad[i],&state,ctx,&next,&audit)){
                fprintf(stderr,"accepted malformed case %u\n",(unsigned)i);++accepted;
            }
            sqlite3_free(audit);
        }
        CHECK(!accepted);
        state.detail[1][1]=.3;
        for(int enabled=0;enabled<2;++enabled){
            char *audit=NULL;MnTrace next;
            CHECK(mn_detail_step(db,enabled?TWO EP("1","1") "}":TWO EP("1","0") "}",&state,ctx,&next,&audit));
            CHECK(next.episode_broad==enabled);
            sqlite3_free(audit);
        }
        printf("{\"temporal_confidence\":%.2f,\"association\":%.2f,\"accessibility\":%.2f,\"malformed_rejected\":10,\"flag_controls\":2}\n",retained,state.detail[1][2],state.detail[1][0]);
    }
    CHECK(!sqlite3_close(db));
    return 0;
}
