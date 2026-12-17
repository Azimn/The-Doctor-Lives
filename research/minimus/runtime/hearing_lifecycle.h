/* RT-N06: source-bound acquisition of an already acknowledged local emission.
 * Original quiet Experience/BrainStore/Ipseity path, legacy v0.4 neural profile.
 * No raw caller text, new output, arbitrary event kind, or motor authority. */
#ifndef MINIMUS_HEARING_LIFECYCLE_H
#define MINIMUS_HEARING_LIFECYCLE_H
static const char hearing_prefix[]="I see my words appear in the conversation: \xe2\x80\x9c";
static const char hearing_end[]="\xe2\x80\x9d";
static const char hearing_fallback[]="I see that my reply has been written to the conversation.";
typedef struct {char utc[40],recorded[40],date[16],beat[8];} HearingTime;
static int hearing_time(sqlite3 *db,HearingTime *t){
 sqlite3_stmt *q=NULL;const char *v;int ok=0;
 const char *sql="SELECT strftime('%Y-%m-%dT%H:%M:%S','now'),strftime('%Y-%m-%d','now','+1 hour'),CAST(((CAST(strftime('%H','now','+1 hour') AS INTEGER)*3600+CAST(strftime('%M','now','+1 hour') AS INTEGER)*60+CAST(strftime('%S','now','+1 hour') AS INTEGER))*1000)/86400 AS INTEGER)";
 if(sqlite3_prepare_v2(db,sql,-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||strlen(v)!=19)goto done;
 if(snprintf(t->utc,sizeof t->utc,"%s+00:00",v)!=25||snprintf(t->recorded,sizeof t->recorded,"%s.000000Z",v)!=27)goto done;
 v=col_text(q,1);if(!v||strlen(v)!=10)goto done;memcpy(t->date,v,11);
 if(sqlite3_column_type(q,2)!=SQLITE_INTEGER||sqlite3_column_int(q,2)<0||sqlite3_column_int(q,2)>999||snprintf(t->beat,sizeof t->beat,"@%03d",sqlite3_column_int(q,2))!=4)goto done;
 ok=1;
 done:sqlite3_finalize(q);return ok;
}
static void hearing_id(const char *prefix,char out[37]){
 unsigned char random[16];unsigned i;static const char hex[]="0123456789abcdef";
 sqlite3_randomness(16,random);memcpy(out,prefix,4);
 for(i=0;i<16;i++){out[4+2*i]=hex[random[i]>>4];out[5+2*i]=hex[random[i]&15];}out[36]=0;
}
/* Exact Python json.dumps ensure_ascii=True string representation for original
 * event and classification payloads. Canonical history uses original IP-N02. */
static void hearing_u16(sqlite3_str *s,uint32_t c){
 char b[6]={'\\','u',0,0,0,0};unsigned i;const char *hex="0123456789abcdef";
 for(i=0;i<4;i++)b[i+2]=hex[(c>>(12-4*i))&15];
 sqlite3_str_append(s,b,6);
}
static int hearing_json_text(sqlite3_str *s,const unsigned char *p,size_t n){
 size_t i=0;uint32_t c;sqlite3_str_appendchar(s,1,'"');
 while(i<n){
  if(!sd_utf8(p,n,&i,&c))return 0;
  switch(c){
  case '"':sqlite3_str_appendall(s,"\\\"");break;
  case '\\':sqlite3_str_appendall(s,"\\\\");break;
  case '\b':sqlite3_str_appendall(s,"\\b");break;
  case '\f':sqlite3_str_appendall(s,"\\f");break;
  case '\n':sqlite3_str_appendall(s,"\\n");break;
  case '\r':sqlite3_str_appendall(s,"\\r");break;
  case '\t':sqlite3_str_appendall(s,"\\t");break;
  default:
   if(c<32||(c>=127&&c<=0xffff))hearing_u16(s,c);
   else if(c>0xffff){c-=0x10000;hearing_u16(s,0xd800+(c>>10));hearing_u16(s,0xdc00+(c&1023));}
   else sqlite3_str_appendchar(s,1,(char)c);
  }
 }
 sqlite3_str_appendchar(s,1,'"');return sqlite3_str_errcode(s)==SQLITE_OK;
}
static char *hearing_payload(sqlite3 *db,const unsigned char *text,size_t n,int withheld){
 sqlite3_str *s=sqlite3_str_new(db);int ok;char *v;
 if(!s)return NULL;
 sqlite3_str_appendall(s,"{\"actor\": null, \"scalars\": {\"achievement\": 0.0, \"arousal\": 0.0, \"authority\": 0.0, \"autonomy\": 0.0, \"control\": 0.0, \"creation\": 0.0, \"intimacy\": 0.0, \"isolation\": 0.0, \"novelty\": 0.0, \"social\": 0.0, \"threat\": 0.0, \"valence\": 0.0}, \"tags\": [\"host_attested_emission\"");
 if(withheld)sqlite3_str_appendall(s,", \"content_withheld\"");
 sqlite3_str_appendall(s,"], \"text\": ");ok=hearing_json_text(s,text,n);
 sqlite3_str_appendchar(s,1,'}');v=sqlite3_str_finish(s);if(!ok){sqlite3_free(v);return NULL;}return v;
}
static char *hearing_reason(sqlite3 *db,const char *source){
 sqlite3_str *s=sqlite3_str_new(db);int ok;char *v;if(!s)return NULL;
 sqlite3_str_appendall(s,"{\"basis\": \"The event was ingested as a non-external experience of this running Pretorius instance.\", \"decision\": \"lived_runtime_memory\", \"silent_preawakening_promotion_forbidden\": true, \"source\": ");
 ok=hearing_json_text(s,(const unsigned char*)source,strlen(source));sqlite3_str_appendchar(s,1,'}');
 v=sqlite3_str_finish(s);if(!ok){sqlite3_free(v);return NULL;}return v;
}
static int hearing_text(sqlite3_stmt *q,int i,const unsigned char *p,size_t n){
 return n<=INT_MAX&&sqlite3_bind_text(q,i,(const char*)p,(int)n,SQLITE_TRANSIENT)==SQLITE_OK;
}
static int hearing_prior_history(sqlite3 *db,void *fp){
 sqlite3_stmt *q=NULL;int rc,ok=0;
 if(sqlite3_prepare_v2(db,"SELECT json_extract(item.value,'$.text'),json_type(item.value,'$.text') FROM main.meta AS m,json_each(m.value,'$.content') AS item WHERE m.key LIKE 'ipseity:tower-history:%'",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const unsigned char *text=sqlite3_column_text(q,0);int n=sqlite3_column_bytes(q,0);
  if(!eq(q,1,"text")||!text||n<=0||minimus_fp_unchanged(fp,text,(size_t)n)!=1)goto done;
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}
static int hearing_rows(sqlite3 *db,const char *source,const unsigned char *text,size_t n,int withheld,sqlite3_int64 tick,const char *evt,const char *mem,const HearingTime *stamp){
 sqlite3_stmt *q=NULL;char *payload=hearing_payload(db,text,n,withheld),*reason=hearing_reason(db,source);int ok=0;
 if(!payload||!reason)goto done;
 if(sqlite3_prepare_v2(db,"INSERT INTO events(id,tick,created_at,kind,source,payload_json,evidence_class,external,confidence,parent_id) VALUES(?1,?2,?3,'confirmed_written_utterance',?4,?5,'lived_runtime_memory',0,1.0,NULL)",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,evt)||!INT(2,tick)||!TEXT(3,stamp->utc)||!TEXT(4,source)||!TEXT(5,payload)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO memories(id,created_tick,updated_tick,kind,text,source,evidence_class,external,confidence,authored,base_salience,tags_json,source_event_id) VALUES(?1,?2,?2,'confirmed_written_utterance',?3,?4,'lived_runtime_memory',0,1.0,0,0.4,?5,?6)",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,mem)||!INT(2,tick)||!hearing_text(q,3,text,n)||!TEXT(4,source)||!TEXT(5,withheld?"[\"content_withheld\", \"host_attested_emission\"]":"[\"host_attested_emission\"]")||!TEXT(6,evt)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO memory_timecodes(memory_id,recorded_tick,recorded_utc,recorded_bmt_date,recorded_beat,recording_status,event_time_basis) VALUES(?1,?2,?3,?4,?5,'runtime_recorded','unknown')",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,mem)||!INT(2,tick)||!TEXT(3,stamp->recorded)||!TEXT(4,stamp->date)||!TEXT(5,stamp->beat)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT OR REPLACE INTO memory_classifications(memory_id,autobiographical_class,event_subtype,canon_rank,continuity,material_category,wording,classification_reasoning_json,status,predecessor_memory_id,classifier,classified_at) VALUES(?1,'lived_runtime_memory','confirmed_written_utterance',NULL,'runtime','autobiography','quoted',?2,'active',NULL,'PretoriusBrain.ingest',?3)",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,mem)||!TEXT(2,reason)||!TEXT(3,stamp->utc)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(payload);sqlite3_free(reason);return ok;
}
static int hearing_history(sqlite3 *db,const Boundary *b,const unsigned char *text,size_t n,sqlite3_int64 tick,const char *evt,const char *mem){
 sqlite3_stmt *q=NULL;char *content=NULL,*key=NULL;const char *v;int ok=0;
 key=sqlite3_mprintf(PREFIX "acquisition:%s",mem);if(!key)goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_array(json_object('attribution','self_observed','external',json('false'),'mode','self_perception','organ','Expression','source_refs',json_array(?1,?2),'text',?3))",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,mem)||!TEXT(2,evt)||!hearing_text(q,3,text,n)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(content=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT minimus_pack_append(?1,'acquisition',?2,?3,?4)",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,key)||!TEXT(2,content)||!TEXT(3,b->head)||!INT(4,tick)||sqlite3_step(q)!=SQLITE_ROW||!col_text(q,0))goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(content);sqlite3_free(key);return ok;
}
static int hearing_find(sqlite3 *db,const char *source,sqlite3_int64 tick,char evt[37],char mem[37]){
 sqlite3_stmt *q=NULL;const char *e,*m;int rc,result=-1;
 if(sqlite3_prepare_v2(db,"SELECT source_event_id,id,created_tick FROM memories WHERE source=?1 AND kind='confirmed_written_utterance' AND evidence_class='lived_runtime_memory' AND external=0",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,source))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_DONE){result=0;goto done;}
 if(rc!=SQLITE_ROW||!(e=col_text(q,0))||!(m=col_text(q,1))||strlen(e)!=36||strlen(m)!=36||
  strncmp(e,"evt_",4)||strncmp(m,"mem_",4)||strspn(e+4,"0123456789abcdef")!=32||strspn(m+4,"0123456789abcdef")!=32||
  sqlite3_column_int64(q,2)!=tick)goto done;
 memcpy(evt,e,37);memcpy(mem,m,37);if(sqlite3_step(q)==SQLITE_DONE)result=1;
 done:sqlite3_finalize(q);return result;
}
/* Supply certified operations only from the current runtime. The pinned
 * baseline also includes this header, but has no certified definitions. */
typedef struct {
 int (*read_boundary)(sqlite3*,Boundary*);
 int (*append_history)(sqlite3*,const Boundary*,const unsigned char*,size_t,sqlite3_int64,const char*,const char*);
 int (*update_needs)(sqlite3*,sqlite3_int64,const double*);
 int (*event_cognition)(sqlite3*,Current*,sqlite3_int64,const unsigned char*,size_t,const double*,const char*,const char*,const char*,const HearingTime*,char**,int*,int*);
 int (*link_reply)(sqlite3*,const char*,const char*,const char*,const char*,sqlite3_int64);
} HearingCertifiedOps;
static void hearing_result(const char *evt,const char *mem,sqlite3_int64 tick,sqlite3_int64 neural,const char *hash,int replay,int thought){
 printf("{\"scope\":\"acknowledged_self_perception_acquisition\",\"event_id\":\"%s\",\"memory_id\":\"%s\",\"waking_tick\":%lld,\"neural_tick\":%lld,\"checkpoint_sha256\":\"%s\",\"replayed\":%s,\"motor_authority\":false,\"deliberation_performed\":%s}\n",evt,mem,(long long)tick,(long long)neural,hash,replay?"true":"false",thought?"true":"false");
}
static int hear_ack_core(sqlite3 *db,Current *c,const Boundary *b,const char *key,const HearingCertifiedOps *ops){
 const int certified=ops!=NULL;
 sqlite3_stmt *q=NULL;min_receipt receipt;void *fp=NULL;unsigned char *text=NULL;char *source=NULL,*lab=NULL,*projection=NULL;
 char evt[37],mem[37],request[70],keyhash[65],intent[65],hash[65],prior_digest[65];
 size_t len=strlen(key),n=0;int rc,withheld=0,flags,ok=0,changed=0,thought=0;sqlite3_int64 wake,rev,next,afterwake,afterrev;
 Boundary after={0};Bytes image={0};HearingTime stamp;SDHash h;double scalars[12]={0};Current next_c;
 if(!len||len>1024||!valid_int(b->wake,&wake)||!valid_int(b->rev,&rev)||wake>=LLONG_MAX-1||rev>=LLONG_MAX-(certified?8:2)||
  (certified&&(!b->world||*b->world||!strncmp(key,"tower-conversation:",19)))||
  get(db,"ipseity:laboratory-ownership-required:v1",&lab)||!lab||!expression_schema(db)||
  min_speech_inspect_snapshot(db,(min_span){key,(int)len},&receipt)!=3||
  receipt.tick>=LLONG_MAX-1||receipt.neural_tick>=LLONG_MAX-1)goto done;
 next=receipt.tick+1;source=sqlite3_mprintf("local-emission:%s",key);if(!source)goto done;
 hex_digest((const unsigned char*)key,len,keyhash);if(snprintf(request,sizeof request,"hear:%s",keyhash)!=69)goto done;
 sd_init(&h);sd_str(&h,certified?"MINIMUS:AS004:certified-self-hearing:v1\n":"MINIMUS:RT-N06:acknowledged-self-hearing:v1\n");custody_u64(&h,len);sd_add(&h,key,len);sd_str(&h,receipt.digest);custody_u64(&h,(uint64_t)receipt.tick);custody_u64(&h,(uint64_t)receipt.neural_tick);sd_final(&h,intent);
 /* Exact replay of an already admitted native source returns the original
  * IDs and checkpoint receipt; never repeat even after subsequent cognition. */
 if(sqlite3_prepare_v2(db,"SELECT input_sha,prior_tick,final_tick,checkpoint_sha FROM minimus_native_requests WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){
  const char *saved=col_text(q,3);
  if(!eq(q,0,intent)||sqlite3_column_int64(q,1)!=receipt.neural_tick||sqlite3_column_int64(q,2)!=receipt.neural_tick+1||!saved||strlen(saved)!=64||
   hearing_find(db,source,next,evt,mem)!=1)goto done;
  memcpy(hash,saved,65);sqlite3_finalize(q);q=NULL;
  if(certified){
   char event_hash[65],tid[41];
   hex_digest((const unsigned char*)evt,strlen(evt),event_hash);snprintf(tid,sizeof tid,"thought_%.32s",event_hash);
   if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM main.thoughts WHERE id=?1 AND tick=?2 AND trigger='event')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,tid)||!INT(2,next)||sqlite3_step(q)!=SQLITE_ROW)goto done;
   thought=sqlite3_column_int(q,0);sqlite3_finalize(q);q=NULL;
  }
  if(!EXEC("COMMIT"))goto done;
  hearing_result(evt,mem,next,receipt.neural_tick+1,hash,1,thought);ok=1;goto done;
 }
 if(rc!=SQLITE_DONE||receipt.tick!=wake||receipt.neural_tick!=c->tick||c->generation==LLONG_MAX||
  hearing_find(db,source,next,evt,mem)!=0)goto done;
 sqlite3_finalize(q);q=NULL;
 /* The certified path executes the original concern-triggered thought.
  * The legacy path still refuses it rather than silently skipping it. */
 if(sqlite3_prepare_v2(db,"SELECT (?2=0 AND EXISTS(SELECT 1 FROM concerns WHERE status='open')) OR EXISTS(SELECT 1 FROM memories WHERE source=?1) OR EXISTS(SELECT 1 FROM events WHERE source=?1)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,source)||!INT(2,certified)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0))goto done;
 sqlite3_finalize(q);q=NULL;
 if(!(fp=minimus_fp_new())||(!certified&&!hearing_prior_history(db,fp))||!minimus_state_digest(db,prior_digest))goto done;
 n=sizeof hearing_prefix-1+(size_t)receipt.text_n+sizeof hearing_end-1;
 text=malloc(n+1>sizeof hearing_fallback?n+1:sizeof hearing_fallback);if(!text)goto done;
 memcpy(text,hearing_prefix,sizeof hearing_prefix-1);
 memcpy(text+sizeof hearing_prefix-1,receipt.text,(size_t)receipt.text_n);
 memcpy(text+sizeof hearing_prefix-1+receipt.text_n,hearing_end,sizeof hearing_end);
 flags=minimus_fp_flags(fp,text,n);if(flags<0)goto done;
 /* The original Experience constructor withholds control/implementation
  * leakage. Engineering-only markers are rejected by the subject gate,
  * not silently replaced unless the original constructor would do so. */
 if(flags&(4|8)){withheld=1;n=sizeof hearing_fallback-1;memcpy(text,hearing_fallback,n+1);}
 if(minimus_fp_unchanged(fp,text,n)!=1||(certified&&strlen((const char*)text)!=n)||!hearing_time(db,&stamp))goto done;
 hearing_id("evt_",evt);hearing_id("mem_",mem);
 if(sqlite3_extension_init(db,NULL,NULL)!=SQLITE_OK||sqlite3_prepare_v2(db,"SELECT minimus_clock(1)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=next)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!hearing_rows(db,source,text,n,withheld,next,evt,mem,&stamp))goto done;
 if(certified){
  if(!ops->append_history(db,b,text,n,next,evt,mem)||!ops->update_needs(db,next,scalars))goto done;
 }else if(!hearing_history(db,b,text,n,next,evt,mem)||!native_update_needs(db,next,1))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE commitments SET status='overdue',updated_tick=?1 WHERE status='open' AND due_tick IS NOT NULL AND due_tick<?1",-1,&q,NULL)!=SQLITE_OK||!INT(1,next)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;rt_fault("hearing-acquired");
 /* Legacy v0.4 has only the twelve Experience scalar inputs. The original
  * neutral Experience uses zero for all; its extra felt-need dict keys are
  * ignored by this exact encoder profile, not by future expanded profiles. */
 if(minimus_encode(text,n,scalars,-1,x)!=0||!finite_array(x,D))goto done;
 step(0.0f,1);if(!valid()||s.tick!=(uint64_t)(receipt.neural_tick+1)||!save_image(&image))goto done;
 hex_digest(image.bytes,image.n,hash);
 if(certified){
  next_c=*c;next_c.tick=(sqlite3_int64)s.tick;memcpy(next_c.hash,hash,65);
  if(!ops->event_cognition(db,&next_c,next,text,n,scalars,evt,source,NULL,&stamp,&projection,&changed,&thought)||changed)goto done;
 }
 if(!(certified?ops->read_boundary(db,&after):boundary(db,&after))||!valid_int(after.wake,&afterwake)||!valid_int(after.rev,&afterrev)||afterwake!=next||afterrev!=rev+(certified?3+3*thought:2)||
  after.count!=b->count+(certified?2+2*thought:1)||strcmp(after.world,b->world))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE minimus_native_checkpoint SET checkpoint=?1,sha=?2,neural_tick=?3,generation=?4,waking_tick=?5,revision=?6,history_head=?7 WHERE id=1 AND generation=?8 AND neural_tick=?9",-1,&q,NULL)!=SQLITE_OK||
  !BLOB(1,image.bytes,image.n)||!TEXT(2,hash)||!INT(3,s.tick)||!INT(4,c->generation+1)||!TEXT(5,after.wake)||!TEXT(6,after.rev)||!TEXT(7,after.head)||
  !INT(8,c->generation)||!INT(9,c->tick)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;rt_fault("hearing-neural-written");
 if(sqlite3_prepare_v2(db,"INSERT INTO minimus_native_requests VALUES(?1,?2,?3,?4,?5,?6)",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,request)||!TEXT(2,intent)||!INT(3,c->tick)||!INT(4,s.tick)||!TEXT(5,hash)||!INT(6,c->generation+1)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(certified&&!withheld&&ops->link_reply&&!ops->link_reply(db,key,evt,mem,receipt.digest,next))goto done;
 if(!custody_write(db,0,NULL))goto done;
 rt_fault("hearing-before-commit");if(!EXEC("COMMIT"))goto done;rt_fault("hearing-after-commit");
 hearing_result(evt,mem,next,(sqlite3_int64)s.tick,hash,0,thought);ok=1;
 done:sqlite3_finalize(q);minimus_fp_free(fp);free(text);sqlite3_free(source);sqlite3_free(lab);sqlite3_free(projection);release_bytes(&image);release_boundary(&after);return ok;
}
/* Keep the four-argument legacy API and its exact neutral semantics. */
static int hear_ack(sqlite3 *db,Current *c,const Boundary *b,const char *key){
 return hear_ack_core(db,c,b,key,NULL);
}
#endif
