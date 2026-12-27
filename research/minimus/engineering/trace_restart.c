/* On-disk synthetic policy history, using the host's actual trace loader. */
#include <stdio.h>
#include <stdlib.h>
#include <limits.h>
#include <math.h>
#include <string.h>
#include <openssl/sha.h>
#include "sqlite_probe.inc"
#ifdef PROBE_SQLITE_ABI
#define SQLITE_FLOAT 2
char *sqlite3_mprintf(const char*,...);
double sqlite3_column_double(sqlite3_stmt*,int);
int sqlite3_exec(sqlite3*,const char*,int(*)(void*,int,char**,char**),void*,char**);
#endif
#define PREFIX "fixture:"
#define CHECK(e) do { if (!(e)) {fprintf(stderr,"failed line %d: %s\n",__LINE__,#e);exit(1);} } while (0)
static void hex_digest(const unsigned char *p,size_t n,char out[65]){
    unsigned char d[32];
    CHECK(SHA256(p,n,d));
    for(int i=0;i<32;i++)sprintf(out+2*i,"%02x",d[i]);
}
#include "../m3/mn_reconsolidation.c"
#include "trace.inc"
#define FP "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
static void sql(sqlite3 *db,const char *s){
    CHECK(s && sqlite3_exec(db,s,NULL,NULL,NULL)==SQLITE_OK);
}
static void advance(sqlite3 *db,int v){
    MnTrace old,next,loaded;
    double ctx[3]={1.,1.,1.},quality[3],drive;
    char cand[65],digest[65],base[65],seal[65],*audit=NULL;
    const char *p5="{\"finalized_text\":\"I recall the garden.\"}";
    CHECK(mn_trace_load(db,"m",FP,&old) && old.version==v-1);
    char *p4=sqlite3_mprintf("{\"memory_id\":\"m\",\"protected_fingerprint\":\"" FP
        "\",\"detail_metrics\":[{\"omission_cause\":0},{\"omission_cause\":%d}]}",v<=2?1:0);
    CHECK(p4 && mn_detail_step(db,p4,&old,ctx,&next,&audit));
    hex_digest((const unsigned char*)p4,strlen(p4),cand);
    hex_digest((const unsigned char*)p5,strlen(p5),digest);
    CHECK(mn_strengthen(old.quality,.5,quality,&drive));
    CHECK(mn_trace_hash(FP,old.hash,cand,v,quality,base) && mn_detail_seal(base,audit,seal));
    char *stmt=sqlite3_mprintf(
      "BEGIN; INSERT INTO policy_decisions VALUES(%d,json_object('mnemosyne_p4',json(%Q),"
      "'mnemosyne_p5',json(%Q),'mnemosyne_p6',json_object('version',%d,'parent',%Q,"
      "'successor',%Q,'candidate_sha256',%Q,'goal_relevance',0.5,"
      "'quality',json_array(%!.17g,%!.17g,%!.17g),'detail_state',json(%Q))));"
      "INSERT INTO thoughts VALUES(%d,'neural_policy:%d','I recall the garden.');"
      "INSERT INTO meta VALUES('" PREFIX "thought:%d',json_object('content',json_array(null,"
      "json_object('text','I recall the garden.','mode','recollection',"
      "'source_refs',json_array('m','e',%Q,%Q,%Q))))); COMMIT;",
      v,p4,p5,v,old.hash,seal,cand,quality[0],quality[1],quality[2],audit,v,v,v,cand,digest,seal);
    sql(db,stmt);
    sqlite3_free(stmt);sqlite3_free(audit);sqlite3_free(p4);
    CHECK(mn_trace_load(db,"m",FP,&loaded) && loaded.version==v);
    CHECK(!strcmp(loaded.hash,seal) && !memcmp(loaded.detail,next.detail,sizeof next.detail));
    CHECK(fabs(loaded.detail[1][0]-(v==1?.88:.76))<1e-12);
}
int main(int argc,char **argv){
    sqlite3 *db=NULL;
    MnTrace t;
    CHECK(argc==3 && !sqlite3_open(argv[2],&db));
    if(strcmp(argv[1],"resume")){
        sql(db,"CREATE TABLE policy_decisions(id INTEGER PRIMARY KEY,state_pressure_json TEXT);"
               "CREATE TABLE thoughts(id INTEGER PRIMARY KEY,generated_by TEXT,text TEXT);"
               "CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);");
        advance(db,1);advance(db,2);
    }
    if(strcmp(argv[1],"pause")){
        advance(db,3);advance(db,4);
        const char *bad[]={
            "DELETE FROM meta WHERE key='fixture:thought:2'",
            "DELETE FROM policy_decisions WHERE id=4",
            "UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.mnemosyne_p6.version',4.5) WHERE id=4",
            "UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.mnemosyne_p6.goal_relevance','0.5junk') WHERE id=4",
            "UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.mnemosyne_p6.quality[0]',CAST(json_extract(state_pressure_json,'$.mnemosyne_p6.quality[0]') AS TEXT)) WHERE id=4"
        };
        int accepted=0;
        for(unsigned i=0;i<sizeof bad/sizeof bad[0];++i){
            sql(db,"SAVEPOINT damage");sql(db,bad[i]);
            if(mn_trace_load(db,"m",FP,&t)){fprintf(stderr,"accepted %u\n",i);++accepted;}
            sql(db,"ROLLBACK TO damage; RELEASE damage");
            CHECK(mn_trace_load(db,"m",FP,&t) && t.version==4);
        }
        CHECK(!accepted);
        printf("{\"versions\":4,\"rejected\":5,\"successor\":\"%s\",\"axes\":[",t.hash);
        for(int i=0;i<MN_DETAIL_MAX;i++)for(int j=0;j<3;j++)
            printf("%s%.17g",i||j?",":"",t.detail[i][j]);
        puts("]}");
    }
    CHECK(!sqlite3_close(db));
    return 0;
}
