/* RT-N08: authenticated neutral visual/auditory acquisition.
 * Provision the source registry in a trusted frozen subject snapshot, then
 * pin it through the existing custody seal. No runtime source enrollment. */
#ifndef MINIMUS_SENSORY_LIFECYCLE_H
#define MINIMUS_SENSORY_LIFECYCLE_H
static int tsp_ingress_allowed(sqlite3 *db,const char *epoch,const char *kind,const char *event);
static int sensory_id(const char *v){
 size_t n=strlen(v);return n>0&&n<=64&&strspn(v,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")==n;
}
static char *sensory_source(const char *id,const char *type,const char *event){
 if(!sensory_id(id)||!sensory_id(event)||(strcmp(type,"visual")&&strcmp(type,"auditory")))return NULL;
 return sqlite3_mprintf("laboratory-home:sensory:%s:%s:%s",type,id,event);
}
static int sensory_unhex(const char *v,unsigned char out[32]){
 static const char *digits="0123456789abcdef";size_t i;const char *a,*b;
 if(strlen(v)!=64)return 0;
 for(i=0;i<32;i++){a=strchr(digits,v[2*i]);b=strchr(digits,v[2*i+1]);if(!a||!b)return 0;out[i]=(unsigned char)(((a-digits)<<4)|(b-digits));}
 return 1;
}
static int sensory_hmac(const char *key,const char *msg,size_t n,char out[65]){
 unsigned char secret[32],pad[64],inner[32];char hex[65];SDHash h;size_t i;
 if(!sensory_unhex(key,secret))return 0;
 for(i=0;i<64;i++)pad[i]=(unsigned char)((i<32?secret[i]:0)^0x36);
 sd_init(&h);sd_add(&h,pad,64);sd_add(&h,msg,n);sd_final(&h,hex);
 if(!sensory_unhex(hex,inner))return 0;
 for(i=0;i<64;i++)pad[i]=(unsigned char)((i<32?secret[i]:0)^0x5c);
 sd_init(&h);sd_add(&h,pad,64);sd_add(&h,inner,32);sd_final(&h,out);
 memset(secret,0,sizeof secret);memset(pad,0,sizeof pad);memset(inner,0,sizeof inner);
 return 1;
}
static int sensory_equal(const unsigned char *a,const char *b,size_t n){
 unsigned diff=0;size_t i;for(i=0;i<n;i++)diff|=(unsigned)(a[i]^(unsigned char)b[i]);return diff==0;
}
static int sensory_request(const char *source,char out[71]){
 char hash[65];hex_digest((const unsigned char*)source,strlen(source),hash);
 return snprintf(out,71,"sense:%s",hash)==70;
}
/* Match original world projector's normalized single-line text domain.
 * Non-ASCII letters are allowed, Unicode whitespace is not laundered. */
static int sensory_normalized(const unsigned char *text,size_t n){
 size_t i=0;uint32_t cp;int space=1;
 if(!n||n>16384)return 0;
 while(i<n){
  if(!sd_utf8(text,n,&i,&cp)||cp<32||cp==127||cp==133||cp==160||cp==5760||
   (cp>=8192&&cp<=8202)||cp==8232||cp==8233||cp==8239||cp==8287||cp==12288)return 0;
  if(cp==32&&space)return 0;
  space=cp==32;
 }
 return !space;
}
/* Parse the bounded authenticated vector. The source signs its exact bytes
 * in a separate domain. No actor, authority claim, or unported concern /
 * thought may be synthesized by this narrowly scoped observation path. */
static int sensory_appraisal(sqlite3 *db,const Bytes *raw,double values[12]){
 sqlite3_stmt *q=NULL;int rc,n=0,ok=0;
 if(!raw||!raw->bytes||!raw->n||raw->n>1024||memchr(raw->bytes,0,raw->n))return 0;
 if(sqlite3_prepare_v2(db,"SELECT json_valid(?1),json_type(?1),json_array_length(?1)",-1,&q,NULL)!=SQLITE_OK||!hearing_text(q,1,raw->bytes,raw->n)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0)!=1||!eq(q,1,"array")||sqlite3_column_int(q,2)!=12)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT value,type FROM json_each(?1) ORDER BY CAST(key AS INTEGER)",-1,&q,NULL)!=SQLITE_OK||!hearing_text(q,1,raw->bytes,raw->n))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  double v=sqlite3_column_double(q,0);
  if(n>=12||(!eq(q,1,"integer")&&!eq(q,1,"real"))||!isfinite(v)||fabs(v)>1.)goto done;
  values[n++]=v;
 }
 if(rc!=SQLITE_DONE||n!=12)goto done;
 /* Use original concern and cognitive pressure, conservatively excluding
  * all potential deliberative cases, even when fatigue raises threshold. */
 /* Valid vectors are evaluated by the owning cognitive transition. */
 ok=1;
 done:sqlite3_finalize(q);return ok;
}
static int sensory_actor(const char *actor){
 size_t i,n=strlen(actor);unsigned char c;
 if(!n||n>80||!sensory_normalized((const unsigned char*)actor,n))return 0;
 c=(unsigned char)actor[0];if(!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')))return 0;
 for(i=0;i<n;i++){
  c=(unsigned char)actor[i];
  if(!((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')||c==' '||c=='.'||c==','||c=='\''||c=='_'||c=='-'))return 0;
 }
 return 1;
}
static char *sensory_payload(sqlite3 *db,const unsigned char *text,size_t n,int withheld,const double *values,const char *actor){
 static const char *keys[]={"achievement","arousal","authority","autonomy","control","creation","intimacy","isolation","novelty","social","threat","valence"};
 static const int ix[]={6,1,3,4,10,11,9,7,5,2,8,0};
 sqlite3_str *s=sqlite3_str_new(db);int ok=0,i;char *v,number[64];
 if(!s)return NULL;
 sqlite3_str_appendall(s,"{\"actor\": ");
 if(actor){if(!hearing_json_text(s,(const unsigned char*)actor,strlen(actor)))goto done;}
 else sqlite3_str_appendall(s,"null");
 sqlite3_str_appendall(s,", \"scalars\": {");
 for(i=0;i<12;i++){
  if(!sd_double(values?values[ix[i]]:0.,number))goto done;
  sqlite3_str_appendf(s,"%s\"%s\": %s",i?", ":"",keys[i],number);
 }
 sqlite3_str_appendall(s,"}, \"tags\": [\"ingress:world\"");
 if(withheld)sqlite3_str_appendall(s,", \"content_withheld\"");
 sqlite3_str_appendall(s,"], \"text\": ");ok=hearing_json_text(s,text,n);
 sqlite3_str_appendchar(s,1,'}');
 done:v=sqlite3_str_finish(s);if(!ok){sqlite3_free(v);return NULL;}return v;
}
static int sensory_rows(sqlite3 *db,const char *source,const unsigned char *text,size_t n,int withheld,sqlite3_int64 tick,const char *evt,const char *mem,const HearingTime *stamp,const double *appraisal,const char *actor,const char *kind){
 sqlite3_stmt *q=NULL;char *payload=sensory_payload(db,text,n,withheld,appraisal,actor),*reason=hearing_reason(db,source);int ok=0;
 double base=appraisal?fmax(.25,fmin(.95,.40+.16*fabs(appraisal[0])+.12*fabs(appraisal[1])+.11*fmax(appraisal[5],0.)+.14*fmax(appraisal[8],0.))):.4;
 if(!payload||!reason)goto done;
 if(sqlite3_prepare_v2(db,"INSERT INTO events(id,tick,created_at,kind,source,payload_json,evidence_class,external,confidence,parent_id) VALUES(?1,?2,?3,?6,?4,?5,'lived_runtime_memory',0,1.0,NULL)",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,evt)||!INT(2,tick)||!TEXT(3,stamp->utc)||!TEXT(4,source)||!TEXT(5,payload)||!TEXT(6,kind)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO memories(id,created_tick,updated_tick,kind,text,source,evidence_class,external,confidence,authored,base_salience,tags_json,source_event_id) VALUES(?1,?2,?2,?8,?3,?4,'lived_runtime_memory',0,1.0,0,?7,?5,?6)",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,mem)||!INT(2,tick)||!hearing_text(q,3,text,n)||!TEXT(4,source)||!TEXT(5,withheld?"[\"content_withheld\", \"ingress:world\"]":"[\"ingress:world\"]")||!TEXT(6,evt)||sqlite3_bind_double(q,7,base)!=SQLITE_OK||!TEXT(8,kind)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO memory_timecodes(memory_id,recorded_tick,recorded_utc,recorded_bmt_date,recorded_beat,recording_status,event_time_basis) VALUES(?1,?2,?3,?4,?5,'runtime_recorded','unknown')",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,mem)||!INT(2,tick)||!TEXT(3,stamp->recorded)||!TEXT(4,stamp->date)||!TEXT(5,stamp->beat)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT OR REPLACE INTO memory_classifications(memory_id,autobiographical_class,event_subtype,canon_rank,continuity,material_category,wording,classification_reasoning_json,status,predecessor_memory_id,classifier,classified_at) VALUES(?1,'lived_runtime_memory',?4,NULL,'runtime','autobiography','quoted',?2,'active',NULL,'PretoriusBrain.ingest',?3)",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,mem)||!TEXT(2,reason)||!TEXT(3,stamp->utc)||!TEXT(4,kind)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(payload);sqlite3_free(reason);return ok;
}
static int sensory_history(sqlite3 *db,const Boundary *b,const unsigned char *text,size_t n,sqlite3_int64 tick,const char *evt,const char *mem){
 sqlite3_stmt *q=NULL;char *content=NULL,*key=NULL;const char *v;int ok=0;
 key=sqlite3_mprintf(PREFIX "acquisition:%s",mem);if(!key)goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_array(json_object('attribution','lived','external',json('false'),'mode','percept','organ','Sensus','source_refs',json_array(?1,?2),'text',?3))",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,mem)||!TEXT(2,evt)||!hearing_text(q,3,text,n)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(content=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT minimus_pack_append(?1,'acquisition',?2,?3,?4)",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,key)||!TEXT(2,content)||!TEXT(3,b->head)||!INT(4,tick)||sqlite3_step(q)!=SQLITE_ROW||!col_text(q,0))goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(content);sqlite3_free(key);return ok;
}

static int sensory_inspect(sqlite3 *db,const char *id,const char *type,const char *event){
 sqlite3_stmt *q=NULL;char *source=sensory_source(id,type,event),request[71],*result=NULL;const char *v;int ok=0;
 if(!source||!sensory_request(source,request))goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_object('scope','authenticated_neutral_sensory_ingress','source',e.source,'source_id',?1,'source_type',?2,'source_event',?3,'event_id',e.id,'memory_id',m.id,'waking_tick',e.tick,'text',m.text,'evidence_class',m.evidence_class,'neural_tick',r.final_tick,'checkpoint_sha256',r.checkpoint_sha,'authorization_receipt_sha256',r.input_sha) FROM events e JOIN memories m ON m.source_event_id=e.id JOIN minimus_native_requests r ON r.id=?4 WHERE e.source=?5 AND e.kind IN ('observation','social') AND m.source=e.source AND m.kind=e.kind",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id)||!TEXT(2,type)||!TEXT(3,event)||!TEXT(4,request)||!TEXT(5,source)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(result=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;if(!EXEC("COMMIT"))goto done;
 puts(result);ok=1;
 done:sqlite3_finalize(q);sqlite3_free(result);sqlite3_free(source);return ok;
}
static int co_dream_affect_enabled(void){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_DREAM_AFFECT");
 return mode&&!strcmp(mode,"1");
}
static int co_phanta(sqlite3 *,sqlite3_int64,const char *,const char *,const char *,const char *,int *,int *);
static int co_tower_read_reflection(sqlite3 *,Current *,sqlite3_int64,const char *,const char *,const unsigned char *,size_t,const HearingTime *,int *);
int tt_reconcile(sqlite3 *,const char *,const char *,const char *,const char *,const char *,const char *,const char *,sqlite3_int64);
static int co_social_neural_appraisal(sqlite3 *db,const char *actor,double arousal,double *out);
/* Lexical move evidence belongs to the authenticated acquisition, not a
 * separate dialogue store. Preserve the original bytes and actor. A parser
 * refusal is an explicit unknown, never a reason to lose valid perception.
 * This projection confers no factual or response authority. */
static int sensory_dialogue_moves(sqlite3 *db,const char *source,const char *actor,const unsigned char *text,size_t n,const char *evt,const char *mem,sqlite3_int64 tick,int authored){
 static const char prefix[]="I heard Rosa Brandl say, \xe2\x80\x9c";
 static const char suffix[]="\xe2\x80\x9d";
 static const char lab_prefix[]="I hear ",lab_separator[]=" say: ";
 size_t begin=0,length=n;
 MdMove moves[MD_MAX_MOVES];int count,i,ok=0;
 if(authored){
  /* The pinned provider wraps its own scripted visitor line. Its source
   * actor is independent of the wording. Do not accept lookalike prose. */
  if(strcmp(actor,"Rosa Brandl")||n<=sizeof(prefix)+sizeof(suffix)-2||
     memcmp(text,prefix,sizeof(prefix)-1)||memcmp(text+n-(sizeof(suffix)-1),suffix,sizeof(suffix)-1))return 1;
  begin=sizeof(prefix)-1;length=n-begin-(sizeof(suffix)-1);
 }else{
  size_t p=sizeof(lab_prefix)-1,a=strlen(actor),s=sizeof(lab_separator)-1;
  /* Strip only the exact wrapper for the already authenticated actor.
   * Raw memory, hash, and full-source byte offsets still include it. */
  if(n>p+a+s&&!memcmp(text,lab_prefix,p)&&!memcmp(text+p,actor,a)&&!memcmp(text+p+a,lab_separator,s)){
   begin=p+a+s;length=n-begin;
  }
 }
 count=md_segment((const char*)text+begin,length,moves);
 sqlite3_stmt *q=NULL;sqlite3_str *builder=sqlite3_str_new(db);char *spans=NULL,hash[65];
 if(!builder)return 0;
 sqlite3_str_appendchar(builder,1,'[');
 for(i=0;i<count;i++)sqlite3_str_appendf(builder,"%s{\"offset\":%u,\"length\":%u,\"flags\":%u}",i?",":"",(unsigned)(begin+moves[i].offset),(unsigned)moves[i].length,moves[i].flags);
 sqlite3_str_appendchar(builder,1,']');
 if(sqlite3_str_errcode(builder)!=SQLITE_OK){sqlite3_free(sqlite3_str_finish(builder));return 0;}
 spans=sqlite3_str_finish(builder);if(!spans)return 0;
 hex_digest(text,n,hash);
 if(sqlite3_prepare_v2(db,"INSERT INTO main.meta(key,value) VALUES(?9||?1,json_object('memory_id',?1,'event_id',?2,'source',?3,'actor',?4,'tick',?5,'content_sha256',?6,'status',?7,'spans',json(?8),'authority',?10))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mem)||!TEXT(2,evt)||!TEXT(3,source)||!TEXT(4,actor)||!INT(5,tick)||!TEXT(6,hash)||!TEXT(7,count<0?"unsegmented":"segmented")||!TEXT(8,spans)||!TEXT(9,authored?"expression:witnessed-authored-moves:":"expression:heard-moves:")||!TEXT(10,authored?"authored_witness_lexical_only":"lexical_only")||sqlite3_step(q)!=SQLITE_DONE)goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(spans);return ok;
}
/* The pinned provider uses a stock first-person description for a completed
 * contact even when Expression deliberately said nothing. Admit the verified
 * encounter, not the provider's claim about speech. This helper runs only
 * after the unmodified receipt has been authenticated. */
static int sensory_tower_silent_contact(sqlite3 *db,const char *policy){
 sqlite3_stmt *q=NULL;int rc=-1,step;
 if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.meta WHERE key='expression:tower-withheld:'||?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy))goto done;
 step=sqlite3_step(q);
 if(step==SQLITE_DONE){rc=0;goto done;}
 if(step!=SQLITE_ROW||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.meta t JOIN main.policy_decisions p ON t.key='expression:tower-withheld:'||p.id WHERE p.id=?1 AND p.trigger='native_situated_source_choice' AND p.selected_action='converse' AND json_extract(t.value,'$.reason')='no_new_grounded_content' AND json_extract(t.value,'$.observation_memory_id')=json_extract(p.state_pressure_json,'$.observation_memory_id') AND NOT EXISTS(SELECT 1 FROM main.emissions e WHERE e.delivery_key='tower-conversation:'||p.id)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy))goto done;
 step=sqlite3_step(q);
 if(step==SQLITE_ROW&&sqlite3_step(q)==SQLITE_DONE)rc=1;
 done:sqlite3_finalize(q);return rc;
}
/* Exact named opening only: the authenticated sink and its self-perception
 * prove I wrote, not that Rosa answered. Return no classification for other
 * renderers or historical modes instead of inferring they used this sink. */
static int sensory_tower_written_opening(sqlite3 *db,const char *policy){
 sqlite3_stmt *q=NULL;int rc=-1,step;
 if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.meta WHERE key='expression:tower-intent:'||?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy))goto done;
 step=sqlite3_step(q);
 if(step==SQLITE_DONE){rc=0;goto done;}
 if(step!=SQLITE_ROW||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.meta t JOIN main.emissions e ON e.delivery_key='tower-conversation:'||?1 JOIN main.minimus_native_requests r ON r.id='tower-expression:'||?1 JOIN main.memories m ON m.id=json_extract(t.value,'$.self_heard_memory_id') JOIN main.events v ON v.id=m.source_event_id WHERE t.key='expression:tower-intent:'||?1 AND json_extract(t.value,'$.status')='resolved' AND json_extract(t.value,'$.observed_recipient')='Rosa Brandl' AND json_extract(t.value,'$.delivery_key')=e.delivery_key AND json_extract(t.value,'$.content_sha256')=e.content_sha256 AND e.state='acknowledged' AND e.sink_id='local-written-transcript' AND e.content='Rosa, what brings you to the tower today?' AND r.prior_tick=e.before_neural_tick AND r.final_tick=r.prior_tick+1 AND m.source='local-emission:'||e.delivery_key AND m.active=1 AND m.external=0 AND m.kind='confirmed_written_utterance' AND m.evidence_class='lived_runtime_memory' AND m.created_tick=e.before_tick+1 AND m.created_tick=json_extract(t.value,'$.resolved_tick') AND m.text=?2||e.content||?3 AND v.id=json_extract(t.value,'$.self_heard_event_id') AND v.source=m.source AND v.tick=m.created_tick AND v.external=0 AND v.kind=m.kind AND v.evidence_class=m.evidence_class AND json_extract(v.payload_json,'$.text')=m.text",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!TEXT(2,hearing_prefix)||!TEXT(3,hearing_end))goto done;
 step=sqlite3_step(q);
 if(step==SQLITE_DONE)rc=0;
 else if(step==SQLITE_ROW&&sqlite3_step(q)==SQLITE_DONE)rc=1;
 done:sqlite3_finalize(q);return rc;
}
static int sensory_ingress_core(sqlite3 *db,Current *c,const Boundary *b,const char *id,const char *type,const char *event,const char *tick,const Bytes *content,const Bytes *appraisal,const char *actor,const char *token_path,int certified,const char *world_op,const char *world_policy,const char *world_hash,int (*read_boundary)(sqlite3*,Boundary*),int (*append_history)(sqlite3*,const Boundary*,const unsigned char*,size_t,sqlite3_int64,const char*,const char*),int (*update_needs)(sqlite3*,sqlite3_int64,const double*),int (*finish_cognition)(sqlite3*,Current*,sqlite3_int64,const unsigned char*,size_t,const double*,const char*,const char*,const char*,const HearingTime*,char**,int*,int*),int (*weather_apply)(sqlite3*,sqlite3_int64,const char*,int,int*,const char*)){
 sqlite3_stmt *q=NULL;void *fp=NULL,*grants=NULL,*grant=NULL;char *source=NULL,*registry=NULL,*lab=NULL,*msg=NULL,*policy=NULL;
 char evt[37],mem[37],request[71],intent[65],hash[65],prior_digest[65],expected_token[65];
 const unsigned char *text=content->bytes;const char *contact_projection=NULL,*key,*kind=actor?"social":"observation";size_t n=content->n;int ok=0,flags,unchanged,changed=0,thought=0,weather=0,closed=0,phrev=0,phentries=0,reflection=0,failed=world_policy&&!strcmp(type,"observation");Current next_c;
 sqlite3_int64 wake,rev,next,afterwake,afterrev;
 Boundary after={0};Bytes image={0},token={0};HearingTime stamp;double scalars[12]={0},neural_scalars[12];
 sqlite3_str *builder=NULL;
 if(world_policy){
  const char *dash=strrchr(event,'-');
  if(!world_op||!sensory_id(world_policy)||!world_hash||strlen(world_hash)!=64||
     strspn(world_hash,"0123456789abcdef")!=64||!dash||strlen(dash+1)!=32||
     strncmp(dash+1,world_hash,32)||(strcmp(type,"action")&&!failed)||!sensory_id(world_op))goto done;
 }else if(world_hash)goto done;
 if(world_op){
  /* Only explicitly provisioned, non-social original Tower receipts.
   * Physical authority stays in the independent pinned provider. */
  if(!certified||(actor?(!appraisal||world_policy||strcmp(type,"observation")||*world_op):appraisal!=NULL)||!b->world||!*b->world||!sensory_id(id)||strlen(id)>63||
     !sensory_id(event)||(strcmp(type,"observation")&&strcmp(type,"action"))||
     (!strcmp(type,"observation")&&!failed?*world_op!=0:!sensory_id(world_op)))goto done;
  if(sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.epoch'),json_extract(?1,'$.source')",-1,&q,NULL)!=SQLITE_OK||
     !TEXT(1,b->world)||sqlite3_step(q)!=SQLITE_ROW||!eq(q,0,id)||!eq(q,1,"2e2ffb0658dea77da4b6cece1b783ad236bf30ff"))goto done;
  sqlite3_finalize(q);q=NULL;
  if(!tsp_ingress_allowed(db,id,type,event))goto done;
  source=sqlite3_mprintf("virtual-world:small-tower:%s:%s:%s",id,type,event);
  kind=actor?"social":"virtual_world_observation";
 }else source=sensory_source(id,type,event);
 if(!source||!sensory_request(source,request)||!valid_int(b->wake,&wake)||!valid_int(b->rev,&rev)||!valid_int(tick,&next)||wake>=LLONG_MAX-1||rev>=LLONG_MAX-(certified?10:2)||next!=wake+1||c->tick>=LLONG_MAX-1||c->generation==LLONG_MAX||!sensory_normalized(text,n)||!read_file(token_path,&token,64)||token.n!=64)goto done;
 if(get(db,"ipseity:laboratory-ownership-required:v1",&lab)||(world_op?lab!=NULL:!lab||!b->world||*b->world))goto done;
 /* This table is trusted provisioning data, copied at native init and
  * included in custody_digest. No input packet supplies the verifier key. */
 if(sqlite3_prepare_v2(db,"SELECT source_type,key_hex FROM minimus_native_sources WHERE source_id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,world_op?"small-tower":id)||sqlite3_step(q)!=SQLITE_ROW||!eq(q,0,world_op?"world":type)||sqlite3_column_type(q,1)!=SQLITE_TEXT||!(key=col_text(q,1))||sqlite3_column_bytes(q,1)!=64||strlen(key)!=64||!(registry=sqlite3_mprintf("%s",key))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(actor&&(!certified||!appraisal||!sensory_actor(actor)))goto done;
 if((appraisal&&(!certified||!sensory_appraisal(db,appraisal,scalars)))||!minimus_state_digest(db,prior_digest))goto done;
 if(world_op&&actor){int si; if(scalars[2]!=.5)goto done;for(si=1;si<12;si++)if(si!=2&&scalars[si]!=0.)goto done;}
 builder=sqlite3_str_new(db);if(!builder)goto done;
 sqlite3_str_appendf(builder,"%s\npretorius\n%s\n%s\n%s\n%s\n%s\n%s\n%s\n",world_policy?(failed?"MINIMUS:AS004:tower-failure:v1":"MINIMUS:AS004:tower-outcome:v1"):world_op&&actor?"MINIMUS:AS004:tower-social:v1":world_op?"MINIMUS:AS004:tower-receipt:v1":actor?"MINIMUS:AS004:social:v1":appraisal?"MINIMUS:AS004:appraisal:v1":certified?"MINIMUS:AS004:sensory:v1":"MINIMUS:RT-N08:v1",id,type,event,tick,b->rev,c->hash,prior_digest);
 if(world_policy){sqlite3_str_appendf(builder,"%s\n%s\n",world_policy,world_hash);}
 if(world_op){sqlite3_str_appendall(builder,world_op);sqlite3_str_appendchar(builder,1,'\n');}
 if(actor){sqlite3_str_appendall(builder,actor);sqlite3_str_appendchar(builder,1,'\n');}
 if(appraisal){sqlite3_str_append(builder,(const char*)appraisal->bytes,(int)appraisal->n);sqlite3_str_appendchar(builder,1,'\n');}
 sqlite3_str_append(builder,(const char*)text,(int)n);
 if(sqlite3_str_errcode(builder)!=SQLITE_OK)goto done;
 msg=sqlite3_str_finish(builder);builder=NULL;
 if(!msg||!sensory_hmac(registry,msg,strlen(msg),expected_token)||!sensory_equal(token.bytes,expected_token,64))goto done;
 hex_digest((const unsigned char*)msg,strlen(msg),intent);
 if(world_policy&&!failed&&!strcmp(world_op,"converse")){
  int withheld=sensory_tower_silent_contact(db,world_policy);
  if(withheld<0)goto done;
  int written=withheld?0:sensory_tower_written_opening(db,world_policy);
  if(written<0)goto done;
  if(withheld||written){
   const char *provider_line="I exchanged a few words with Rosa Brandl.";
   const char *lived_line=withheld?"I encountered Rosa Brandl without speaking.":"I wrote an opening addressed to Rosa Brandl.";
   if(n!=strlen(provider_line)||memcmp(text,provider_line,n))goto done;
   contact_projection=withheld?"contact_without_local_speech":"written_opening_without_exchange_claim";text=(const unsigned char*)lived_line;n=strlen(lived_line);
  }
 }
 /* Legacy quiet scope remains restricted; certified input can provoke thought. */
 if(sqlite3_prepare_v2(db,"SELECT (?3=0 AND EXISTS(SELECT 1 FROM concerns WHERE status='open')) OR EXISTS(SELECT 1 FROM memories WHERE source=?1) OR EXISTS(SELECT 1 FROM events WHERE source=?1) OR EXISTS(SELECT 1 FROM minimus_native_requests WHERE id=?2)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,source)||!TEXT(2,request)||!INT(3,certified)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0))goto done;
 sqlite3_finalize(q);q=NULL;
 if(!(fp=minimus_fp_new())||(certified?minimus_fp_subject_v2(fp,text,n,0)!=1:(!hearing_prior_history(db,fp)||!subject_preflight(fp,text,n,&flags,&unchanged)||unchanged!=1||!(flags&1)||(flags&(4|8|16|32))))||!hearing_time(db,&stamp))goto done;
 /* IP-N02 exact-byte, process-local, single-use handoff. Only the
  * authenticated source + owning lexical gate above may issue. Durable
  * request receipt independently rejects reuse after a cold restart. */
 if(!(grants=minimus_grants_new())||!minimus_grant_issue(grants,0,msg,strlen(msg))||!(grant=minimus_grant_take(grants,0))||!minimus_grant_matches(grant,msg,strlen(msg))||minimus_grants_pending(grants))goto done;
 minimus_grant_drop(grant);grant=NULL;
 memcpy(neural_scalars,scalars,sizeof scalars);
 if(certified&&actor&&!co_social_neural_appraisal(db,actor,scalars[1],&neural_scalars[1]))goto done;
 hearing_id("evt_",evt);hearing_id("mem_",mem);
 if(sqlite3_extension_init(db,NULL,NULL)!=SQLITE_OK||sqlite3_prepare_v2(db,"SELECT minimus_clock(1)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=next)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!sensory_rows(db,source,text,n,0,next,evt,mem,&stamp,appraisal?scalars:NULL,actor,kind)||!append_history(db,b,text,n,next,evt,mem)||!update_needs(db,next,appraisal?scalars:NULL))goto done;
 if(certified&&actor&&!world_op&&!strcmp(type,"auditory")&&!sensory_dialogue_moves(db,source,actor,text,n,evt,mem,next,0))goto done;
 /* Authored world testimony is available for examination, but must not
  * arm a live reply opportunity or alter the witness memory. */
 if(certified&&actor&&world_op&&!sensory_dialogue_moves(db,source,actor,text,n,evt,mem,next,1))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE commitments SET status='overdue',updated_tick=?1 WHERE status='open' AND due_tick IS NOT NULL AND due_tick<?1",-1,&q,NULL)!=SQLITE_OK||!INT(1,next)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;rt_fault("sensory-acquired");
 /* Legacy v0.4 has only the twelve Experience scalar inputs. The original
  * neutral Experience uses zero for all; its extra felt-need dict keys are
  * ignored by this exact encoder profile, not by future expanded profiles. */
 if(minimus_encode(text,n,neural_scalars,-1,x)!=0||!finite_array(x,D))goto done;
 step(0.0f,1);if(!valid()||s.tick!=(uint64_t)(c->tick+1)||!save_image(&image))goto done;
 hex_digest(image.bytes,image.n,hash);
 next_c=*c;next_c.tick=(sqlite3_int64)s.tick;memcpy(next_c.hash,hash,sizeof hash);
 if(finish_cognition&&!finish_cognition(db,&next_c,next,text,n,scalars,evt,source,actor,&stamp,&policy,&changed,&thought))goto done;
 /* For experimental sleep only, defer the existing single weather step
  * until the authentic recollection has been created. */
 int defer_weather=world_policy&&!failed&&world_op&&!strcmp(world_op,"sleep")&&co_dream_affect_enabled();
 if(weather_apply&&!defer_weather&&!weather_apply(db,next,mem,0,&weather,failed?"":world_op))goto done;
 if(world_policy){
  /* The host authenticated the full original event and its policy link.
   * Reuse the original immediate/longer-term completion participant before
   * publishing the acquisition. No matching open intention, no closure. */
  {char *owned_text=sqlite3_mprintf("%.*s",(int)n,text);int reconciled;
   if(!owned_text)goto done;
   reconciled=tt_reconcile(db,world_policy,failed?"action_failed":"completed",world_op,id,event,mem,owned_text,next);sqlite3_free(owned_text);
   if(reconciled!=1)goto done;
  }
  if(sqlite3_prepare_v2(db,"INSERT INTO main.meta(key,value) VALUES('small-tower:native-verified-outcome:'||?1,json_object('source_sha256',?2,'event_id',?3,'operation',?4,'memory_id',?5,'status',?6))",-1,&q,NULL)!=SQLITE_OK||
     !TEXT(1,world_policy)||!TEXT(2,world_hash)||!TEXT(3,event)||!TEXT(4,world_op)||!TEXT(5,mem)||!TEXT(6,failed?"broken":"kept")||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
  if(contact_projection){
   if(sqlite3_prepare_v2(db,"INSERT INTO main.meta(key,value) VALUES('small-tower:contact-provenance:'||?1,json_object('provider_text',?2,'source_sha256',?3,'event_id',?4,'memory_id',?5,'projection',?6))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,world_policy)||sqlite3_bind_text(q,2,(const char*)content->bytes,(int)content->n,SQLITE_TRANSIENT)!=SQLITE_OK||!TEXT(3,world_hash)||!TEXT(4,event)||!TEXT(5,mem)||!TEXT(6,contact_projection)||sqlite3_step(q)!=SQLITE_DONE)goto done;
   sqlite3_finalize(q);q=NULL;
  }
  if(sqlite3_prepare_v2(db,"SELECT minimus_clock(0)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
  sqlite3_finalize(q);q=NULL;closed=1;rt_fault("tower-outcome-closed");
  if(!failed&&!co_phanta(db,next,id,source,world_op,mem,&phrev,&phentries))goto done;
  rt_fault("tower-imagination");
  if(defer_weather&&weather_apply&&!weather_apply(db,next,mem,0,&weather,world_op))goto done;
  if(!failed&&!strcmp(world_op,"read")&&!co_tower_read_reflection(db,&next_c,next,evt,mem,text,n,&stamp,&reflection))goto done;
 }
 if(!read_boundary(db,&after)||!valid_int(after.wake,&afterwake)||!valid_int(after.rev,&afterrev)||afterwake!=next||afterrev!=rev+2+certified+changed+3*thought+2*weather+closed+phrev+3*reflection||
  after.count!=b->count+1+certified+changed +2*thought+weather+phentries+2*reflection||strcmp(after.world,b->world))goto done;
 rt_fault("sensory-policy-projected");
 if(sqlite3_prepare_v2(db,"UPDATE minimus_native_checkpoint SET checkpoint=?1,sha=?2,neural_tick=?3,generation=?4,waking_tick=?5,revision=?6,history_head=?7 WHERE id=1 AND generation=?8 AND neural_tick=?9",-1,&q,NULL)!=SQLITE_OK||
  !BLOB(1,image.bytes,image.n)||!TEXT(2,hash)||!INT(3,s.tick)||!INT(4,c->generation+1)||!TEXT(5,after.wake)||!TEXT(6,after.rev)||!TEXT(7,after.head)||
  !INT(8,c->generation)||!INT(9,c->tick)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;rt_fault("sensory-neural-written");
 if(sqlite3_prepare_v2(db,"INSERT INTO minimus_native_requests VALUES(?1,?2,?3,?4,?5,?6)",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,request)||!TEXT(2,intent)||!INT(3,c->tick)||!INT(4,s.tick)||!TEXT(5,hash)||!INT(6,c->generation+1)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 rt_fault("sensory-receipt-written");
 if(!custody_write(db,0,NULL))goto done;
 rt_fault("sensory-before-commit");if(!EXEC("COMMIT"))goto done;rt_fault("sensory-after-commit");
 printf("{\"scope\":\"%s\",\"event_id\":\"%s\",\"memory_id\":\"%s\",\"waking_tick\":%lld,\"neural_tick\":%lld,\"checkpoint_sha256\":\"%s\",\"deliberation_performed\":%s,\"motor_authority\":false",world_policy?"certified_tower_outcome_ingress":world_op?"certified_tower_receipt_ingress":actor?"certified_social_ingress":appraisal?"certified_appraised_sensory_ingress":certified?"certified_neutral_sensory_ingress":"authenticated_neutral_sensory_ingress",evt,mem,(long long)next,(long long)s.tick,hash,thought?"true":"false");if(policy)printf(",\"policy_projection\":%s",policy);if(closed)printf(",\"intention_closed\":true,\"intention_status\":\"%s\"",failed?"broken":"kept");puts("}");ok=1;
 done:sqlite3_finalize(q);minimus_fp_free(fp);minimus_grant_drop(grant);minimus_grants_free(grants);
 if(builder)sqlite3_free(sqlite3_str_finish(builder));
 if(registry){memset(registry,0,strlen(registry));sqlite3_free(registry);}
 sqlite3_free(msg);sqlite3_free(source);sqlite3_free(lab);sqlite3_free(policy);
 release_bytes(&token);release_bytes(&image);release_boundary(&after);return ok;
}
static int sensory_legacy_needs(sqlite3 *db,sqlite3_int64 tick,const double *appraisal){return !appraisal&&native_update_needs(db,tick,1);}
static int sensory_ingress(sqlite3 *db,Current *c,const Boundary *b,const char *id,const char *type,const char *event,const char *tick,const Bytes *content,const char *token_path){return sensory_ingress_core(db,c,b,id,type,event,tick,content,NULL,NULL,token_path,0,NULL,NULL,NULL,boundary,sensory_history,sensory_legacy_needs,NULL,NULL);}
#endif
