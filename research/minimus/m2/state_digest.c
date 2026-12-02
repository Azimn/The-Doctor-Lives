/* IP-N03 native digest entry points; the reusable header also fits lifecycle.c. */
#define sqlite3_extension_init ipn01_digest_donor_init
#include "ipseity_append.c"
#undef sqlite3_extension_init
#include "state_digest.h"
static void digest_sql(sqlite3_context *ctx,int argc,sqlite3_value **argv){char hash[65];(void)argc;(void)argv;if(minimus_state_digest(sqlite3_context_db_handle(ctx),hash))sqlite3_result_text(ctx,hash,-1,SQLITE_TRANSIENT);else sqlite3_result_error(ctx,"canonical state digest rejected",-1);}
int sqlite3_extension_init(sqlite3 *db,char **err,const sqlite3_api_routines *api){(void)err;SQLITE_EXTENSION_INIT2(api);return sqlite3_create_function_v2(db,"minimus_state_digest",0,SQLITE_UTF8|SQLITE_DIRECTONLY,NULL,digest_sql,NULL,NULL,NULL);}
#ifdef MINIMUS_DIGEST_TEST
int minimus_test_double(double v,char out[64]){return sd_domain()&&sd_double(v,out);}
#endif
#ifdef MINIMUS_DIGEST_CLI
int main(int argc,char **argv){sqlite3 *db=NULL;char hash[65];int ok=0;if(argc!=2){fprintf(stderr,"usage: minimus-digest DATABASE\n");return 2;}if(sqlite3_open_v2(argv[1],&db,SQLITE_OPEN_READONLY,NULL)==SQLITE_OK&&sqlite3_exec(db,"BEGIN",NULL,NULL,NULL)==SQLITE_OK)ok=minimus_state_digest(db,hash);sqlite3_close(db);if(!ok){fprintf(stderr,"canonical state digest rejected\n");return 1;}puts(hash);return 0;}
#endif
