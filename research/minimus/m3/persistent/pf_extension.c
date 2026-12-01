#include <sqlite3ext.h>
SQLITE_EXTENSION_INIT1
#include "pf_telos.c"
static void reserve_sql(sqlite3_context *ctx,int argc,sqlite3_value **v){
 const char *a[5];int i,rc;
 if(argc!=5){sqlite3_result_error(ctx,"invalid reserve argc",-1);return;}
 for(i=0;i<5;i++) {a[i]=(const char *)sqlite3_value_text(v[i]);if(!a[i]||sqlite3_value_type(v[i])!=SQLITE_TEXT||strlen(a[i])!=(size_t)sqlite3_value_bytes(v[i])){sqlite3_result_error(ctx,"invalid reserve text",-1);return;}}
 rc=pf_reserve(sqlite3_context_db_handle(ctx),a[0],a[1],a[2],a[3],a[4]);if(rc<0)sqlite3_result_error(ctx,"native reserve rejected",-1);else sqlite3_result_int(ctx,rc);
}
int sqlite3_extension_init(sqlite3 *db,char **err,const sqlite3_api_routines *api){(void)err;SQLITE_EXTENSION_INIT2(api);return sqlite3_create_function_v2(db,"minimus_telos_reserve",5,SQLITE_UTF8|SQLITE_DIRECTONLY,NULL,reserve_sql,NULL,NULL,NULL);}
