/* Certified PretoriusBrain.sleep: associative recurrent replay only.
 * One owning transaction, one clock, one recurrent image. No imagined
 * experience, world authorization, or assertion of autonomous sleep choice.
 * Batch atomicity is stronger than the reference's pending replay records:
 * a crash before commit restores the entire input state. */
#ifndef MINIMUS_CERTIFIED_SLEEP_H
#define MINIMUS_CERTIFIED_SLEEP_H
static void co_sleep_receipt(const char *id,sqlite3_int64 wake,sqlite3_int64 prior,sqlite3_int64 end,sqlite3_int64 count,const char *hash,int replay){
 printf("{\"scope\":\"certified_unconscious_replay\",\"request\":\"%s\",\"waking_tick\":%lld,\"prior_neural_tick\":%lld,\"neural_tick\":%lld,\"requested_replays\":%lld,\"fragments\":%lld,\"checkpoint_sha256\":\"%s\",\"replayed\":%s,\"experienced_dream\":false,\"motor_authority\":false}\n",id,(long long)wake,(long long)prior,(long long)end,(long long)count,(long long)(end-prior),hash,replay?"true":"false");
}
static int co_sleep(sqlite3 *db,Current *c,const Boundary *b,const char *id,sqlite3_int64 prior,sqlite3_int64 count){
 sqlite3_stmt *q=NULL;sqlite3_str *builder=NULL,*ids=NULL;void *fp=NULL;Boundary after={0};Bytes image={0};HearingTime stamp;
 char request[121],input[65],hash[65],rid[40],*intent=NULL,*fragment_key=NULL,*joined=NULL,*selected=NULL;
 sqlite3_int64 wake,rev,end,afterrev,i,k,n=0;size_t length=0,cut=0,at=0;int rc,ok=0,num;uint32_t cp;double scalars[12]={0};
 if(!request_id(id)||strlen(id)>96||count<1||count>64||!valid_int(b->wake,&wake)||!valid_int(b->rev,&rev)||prior>LLONG_MAX-count||rev>LLONG_MAX-2*count)goto done;
 num=snprintf(request,sizeof request,"certified-sleep:%s",id);if(num<0||(size_t)num>=sizeof request)goto done;
 /* Waking tick and current source state are bound when the first batch
  * executes; request ID and expected prior neural tick prevent replay. */
 intent=sqlite3_mprintf("MINIMUS:AS004:sleep:v1:%s:%lld:%lld",id,(long long)prior,(long long)count);
 if(!intent)goto done;
 hex_digest((const unsigned char*)intent,strlen(intent),input);
 if(sqlite3_prepare_v2(db,"SELECT input_sha,prior_tick,final_tick,checkpoint_sha FROM minimus_native_requests WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){
  const char *saved=col_text(q,3);
  end=sqlite3_column_int64(q,2);
  if(!eq(q,0,input)||sqlite3_column_int64(q,1)!=prior||end<prior||end-prior>count||!saved||strlen(saved)!=64)goto done;
  memcpy(hash,saved,65);sqlite3_finalize(q);q=NULL;
  /* Recover the original waking tick from the first persisted fragment.
   * Empty replay batches have no physiological or cognitive transition. */
  fragment_key=sqlite3_mprintf("%s:0",input);if(!fragment_key)goto done;
  {char fhash[65];hex_digest((const unsigned char*)fragment_key,strlen(fragment_key),fhash);snprintf(rid,sizeof rid,"replay_%.32s",fhash);}
  if(end>prior){
   if(sqlite3_prepare_v2(db,"SELECT tick FROM sleep_fragments WHERE id=?1 AND trigger='associative_replay'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,rid)||sqlite3_step(q)!=SQLITE_ROW)goto done;
   wake=sqlite3_column_int64(q,0);sqlite3_finalize(q);q=NULL;
  }
  if(!EXEC("COMMIT"))goto done;
  co_sleep_receipt(id,wake,prior,end,count,hash,1);ok=1;goto done;
 }
 if(rc!=SQLITE_DONE||prior!=c->tick||c->generation==LLONG_MAX||!(fp=minimus_fp_new())||sqlite3_extension_init(db,NULL,NULL)!=SQLITE_OK)goto done;
 sqlite3_finalize(q);q=NULL;
 /* The original profile's extra felt-needs keys are not encoder scalar
  * channels (same invariant as neutral RT-N08). No reward or new input. */
 for(i=0;i<count;i++){
  if(!co_clear_scratch(db)||!rt10_certified_retrieve(db,fp,wake,(const unsigned char*)"",0,10))goto done;
  if(sqlite3_prepare_v2(db,"SELECT count(*) FROM rt10_ranked",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
  n=sqlite3_column_int64(q,0);sqlite3_finalize(q);q=NULL;
  if(n<0||n>10)goto done;
  if(!n)break;
  if(sqlite3_prepare_v2(db,"WITH ordered AS (SELECT id,text,row_number() OVER(ORDER BY activated DESC,updated_tick DESC,created_tick DESC,id DESC)-1 pos FROM rt10_ranked) SELECT id,text FROM ordered ORDER BY (pos-?1+?2)%?2 LIMIT 3",-1,&q,NULL)!=SQLITE_OK||!INT(1,i%n)||!INT(2,n))goto done;
  builder=sqlite3_str_new(db);ids=sqlite3_str_new(db);if(!builder||!ids)goto done;
  sqlite3_str_appendchar(ids,1,'[');k=0;
  while((rc=sqlite3_step(q))==SQLITE_ROW){
   const unsigned char *v=sqlite3_column_text(q,1);const char *mid=col_text(q,0);int bytes=sqlite3_column_bytes(q,1);
   if(!v||!mid||bytes<0)goto done;
   if(k++){sqlite3_str_appendall(builder," | ");sqlite3_str_appendchar(ids,1,',');}
   sqlite3_str_append(builder,(const char*)v,bytes);if(!bridge_json(ids,mid))goto done;
  }
  if(rc!=SQLITE_DONE||k!=(n<3?n:3))goto done;
  sqlite3_finalize(q);q=NULL;sqlite3_str_appendchar(ids,1,']');
  if(sqlite3_str_errcode(builder)!=SQLITE_OK||sqlite3_str_errcode(ids)!=SQLITE_OK)goto done;
  length=(size_t)sqlite3_str_length(builder);joined=sqlite3_str_finish(builder);builder=NULL;selected=sqlite3_str_finish(ids);ids=NULL;
  if(!joined||!selected||!hearing_time(db,&stamp))goto done;
  /* Python [:1000] counts Unicode codepoints, not UTF-8 bytes. The
   * untruncated text goes to the original encoder. */
  cut=0;at=0;
  while(cut<length&&at<1000){if(!sd_utf8((const unsigned char*)joined,length,&cut,&cp))goto done;at++;}
  fragment_key=sqlite3_mprintf("%s:%lld",input,(long long)i);if(!fragment_key)goto done;
  {char fhash[65];hex_digest((const unsigned char*)fragment_key,strlen(fragment_key),fhash);snprintf(rid,sizeof rid,"replay_%.32s",fhash);}
  sqlite3_free(fragment_key);fragment_key=NULL;
  if(sqlite3_prepare_v2(db,"INSERT INTO sleep_fragments(id,tick,created_at,trigger,record_ids_json,summary) VALUES(?1,?2,?3,'associative_replay_pending',?4,?5)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,rid)||!INT(2,wake)||!TEXT(3,stamp.utc)||!TEXT(4,selected)||!hearing_text(q,5,(const unsigned char*)joined,cut)||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_prepare_v2(db,"SELECT minimus_clock(0)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=rev+2*i+1)goto done;
  sqlite3_finalize(q);q=NULL;rt_fault("sleep-pending");
  if(minimus_encode((const unsigned char*)joined,length,scalars,-1,x)!=0||!finite_array(x,D))goto done;
  step(0.0f,1);if(!valid()||s.tick!=(uint64_t)(prior+i+1))goto done;
  rt_fault("sleep-recurrent");
  if(sqlite3_prepare_v2(db,"UPDATE memories SET rehearsal_count=rehearsal_count+1,last_rehearsed_tick=?1,updated_tick=?1 WHERE active=1 AND id IN (SELECT value FROM json_each(?2)) AND NOT(kind='dream_recollection' AND evidence_class='dreamed_not_lived')",-1,&q,NULL)!=SQLITE_OK||!INT(1,wake)||!TEXT(2,selected)||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_prepare_v2(db,"UPDATE sleep_fragments SET trigger='associative_replay' WHERE id=?1 AND trigger='associative_replay_pending'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,rid)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_prepare_v2(db,"SELECT minimus_clock(0)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=rev+2*i+2)goto done;
  sqlite3_finalize(q);q=NULL;sqlite3_free(joined);joined=NULL;sqlite3_free(selected);selected=NULL;rt_fault("sleep-rehearsed");
 }
 end=(sqlite3_int64)s.tick;
 /* An empty archive must not generate artificial experience or recurrence.
  * Refuse an empty batch rather than mint a zero-fragment durable receipt. */
 if(end==prior||end-prior!=i||!save_image(&image)||!co_quiet_boundary(db,&after)||!valid_int(after.rev,&afterrev)||afterrev!=rev+2*i||strcmp(after.wake,b->wake)||strcmp(after.head,b->head)||strcmp(after.world,b->world)||after.count!=b->count)goto done;
 hex_digest(image.bytes,image.n,hash);
 if(sqlite3_prepare_v2(db,"UPDATE minimus_native_checkpoint SET checkpoint=?1,sha=?2,neural_tick=?3,generation=?4,revision=?5 WHERE id=1 AND neural_tick=?6 AND generation=?7",-1,&q,NULL)!=SQLITE_OK||!BLOB(1,image.bytes,image.n)||!TEXT(2,hash)||!INT(3,end)||!INT(4,c->generation+1)||!TEXT(5,after.rev)||!INT(6,prior)||!INT(7,c->generation)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO minimus_native_requests VALUES(?1,?2,?3,?4,?5,?6)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request)||!TEXT(2,input)||!INT(3,prior)||!INT(4,end)||!TEXT(5,hash)||!INT(6,c->generation+1)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!custody_write(db,0,NULL))goto done;
 rt_fault("sleep-before-commit");if(!EXEC("COMMIT"))goto done;rt_fault("sleep-after-commit");
 co_sleep_receipt(id,wake,prior,end,count,hash,0);ok=1;
 done:sqlite3_finalize(q);minimus_fp_free(fp);release_boundary(&after);release_bytes(&image);
 if(builder)sqlite3_free(sqlite3_str_finish(builder));
 if(ids)sqlite3_free(sqlite3_str_finish(ids));
 sqlite3_free(intent);sqlite3_free(fragment_key);sqlite3_free(joined);sqlite3_free(selected);return ok;
}
#endif
