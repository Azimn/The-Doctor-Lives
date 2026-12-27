/* TL-N02: same-connection Telos mutation; only for trusted canonical host. */
#include <sqlite3ext.h>
SQLITE_EXTENSION_INIT1
#include <string.h>
#define PREFIX "telos:native:tower-prospective:"
#define RID "telos_prospective_"
#define KEY "telos:tower-prospective-completion:"
static int starts(const char *s,const char *p){return s&&strncmp(s,p,strlen(p))==0&&s[strlen(p)]!=0;}
static int exact_text(sqlite3_value *v){const unsigned char *s;if(sqlite3_value_type(v)!=SQLITE_TEXT)return 0;s=sqlite3_value_text(v);return s&&strlen((const char*)s)==(size_t)sqlite3_value_bytes(v);}
static int bindv(sqlite3_stmt *s,int i,sqlite3_value *v){return sqlite3_bind_value(s,i,v);}
static void close_goal(sqlite3_context *ctx,int argc,sqlite3_value **v){
    sqlite3 *db=sqlite3_context_db_handle(ctx);sqlite3_stmt *s=NULL;char *key=NULL;int rc=SQLITE_ERROR,i;const char *error="Telos native SQL failure",*rid,*source;
    if(argc!=5||sqlite3_get_autocommit(db)){sqlite3_result_error(ctx,"Telos requires existing transaction",-1);return;}
    if(!exact_text(v[0])||!exact_text(v[1])||sqlite3_value_type(v[2])!=SQLITE_INTEGER||sqlite3_value_int64(v[2])<0||sqlite3_value_type(v[3])!=SQLITE_TEXT||!exact_text(v[4])){sqlite3_result_error(ctx,"Malformed Telos mutation",-1);return;}
    rid=(const char*)sqlite3_value_text(v[0]);source=(const char*)sqlite3_value_text(v[1]);
    if(!starts(rid,RID)||!starts(source,PREFIX)||strcmp(rid+strlen(RID),source+strlen(PREFIX))){sqlite3_result_error(ctx,"Malformed Telos identity",-1);return;}
    key=sqlite3_mprintf(KEY "%s",rid);if(!key){sqlite3_result_error_nomem(ctx);return;}
    rc=sqlite3_prepare_v2(db,"SELECT status,source FROM commitments WHERE id=?",-1,&s,NULL);if(rc!=SQLITE_OK||bindv(s,1,v[0])!=SQLITE_OK)goto done;
    rc=sqlite3_step(s);
    if(rc!=SQLITE_ROW||sqlite3_column_type(s,1)!=SQLITE_TEXT||sqlite3_column_bytes(s,1)!=sqlite3_value_bytes(v[1])||memcmp(sqlite3_column_text(s,1),source,(size_t)sqlite3_value_bytes(v[1]))){error="Unverified prospective goal";goto done;}
    if(sqlite3_column_type(s,0)!=SQLITE_TEXT||sqlite3_column_bytes(s,0)!=4||memcmp(sqlite3_column_text(s,0),"open",4)){error="Prospective goal already closed";goto done;}
    sqlite3_finalize(s);s=NULL;
    rc=sqlite3_prepare_v2(db,"UPDATE commitments SET status='kept',updated_tick=?,outcome=? WHERE id=? AND status='open' AND source=?",-1,&s,NULL);if(rc!=SQLITE_OK)goto done;
    {const int idx[]={2,3,0,1};for(i=0;i<4;i++)if(bindv(s,i+1,v[idx[i]])!=SQLITE_OK)goto done;}
    if(sqlite3_step(s)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
    sqlite3_finalize(s);s=NULL;
    rc=sqlite3_prepare_v2(db,"INSERT OR REPLACE INTO meta(key,value) VALUES(?,?)",-1,&s,NULL);if(rc!=SQLITE_OK||sqlite3_bind_text(s,1,key,-1,SQLITE_TRANSIENT)!=SQLITE_OK||bindv(s,2,v[4])!=SQLITE_OK||sqlite3_step(s)!=SQLITE_DONE)goto done;
    sqlite3_finalize(s);sqlite3_free(key);sqlite3_result_int(ctx,1);return;
done:
    sqlite3_finalize(s);sqlite3_free(key);sqlite3_result_error(ctx,error,-1);
}
#ifdef _WIN32
__declspec(dllexport)
#endif
int sqlite3_extension_init(sqlite3 *db,char **err,const sqlite3_api_routines *api){
    SQLITE_EXTENSION_INIT2(api);(void)err;
    return sqlite3_create_function_v2(db,"minimus_telos_close",5,SQLITE_UTF8|SQLITE_DIRECTONLY,NULL,close_goal,NULL,NULL,NULL);
}
