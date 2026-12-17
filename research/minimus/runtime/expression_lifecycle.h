/* RT-N03: operational Expression custody in the existing cartridge.
 * Receipt evidence never confers subject admission or motor authority. */
#ifndef MINIMUS_EXPRESSION_LIFECYCLE_H
#define MINIMUS_EXPRESSION_LIFECYCLE_H
#include "speech_delivery.h"
static const char *const expression_columns[]={
 "delivery_key","content","content_sha256","state","sink_id",
 "before_tick","before_neural_tick","emitted_utc","emitted_bmt_date","emitted_beat"
};
static const char expression_schema_sql[]=
 "CREATE TABLE emissions(delivery_key TEXT PRIMARY KEY,"
 "content TEXT NOT NULL,content_sha256 TEXT NOT NULL,"
 "state TEXT NOT NULL CHECK(state IN ('prepared','emitting','acknowledged')),"
 "sink_id TEXT,before_tick INTEGER NOT NULL,before_neural_tick INTEGER NOT NULL,"
 "emitted_utc TEXT,emitted_bmt_date TEXT,emitted_beat TEXT)";
static int expression_schema(sqlite3 *db){
 sqlite3_stmt *q=NULL;int i=0,rc,ok=0;
 if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.sqlite_master WHERE name='emissions' AND type='table'",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT name,type,pk,hidden FROM pragma_table_xinfo('emissions','main') ORDER BY cid",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  if(i>=10||!eq(q,0,expression_columns[i])||!eq(q,1,(i==5||i==6)?"INTEGER":"TEXT")||
     sqlite3_column_int(q,2)!=(i==0)||sqlite3_column_int(q,3)!=0)goto done;
  i++;
 }
 ok=rc==SQLITE_DONE&&i==10;
 done:sqlite3_finalize(q);return ok;
}
/* Engineering fingerprint of exact rowid-ordered scalar values; caller owns
 * transaction and commit. No source is promoted into cognitive authority. */
static int expression_snapshot(sqlite3 *source,sqlite3 *target,char out[65],sqlite3_int64 *count){
 SDHash h;sqlite3_stmt *read=NULL,*write=NULL;sqlite3_int64 n=0;int i,rc,ok=0;min_receipt receipt;
 const char *rows="SELECT rowid,delivery_key,content,content_sha256,state,sink_id,before_tick,before_neural_tick,emitted_utc,emitted_bmt_date,emitted_beat FROM main.emissions ORDER BY rowid";
 if(!source||!out||!count||sqlite3_get_autocommit(source)||!sd_domain()||!expression_schema(source))goto done;
 if(target){
  if(sqlite3_get_autocommit(target)||sqlite3_exec(target,expression_schema_sql,NULL,NULL,NULL)!=SQLITE_OK||
     sqlite3_prepare_v2(target,"INSERT INTO main.emissions(rowid,delivery_key,content,content_sha256,state,sink_id,before_tick,before_neural_tick,emitted_utc,emitted_bmt_date,emitted_beat) VALUES(?,?,?,?,?,?,?,?,?,?,?)",-1,&write,NULL)!=SQLITE_OK)goto done;
 }
 if(sqlite3_prepare_v2(source,rows,-1,&read,NULL)!=SQLITE_OK)goto done;
 sd_init(&h);sd_str(&h,"minimus-expression-journal-v1\n");
 while((rc=sqlite3_step(read))==SQLITE_ROW){
  min_span key;
  if(n==LLONG_MAX||sqlite3_column_type(read,0)!=SQLITE_INTEGER||sqlite3_column_type(read,1)!=SQLITE_TEXT)goto done;
  key.p=(const char*)sqlite3_column_text(read,1);key.n=sqlite3_column_bytes(read,1);
  if(min_speech_inspect_snapshot(source,key,&receipt)<=0)goto done;
  sd_char(&h,'[');
  for(i=0;i<11;i++){
   if(i)sd_char(&h,',');
   if(!sd_value(&h,read,i))goto done;
   if(write&&sqlite3_bind_value(write,i+1,sqlite3_column_value(read,i))!=SQLITE_OK)goto done;
  }
  sd_str(&h,"]\n");
  if(write&&(sqlite3_step(write)!=SQLITE_DONE||sqlite3_reset(write)!=SQLITE_OK||sqlite3_clear_bindings(write)!=SQLITE_OK))goto done;
  n++;
 }
 if(rc!=SQLITE_DONE)goto done;
 sd_final(&h,out);*count=n;ok=1;
 done:sqlite3_finalize(read);sqlite3_finalize(write);return ok;
}
static int expression_source(const char *path,sqlite3 *target,char out[65],sqlite3_int64 *count){
 sqlite3 *source=NULL;int ok=0;
 if(sqlite3_open_v2(path,&source,SQLITE_OPEN_READONLY,NULL)!=SQLITE_OK)goto done;
 sqlite3_busy_timeout(source,10000);
 if(sqlite3_exec(source,"BEGIN",NULL,NULL,NULL)!=SQLITE_OK||
    !expression_snapshot(source,target,out,count)||
    sqlite3_exec(source,"COMMIT",NULL,NULL,NULL)!=SQLITE_OK)goto done;
 ok=1;
 done:sqlite3_close(source);return ok;
}
static int expression_source_report(const char *path){
 char hash[65];sqlite3_int64 n;
 if(!expression_source(path,NULL,hash,&n))return 0;
 printf("{\"scope\":\"expression_custody_only\",\"entries\":%lld,\"journal_sha256\":\"%s\",\"admission_authority\":false}\n",(long long)n,hash);
 return 1;
}
static int expression_import(sqlite3 *db,const char *path,const char *expected){
 char hash[65],copy[65],before[65],after[65];sqlite3_int64 n,m;
 if(strlen(expected)!=64||strspn(expected,"0123456789abcdef")!=64||
    !minimus_state_digest(db,before)||!expression_source(path,db,hash,&n)||strcmp(hash,expected)||
    !expression_snapshot(db,NULL,copy,&m)||m!=n||strcmp(copy,hash)||
    !minimus_state_digest(db,after)||strcmp(before,after)||!custody_write(db,0,NULL))return 0;
 rt_fault("speech-import-before-commit");
 if(!EXEC("COMMIT"))return 0;
 rt_fault("speech-import-after-commit");
 printf("{\"scope\":\"expression_custody_only\",\"imported\":%lld,\"journal_sha256\":\"%s\",\"canonical_state_unchanged\":true,\"admission_authority\":false}\n",(long long)n,hash);
 return 1;
}
/* Operator lab file sink only. Retain earlier acknowledged rows so the
 * next typed turn can still prove who received what. No cognitive admission
 * on import; the separate authenticated hearing operation owns that. */
static int expression_add_lab_receipt(sqlite3 *db,const Boundary *b,const Current *c,
 const char *path,const char *expected,const char *key){
 sqlite3 *source=NULL;sqlite3_stmt *read=NULL,*write=NULL;
 char hash[65],before[65],after[65];sqlite3_int64 n,wake;int i,ok=0;min_receipt r;
 if(strlen(key)!=46||strncmp(key,"lab-reply:evt_",14)||strspn(key+14,"0123456789abcdef")!=32||
    !valid_int(b->wake,&wake)||sqlite3_open_v2(path,&source,SQLITE_OPEN_READONLY,NULL)!=SQLITE_OK||
    sqlite3_exec(source,"BEGIN",NULL,NULL,NULL)!=SQLITE_OK||
    !expression_snapshot(source,NULL,hash,&n)||n!=1||strcmp(hash,expected)||
    min_speech_inspect_snapshot(source,(min_span){key,(int)strlen(key)},&r)!=3||
    r.tick!=wake||r.neural_tick!=c->tick||!minimus_state_digest(db,before))goto done;
 if(!expression_schema(db)&&(sqlite3_exec(db,expression_schema_sql,NULL,NULL,NULL)!=SQLITE_OK||
    !expression_schema(db)))goto done;
 if(sqlite3_prepare_v2(source,"SELECT delivery_key,content,content_sha256,state,sink_id,before_tick,before_neural_tick,emitted_utc,emitted_bmt_date,emitted_beat FROM main.emissions",-1,&read,NULL)!=SQLITE_OK||
    sqlite3_step(read)!=SQLITE_ROW||!eq(read,4,"minimus-operator-lab-file")||
    sqlite3_prepare_v2(db,"INSERT INTO main.emissions(delivery_key,content,content_sha256,state,sink_id,before_tick,before_neural_tick,emitted_utc,emitted_bmt_date,emitted_beat) VALUES(?,?,?,?,?,?,?,?,?,?)",-1,&write,NULL)!=SQLITE_OK)goto done;
 for(i=0;i<10;i++)if(sqlite3_bind_value(write,i+1,sqlite3_column_value(read,i))!=SQLITE_OK)goto done;
 if(sqlite3_step(write)!=SQLITE_DONE||sqlite3_step(read)!=SQLITE_DONE||
    !minimus_state_digest(db,after)||strcmp(before,after)||!custody_write(db,0,NULL)||
    !EXEC("COMMIT"))goto done;
 printf("{\"scope\":\"lab_expression_custody_only\",\"imported\":1,\"journal_sha256\":\"%s\",\"canonical_state_unchanged\":true,\"admission_authority\":false}\n",hash);
 ok=1;
 done:sqlite3_finalize(read);sqlite3_finalize(write);sqlite3_close(source);return ok;
}
static int expression_status(sqlite3 *db,const Boundary *b,const Current *c,const char *key){
 min_receipt r;sqlite3_int64 wake;size_t n=strlen(key);int rc;
 if(!n||n>INT_MAX||!valid_int(b->wake,&wake)||!expression_schema(db))return 0;
 rc=min_speech_inspect_snapshot(db,(min_span){key,(int)n},&r);
 if(rc<0||!EXEC("COMMIT"))return 0;
 if(!rc){puts("{\"scope\":\"expression_custody_only\",\"state\":\"absent\",\"admission_authority\":false}");return 1;}
 printf("{\"scope\":\"expression_custody_only\",\"state\":\"%s\",\"content_sha256\":\"%s\",\"text_bytes\":%d,\"before_tick\":%lld,\"before_neural_tick\":%lld,\"acknowledged_at_current_clocks\":%s,\"admission_authority\":false}\n",
   rc==1?"prepared":rc==2?"emitting":"acknowledged",r.digest,r.text_n,(long long)r.tick,(long long)r.neural_tick,
   rc==3&&r.tick==wake&&r.neural_tick==c->tick?"true":"false");
 return 1;
}

static int fingerprint(sqlite3 *db,const Current *c){
 char hash[65];
 if(!minimus_state_digest(db,hash)||!EXEC("COMMIT"))return 0;
 printf("{\"scope\":\"canonical_state_fingerprint\",\"state_sha256\":\"%s\",\"neural_checkpoint_sha256\":\"%s\",\"admission_authority\":false}\n",hash,c->hash);
 return 1;
}
#endif
