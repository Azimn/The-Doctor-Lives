/* IP-N02: original canonical storage, no new state authority. */
#define sqlite3_extension_init ipn01_init
#include "ipseity_append.c"
#undef sqlite3_extension_init
#include <stdio.h>

/* The caller retains source/linguistic validation and transaction ownership. */
static void clock_mutate(sqlite3_context *ctx,int argc,sqlite3_value **argv){
 sqlite3 *db=sqlite3_context_db_handle(ctx);sqlite3_stmt *s=NULL;char *tick=NULL,*rev=NULL;sqlite3_int64 t=0,r=0;int advance,ok=0;
 if(argc!=1||sqlite3_value_type(argv[0])!=SQLITE_INTEGER||sqlite3_get_autocommit(db))goto done;
 if(sqlite3_value_int64(argv[0])!=0&&sqlite3_value_int64(argv[0])!=1)goto done;
 advance=sqlite3_value_int(argv[0]);if(advance!=0&&advance!=1)goto done;
 if(get(db,"state_version",&rev)||!valid_int(rev,&r))goto done;
 if(advance&&(get(db,"tick",&tick)||!valid_int(tick,&t)))goto done;
 if(sqlite3_prepare_v2(db,advance?"INSERT OR REPLACE INTO meta(key,value) VALUES('tick',CAST(?1 AS TEXT)),('state_version',CAST(?2 AS TEXT))":"INSERT OR REPLACE INTO meta(key,value) VALUES('state_version',CAST(?2 AS TEXT))",-1,&s,NULL)!=SQLITE_OK)goto done;
 if((advance&&sqlite3_bind_int64(s,1,t+1)!=SQLITE_OK)||sqlite3_bind_int64(s,2,r+1)!=SQLITE_OK||sqlite3_step(s)!=SQLITE_DONE)goto done;
 ok=1;
 done:sqlite3_finalize(s);sqlite3_free(tick);sqlite3_free(rev);
 if(ok)sqlite3_result_int64(ctx,advance?t+1:r+1);else sqlite3_result_error(ctx,"invalid canonical clock mutation; rollback parent",-1);
}
static const char *value_text(sqlite3_value *v){
 const char *s=(const char*)sqlite3_value_text(v);return sqlite3_value_type(v)==SQLITE_TEXT&&s&&strlen(s)==(size_t)sqlite3_value_bytes(v)?s:NULL;
}
static const char *col_text(sqlite3_stmt *s,int i){
 const char *p=(const char*)sqlite3_column_text(s,i);return p&&sqlite3_column_type(s,i)==SQLITE_TEXT&&strlen(p)==(size_t)sqlite3_column_bytes(s,i)?p:NULL;
}
/* Stable JSON order matches the original _stable record schema. The content
 * array is the original validated canonical projection, not arbitrary authority. */
static void pack_append(sqlite3_context *ctx,int argc,sqlite3_value **argv){
 sqlite3 *db=sqlite3_context_db_handle(ctx);sqlite3_stmt *s=NULL;const char *key,*phase,*content,*previous,*p;char *payload=NULL,*entry=NULL,*head=NULL;char hash[65];sqlite3_int64 tick;int ok=0;
 if(argc!=5||sqlite3_get_autocommit(db)||!(key=value_text(argv[0]))||!(phase=value_text(argv[1]))||!(content=value_text(argv[2]))||!(previous=value_text(argv[3]))||sqlite3_value_type(argv[4])!=SQLITE_INTEGER)goto done;
 tick=sqlite3_value_int64(argv[4]);if(tick<0)goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_object('content',json(?3),'key',?1,'phase',?2,'previous_sha256',json_extract(?4,'$.sha256'),'sequence',json_extract(?4,'$.sequence')+1,'subject','pretorius','tick',?5) WHERE json_type(?3)='array' AND json(?3)=?3 AND json_type(?4,'$.sequence')='integer' AND json_extract(?4,'$.sequence')>=0 AND json_extract(?4,'$.sequence')<9223372036854775807",-1,&s,NULL)!=SQLITE_OK)goto done;
 if(sqlite3_bind_text(s,1,key,-1,SQLITE_TRANSIENT)||sqlite3_bind_text(s,2,phase,-1,SQLITE_TRANSIENT)||sqlite3_bind_text(s,3,content,-1,SQLITE_TRANSIENT)||sqlite3_bind_text(s,4,previous,-1,SQLITE_TRANSIENT)||sqlite3_bind_int64(s,5,tick)||sqlite3_step(s)!=SQLITE_ROW||!(p=col_text(s,0)))goto done;
 payload=sqlite3_mprintf("%s",p);if(!payload)goto done;sqlite3_finalize(s);s=NULL;
 hex_digest((const unsigned char*)payload,strlen(payload),hash);
 if(sqlite3_prepare_v2(db,"SELECT json_object('content',json_extract(?1,'$.content'),'key',json_extract(?1,'$.key'),'phase',json_extract(?1,'$.phase'),'previous_sha256',json_extract(?1,'$.previous_sha256'),'sequence',json_extract(?1,'$.sequence'),'sha256',?2,'subject','pretorius','tick',json_extract(?1,'$.tick')),json_object('sequence',json_extract(?1,'$.sequence'),'sha256',?2)",-1,&s,NULL)!=SQLITE_OK)goto done;
 if(sqlite3_bind_text(s,1,payload,-1,SQLITE_TRANSIENT)||sqlite3_bind_text(s,2,hash,-1,SQLITE_TRANSIENT)||sqlite3_step(s)!=SQLITE_ROW||!(p=col_text(s,0)))goto done;
 entry=sqlite3_mprintf("%s",p);p=col_text(s,1);if(!entry||!p)goto done;head=sqlite3_mprintf("%s",p);if(!head)goto done;sqlite3_finalize(s);s=NULL;
 if(sqlite3_prepare_v2(db,"SELECT minimus_ipseity_append(?1,?2,?3,?4,?5)",-1,&s,NULL)!=SQLITE_OK)goto done;
 if(sqlite3_bind_text(s,1,key,-1,SQLITE_TRANSIENT)||sqlite3_bind_text(s,2,entry,-1,SQLITE_TRANSIENT)||sqlite3_bind_text(s,3,payload,-1,SQLITE_TRANSIENT)||sqlite3_bind_text(s,4,previous,-1,SQLITE_TRANSIENT)||sqlite3_bind_text(s,5,head,-1,SQLITE_TRANSIENT)||sqlite3_step(s)!=SQLITE_ROW||sqlite3_column_int(s,0)!=1)goto done;
 ok=1;
 done:sqlite3_finalize(s);sqlite3_free(payload);sqlite3_free(head);
 if(ok)sqlite3_result_text(ctx,entry,-1,SQLITE_TRANSIENT);else sqlite3_result_error(ctx,"invalid canonical admission construction; rollback parent",-1);sqlite3_free(entry);
}
/* Structural audit only: no claim of linguistic/source authority. Ordered
 * SQL query uses SQLite's own sorter and one current snapshot. */
static int audit_format(sqlite3 *db,sqlite3_int64 *count,int allow_v2){
 sqlite3_stmt *s=NULL;char last[65]={0},hash[65],*last_key=NULL,*head=NULL,*tail=NULL,*expect=NULL;sqlite3_int64 n=0;int rc,ok=0;const char *key,*payload,*digest,*prev,*subject,*embedded,*form,*binding;int fields;
 const char *sql="SELECT key,json_remove(value,'$.sha256'),json_extract(value,'$.sha256'),json_extract(value,'$.previous_sha256'),json_extract(value,'$.subject'),json_extract(value,'$.key'),json_extract(value,'$.sequence'),json_type(value,'$.sequence'),json_type(value,'$.tick'),json_type(value,'$.content'),json_type(value,'$.phase'),json_type(value,'$.previous_sha256'),json_extract(value,'$.tick'),(SELECT count(*) FROM json_each(meta.value)),(SELECT count(DISTINCT key) FROM json_each(meta.value)),json_type(value,'$.form_version'),json_extract(value,'$.form_version'),json_type(value,'$.memory_binding') FROM meta WHERE key LIKE 'ipseity:tower-history:%' ORDER BY json_extract(value,'$.sequence')";
 if(sqlite3_prepare_v2(db,sql,-1,&s,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(s))==SQLITE_ROW){
  key=col_text(s,0);payload=col_text(s,1);digest=col_text(s,2);prev=col_text(s,3);subject=col_text(s,4);embedded=col_text(s,5);
  if(!key||strncmp(key,PREFIX,sizeof(PREFIX)-1)||!key[sizeof(PREFIX)-1]||!payload||!digest||strlen(digest)!=64||!subject||strcmp(subject,"pretorius")||!embedded||strcmp(key,embedded)||n==LLONG_MAX||sqlite3_column_type(s,6)!=SQLITE_INTEGER||sqlite3_column_int64(s,6)!=n+1||!col_text(s,7)||strcmp(col_text(s,7),"integer")||!col_text(s,8)||strcmp(col_text(s,8),"integer")||sqlite3_column_int64(s,12)<0||!col_text(s,9)||strcmp(col_text(s,9),"array")||!col_text(s,10)||strcmp(col_text(s,10),"text")||!col_text(s,11))goto done;
  form=col_text(s,15);binding=col_text(s,17);fields=8;
  if(form){
   if(!allow_v2||strcmp(form,"integer")||sqlite3_column_int64(s,16)!=2||(binding&&strcmp(binding,"object")))goto done;
   fields=9+(binding!=NULL);
  }else if(binding)goto done;
  if(sqlite3_column_int(s,13)!=fields||sqlite3_column_int(s,14)!=fields)goto done;
  if(n==0?strcmp(col_text(s,11),"null")!=0:(!prev||strcmp(col_text(s,11),"text")||strcmp(prev,last)))goto done;
  hex_digest((const unsigned char*)payload,strlen(payload),hash);if(strcmp(hash,digest))goto done;
  memcpy(last,hash,65);sqlite3_free(last_key);last_key=sqlite3_mprintf("%s",key);if(!last_key)goto done;n++;
 }
 if(rc!=SQLITE_DONE||get(db,HEAD,&head)||get(db,TAIL,&tail))goto done;
 expect=n?sqlite3_mprintf("{\"sequence\":%lld,\"sha256\":\"%s\"}",(long long)n,last):sqlite3_mprintf("{\"sequence\":0,\"sha256\":null}");
 if(!expect||strcmp(head?head:"{\"sequence\":0,\"sha256\":null}",expect)||(tail&&(!last_key||strcmp(tail,last_key))))goto done;
 *count=n;ok=1;
 done:sqlite3_finalize(s);sqlite3_free(last_key);sqlite3_free(head);sqlite3_free(tail);sqlite3_free(expect);return ok;
}
static int audit(sqlite3 *db,sqlite3_int64 *count){return audit_format(db,count,0);}
static void audit_sql(sqlite3_context *ctx,int argc,sqlite3_value **argv){sqlite3_int64 count=0;(void)argc;(void)argv;if(audit(sqlite3_context_db_handle(ctx),&count))sqlite3_result_int64(ctx,count);else sqlite3_result_error(ctx,"broken canonical structural history",-1);}

/* Process-local exact byte handoffs. Issuance remains at original trusted
 * selected-recall boundary. A detached grant is consumed even on mismatch. */
typedef struct {size_t n;unsigned char data[];} Grant;
typedef struct {Grant *slot[2];} Grants;
void *minimus_grants_new(void){return calloc(1,sizeof(Grants));}
void minimus_grant_drop(void *v){Grant *g=v;if(g){memset(g->data,0,g->n);free(g);}}
void *minimus_grant_take(void *v,int kind){Grants *g=v;Grant *r;if(!g||kind<0||kind>1)return NULL;r=g->slot[kind];g->slot[kind]=NULL;return r;}
void minimus_grant_clear(void *v,int kind){minimus_grant_drop(minimus_grant_take(v,kind));}
void minimus_grants_free(void *v){if(v){minimus_grant_clear(v,0);minimus_grant_clear(v,1);free(v);}}
int minimus_grants_pending(void *v){Grants *g=v;return g&&(g->slot[0]||g->slot[1]);}
int minimus_grant_issue(void *v,int kind,const void *data,size_t n){Grants *g=v;Grant *p;if(!g||kind<0||kind>1||!data||!n||n>1048576||minimus_grants_pending(g))return 0;p=malloc(sizeof *p+n);if(!p)return 0;p->n=n;memcpy(p->data,data,n);g->slot[kind]=p;return 1;}
int minimus_grant_matches(void *v,const void *data,size_t n){Grant *g=v;return g&&data&&g->n==n&&!memcmp(g->data,data,n);}

int sqlite3_extension_init(sqlite3 *db,char **err,const sqlite3_api_routines *api){int rc=ipn01_init(db,err,api);if(rc!=SQLITE_OK)return rc;
 if((rc=sqlite3_create_function_v2(db,"minimus_clock",1,SQLITE_UTF8|SQLITE_DIRECTONLY,NULL,clock_mutate,NULL,NULL,NULL))!=SQLITE_OK)return rc;
 if((rc=sqlite3_create_function_v2(db,"minimus_pack_append",5,SQLITE_UTF8|SQLITE_DIRECTONLY,NULL,pack_append,NULL,NULL,NULL))!=SQLITE_OK)return rc;
 return sqlite3_create_function_v2(db,"minimus_history_audit",0,SQLITE_UTF8|SQLITE_DIRECTONLY,NULL,audit_sql,NULL,NULL,NULL);
}
#ifdef MINIMUS_AUDIT_CLI
int main(int argc,char **argv){sqlite3 *db=NULL;sqlite3_int64 n=0;int ok=0;if(argc!=2){fprintf(stderr,"usage: minimus-audit BRAIN.sqlite3\n");return 2;}
 if(sqlite3_open_v2(argv[1],&db,SQLITE_OPEN_READONLY,NULL)==SQLITE_OK&&sqlite3_exec(db,"BEGIN",NULL,NULL,NULL)==SQLITE_OK)ok=audit(db,&n);
 sqlite3_close(db);if(!ok){fprintf(stderr,"structural audit rejected\n");return 1;}printf("{\"structural_history_entries\":%lld,\"linguistic_validation\":false}\n",(long long)n);return 0;}
#endif
