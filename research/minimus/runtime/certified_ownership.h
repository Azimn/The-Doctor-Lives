/* Certified TowerIpseity._stable and _memory_fingerprint.
 * Reuse the canonical stream hash and shortest-roundtrip float serializer.
 * This is derived evidence, never permission to claim or mutate a memory. */
#ifndef MINIMUS_CERTIFIED_OWNERSHIP_H
#define MINIMUS_CERTIFIED_OWNERSHIP_H

/* The certified serializer is compact UTF-8 (ensure_ascii=False), whereas
 * BrainStore.digest uses spaced ASCII JSON. Keep those domains distinct. */
static int co_text(SDHash *h,const unsigned char *p,size_t n){
 size_t at=0,start;uint32_t u;
 if(!p&&n)return 0;
 sd_char(h,'"');
 while(at<n){
  start=at;if(!sd_utf8(p,n,&at,&u))return 0;
  if(u<32||u=='"'||u=='\\')sd_json_char(h,u);
  else sd_add(h,p+start,at-start);
 }
 sd_char(h,'"');return 1;
}
static int co_value(SDHash *h,sqlite3_stmt *q,int col){
 const unsigned char *p;int n;
 if(sqlite3_column_type(q,col)==SQLITE_TEXT){
  p=sqlite3_column_text(q,col);n=sqlite3_column_bytes(q,col);
  return p&&co_text(h,p,(size_t)n);
 }
 /* Certified _stable does not use default=str for SQLite BLOBs. */
 if(sqlite3_column_type(q,col)==SQLITE_BLOB)return 0;
 return sd_value(h,q,col);
}
static int co_row(SDHash *h,sqlite3_stmt *q){
 int n=sqlite3_column_count(q),i,j,order[128];const char *name;
 if(n<1||n>128)return 0;
 for(i=0;i<n;i++){
  name=sqlite3_column_name(q,i);if(!name)return 0;
  for(j=i;j>0&&strcmp(sqlite3_column_name(q,order[j-1]),name)>0;j--)order[j]=order[j-1];
  order[j]=i;
 }
 for(i=1;i<n;i++)if(!strcmp(sqlite3_column_name(q,order[i-1]),sqlite3_column_name(q,order[i])))return 0;
 sd_char(h,'{');
 for(j=0;j<n;j++){
  i=order[j];name=sqlite3_column_name(q,i);
  if(j)sd_char(h,',');
  if(!co_text(h,(const unsigned char*)name,strlen(name)))return 0;
  sd_char(h,':');if(!co_value(h,q,i))return 0;
 }
 sd_char(h,'}');return 1;
}
static int co_select(SDHash *h,sqlite3 *db,const char *sql,const char *mid,int required){
 sqlite3_stmt *q=NULL;int rc,ok=0;
 if(sqlite3_prepare_v2(db,sql,-1,&q,NULL)!=SQLITE_OK||sqlite3_bind_text(q,1,mid,-1,SQLITE_TRANSIENT)!=SQLITE_OK)goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_DONE&&!required){sd_str(h,"null");ok=1;}
 else if(rc==SQLITE_ROW&&co_row(h,q)&&sqlite3_step(q)==SQLITE_DONE)ok=1;
 done:sqlite3_finalize(q);return ok;
}
static int co_memory_fingerprint(sqlite3 *db,const char *mid,char digest[65]){
 SDHash h;
 if(!db||sqlite3_get_autocommit(db)||!mid||!sd_domain())return 0;
 sd_init(&h);
 if(!co_select(&h,db,"SELECT id,text,source,kind,evidence_class,external,source_event_id,confidence,authored,base_salience,tags_json FROM main.memories WHERE id=?1",mid,1))return 0;
 sd_final(&h,digest);return 1;
}
static int co_metadata_fingerprint(sqlite3 *db,const char *mid,char digest[65]){
 SDHash h;
 if(!db||sqlite3_get_autocommit(db)||!mid||!sd_domain())return 0;
 sd_init(&h);sd_str(&h,"{\"classification\":");
 if(!co_select(&h,db,"SELECT * FROM main.memory_classifications WHERE memory_id=?1",mid,0))return 0;
 sd_str(&h,",\"provenance\":");
 if(!co_select(&h,db,"SELECT * FROM main.memory_provenance WHERE memory_id=?1",mid,0))return 0;
 sd_char(&h,'}');sd_final(&h,digest);return 1;
}
/* Diagnostic only. A valid hash is necessary, not sufficient, for ownership. */
static int certified_memory_fingerprint_report(const char *path,const char *mid){
 sqlite3 *db=NULL;char memory[65],metadata_digest[65];int ok=0;
 if(sqlite3_open_v2(path,&db,SQLITE_OPEN_READONLY,NULL)!=SQLITE_OK||
    sqlite3_exec(db,"BEGIN",NULL,NULL,NULL)!=SQLITE_OK||
    !co_memory_fingerprint(db,mid,memory)||!co_metadata_fingerprint(db,mid,metadata_digest)||
    sqlite3_exec(db,"COMMIT",NULL,NULL,NULL)!=SQLITE_OK)goto done;
 printf("{\"scope\":\"certified_memory_fingerprints_only\",\"memory_sha256\":\"%s\",\"metadata_sha256\":\"%s\",\"ownership_validated\":false}\n",memory,metadata_digest);ok=1;
 done:if(db){if(!sqlite3_get_autocommit(db))sqlite3_exec(db,"ROLLBACK",NULL,NULL,NULL);sqlite3_close(db);}return ok;
}
#endif
