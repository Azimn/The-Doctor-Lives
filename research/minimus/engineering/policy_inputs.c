/* Isolate the host reader and decision with a fixed gap and policy producer. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../runtime/mn_epistemic_policy.h"
#include "sqlite_probe.inc"
#ifdef PROBE_SQLITE_ABI
#define SQLITE_TRANSIENT ((void(*)(void*))-1)
int sqlite3_exec(sqlite3*,const char*,int(*)(void*,int,char**,char**),void*,char**);
char *sqlite3_mprintf(const char*,...);
double sqlite3_column_double(sqlite3_stmt*,int);
int sqlite3_bind_double(sqlite3_stmt*,int,double);
int sqlite3_bind_int64(sqlite3_stmt*,int,sqlite3_int64);
#endif
#define INT(i,x) (sqlite3_bind_int64(q,i,x)==SQLITE_OK)
#define CHECK(e) do { if(!(e)){fprintf(stderr,"failed at %d: %s\n",__LINE__,#e);exit(1);} }while(0)
typedef struct {const char *world;} Boundary;
static const char *policy_json;
static int co_policy_core_mode(sqlite3 *db,const Boundary *b,const unsigned char *s,int n,char **out,int x,int y){
    (void)db;(void)b;(void)s;(void)n;(void)x;(void)y;
    *out=sqlite3_mprintf("%s",policy_json);
    return *out!=NULL;
}
static int mn_ep_gap(sqlite3 *db,const char *world,char **id,char **entry,char **source,char **question,double *u,double *importance){
    (void)db;(void)world;
    *id=sqlite3_mprintf("gap");*entry=sqlite3_mprintf("entry");
    *source=sqlite3_mprintf("fixture");*question=sqlite3_mprintf("garden");
    *u=*importance=.95;
    return *id && *entry && *source && *question;
}
#include "policy_host.inc"
static void execute(sqlite3 *db,const char *sql){
    CHECK(sql && sqlite3_exec(db,sql,NULL,NULL,NULL)==SQLITE_OK);
}
static int attempt(sqlite3 *db,int field,const char *value,int wake){
    const char *v[]={"0.8","0.5","1","0"};
    if(field>=0)v[field]=value;
    execute(db,"DELETE FROM co_policy_state");
    if(field!=-2){
        char *stmt=sqlite3_mprintf("INSERT INTO co_policy_state VALUES"
           "('needs','curiosity','{\"felt\":%s}'),('needs','fatigue','{\"felt\":%s}')",v[0],v[1]);
        execute(db,stmt);sqlite3_free(stmt);
    }
    char *packet=sqlite3_mprintf("{\"action_scores\":{\"explore\":%s,\"persist\":%s}}",v[2],v[3]);
    CHECK(packet);
    policy_json=packet;
    Boundary b={"test"};
    char *query=NULL,*audit=NULL;
    int ok=mn_ep_prepare(db,&b,wake,"cue",&query,&audit);
    if(!ok)CHECK(!query && !audit);
    else if(field<0){
        CHECK(audit);
        if(wake==9)CHECK(!query && strstr(audit,"\"cooldown\":1"));
        else CHECK(query && !strcmp(query,"cue garden") && strstr(audit,"\"action\":\"recall\""));
        if(field==-2)CHECK(strstr(audit,"\"curiosity\":0.0") && strstr(audit,"\"fatigue\":0.0"));
    }
    sqlite3_free(query);sqlite3_free(audit);sqlite3_free(packet);
    return ok;
}
int main(void){
    sqlite3 *db=NULL;
    CHECK(!sqlite3_open(":memory:",&db));
    execute(db,"CREATE TEMP TABLE co_policy_state(family,k,val);"
               "CREATE TABLE policy_decisions(trigger,tick,state_pressure_json)");
    CHECK(attempt(db,-1,NULL,8));
    CHECK(attempt(db,-2,NULL,8));
    const char *bad[]={"\"0.5junk\"","\"0.5\"","true","false","null","[]","{}","-0.1","1.1","1e999"};
    unsigned accepted=0, tested=0;
    for(int f=0;f<4;f++)for(size_t i=0;i<sizeof bad/sizeof bad[0];i++){
        accepted+=attempt(db,f,bad[i],8);++tested;
    }
    execute(db,"INSERT INTO policy_decisions VALUES('situated-context',8,"
               "'{\"mnemosyne_epistemic\":{\"action\":\"recall\"}}')");
    CHECK(attempt(db,-1,NULL,9));
    CHECK(attempt(db,-1,NULL,10));
    CHECK(!sqlite3_close(db));
    if(accepted)fprintf(stderr,"accepted %u of %u invalid inputs\n",accepted,tested);
    CHECK(!accepted);
    printf("{\"rejected\":%u,\"valid_controls\":4}\n",tested);
    return 0;
}
