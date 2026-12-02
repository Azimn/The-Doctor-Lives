/* RT-N05: transaction-bound native cartridge custody.
 * This digest detects unintended drift, not a malicious writer with DB access.
 * Explicit type tags and fixed LE lengths avoid JSON scalar ambiguities.
 * The existing neural envelope digest independently covers its BLOB. */
#ifndef MINIMUS_CUSTODY_H
#define MINIMUS_CUSTODY_H
static void custody_u64(SDHash *h,uint64_t value){
 unsigned char b[8];unsigned i;
 for(i=0;i<8;i++)b[i]=(unsigned char)(value>>(8*i));
 sd_add(h,b,sizeof b);
}
static int custody_value(SDHash *h,sqlite3_stmt *q,int i){
 int kind=sqlite3_column_type(q,i),n;const void *bytes;uint64_t bits;double number;
 sd_char(h,(unsigned char)kind);
 switch(kind){
 case SQLITE_NULL:return 1;
 case SQLITE_INTEGER:custody_u64(h,(uint64_t)sqlite3_column_int64(q,i));return 1;
 case SQLITE_FLOAT:
  number=sqlite3_column_double(q,i);memcpy(&bits,&number,sizeof bits);
  custody_u64(h,bits);return 1;
 case SQLITE_TEXT:bytes=sqlite3_column_text(q,i);break;
 case SQLITE_BLOB:bytes=sqlite3_column_blob(q,i);break;
 default:return 0;
 }
 n=sqlite3_column_bytes(q,i);
 if(n<0||(!bytes&&n))return 0;
 custody_u64(h,(uint64_t)n);if(n)sd_add(h,bytes,(size_t)n);
 return 1;
}
static int custody_rows(SDHash *h,sqlite3 *db,const char *sql){
 sqlite3_stmt *q=NULL;int rc,i,n,ok=0;
 if(sqlite3_prepare_v2(db,sql,-1,&q,NULL)!=SQLITE_OK)goto done;
 n=sqlite3_column_count(q);if(n<=0||n>2048)goto done;
 custody_u64(h,(uint64_t)n);
 for(i=0;i<n;i++){
  const char *name=sqlite3_column_name(q,i);
  if(!name)goto done;
  custody_u64(h,strlen(name));sd_str(h,name);
 }
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  sd_char(h,0x52);
  for(i=0;i<n;i++)if(!custody_value(h,q,i))goto done;
 }
 if(rc!=SQLITE_DONE)goto done;
 sd_char(h,0x45);ok=1;
 done:sqlite3_finalize(q);return ok;
}
static int custody_digest(sqlite3 *db,char out[65]){
 SDHash h;sqlite3_stmt *q=NULL;char *sql=NULL;const char *table;int rc,ok=0;
 const char *schema_sql="SELECT type,name,tbl_name,sql FROM main.sqlite_master WHERE tbl_name!='minimus_native_custody' ORDER BY type,name";
 if(!db||sqlite3_get_autocommit(db)||!sd_domain())return 0;
 sd_init(&h);sd_str(&h,"minimus-cartridge-custody-v1\n");
 if(!custody_rows(&h,db,schema_sql))goto done;
 if(sqlite3_prepare_v2(db,"SELECT name FROM main.sqlite_master WHERE type='table' AND name!='minimus_native_custody' ORDER BY name",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  table=col_text(q,0);if(!table)goto done;
  custody_u64(&h,strlen(table));sd_str(&h,table);
  if(!strcmp(table,"minimus_native_checkpoint"))
   sql=sqlite3_mprintf("SELECT rowid,id,sha,neural_tick,initial_tick,generation,waking_tick,revision,history_head,world_binding FROM main.minimus_native_checkpoint ORDER BY rowid");
  else sql=sqlite3_mprintf("SELECT rowid,* FROM main.\"%w\" ORDER BY rowid",table);
  if(!sql||!custody_rows(&h,db,sql))goto done;
  sqlite3_free(sql);sql=NULL;
 }
 if(rc!=SQLITE_DONE)goto done;
 sd_final(&h,out);ok=1;
 done:sqlite3_free(sql);sqlite3_finalize(q);return ok;
}
static const char custody_schema[]="CREATE TABLE minimus_native_custody(id INTEGER PRIMARY KEY CHECK(id=1),format INTEGER NOT NULL CHECK(format=1),digest TEXT NOT NULL)";
/* 0 absent, 1 exact valid-format record, -1 malformed or inaccessible. */
static int custody_saved(sqlite3 *db,char out[65]){
 sqlite3_stmt *q=NULL;int rc,ok=-1;const char *hash;
 if(sqlite3_prepare_v2(db,"SELECT sql FROM main.sqlite_master WHERE name='minimus_native_custody' AND type='table'",-1,&q,NULL)!=SQLITE_OK)goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_DONE){ok=0;goto done;}
 if(rc!=SQLITE_ROW||!eq(q,0,custody_schema))goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT id,format,digest FROM main.minimus_native_custody ORDER BY id",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||
    sqlite3_column_type(q,0)!=SQLITE_INTEGER||sqlite3_column_int64(q,0)!=1||
    sqlite3_column_type(q,1)!=SQLITE_INTEGER||sqlite3_column_int64(q,1)!=1||
    !(hash=col_text(q,2))||strlen(hash)!=64||strspn(hash,"0123456789abcdef")!=64)goto done;
 memcpy(out,hash,65);
 if(sqlite3_step(q)==SQLITE_DONE)ok=1;
 done:sqlite3_finalize(q);return ok;
}
static int custody_write(sqlite3 *db,int initial,const char *expected){
 sqlite3_stmt *q=NULL;char hash[65],saved[65];int ok=0,status;
 status=custody_saved(db,saved);
 if(status!=(initial?0:1)||!custody_digest(db,hash)||(expected&&strcmp(hash,expected)))goto done;
 if(initial&&!EXEC(custody_schema))goto done;
 if(sqlite3_prepare_v2(db,initial?"INSERT INTO minimus_native_custody VALUES(1,1,?1)":"UPDATE minimus_native_custody SET digest=?1 WHERE id=1 AND format=1",-1,&q,NULL)!=SQLITE_OK||
    !TEXT(1,hash)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 ok=1;
 done:sqlite3_finalize(q);return ok;
}
static int custody_verify(sqlite3 *db){
 char saved[65],actual[65];
 return custody_saved(db,saved)==1&&custody_digest(db,actual)&&!strcmp(saved,actual);
}
static int custody_legacy_report(sqlite3 *db){
 char hash[65],saved[65];
 if(custody_saved(db,saved)!=0||!custody_digest(db,hash)||!EXEC("COMMIT"))return 0;
 printf("{\"scope\":\"unsealed_cartridge_preflight\",\"custody_sha256\":\"%s\",\"admission_authority\":false}\n",hash);
 return 1;
}
static int custody_seal(sqlite3 *db,const char *expected){
 if(strlen(expected)!=64||strspn(expected,"0123456789abcdef")!=64||!custody_write(db,1,expected))return 0;
 rt_fault("custody-seal-before-commit");
 if(!EXEC("COMMIT"))return 0;
 rt_fault("custody-seal-after-commit");
 printf("{\"scope\":\"cartridge_custody_only\",\"sealed\":true,\"custody_sha256\":\"%s\",\"admission_authority\":false}\n",expected);
 return 1;
}
#endif
