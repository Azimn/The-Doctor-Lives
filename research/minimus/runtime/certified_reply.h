/* After candidate selection, replace the generic utterance with an explicit
 * uncertainty response, without asserting the question's premise. */
static const char co_reply_uncertainty_text[]="I heard your question, but I cannot give you a reliable answer.";
static int co_reply_realize(sqlite3 *db,const char *policy,const char *key){
 sqlite3_stmt *q=NULL;char hash[65];int ok=0;
 hex_digest((const unsigned char*)co_reply_uncertainty_text,strlen(co_reply_uncertainty_text),hash);
 if(sqlite3_prepare_v2(db,"UPDATE main.emissions SET content=?2,content_sha256=?3 WHERE delivery_key=?1 AND state='prepared'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||!TEXT(2,co_reply_uncertainty_text)||!TEXT(3,hash)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"UPDATE main.meta SET value=json_set(value,'$.intent','uncertainty_reply','$.content_sha256',?2,'$.activity_memory_id',NULL,'$.operation',NULL) WHERE key='expression:tower-intent:'||?1 AND json_extract(value,'$.status')='prepared' AND json_type(value,'$.reply_candidate')='object'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!TEXT(2,hash)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 ok=1;
 done:sqlite3_finalize(q);return ok;
}
/* The caller owns the existing authenticated ACK transaction. An old
 * candidate on a non-reply emission is audit context only, never consumed. */
static int co_reply_intention(sqlite3 *db,const char *policy,const char *key,const min_receipt *receipt,int state,const char *memory,const char *event){
 sqlite3_stmt *q=NULL;char hash[65];int rc,ok=0;char *incoming=NULL;const char *v;
 if(sqlite3_prepare_v2(db,"SELECT json_extract(value,'$.intent') FROM main.meta WHERE key='expression:tower-intent:'||?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 if(!eq(q,0,"uncertainty_reply")){ok=sqlite3_step(q)==SQLITE_DONE;goto done;}
 if(sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 hex_digest((const unsigned char*)co_reply_uncertainty_text,strlen(co_reply_uncertainty_text),hash);
 if(strcmp(hash,receipt->digest)||receipt->tick>=LLONG_MAX-1||(state!=1&&state!=3)||((memory==NULL)!=(event==NULL)))goto done;
 if(sqlite3_prepare_v2(db,"SELECT i.key FROM main.meta p JOIN main.meta i ON i.key='expression:event-intent:'||json_extract(p.value,'$.reply_candidate.event_id') WHERE p.key='expression:tower-intent:'||?1 AND json_extract(i.value,'$.event_id')=json_extract(p.value,'$.reply_candidate.event_id') AND json_extract(i.value,'$.actor')=json_extract(p.value,'$.reply_candidate.actor') AND json_extract(i.value,'$.memory_id')=json_extract(p.value,'$.reply_candidate.memory_id') AND json_extract(i.value,'$.content_sha256')=json_extract(p.value,'$.reply_candidate.content_sha256') AND json_extract(i.value,'$.intent')='consider_reply' AND ((?2=1 AND json_extract(i.value,'$.status')='unresolved') OR (?2=3 AND json_extract(i.value,'$.status')='responded' AND json_extract(i.value,'$.reply_delivery_key')=?3 AND json_extract(i.value,'$.resolved_tick')=?4 AND json_extract(i.value,'$.reply_memory_id')=json_extract(p.value,'$.self_heard_memory_id') AND json_extract(i.value,'$.reply_event_id')=json_extract(p.value,'$.self_heard_event_id')))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,state)||!TEXT(3,key)||!INT(4,receipt->tick+1))goto done;
 rc=sqlite3_step(q);
 if(rc!=SQLITE_ROW||!(v=col_text(q,0))||!(incoming=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(state==1&&memory&&event){
  if(sqlite3_prepare_v2(db,"UPDATE main.meta SET value=json_set(value,'$.status','responded','$.reply_delivery_key',?2,'$.resolved_tick',?3,'$.reply_memory_id',?4,'$.reply_event_id',?5) WHERE key=?1 AND json_extract(value,'$.status')='unresolved'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,incoming)||!TEXT(2,key)||!INT(3,receipt->tick+1)||!TEXT(4,memory)||!TEXT(5,event)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 }
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(incoming);return ok;
}
