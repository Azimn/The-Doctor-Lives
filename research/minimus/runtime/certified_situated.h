/* Bounded source-signed laboratory situated choice. Not Tower motor authority. */
#ifndef MINIMUS_CERTIFIED_SITUATED_H
#define MINIMUS_CERTIFIED_SITUATED_H
#include "certified_tower_experience.h"
int tt_reserve(sqlite3 *,const char *,const char *,sqlite3_int64);
int minimus_tower_regulation(const char *,const char *const *,size_t,const char *const *,size_t,double *);
int minimus_tower_supply(const char *,unsigned,const char *const *,size_t,double *);
int minimus_tower_supply_route(const char *,unsigned,int,unsigned,uint64_t,const char *const *,size_t,double *);
typedef struct {char *key,*text;int tendency;double reg;int supply_applied;} CoOffer;
static void co_free_offers(CoOffer *a){int i;for(i=0;i<32;i++){sqlite3_free(a[i].key);sqlite3_free(a[i].text);}}
static int co_offer_packet(sqlite3 *db,const Bytes *raw,CoOffer *offers,int *count,void *fp){
 sqlite3_stmt *q=NULL;int rc,i,n=0,k,ok=0;const char *key,*text,*tendency;double pressure;
 if(!raw->bytes||!raw->n||raw->n>32768||memchr(raw->bytes,0,raw->n))goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_valid(?1),json_type(?1),json_array_length(?1)",-1,&q,NULL)!=SQLITE_OK||!hearing_text(q,1,raw->bytes,raw->n)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0)!=1||!eq(q,1,"array")||sqlite3_column_int(q,2)<1||sqlite3_column_int(q,2)>32)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT json_extract(j.value,'$.key'),json_extract(j.value,'$.text'),json_extract(j.value,'$.tendency'),json_extract(j.value,'$.regulatory'),json_type(j.value,'$.regulatory'),(SELECT count(*) FROM json_each(j.value)),(SELECT count(DISTINCT key) FROM json_each(j.value)),j.type FROM json_each(?1) j ORDER BY CAST(j.key AS INTEGER)",-1,&q,NULL)!=SQLITE_OK||!hearing_text(q,1,raw->bytes,raw->n))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  key=col_text(q,0);text=col_text(q,1);tendency=col_text(q,2);pressure=sqlite3_column_double(q,3);
  if(n>=32||!eq(q,7,"object")||sqlite3_column_int(q,5)!=4||sqlite3_column_int(q,6)!=4||!key||!sensory_id(key)||!text||strlen(text)>512||strncmp(text,"I could ",8)||strlen(text)<=8||!sensory_normalized((const unsigned char*)text,strlen(text))||minimus_fp_subject_v2(fp,(const unsigned char*)text,strlen(text),0)!=1||!tendency||(!eq(q,4,"integer")&&!eq(q,4,"real"))||!isfinite(pressure)||fabs(pressure)>.20)goto done;
  for(i=0;i<n;i++)if(!strcmp(offers[i].key,key))goto done;
  for(k=0;k<A&&strcmp(tendency,names[k]);k++){}
  if(k==A)goto done;
  offers[n].key=sqlite3_mprintf("%s",key);offers[n].text=sqlite3_mprintf("%s",text);
  if(!offers[n].key||!offers[n].text)goto done;
  offers[n].tendency=k;offers[n].reg=pressure;n++;
 }
 if(rc==SQLITE_DONE&&n){*count=n;ok=1;}
 done:sqlite3_finalize(q);return ok;
}
static int co_situated_identity(const char *source,char request[81],char pid[40],char tid[41]){
 char hash[65],*input=sqlite3_mprintf("MINIMUS:AS004:situated-source:v1\n%s",source);
 if(!input)return 0;
 hex_digest((const unsigned char*)input,strlen(input),hash);sqlite3_free(input);
 snprintf(request,81,"situated:%s",hash);snprintf(pid,40,"policy_%.32s",hash);snprintf(tid,41,"thought_%.32s",hash);return 1;
}
static int co_situated_result(sqlite3 *db,const char *request,const char *pid,const char *tid,char **result){
 sqlite3_stmt *q=NULL;const char *v;int ok=0;
 if(sqlite3_prepare_v2(db,"SELECT json_object('scope','certified_source_situated_choice','policy_id',p.id,'thought_id',t.id,'selected_action',p.selected_action,'action_scores',json(p.action_scores_json),'appraisal',json(p.state_pressure_json),'waking_tick',p.tick,'motor_authority',json('false')) FROM main.policy_decisions p JOIN main.thoughts t ON t.generated_by='native_situated_source_choice:'||p.id JOIN minimus_native_requests r ON r.id=?1 WHERE p.id=?2 AND t.id=?3 AND p.trigger='native_situated_source_choice' AND t.trigger=p.trigger AND t.tick=p.tick AND r.prior_tick=r.final_tick",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request)||!TEXT(2,pid)||!TEXT(3,tid)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(*result=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 ok=1;
 done:sqlite3_finalize(q);return ok;
}
static char *co_tower_observation_source(const char *epoch,const char *revision){
 if(!sensory_id(epoch)||strlen(epoch)>63||strlen(revision)!=64||strspn(revision,"0123456789abcdef")!=64)return NULL;
 return sqlite3_mprintf("virtual-world:small-tower:%s:observation:%.48s",epoch,revision);
}
static int co_situated_inspect(sqlite3 *db,const char *id,const char *type,const char *event,int tower){
 char *source=tower?co_tower_observation_source(id,event):sensory_source(id,type,event),request[81],pid[40],tid[41],*result=NULL;int ok=0;
 if(source&&co_situated_identity(source,request,pid,tid)&&co_situated_result(db,request,pid,tid,&result)&&EXEC("COMMIT")){puts(result);ok=1;}
 sqlite3_free(source);sqlite3_free(result);return ok;
}
/* Latest owned shelf observation and exact subsequent owned physical
 * completion receipts. No hidden stock or elapsed-time approximation. */
static int co_tower_supply(sqlite3 *db,const char *epoch,sqlite3_int64 wake,
 const char *const *keys,size_t n,double *scores,int *applied,char **audit){
 sqlite3_stmt *q=NULL;
 char *prefix=NULL,*store=NULL,*mid=NULL;
 const char *v;
 sqlite3_int64 observed=0,elapsed=0;
 TowerCadence cadence;
 unsigned completed=0,garden_mask=0;
 int garden_known=0;
 double supply[32],route_scores[32];
 size_t i;
 int rc,ok=0;
 prefix=sqlite3_mprintf("virtual-world:small-tower:%s:",epoch);
 if(!prefix||!tc_load(db,epoch,&cadence))goto done;
 if(sqlite3_prepare_v2(db,
  "SELECT m.id,m.text,m.created_tick FROM main.memories m "
  "JOIN rt10_memory_owned o ON o.id=m.id "
  "WHERE m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' "
  "AND substr(m.source,1,length(?1)+12)=?1||'observation:' "
  "AND instr(m.text,'I can see Stores shelf.')>0 AND m.created_tick<=?2 "
  "ORDER BY m.created_tick DESC,m.id DESC LIMIT 1",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,prefix)||!INT(2,wake))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){
  if(!(v=col_text(q,0))||!(mid=sqlite3_mprintf("%s",v))||
     !(v=col_text(q,1))||!(store=sqlite3_mprintf("%s",v)))goto done;
  observed=sqlite3_column_int64(q,2);
  if(observed<0||observed>wake||sqlite3_step(q)!=SQLITE_DONE)goto done;
 }else if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,
  "WITH eligible AS (SELECT m.id,CASE m.text "
  "WHEN 'I gathered fallen wood for the hearth.' THEN 1 "
  "WHEN 'I drew a measured supply of water.' THEN 2 "
  "WHEN 'I tended the patch beside the tower.' THEN 4 ELSE 0 END bit "
  "FROM main.memories m JOIN rt10_memory_owned o ON o.id=m.id "
  "JOIN main.events e ON e.id=m.source_event_id AND e.source=m.source "
  "WHERE ?4 IS NOT NULL AND m.active=1 AND m.external=0 AND e.external=0 "
  "AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class "
  "AND e.kind=m.kind AND e.tick=m.created_tick "
  "AND json_extract(e.payload_json,'$.text')=m.text "
  "AND substr(m.source,1,length(?1)+7)=?1||'action:' "
  "AND m.created_tick>?2 AND m.created_tick<=?3), "
  "garden AS (SELECT m.id,p.id pid,"
  "json_extract(p.state_pressure_json,'$.remembered_supply.cadence_elapsed') prior_elapsed,"
  "json_extract(p.state_pressure_json,'$.remembered_supply.cadence_count') prior_count,"
  "json_extract(p.state_pressure_json,'$.remembered_supply.cadence_chain') prior_chain,"
  "(CASE WHEN json_type(p.state_pressure_json,'$.offer_appraisals.gather_fuel') IS NOT NULL THEN 1 ELSE 0 END)+"
  "(CASE WHEN json_type(p.state_pressure_json,'$.offer_appraisals.draw_water') IS NOT NULL THEN 2 ELSE 0 END)+"
  "(CASE WHEN json_type(p.state_pressure_json,'$.offer_appraisals.tend') IS NOT NULL THEN 4 ELSE 0 END) mask "
  "FROM main.policy_decisions p JOIN main.memories m "
  "ON m.id=json_extract(p.state_pressure_json,'$.observation_memory_id') "
  "JOIN rt10_memory_owned o ON o.id=m.id "
  "WHERE p.trigger='native_situated_source_choice' AND p.tick=m.created_tick "
  "AND p.tick<=?3 AND m.active=1 AND m.external=0 "
  "AND m.evidence_class='lived_runtime_memory' "
  "AND substr(m.source,1,length(?1)+12)=?1||'observation:' "
  "AND substr(m.text,1,23)='I am in my garden path.' "
  "AND json_type(p.state_pressure_json,'$.offer_appraisals')='object' "
  "ORDER BY p.tick DESC,p.id DESC LIMIT 1), "
  "cadence_delta AS (SELECT ?6-prior_elapsed elapsed FROM garden "
  "WHERE ?5>0 AND typeof(prior_count)='integer' AND typeof(prior_elapsed)='integer' "
  "AND prior_count>0 AND prior_count<=?5 AND prior_elapsed>=prior_count AND prior_elapsed<=?6 "
  "AND typeof(prior_chain)='text' AND length(prior_chain)=64 "
  "AND ((prior_count=?5 AND prior_elapsed=?6 AND prior_chain=?7) "
  "OR (prior_count<?5 AND ?6-prior_elapsed>=?5-prior_count "
  "AND ((?6-prior_elapsed)-1)/1000<?5-prior_count))) "
  "SELECT coalesce((SELECT sum(DISTINCT bit) FROM eligible),0),"
  "json_object('version','native-remembered-supply-route-cadence-v3','source_memory_id',?4,"
  "'completed_memory_ids',json((SELECT json_group_array(id) FROM "
  "(SELECT id FROM eligible WHERE bit>0 ORDER BY id))),"
  "'last_garden_memory_id',(SELECT id FROM garden),"
  "'last_garden_policy_id',(SELECT pid FROM garden),"
  "'last_garden_offer_mask',(SELECT mask FROM garden),"
  "'cadence_count',CASE WHEN ?5>0 THEN ?5 ELSE NULL END,"
  "'cadence_elapsed',CASE WHEN ?5>0 THEN ?6 ELSE NULL END,"
  "'cadence_chain',CASE WHEN ?5>0 THEN ?7 ELSE NULL END,"
  "'route_elapsed_lower_bound',coalesce((SELECT elapsed FROM cadence_delta),0),"
  "'route_cadence_implemented',json(CASE WHEN EXISTS(SELECT 1 FROM cadence_delta) THEN 'true' ELSE 'false' END)),"
  "EXISTS(SELECT 1 FROM garden),coalesce((SELECT mask FROM garden),0),"
  "coalesce((SELECT elapsed FROM cadence_delta),0)",
  -1,&q,NULL)!=SQLITE_OK||!TEXT(1,prefix)||!INT(2,observed)||!INT(3,wake)||
  sqlite3_bind_text(q,4,mid,-1,SQLITE_TRANSIENT)!=SQLITE_OK||
  !INT(5,cadence.count)||!INT(6,cadence.total)||!TEXT(7,cadence.chain)||
  sqlite3_step(q)!=SQLITE_ROW)goto done;
 completed=(unsigned)sqlite3_column_int(q,0);
 garden_known=sqlite3_column_int(q,2);
 garden_mask=(unsigned)sqlite3_column_int(q,3);
 elapsed=sqlite3_column_int64(q,4);
 if(elapsed<0||elapsed>TSP_MAX_SEQUENCE||!(v=col_text(q,1))||!(*audit=sqlite3_mprintf("%s",v))||
    sqlite3_step(q)!=SQLITE_DONE||minimus_tower_supply(store,completed,keys,n,supply)||
    minimus_tower_supply_route(store,completed,garden_known,garden_mask,elapsed,keys,n,route_scores))goto done;
 /* Legacy garden choices without a sealed anchor retain zero lower bound. */
 for(i=0;i<n;i++){
  double before=scores[i];
  if(scores[i]<supply[i]&&supply[i]>0.)scores[i]=supply[i];
  if(scores[i]<route_scores[i]&&route_scores[i]>0.)scores[i]=route_scores[i];
  applied[i]=scores[i]>before;
 }
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(prefix);sqlite3_free(store);sqlite3_free(mid);return ok;
}
static int co_tower_regulate(sqlite3 *db,const char *epoch,sqlite3_int64 wake,const char *observation,CoOffer *offers,int n,char **supply_audit){
 sqlite3_stmt *q=NULL;char *prefix=NULL,*history[128]={0};const char *keys[32],*prior[128],*v;double scores[32];int applied[32]={0},i,count=0,rc,ok=0;
 prefix=sqlite3_mprintf("virtual-world:small-tower:%s:observation:",epoch);
 if(!prefix)goto done;
 for(i=0;i<n;i++){if(offers[i].reg!=0.)goto done;keys[i]=offers[i].key;}
 if(sqlite3_prepare_v2(db,"SELECT m.text FROM main.memories m JOIN rt10_memory_owned o ON o.id=m.id WHERE m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND substr(m.source,1,length(?1))=?1 AND m.created_tick<=?2 ORDER BY m.created_tick DESC,m.id DESC LIMIT 128",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,prefix)||!INT(2,wake))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){if(count>=128||!(v=col_text(q,0))||!(history[count]=sqlite3_mprintf("%s",v)))goto done;prior[count]=history[count];count++;}
 if(rc!=SQLITE_DONE||minimus_tower_regulation(observation,keys,(size_t)n,prior,(size_t)count,scores)!=0)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_tower_supply(db,epoch,wake,keys,(size_t)n,scores,applied,supply_audit))goto done;
 for(i=0;i<n;i++){offers[i].reg=scores[i];offers[i].supply_applied=applied[i];}
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(prefix);for(i=0;i<count;i++)sqlite3_free(history[i]);return ok;
}
/* Minimal native Expression participant: only a selected public conversation
 * may prepare a greeting. Never render private Noesis text or fabricate ACK.
 * The caller owns the canonical transaction and seals the same journal. */
#include "certified_reply.h"
#ifdef MINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION
/* One authored, attributed responder. No question, asserted world fact,
 * visitor-memory promotion, or motion authorization comes from these words. */
static int co_tower_topical(sqlite3 *db,const char *policy,sqlite3_int64 wake,sqlite3_int64 last_public,int *found){
 sqlite3_stmt *q=NULL;int rc,ok=0;char hash[65];
 const char *enabled=getenv("MINIMUS_EXPERIMENT_TOWER_TOPICAL_REPLY");
 const char *expected="I heard Rosa Brandl say, \xe2\x80\x9c""Coal by weight, Doctor. The old account needs no ceremony.\xe2\x80\x9d";
 const char *dedup=getenv("MINIMUS_EXPERIMENT_TOWER_REJOINDER_DEDUP");
 *found=0;
 if(!enabled||strcmp(enabled,"1"))return 1;
 if(sqlite3_prepare_v2(db,
  "SELECT m.text,json_extract(h.value,'$.content_sha256')"
  ", (?4=1 AND EXISTS(SELECT 1 FROM main.emissions delivered"
  " JOIN main.meta used ON used.key='expression:tower-intent:'||substr(delivered.delivery_key,length('tower-conversation:')+1)"
  " JOIN main.memories said ON said.source='local-emission:'||delivered.delivery_key"
  " JOIN temp.rt10_memory_owned owned_said ON owned_said.id=said.id"
  " JOIN main.memories heard ON heard.id=json_extract(used.value,'$.grounded_visitor.memory_id')"
  " JOIN temp.rt10_memory_owned owned_heard ON owned_heard.id=heard.id"
  " WHERE delivered.delivery_key LIKE 'tower-conversation:%' AND delivered.state='acknowledged'"
  " AND delivered.sink_id='local-written-transcript' AND delivered.before_tick BETWEEN ?2-24 AND ?2-1"
  " AND said.active=1 AND said.external=0 AND said.kind='confirmed_written_utterance'"
  " AND said.created_tick=delivered.before_tick+1 AND said.evidence_class='lived_runtime_memory'"
  " AND json_extract(used.value,'$.intent')='attributed_rejoinder'"
  " AND json_extract(used.value,'$.grounded_visitor.authority')='lexical_only'"
  " AND json_extract(used.value,'$.grounded_visitor.event_id')=heard.source_event_id"
  " AND heard.text=m.text))"
  " FROM main.policy_decisions p"
  " JOIN main.memories m ON m.id=json_extract(p.state_pressure_json,'$.social_context.memory_id')"
  " JOIN temp.rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id"
  " JOIN main.meta h ON h.key='expression:heard-moves:'||m.id"
  " WHERE p.id=?1 AND p.tick=?2 AND p.trigger='native_situated_source_choice' AND p.selected_action='converse'"
  " AND json_extract(p.state_pressure_json,'$.social_context.statement_truth_verified')=0"
  " AND m.active=1 AND m.external=0 AND e.external=0 AND m.kind='social' AND e.kind=m.kind"
  " AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class"
  " AND e.source=m.source AND e.tick=m.created_tick AND m.created_tick<?2 AND m.created_tick>?3 AND m.created_tick>=?2-4"
  " AND json_extract(e.payload_json,'$.text')=m.text AND json_extract(e.payload_json,'$.actor')='Rosa Brandl'"
  " AND json_extract(h.value,'$.actor')='Rosa Brandl' AND json_extract(h.value,'$.memory_id')=m.id"
  " AND json_extract(h.value,'$.event_id')=e.id AND json_extract(h.value,'$.source')=m.source"
  " AND json_extract(h.value,'$.tick')=e.tick AND json_extract(h.value,'$.status')='segmented'"
  " AND json_extract(h.value,'$.authority')='lexical_only'"

  " AND NOT EXISTS(SELECT 1 FROM json_each(m.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))",
  -1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,wake)||!INT(3,last_public)||sqlite3_bind_int(q,4,dedup&&!strcmp(dedup,"1"))!=SQLITE_OK)goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){
  const char *body=col_text(q,0),*digest=col_text(q,1);
  if(body&&digest&&!strcmp(body,expected)){
   hex_digest((const unsigned char*)body,strlen(body),hash);
   if(!strcmp(hash,digest))*found=sqlite3_column_int(q,2)?2:1;
  }
  rc=sqlite3_step(q);
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}
#endif

#if defined(MINIMUS_EXPERIMENT_AUTHORED_VISITOR) && defined(MINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION)
/* Bounded purpose-response family from the existing topic/rejoinder mechanism.
 * Recognizes only an owned single direct statement; no belief in testimony,
 * no laboratory access, and no new reason to select conversation. */
/* Rejoinder context is earned by actual acknowledged speech, not a planned reply.
 * Require the latest public utterance, its exact self-hearing/request and the
 * original owned visitor event. Bound the interval and reject intervening
 * authored visitor input; no extra state is needed. */
static int co_delivered_visit_context(sqlite3 *db,const char *epoch,sqlite3_int64 wake,sqlite3_int64 last_public,const char *same_body,int *found){
 sqlite3_stmt *q=NULL;int rc,ok=0;char digest[65];const char *opening=same_body?"A result obtained by accident is a curiosity. Obtained twice, it begins to be science.":"My experiments? Very well. What precisely interests you?";
 *found=0;
 if(last_public<=0||last_public>=wake||wake-last_public>8)return 1;
 hex_digest((const unsigned char*)opening,strlen(opening),digest);
 if(sqlite3_prepare_v2(db,
 "SELECT p.delivery_key FROM main.emissions p"
 " JOIN main.meta i ON i.key='expression:tower-intent:'||substr(p.delivery_key,length('tower-conversation:')+1)"
 " JOIN main.memories m ON m.source='local-emission:'||p.delivery_key"
 " JOIN temp.rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id"
 " JOIN main.minimus_native_requests r ON r.id='tower-expression:'||substr(p.delivery_key,length('tower-conversation:')+1)"
 " JOIN main.memories h ON h.id=json_extract(i.value,'$.grounded_visitor.memory_id')"
 " JOIN temp.rt10_memory_owned ho ON ho.id=h.id JOIN main.events he ON he.id=h.source_event_id"
 " WHERE p.delivery_key LIKE 'tower-conversation:%' AND p.state='acknowledged' AND p.sink_id='local-written-transcript'"
 " AND p.content=?1 AND p.content_sha256=?2 AND p.before_tick+1=?3"
 " AND m.active=1 AND m.external=0 AND m.kind='confirmed_written_utterance' AND m.evidence_class='lived_runtime_memory'"
 " AND m.created_tick=?3 AND e.tick=?3 AND e.source=m.source AND e.kind=m.kind AND e.external=0"
 " AND e.evidence_class=m.evidence_class AND json_extract(e.payload_json,'$.text')=m.text AND m.text=?4||p.content||?5"
 " AND r.prior_tick=p.before_neural_tick AND r.final_tick=p.before_neural_tick+1"
 " AND json_extract(i.value,'$.intent')=?7 AND json_extract(i.value,'$.status')='resolved'"
 " AND json_extract(i.value,'$.delivery_key')=p.delivery_key AND json_extract(i.value,'$.content_sha256')=p.content_sha256"
 " AND json_extract(i.value,'$.resolved_tick')=?3 AND json_extract(i.value,'$.self_heard_memory_id')=m.id"
 " AND json_extract(i.value,'$.self_heard_event_id')=e.id"
 " AND h.active=1 AND h.external=0 AND he.external=0 AND h.kind='social' AND he.kind=h.kind"
 " AND h.evidence_class='lived_runtime_memory' AND he.evidence_class=h.evidence_class"
 " AND he.source=h.source AND he.tick=h.created_tick AND h.created_tick<p.before_tick"
 " AND json_extract(i.value,'$.grounded_visitor.event_id')=he.id"
 " AND json_extract(i.value,'$.grounded_visitor.source_tick')=h.created_tick"
 " AND json_extract(i.value,'$.grounded_visitor.authority')='lexical_only'"
 " AND json_extract(i.value,'$.grounded_visitor.statement_truth_verified')=0"
 " AND substr(h.source,1,length('virtual-world:small-tower:'||?6||':authored-visitor:'))='virtual-world:small-tower:'||?6||':authored-visitor:'"
 " AND json_extract(he.payload_json,'$.actor')='Rosa Brandl' AND json_extract(he.payload_json,'$.text')=h.text"
 " AND (?8 IS NULL OR h.text=?8)"
 " AND NOT EXISTS(SELECT 1 FROM json_each(h.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))",
 -1,&q,NULL)!=SQLITE_OK||!TEXT(1,opening)||!TEXT(2,digest)||!INT(3,last_public)||!TEXT(4,hearing_prefix)||!TEXT(5,hearing_end)||!TEXT(6,epoch)||!TEXT(7,same_body?"visitor_method_rejoinder":"visitor_purpose_followup")||!TEXT(8,same_body))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){*found=1;rc=sqlite3_step(q);if(rc==SQLITE_ROW){*found=0;while(rc==SQLITE_ROW)rc=sqlite3_step(q);}}
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}
static int co_authored_visit_purpose(sqlite3 *db,const char *policy,const char *epoch,sqlite3_int64 wake,sqlite3_int64 last_public,int *found){
 sqlite3_stmt *q=NULL;int rc,ok=0,method=0,intervening=0,changed=0;char hash[65];
 const char *method_body=NULL;
 const char *method_forms[]={
 "I heard Rosa Brandl say, \xe2\x80\x9c""I am interested in your methods.\xe2\x80\x9d",
 "I heard Rosa Brandl say, \xe2\x80\x9c""Your methods interest me.\xe2\x80\x9d",
 "I heard Rosa Brandl say, \xe2\x80\x9c""I should like to understand your methods.\xe2\x80\x9d"};
 const char *enabled=getenv("MINIMUS_EXPERIMENT_TOWER_VISIT_PURPOSE");
 *found=0;if(!enabled||strcmp(enabled,"1"))return 1;
 if(sqlite3_prepare_v2(db,
 "SELECT m.text,json_extract(h.value,'$.content_sha256'),(SELECT count(*) FROM main.memories intervening JOIN temp.rt10_memory_owned io ON io.id=intervening.id WHERE intervening.kind='social' AND intervening.active=1 AND intervening.created_tick>?3 AND intervening.created_tick<m.created_tick AND substr(intervening.source,1,length('virtual-world:small-tower:'||?4||':authored-visitor:'))='virtual-world:small-tower:'||?4||':authored-visitor:'),(SELECT count(*) FROM main.memories intervening JOIN temp.rt10_memory_owned io ON io.id=intervening.id WHERE intervening.kind='social' AND intervening.active=1 AND intervening.created_tick>?3 AND intervening.created_tick<m.created_tick AND substr(intervening.source,1,length('virtual-world:small-tower:'||?4||':authored-visitor:'))='virtual-world:small-tower:'||?4||':authored-visitor:' AND intervening.text<>m.text) FROM main.policy_decisions p"
 " JOIN main.memories m ON m.id=json_extract(p.state_pressure_json,'$.social_context.memory_id')"
 " JOIN temp.rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id"
 " JOIN main.meta h ON h.key='expression:heard-moves:'||m.id"
 " WHERE p.id=?1 AND p.tick=?2 AND p.trigger='native_situated_source_choice' AND p.selected_action='converse'"
 " AND json_extract(p.state_pressure_json,'$.social_context.statement_truth_verified')=0"
 " AND m.active=1 AND m.external=0 AND e.external=0 AND m.kind='social' AND e.kind=m.kind"
 " AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class"
 " AND e.source=m.source AND e.tick=m.created_tick AND m.created_tick<?2 AND m.created_tick>?3 AND m.created_tick>=?2-4"
 " AND substr(m.source,1,length('virtual-world:small-tower:'||?4||':authored-visitor:'))='virtual-world:small-tower:'||?4||':authored-visitor:'"
 " AND json_extract(e.payload_json,'$.text')=m.text AND json_extract(e.payload_json,'$.actor')='Rosa Brandl'"
 " AND json_extract(h.value,'$.actor')='Rosa Brandl' AND json_extract(h.value,'$.memory_id')=m.id"
 " AND json_extract(h.value,'$.event_id')=e.id AND json_extract(h.value,'$.source')=m.source"
 " AND json_extract(h.value,'$.tick')=e.tick AND json_extract(h.value,'$.status')='segmented'"
 " AND json_extract(h.value,'$.authority')='lexical_only' AND json_array_length(h.value,'$.spans')=1"
 " AND json_extract(h.value,'$.spans[0].flags')=2 AND json_extract(h.value,'$.spans[0].offset')=0"
 " AND json_extract(h.value,'$.spans[0].length')=length(CAST(m.text AS BLOB))"
 " AND NOT EXISTS(SELECT 1 FROM main.meta i WHERE i.key='expression:event-intent:'||e.id)"
 " AND NOT EXISTS(SELECT 1 FROM json_each(m.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))",
 -1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,wake)||!INT(3,last_public)||!TEXT(4,epoch))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){
  const char *body=col_text(q,0),*digest=col_text(q,1);
  if(body&&digest&&(!strcmp(body,"I heard Rosa Brandl say, \xe2\x80\x9c""I came to see your experiments.\xe2\x80\x9d")||
       !strcmp(body,"I heard Rosa Brandl say, \xe2\x80\x9c""I have come to see your experiments.\xe2\x80\x9d")||
       !strcmp(body,"I heard Rosa Brandl say, \xe2\x80\x9c""I came to hear about your experiments.\xe2\x80\x9d"))){
    hex_digest((const unsigned char*)body,strlen(body),hash);
    if(!strcmp(hash,digest))*found=1;
  }
  if(body&&digest){
   int j;const char *flag=getenv("MINIMUS_EXPERIMENT_TOWER_METHOD_REJOINDER");
   for(j=0;j<3;j++)if(!strcmp(body,method_forms[j])){
    hex_digest((const unsigned char*)body,strlen(body),hash);
    if(flag&&!strcmp(flag,"1")&&!strcmp(hash,digest)){
     method=1;method_body=method_forms[j];
     intervening=sqlite3_column_int(q,2);changed=sqlite3_column_int(q,3);
    }
    break;
   }
  }
  rc=sqlite3_step(q);
 }
 ok=rc==SQLITE_DONE;
 if(ok&&method){
  int previous=0;
  if(intervening==0){
   if(!co_delivered_visit_context(db,epoch,wake,last_public,NULL,&previous))ok=0;
   else if(previous)*found=2;
  }
  /* Exact repetition of a delivered method response is not a reason to
   * greet the same visitor again. A different intervening statement ends
   * this narrow suppression, as does a newer delivered public utterance. */
  if(ok&&*found!=2&&changed==0){
   const char *quiet=getenv("MINIMUS_EXPERIMENT_TOWER_METHOD_QUIET_REPEAT");
   if(quiet&&!strcmp(quiet,"1")){
    if(!co_delivered_visit_context(db,epoch,wake,last_public,method_body,&previous))ok=0;
    else if(previous)*found=3;
   }
  }
 }
 done:sqlite3_finalize(q);return ok;
}
/* TRAINS-inspired local grounding: a fragment contributes to the immediately
 * preceding delivered clarification, not to an arbitrary similar memory.
 * Only a small authored fragment vocabulary is qualified here. No stance
 * or agreement is inferred from a topic alone. A claim after the delivered
 * argument request is attributed testimony, and motivates a demand for
 * evidence, never an adopted belief. */
/* Deliberately small compositional reported-claim recognizer. The subject,
 * reporting verb, and proposition are independent choices. It consumes the
 * entire authored event; no substring match or inferred speaker stance. */
static int co_galvanism_claim(const char *body){
 static const char prefix[]="I heard Rosa Brandl say, “";
 static const char *subjects[]={"He ","Henry "};
 static const char *verbs[]={"believes that ","maintains that "};
 static const char *claims[]={"electricity is the source of life.”","electricity alone creates life.”"};
 size_t j,k,n;
 if(!body||strncmp(body,prefix,sizeof prefix-1))return 0;
 body+=sizeof prefix-1;
 for(j=0;j<sizeof subjects/sizeof *subjects;j++){
  size_t subj=strlen(subjects[j]);
  if(strncmp(body,subjects[j],subj))continue;
  for(k=0;k<sizeof verbs/sizeof *verbs;k++){
   size_t verb=strlen(verbs[k]);
   if(strncmp(body+subj,verbs[k],verb))continue;
   for(n=0;n<sizeof claims/sizeof *claims;n++)
    if(!strcmp(body+subj+verb,claims[n]))return 1;
  }
 }
 return 0;
}
/* Whole-event reported lack of proof, composable actor, observation and
 * evidence clauses. Positive evidence, quoted or compound reports do not
 * use this response. The underlying testimony remains unverified. */
static int co_galvanism_no_evidence(const char *body){
 static const char prefix[]="I heard Rosa Brandl say, “";
 static const char *subjects[]={"He ","Henry "};
 static const char *observations[]={"showed me the apparatus ","described the apparatus "};
 static const char *outcomes[]={"but gave me no proof.”","but offered no evidence.”"};
 size_t j,k,n;
 if(!body||strncmp(body,prefix,sizeof prefix-1))return 0;
 body+=sizeof prefix-1;
 for(j=0;j<sizeof subjects/sizeof *subjects;j++){
  size_t subj=strlen(subjects[j]);
  if(strncmp(body,subjects[j],subj))continue;
  for(k=0;k<sizeof observations/sizeof *observations;k++){
   size_t obs=strlen(observations[k]);
   if(strncmp(body+subj,observations[k],obs))continue;
   for(n=0;n<sizeof outcomes/sizeof *outcomes;n++)
    if(!strcmp(body+subj+obs,outcomes[n]))return 1;
  }
 }
 return 0;
}
static int co_agreement_fragment(sqlite3 *db,const char *policy,const char *epoch,sqlite3_int64 wake,sqlite3_int64 last_public,int proposition,int *found){
 sqlite3_stmt *q=NULL;int rc,ok=0;char digest[65],opening_hash[65],topic_hash[65],*query=NULL;
 const char *topic="I heard Rosa Brandl say, “About the use of galvanism.”";
 const char *flag=getenv(proposition==2?"MINIMUS_EXPERIMENT_TOWER_AGREEMENT_EVIDENCE":proposition?"MINIMUS_EXPERIMENT_TOWER_AGREEMENT_PROPOSITION":"MINIMUS_EXPERIMENT_TOWER_AGREEMENT_FRAGMENT");
 const char *opening=proposition==2?"A proposition, not a demonstration. I should like to see the evidence.":proposition?"Very well. What is the argument, precisely?":co_reply_clarification_text;
 *found=0;
 if(!flag||strcmp(flag,"1")||last_public<=0||last_public>=wake||wake-last_public>8)return 1;
 hex_digest((const unsigned char*)opening,strlen(opening),opening_hash);
 hex_digest((const unsigned char*)topic,strlen(topic),topic_hash);
 const char *head=
 "SELECT m.text,json_extract(h.value,'$.content_sha256'),original.text,json_extract(oh.value,'$.content_sha256') FROM main.policy_decisions p"
 " JOIN main.memories m ON m.id=json_extract(p.state_pressure_json,'$.social_context.memory_id')"
 " JOIN temp.rt10_memory_owned mo ON mo.id=m.id JOIN main.events e ON e.id=m.source_event_id"
 " JOIN main.meta h ON h.key='expression:heard-moves:'||m.id"
 " JOIN main.emissions a ON a.before_tick+1=?3 AND a.state='acknowledged' AND a.sink_id='local-written-transcript'"
 " JOIN main.meta i ON i.key='expression:tower-intent:'||substr(a.delivery_key,length('tower-conversation:')+1)"
 " JOIN main.minimus_native_requests nr ON nr.id='tower-expression:'||substr(a.delivery_key,length('tower-conversation:')+1)"
 " JOIN main.memories spoken ON spoken.source='local-emission:'||a.delivery_key"
 " JOIN temp.rt10_memory_owned so ON so.id=spoken.id JOIN main.events se ON se.id=spoken.source_event_id"
 " JOIN main.memories original ON original.id=json_extract(i.value,CASE WHEN ?9 THEN '$.grounded_visitor.memory_id' ELSE '$.reply_candidate.memory_id' END)"
 " JOIN temp.rt10_memory_owned oo ON oo.id=original.id JOIN main.events oe ON oe.id=original.source_event_id"
 " LEFT JOIN main.meta oi ON oi.key='expression:event-intent:'||oe.id"
 " LEFT JOIN main.meta oh ON oh.key='expression:heard-moves:'||original.id"
 " WHERE p.id=?1 AND p.tick=?2 AND p.trigger='native_situated_source_choice' AND p.selected_action='converse'"
 " AND m.active=1 AND m.external=0 AND e.external=0 AND m.kind='social' AND e.kind=m.kind"
 " AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class AND e.source=m.source AND e.tick=m.created_tick"
 " AND m.created_tick>?3 AND m.created_tick<?2 AND m.created_tick>=?2-4"
 " AND substr(m.source,1,length('virtual-world:small-tower:'||?4||':authored-visitor:'))='virtual-world:small-tower:'||?4||':authored-visitor:'"
 " AND json_extract(e.payload_json,'$.text')=m.text AND json_extract(e.payload_json,'$.actor')='Rosa Brandl'"
 " AND json_extract(h.value,'$.memory_id')=m.id AND json_extract(h.value,'$.event_id')=e.id AND json_extract(h.value,'$.actor')='Rosa Brandl'"
 " AND json_extract(h.value,'$.source')=m.source AND json_extract(h.value,'$.tick')=m.created_tick AND json_extract(h.value,'$.status')='segmented' AND json_extract(h.value,'$.authority')='lexical_only'"
;
 const char *tail=
 " AND a.delivery_key LIKE 'tower-conversation:%' AND a.content=?5 AND a.content_sha256=?6"
 " AND nr.prior_tick=a.before_neural_tick AND nr.final_tick=a.before_neural_tick+1"
 " AND spoken.active=1 AND spoken.external=0 AND se.external=0 AND spoken.kind='confirmed_written_utterance' AND se.kind=spoken.kind"
 " AND spoken.evidence_class='lived_runtime_memory' AND se.evidence_class=spoken.evidence_class AND se.source=spoken.source AND se.tick=?3 AND spoken.created_tick=?3"
 " AND json_extract(se.payload_json,'$.text')=spoken.text AND spoken.text=?7||a.content||?8"
 " AND json_extract(i.value,'$.intent')=CASE WHEN ?9=2 THEN 'agreement_proposition_rejoinder' WHEN ?9=1 THEN 'agreement_fragment_rejoinder' ELSE 'agreement_clarification_reply' END AND json_extract(i.value,'$.status')='resolved'"
 " AND json_extract(i.value,'$.delivery_key')=a.delivery_key AND json_extract(i.value,'$.content_sha256')=a.content_sha256"
 " AND json_extract(i.value,'$.resolved_tick')=?3 AND json_extract(i.value,'$.self_heard_memory_id')=spoken.id AND json_extract(i.value,'$.self_heard_event_id')=se.id"
 " AND original.active=1 AND original.external=0 AND oe.external=0 AND original.kind='social' AND oe.kind=original.kind"
 " AND original.evidence_class='lived_runtime_memory' AND oe.evidence_class=original.evidence_class AND oe.source=original.source AND oe.tick=original.created_tick AND original.created_tick<a.before_tick"
 " AND substr(original.source,1,length('virtual-world:small-tower:'||?4||':authored-visitor:'))='virtual-world:small-tower:'||?4||':authored-visitor:'"
 " AND json_extract(oe.payload_json,'$.text')=original.text AND json_extract(oe.payload_json,'$.actor')='Rosa Brandl'"
 " AND ((?9=0"
 " AND json_extract(i.value,'$.reply_candidate.actor')='Rosa Brandl' AND json_extract(i.value,'$.reply_candidate.event_id')=oe.id"
 " AND json_extract(oi.value,'$.event_id')=oe.id AND json_extract(oi.value,'$.memory_id')=original.id AND json_extract(oi.value,'$.actor')='Rosa Brandl'"
 " AND json_extract(oi.value,'$.content_sha256')=json_extract(i.value,'$.reply_candidate.content_sha256') AND json_extract(oi.value,'$.intent')='consider_reply'"
 " AND json_extract(oi.value,'$.status')='responded' AND json_extract(oi.value,'$.answer_outcome')='not_established' AND json_extract(oi.value,'$.reply_delivery_key')=a.delivery_key"
 " AND json_extract(oi.value,'$.reply_memory_id')=spoken.id AND json_extract(oi.value,'$.reply_event_id')=se.id AND json_extract(oi.value,'$.resolved_tick')=?3"
 " ) OR (?9<>0 AND (?9=2 OR original.text=?10)"
 " AND json_extract(i.value,'$.grounded_visitor.event_id')=oe.id AND json_extract(i.value,'$.grounded_visitor.source_tick')=original.created_tick"
 " AND json_extract(i.value,'$.grounded_visitor.authority')='lexical_only' AND json_extract(i.value,'$.grounded_visitor.statement_truth_verified')=0"
 " AND json_extract(oh.value,'$.memory_id')=original.id AND json_extract(oh.value,'$.event_id')=oe.id AND json_extract(oh.value,'$.actor')='Rosa Brandl'"
 " AND json_extract(oh.value,'$.source')=original.source AND json_extract(oh.value,'$.tick')=original.created_tick AND json_extract(oh.value,'$.status')='segmented' AND json_extract(oh.value,'$.authority')='lexical_only'"
 " AND (?9=2 OR json_extract(oh.value,'$.content_sha256')=?11)))"
 " AND NOT EXISTS(SELECT 1 FROM main.memories between_turns JOIN temp.rt10_memory_owned bo ON bo.id=between_turns.id WHERE between_turns.kind='social' AND between_turns.active=1 AND between_turns.created_tick>?3 AND between_turns.created_tick<m.created_tick AND substr(between_turns.source,1,length('virtual-world:small-tower:'||?4||':authored-visitor:'))='virtual-world:small-tower:'||?4||':authored-visitor:')"
 " AND NOT EXISTS(SELECT 1 FROM json_each(m.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))"
 " AND NOT EXISTS(SELECT 1 FROM json_each(original.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))";
 query=sqlite3_mprintf("%s%s",head,tail);
 if(!query||sqlite3_prepare_v2(db,query,-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,wake)||!INT(3,last_public)||!TEXT(4,epoch)||!TEXT(5,opening)||!TEXT(6,opening_hash)||!TEXT(7,hearing_prefix)||!TEXT(8,hearing_end)||!INT(9,proposition)||!TEXT(10,topic)||!TEXT(11,topic_hash))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){
  const char *body=col_text(q,0),*hash=col_text(q,1);
  if(body&&hash&&((!proposition&&(!strcmp(body,"I heard Rosa Brandl say, “About the use of galvanism.”")||
                  !strcmp(body,"I heard Rosa Brandl say, “About the laboratory.”")||
                  !strcmp(body,"I heard Rosa Brandl say, “About the experiments.”")))||
                  (proposition==1&&co_galvanism_claim(body))||
                  (proposition==2&&co_galvanism_no_evidence(body)))){
    int prior_ok=1;
    if(proposition==2){
     const char *prior=col_text(q,2),*prior_hash=col_text(q,3);
     prior_ok=0;
     if(prior&&prior_hash&&co_galvanism_claim(prior)){
      hex_digest((const unsigned char*)prior,strlen(prior),digest);
      prior_ok=!strcmp(digest,prior_hash);
     }
    }
    hex_digest((const unsigned char*)body,strlen(body),digest);
    if(prior_ok&&!strcmp(digest,hash))*found=1;
  }
  rc=sqlite3_step(q);
  if(rc==SQLITE_ROW){*found=0;while(rc==SQLITE_ROW)rc=sqlite3_step(q);}
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_free(query);return ok;
}
#endif
static int expression_prepare_conversation(sqlite3 *db,const char *policy,const char *epoch,sqlite3_int64 wake,sqlite3_int64 neural){
 sqlite3_stmt *q=NULL;char key[100],hash[65];int k,ok=0,exists,asked=0,repeat_quiet=0;
#ifdef MINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION
 int method_quiet=0;
#endif
 sqlite3_int64 last_public=0;TxEpisode activity={0};const char *report=NULL;
 const char *intent="question",*text="Good day. What brings you to the tower today?";
 /* Initiate a public question on the first neutral conversational opportunity.
  * Only an owned, acknowledged copy of this exact question inhibits repetition.
  * Do not infer a reply, visitor identity, or disclose private thought. */
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM main.sqlite_master WHERE name='emissions' AND type='table')",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 exists=sqlite3_column_int(q,0);sqlite3_finalize(q);q=NULL;
 if(exists){
  if(!expression_schema(db)||sqlite3_prepare_v2(db,"SELECT coalesce(max(CASE WHEN p.content=?4 THEN 1 ELSE 0 END),0),coalesce(max(m.created_tick),0) FROM main.emissions p JOIN main.memories m ON m.source='local-emission:'||p.delivery_key JOIN temp.rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id JOIN main.minimus_native_requests r ON r.id='tower-expression:'||substr(p.delivery_key,length('tower-conversation:')+1) WHERE p.state='acknowledged' AND p.sink_id='local-written-transcript' AND p.before_tick<?1 AND p.delivery_key LIKE 'tower-conversation:%' AND m.active=1 AND m.external=0 AND m.kind='confirmed_written_utterance' AND m.evidence_class='lived_runtime_memory' AND m.created_tick=p.before_tick+1 AND e.tick=m.created_tick AND e.source=m.source AND e.kind=m.kind AND e.external=0 AND e.evidence_class=m.evidence_class AND json_extract(e.payload_json,'$.text')=m.text AND r.prior_tick=p.before_neural_tick AND r.final_tick=p.before_neural_tick+1 AND m.text=?2||p.content||?3",-1,&q,NULL)!=SQLITE_OK||!INT(1,wake)||!TEXT(2,hearing_prefix)||!TEXT(3,hearing_end)||!TEXT(4,text)||sqlite3_step(q)!=SQLITE_ROW)goto done;
  asked=sqlite3_column_int(q,0);last_public=sqlite3_column_int64(q,1);
  if(asked){intent="greeting";text="Good day. I am glad to have another opportunity to talk.";}
  sqlite3_finalize(q);q=NULL;
 }
 /* A selected conversation can acknowledge the current authenticated
  * physical condition without disclosing private thoughts. */
 if(sqlite3_prepare_v2(db,"SELECT (trim(m.text)='I feel worn out' OR instr('. '||trim(m.text)||' ','. I feel worn out. ')>0 OR instr('. '||trim(m.text)||' ','. I feel worn out and find it hard to concentrate. ')>0) AND instr('. '||trim(m.text)||' ','. I am not tired. ')=0,instr('. '||trim(m.text)||' ','. I am getting tired. ')>0 AND instr('. '||trim(m.text)||' ','. I am not tired. ')=0,instr('. '||trim(m.text)||' ','. I am painfully hungry. ')>0 AND instr('. '||trim(m.text)||' ','. I am not hungry. ')=0,instr('. '||trim(m.text)||' ','. I could do with something to eat. ')>0 AND instr('. '||trim(m.text)||' ','. I am not hungry. ')=0 FROM main.policy_decisions p JOIN main.memories m ON m.id=json_extract(p.state_pressure_json,'$.observation_memory_id') JOIN temp.rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id WHERE p.id=?1 AND p.tick=?2 AND p.trigger='native_situated_source_choice' AND p.selected_action='converse' AND m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND m.kind='virtual_world_observation' AND m.created_tick=?2 AND e.tick=?2 AND e.source=m.source AND e.external=0 AND e.kind=m.kind AND e.evidence_class=m.evidence_class AND json_extract(e.payload_json,'$.text')=m.text",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,wake)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 /* Corpus uses these same observed conditions in native regulation.
  * Express only an authenticated present condition, never inferred hunger
  * from a dream, prior memory, visitor identity or private thought. */
 {
  int worn=sqlite3_column_int(q,0),tired=sqlite3_column_int(q,1),urgent=sqlite3_column_int(q,2),hungry=sqlite3_column_int(q,3);
  if(worn||tired||urgent||hungry)intent="condition_report";
  if(worn)text=(urgent||hungry)?"Good day. I am rather tired at present, and could do with something to eat.":"Good day. I am rather tired at present.";
  else if(tired)text=(urgent||hungry)?"Good day. I am getting rather tired, and could do with something to eat.":"Good day. I am getting rather tired.";
  else if(urgent)text="Good day. I am quite hungry at present.";
  else if(hungry)text="Good day. I could do with something to eat.";
 }
 if(sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(asked&&!strcmp(intent,"greeting")&&last_public<wake){
  if(!co_expression_activity(db,epoch,wake,last_public,&report,&activity))goto done;
  if(report){intent="experience_report";text=report;}
 }
#ifdef MINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION
 if(asked&&!strcmp(intent,"greeting")){
  int topical=0;
  if(!co_tower_topical(db,policy,wake,last_public,&topical))goto done;
  if(topical==2){
   const char *quiet=getenv("MINIMUS_EXPERIMENT_TOWER_QUIET_REPEAT");
   repeat_quiet=quiet&&!strcmp(quiet,"1");
  }
  if(topical==1){
   intent="attributed_rejoinder";
   text="By weight, then. Ceremony is a remarkably poor substitute for a pair of scales.";
  }
 }
#endif

#if defined(MINIMUS_EXPERIMENT_AUTHORED_VISITOR) && defined(MINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION)
 if(!repeat_quiet&&(!strcmp(intent,"question")||!strcmp(intent,"greeting"))){
  int purpose=0;
  if(!co_authored_visit_purpose(db,policy,epoch,wake,last_public,&purpose))goto done;
  if(purpose==1){intent="visitor_purpose_followup";text="My experiments? Very well. What precisely interests you?";}
  if(purpose==2){intent="visitor_method_rejoinder";text="A result obtained by accident is a curiosity. Obtained twice, it begins to be science.";}
  if(purpose==3){repeat_quiet=1;method_quiet=1;}
  if(!purpose){
   int fragment=0;
   if(!co_agreement_fragment(db,policy,epoch,wake,last_public,0,&fragment))goto done;
   if(fragment){intent="agreement_fragment_rejoinder";text="Very well. What is the argument, precisely?";}
   else {
    int claim=0;
    if(!co_agreement_fragment(db,policy,epoch,wake,last_public,1,&claim))goto done;
    if(claim){intent="agreement_proposition_rejoinder";text="A proposition, not a demonstration. I should like to see the evidence.";}
    else {
     int evidence=0;
     if(!co_agreement_fragment(db,policy,epoch,wake,last_public,2,&evidence))goto done;
     if(evidence){intent="agreement_evidence_rejoinder";text="An apparatus is a beginning, not a conclusion.";}
    }
   }
  }
 }
#endif
 k=snprintf(key,sizeof key,"tower-conversation:%s",policy);
 if(k<0||(size_t)k>=sizeof key||wake<0||neural<0)goto done;
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM main.sqlite_master WHERE name='emissions' AND type='table')",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 exists=sqlite3_column_int(q,0);sqlite3_finalize(q);q=NULL;
 if((!exists&&!EXEC(expression_schema_sql))||!expression_schema(db))goto done;
 hex_digest((const unsigned char*)text,strlen(text),hash);
 if(sqlite3_prepare_v2(db,"INSERT INTO main.emissions(delivery_key,content,content_sha256,state,before_tick,before_neural_tick) VALUES(?1,?2,?3,'prepared',?4,?5)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||!TEXT(2,text)||!TEXT(3,hash)||!INT(4,wake)||!INT(5,neural)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 /* Persist a source-bound public intention beside the existing prepared
  * emission, in the same owner transaction. It constrains receipt delivery,
  * but does not grant independent motor or subject-admission authority. */
 if(sqlite3_prepare_v2(db,"INSERT INTO main.meta(key,value) SELECT 'expression:tower-intent:'||p.id,json_object('intent',?2,'public',json('true'),'observation_memory_id',json_extract(p.state_pressure_json,'$.observation_memory_id'),'activity_memory_id',?3,'operation',?4,'prior_public_tick',?5,'content_sha256',?6,'lifecycle_version',1,'status','prepared','delivery_key',?8,'prepared_tick',?7,'prepared_neural_tick',?9) FROM main.policy_decisions p WHERE p.id=?1 AND p.tick=?7",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!TEXT(2,intent)||sqlite3_bind_text(q,3,report?activity.memory:NULL,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(q,4,report?activity.action:NULL,-1,SQLITE_TRANSIENT)!=SQLITE_OK||!INT(5,last_public)||!TEXT(6,hash)||!INT(7,wake)||!TEXT(8,key)||!INT(9,neural)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
#ifdef MINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION
 /* This is evidence custody, not permission to admit the testimony as truth.
  * Set it only for the responder that just verified this policy's source. */
 if(!strcmp(intent,"attributed_rejoinder")||!strcmp(intent,"visitor_purpose_followup")||!strcmp(intent,"visitor_method_rejoinder")||!strcmp(intent,"agreement_fragment_rejoinder")||!strcmp(intent,"agreement_proposition_rejoinder")||!strcmp(intent,"agreement_evidence_rejoinder")){
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_prepare_v2(db,
   "UPDATE main.meta AS intent SET value=json_set(value,'$.grounded_visitor',"
   " (SELECT json_object('memory_id',m.id,'event_id',m.source_event_id,'source_tick',m.created_tick,"
   " 'authority','lexical_only','statement_truth_verified',json('false'))"
   " FROM main.policy_decisions p JOIN main.memories m ON m.id=json_extract(p.state_pressure_json,'$.social_context.memory_id')"
   " WHERE p.id=?1 AND p.tick=?2)) WHERE key='expression:tower-intent:'||?1"
   " AND json_extract(value,'$.status')='prepared' AND json_extract(value,'$.intent')=?3",
   -1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,wake)||!TEXT(3,intent)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 }
#endif
 /* Bind only the exact owned encounter selected by the situated policy.
  * This is a reply candidate, not a delivered reply or permission to consume it. */
 sqlite3_finalize(q);q=NULL;
 /* PHASE141_REPLY_CANDIDATE_BEGIN */
 if(sqlite3_prepare_v2(db,
  "WITH eligible AS ( "
  " SELECT e.id event_id,m.id memory_id,json_extract(i.value,'$.actor') actor,json_extract(i.value,'$.content_sha256') digest "
  " FROM main.policy_decisions p "
  " JOIN main.memories m ON (m.id=json_extract(p.state_pressure_json,'$.social_context.memory_id') "
  " OR (?3=1 AND m.kind='social' AND m.created_tick>?4 AND m.created_tick>=?2-4)) "
  " JOIN temp.rt10_memory_owned o ON o.id=m.id "
  " JOIN main.events e ON e.id=m.source_event_id "
  " JOIN main.meta i ON i.key='expression:event-intent:'||e.id "
  " JOIN main.meta h ON h.key='expression:heard-moves:'||m.id "
  " JOIN main.thoughts t ON t.id=json_extract(i.value,'$.thought_id') "
  " JOIN main.policy_decisions d ON d.id=json_extract(i.value,'$.policy_id') "
  " WHERE p.id=?1 AND p.tick=?2 AND p.trigger='native_situated_source_choice' AND p.selected_action='converse' "
  " AND m.active=1 AND m.external=0 AND e.external=0 AND m.kind='social' AND e.kind=m.kind "
  " AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class "
  " AND e.source=m.source AND e.tick=m.created_tick AND m.created_tick<?2 "
  " AND json_extract(e.payload_json,'$.text')=m.text AND json_extract(e.payload_json,'$.actor')=json_extract(i.value,'$.actor') "
  " AND json_extract(i.value,'$.event_id')=e.id AND json_extract(i.value,'$.memory_id')=m.id "
  " AND json_extract(i.value,'$.source')=m.source AND json_extract(i.value,'$.tick')=m.created_tick "
  " AND json_extract(i.value,'$.status')='unresolved' AND json_extract(i.value,'$.intent')='consider_reply' "
  " AND (?3=0 OR (substr(e.source,1,length('virtual-world:small-tower:'||?5||':'))='virtual-world:small-tower:'||?5||':' "
  " AND json_extract(i.value,'$.actor')=(SELECT json_extract(se.payload_json,'$.actor') FROM main.memories sm "
  " JOIN main.events se ON se.id=sm.source_event_id WHERE sm.id=json_extract(p.state_pressure_json,'$.social_context.memory_id')))) "
  " AND t.trigger='event' AND t.tick=e.tick AND t.generated_by='neural_policy:'||d.id AND d.tick=e.tick AND d.selected_action IN ('approach','cooperate') "
  " AND json_extract(h.value,'$.event_id')=e.id AND json_extract(h.value,'$.memory_id')=m.id "
  " AND json_extract(h.value,'$.actor')=json_extract(i.value,'$.actor') AND json_extract(h.value,'$.source')=m.source "
  " AND json_extract(h.value,'$.tick')=e.tick AND json_extract(h.value,'$.status')='segmented' "
  " AND json_extract(h.value,'$.authority')='lexical_only' AND json_extract(h.value,'$.content_sha256')=json_extract(i.value,'$.content_sha256') "
  " AND EXISTS(SELECT 1 FROM json_each(i.value,'$.question_spans') j WHERE (json_extract(j.value,'$.flags') & 1)!=0) "
  " AND NOT EXISTS(SELECT 1 FROM json_each(m.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld')) "
  ") "
  "UPDATE main.meta SET value=json_set(value,'$.reply_candidate',json((SELECT json_object('event_id',event_id,'memory_id',memory_id,'actor',actor,'content_sha256',digest) FROM eligible))) "
  " WHERE key='expression:tower-intent:'||?1 AND json_extract(value,'$.status')='prepared' AND (SELECT count(*) FROM eligible)=1 "
 ,-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,wake)||!INT(3,repeat_quiet)||!INT(4,last_public)||!TEXT(5,epoch)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 /* PHASE141_REPLY_CANDIDATE_END */
 if(sqlite3_changes(db)==1){sqlite3_finalize(q);q=NULL;if(!co_reply_realize(db,policy,key))goto done;}
#ifdef MINIMUS_EXPERIMENT_AUTHORED_VISITOR
 else if(!repeat_quiet){
  int deferred=0;sqlite3_finalize(q);q=NULL;
  if(!co_deferred_prepare(db,policy,key,epoch,wake,last_public,&deferred))goto done;
 }
#endif
#ifdef MINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION
 else if(repeat_quiet){
  sqlite3_finalize(q);q=NULL;
  /* Drop the provisional, undelivered greeting inside the same transaction.
   * The only observable result is the authenticated reason, never an ACK. */
  if(sqlite3_prepare_v2(db,"DELETE FROM main.emissions WHERE delivery_key=?1 AND state='prepared'",-1,&q,NULL)!=SQLITE_OK||
     !TEXT(1,key)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_prepare_v2(db,"DELETE FROM main.meta WHERE key='expression:tower-intent:'||?1 AND json_extract(value,'$.status')='prepared'",-1,&q,NULL)!=SQLITE_OK||
     !TEXT(1,policy)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_prepare_v2(db,"INSERT INTO main.meta(key,value) VALUES('expression:tower-withheld:'||?1,'already_acknowledged_testimony')",-1,&q,NULL)!=SQLITE_OK||
     !TEXT(1,policy)||sqlite3_step(q)!=SQLITE_DONE)goto done;
  if(method_quiet){
   sqlite3_finalize(q);q=NULL;
   if(sqlite3_prepare_v2(db,"INSERT INTO main.meta(key,value) SELECT 'expression:tower-withheld-context:'||p.id,json_object('kind','method_exact_repeat','selected_memory_id',m.id,'selected_event_id',m.source_event_id,'prior_public_tick',?3,'authority','lexical_only','statement_truth_verified',json('false')) FROM main.policy_decisions p JOIN main.memories m ON m.id=json_extract(p.state_pressure_json,'$.social_context.memory_id') WHERE p.id=?1 AND p.tick=?2",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,wake)||!INT(3,last_public)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
  }
 }
#endif
 ok=1;
 done:sqlite3_finalize(q);return ok;
}

/* Versioned intentions are consumed only by their own authenticated
 * emission and self-perception. Older sealed cartridges remain readable.
 * The caller owns the transaction; a failed binding must roll it back. */
static int co_expression_intention(sqlite3 *db,const char *policy,const char *key,const min_receipt *receipt,int state,const char *memory,const char *event){
 sqlite3_stmt *q=NULL;int rc,ok=0,legacy;
 if(sqlite3_prepare_v2(db,"SELECT json_type(value,'$.lifecycle_version'),json_extract(value,'$.lifecycle_version'),json_extract(value,'$.status'),json_extract(value,'$.delivery_key'),json_extract(value,'$.content_sha256'),json_extract(value,'$.prepared_tick'),json_extract(value,'$.prepared_neural_tick'),json_extract(value,'$.self_heard_memory_id'),json_extract(value,'$.self_heard_event_id'),json_extract(value,'$.resolved_tick') FROM main.meta WHERE key='expression:tower-intent:'||?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_DONE){ok=state==3;goto done;} /* historical ACK only; no new delivery without intention */
 if(rc!=SQLITE_ROW)goto done;
 legacy=sqlite3_column_type(q,0)==SQLITE_NULL;
 if(legacy){ok=state==3&&sqlite3_step(q)==SQLITE_DONE;goto done;}
 if(!eq(q,0,"integer")||sqlite3_column_int(q,1)!=1||!eq(q,2,state==1?"prepared":"resolved")||!eq(q,3,key)||!eq(q,4,receipt->digest)||sqlite3_column_type(q,5)!=SQLITE_INTEGER||sqlite3_column_int64(q,5)!=receipt->tick||sqlite3_column_type(q,6)!=SQLITE_INTEGER||sqlite3_column_int64(q,6)!=receipt->neural_tick)goto done;
 if(state==1){
  if(sqlite3_column_type(q,7)!=SQLITE_NULL||sqlite3_column_type(q,8)!=SQLITE_NULL||sqlite3_column_type(q,9)!=SQLITE_NULL)goto done;
 }else{
  if(sqlite3_column_type(q,7)!=SQLITE_TEXT||sqlite3_column_type(q,8)!=SQLITE_TEXT||sqlite3_column_type(q,9)!=SQLITE_INTEGER||receipt->tick>=LLONG_MAX-1||sqlite3_column_int64(q,9)!=receipt->tick+1||(memory&&!eq(q,7,memory))||(event&&!eq(q,8,event)))goto done;
 }
 if(sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_reply_intention(db,policy,key,receipt,state,memory,event)||!co_deferred_ack(db,policy,key,receipt,state,memory,event))goto done;
 if(state==1&&memory&&event){
  if(receipt->tick>=LLONG_MAX-1||sqlite3_prepare_v2(db,"UPDATE main.meta SET value=json_set(value,'$.status','resolved','$.self_heard_memory_id',?2,'$.self_heard_event_id',?3,'$.resolved_tick',?4) WHERE key='expression:tower-intent:'||?1 AND json_extract(value,'$.status')='prepared'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!TEXT(2,memory)||!TEXT(3,event)||!INT(4,receipt->tick+1)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 }
 ok=1;
 done:sqlite3_finalize(q);return ok;
}

/* The trusted Tower host operates an idempotent written transcript sink.
 * A prepared public line is never self-perceived until the sink ACK is
 * authenticated. The ACK and perception commit together in this cartridge. */
static int co_expression_lookup(sqlite3 *db,const Boundary *b,const char *epoch,const char *policy,char key[100],min_receipt *receipt){
 sqlite3_stmt *q=NULL;int k,rc=-1;
 if(!b->world||!*b->world||!sensory_id(epoch)||strlen(policy)!=39||strncmp(policy,"policy_",7)||strspn(policy+7,"0123456789abcdef")!=32)goto done;
 k=snprintf(key,100,"tower-conversation:%s",policy);if(k<0||k>=100)goto done;
 if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.policy_decisions p JOIN main.commitments c ON c.source='telos:native:tower:'||p.id WHERE p.id=?1 AND p.trigger='native_situated_source_choice' AND p.selected_action='converse' AND json_extract(?2,'$.epoch')=?3 AND c.status IN ('open','overdue','kept','broken') AND EXISTS(SELECT 1 FROM main.memories m JOIN main.events e ON e.id=m.source_event_id WHERE m.id=json_extract(p.state_pressure_json,'$.observation_memory_id') AND m.kind='virtual_world_observation' AND m.external=0 AND e.external=0 AND e.source=m.source AND e.tick=m.created_tick AND substr(m.source,1,length('virtual-world:small-tower:'||?3||':observation:'))='virtual-world:small-tower:'||?3||':observation:')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!TEXT(2,b->world)||!TEXT(3,epoch)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_step(q)!=SQLITE_DONE||!expression_schema(db))goto done;
 rc=min_speech_inspect_snapshot(db,(min_span){key,k},receipt);
#ifdef MINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION
 if(rc==0){
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.meta WHERE key='expression:tower-withheld:'||?1 AND value='already_acknowledged_testimony'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)){rc=-1;goto done;}
  if(sqlite3_step(q)==SQLITE_ROW&&sqlite3_step(q)==SQLITE_DONE)rc=4;
 }
#endif
 /* Never offer a fresh delivery which the ACK path must reject. Historical
  * acknowledged receipts remain inspectable at later clocks. */
 if(rc==1){
  sqlite3_int64 wake;
  sqlite3_finalize(q);q=NULL;
  if(!valid_int(b->wake,&wake)||wake!=receipt->tick||
     sqlite3_prepare_v2(db,"SELECT 1 FROM main.minimus_native_checkpoint WHERE id=1 AND neural_tick=?2 AND EXISTS(SELECT 1 FROM main.commitments WHERE source='telos:native:tower:'||?1 AND status IN ('open','overdue'))",-1,&q,NULL)!=SQLITE_OK||
     !TEXT(1,policy)||!INT(2,receipt->neural_tick)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_step(q)!=SQLITE_DONE)rc=-1;
 }
 if((rc==1||rc==3)&&!co_expression_intention(db,policy,key,receipt,rc,NULL,NULL))rc=-1;
 done:sqlite3_finalize(q);return rc;
}
static int co_expression_preview(sqlite3 *db,const Boundary *b,const char *epoch,const char *policy){
 char key[100];min_receipt receipt;sqlite3_stmt *q=NULL;char *out=NULL;const char *v;int ok=0,rc=co_expression_lookup(db,b,epoch,policy,key,&receipt);
#ifdef MINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION
 if(rc==4){
  if(!EXEC("COMMIT"))goto done;
  puts("{\"state\":\"withheld\",\"reason\":\"already_acknowledged_testimony\"}");ok=1;goto done;
 }
#endif
 if(rc!=1&&rc!=3)goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_object('key',?1,'content',?2,'digest',?3,'state',?4)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||!hearing_text(q,2,(const unsigned char*)receipt.text,(size_t)receipt.text_n)||!TEXT(3,receipt.digest)||!TEXT(4,rc==1?"prepared":"acknowledged")||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(out=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;if(!EXEC("COMMIT"))goto done;puts(out);ok=1;
 done:sqlite3_finalize(q);sqlite3_free(out);return ok;
}
static int co_expression_ack(sqlite3 *db,Current *c,const Boundary *b,const char *epoch,const char *policy,const char *token_path){
 sqlite3_stmt *q=NULL;Boundary after={0};Bytes token={0},image={0};HearingTime stamp;min_receipt receipt;Current next_c;
 char key[100],request[121],intent[65],expected[65],hash[65],evt[37],mem[37];char *secret=NULL,*message=NULL,*source=NULL,*text=NULL,*projection=NULL;const char *v;
 sqlite3_int64 wake,rev,next,aw,ar;double scalars[12]={0};int rc,ok=0,changed=0,thought=0,k;size_t n;
 rc=co_expression_lookup(db,b,epoch,policy,key,&receipt);
 if((rc!=1&&rc!=3)||!read_file(token_path,&token,64)||token.n!=64||!valid_int(b->wake,&wake)||!valid_int(b->rev,&rev))goto done;
 if(sqlite3_prepare_v2(db,"SELECT key_hex FROM main.minimus_native_sources WHERE source_id='small-tower' AND source_type='world'",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||strlen(v)!=64||!(secret=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 message=sqlite3_mprintf("MINIMUS:tower-written-sink:v1\n%s\n%s\n%s\n%s\nlocal-written-transcript",epoch,policy,key,receipt.digest);
 source=sqlite3_mprintf("local-emission:%s",key);
 if(!message||!source||!sensory_hmac(secret,message,strlen(message),expected)||!sensory_equal(token.bytes,expected,64))goto done;
 k=snprintf(request,sizeof request,"tower-expression:%s",policy);
 if(k<0||(size_t)k>=sizeof request)goto done;
 hex_digest((const unsigned char*)message,strlen(message),intent);
 if(sqlite3_prepare_v2(db,"SELECT input_sha,prior_tick,final_tick FROM minimus_native_requests WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request))goto done;
 k=sqlite3_step(q);
 if(rc==3){
  if(k!=SQLITE_ROW||!eq(q,0,intent)||sqlite3_column_int64(q,1)!=receipt.neural_tick||receipt.neural_tick>=LLONG_MAX-1||sqlite3_column_int64(q,2)!=receipt.neural_tick+1||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
  if(strcmp(receipt.sink,"local-written-transcript")||receipt.tick>=LLONG_MAX-1||hearing_find(db,source,receipt.tick+1,evt,mem)!=1||!co_expression_intention(db,policy,key,&receipt,3,mem,evt)||!EXEC("COMMIT"))goto done;
  printf("{\"acknowledged\":true,\"replayed\":true,\"memory_id\":\"%s\"}\n",mem);ok=1;goto done;
 }
 if(k!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(receipt.tick!=wake||receipt.neural_tick!=c->tick||wake>=LLONG_MAX-1||rev>=LLONG_MAX-8||c->tick>=LLONG_MAX-1||c->generation==LLONG_MAX||hearing_find(db,source,wake+1,evt,mem)!=0)goto done;
 if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.commitments WHERE source='telos:native:tower:'||?1 AND status IN ('open','overdue')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 sqlite3_finalize(q);q=NULL;
 next=wake+1;
 text=sqlite3_mprintf("%s%s%s",hearing_prefix,receipt.text,hearing_end);if(!text||!hearing_time(db,&stamp))goto done;n=strlen(text);
 if(sqlite3_prepare_v2(db,"UPDATE main.emissions SET state='acknowledged',sink_id='local-written-transcript',emitted_utc=?2,emitted_bmt_date=?3,emitted_beat=?4 WHERE delivery_key=?1 AND state='prepared' AND content_sha256=?5",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||!TEXT(2,stamp.utc)||!TEXT(3,stamp.date)||!TEXT(4,stamp.beat)||!TEXT(5,receipt.digest)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;hearing_id("evt_",evt);hearing_id("mem_",mem);
 if(sqlite3_extension_init(db,NULL,NULL)!=SQLITE_OK||sqlite3_prepare_v2(db,"SELECT minimus_clock(1)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=next)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!hearing_rows(db,source,(const unsigned char*)text,n,0,next,evt,mem,&stamp)||!co_sensory_history(db,b,(const unsigned char*)text,n,next,evt,mem)||!co_ingress_needs(db,next,scalars))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE commitments SET status='overdue',updated_tick=?1 WHERE status='open' AND due_tick IS NOT NULL AND due_tick<?1",-1,&q,NULL)!=SQLITE_OK||!INT(1,next)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(minimus_encode((const unsigned char*)text,n,scalars,-1,x)!=0||!finite_array(x,D))goto done;
 step(0.0f,1);if(!valid()||s.tick!=(uint64_t)(c->tick+1)||!save_image(&image))goto done;
 hex_digest(image.bytes,image.n,hash);next_c=*c;next_c.tick=(sqlite3_int64)s.tick;memcpy(next_c.hash,hash,65);
 if(!co_event_cognition(db,&next_c,next,(const unsigned char*)text,n,scalars,evt,source,NULL,&stamp,&projection,&changed,&thought))goto done;
 if(!co_quiet_boundary(db,&after)||!valid_int(after.wake,&aw)||!valid_int(after.rev,&ar)||aw!=next||ar!=rev+3+changed+3*thought||after.count!=b->count+2+changed+2*thought||strcmp(after.world,b->world))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE minimus_native_checkpoint SET checkpoint=?1,sha=?2,neural_tick=?3,generation=?4,waking_tick=?5,revision=?6,history_head=?7 WHERE id=1 AND generation=?8 AND neural_tick=?9",-1,&q,NULL)!=SQLITE_OK||!BLOB(1,image.bytes,image.n)||!TEXT(2,hash)||!INT(3,s.tick)||!INT(4,c->generation+1)||!TEXT(5,after.wake)||!TEXT(6,after.rev)||!TEXT(7,after.head)||!INT(8,c->generation)||!INT(9,c->tick)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO minimus_native_requests VALUES(?1,?2,?3,?4,?5,?6)",-1,&q,NULL)!=SQLITE_OK||
    !TEXT(1,request)||!TEXT(2,intent)||!INT(3,c->tick)||!INT(4,s.tick)||!TEXT(5,hash)||!INT(6,c->generation+1)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_expression_intention(db,policy,key,&receipt,1,mem,evt)||!custody_write(db,0,NULL))goto done;
 rt_fault("tower-expression-before-commit");if(!EXEC("COMMIT"))goto done;rt_fault("tower-expression-after-commit");
 printf("{\"acknowledged\":true,\"replayed\":false,\"memory_id\":\"%s\"}\n",mem);ok=1;
 done:sqlite3_finalize(q);if(secret){memset(secret,0,strlen(secret));sqlite3_free(secret);}sqlite3_free(message);sqlite3_free(source);sqlite3_free(text);sqlite3_free(projection);release_bytes(&token);release_bytes(&image);release_boundary(&after);return ok;
}

/* Reconsider a related unresolved interpretation from an earlier owned
 * observation. This is hypothesis continuity, not corroboration or belief.
 * The current observation generates the matching key; no free-standing
 * past reading, imagined memory, or foreign epoch can supply this cue. */
static int co_situated_conclave_prior(sqlite3 *db,const char *context,const char *epoch,sqlite3_int64 wake,sqlite3_str *builder){
 sqlite3_stmt *q=NULL;char *prefix=sqlite3_mprintf("virtual-world:small-tower:%s:",epoch);int rc,ok=0;size_t remaining=1200;
 if(!prefix)goto done;
 if(sqlite3_prepare_v2(db,
 "WITH eligible AS (SELECT old.proposition,old.question,old.tradition_id,old.proposition_key,"
 /* Only source-bound, later owned observations can affect the recalled
  * interpretation's status. Preserve both directions independently. */
 " coalesce((SELECT max(CASE cs.direction WHEN 'for' THEN 1 ELSE 0 END)+"
 " max(CASE cs.direction WHEN 'against' THEN 2 ELSE 0 END)+"
 /* A newly arrived owned evidence link has priority over mere recency.
  * Bit 4 is scheduling metadata, not a third truth direction. */
 " max(CASE WHEN sm.created_tick=?2 THEN 4 ELSE 0 END)"
 " FROM main.conclave_support cs JOIN main.events se ON se.id=cs.evidence_ref"
 " JOIN main.memories sm ON sm.source_event_id=se.id JOIN temp.rt10_memory_owned so ON so.id=sm.id"
 " WHERE cs.reading_id=old.id AND cs.source_kind='world_verified'"
 " AND cs.direction IN ('for','against') AND sm.active=1 AND sm.external=0 AND se.external=0"
 " AND sm.evidence_class='lived_runtime_memory' AND se.evidence_class=sm.evidence_class"
 " AND sm.kind='virtual_world_observation' AND se.kind=sm.kind AND se.source=sm.source"
 " AND se.tick=sm.created_tick AND sm.created_tick>m.created_tick AND sm.created_tick<=?2"
 " AND substr(sm.source,1,length(?3)+12)=?3||'observation:' AND json_extract(se.payload_json,'$.text')=sm.text),0) support,"
 " m.created_tick,old.id"
 " FROM main.conclave_readings old"
 " JOIN main.events e ON e.id=old.source_event_id"
 " JOIN main.memories m ON m.source_event_id=e.id"
 " JOIN temp.rt10_memory_owned o ON o.id=m.id"
 " WHERE old.context_key<>?1 AND substr(old.context_key,1,6)='tower:'"
 " AND old.state='generated' AND old.source_kind='world_verified'"
 " AND m.active=1 AND m.external=0 AND e.external=0"
 " AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class"
 " AND m.kind='virtual_world_observation' AND e.kind=m.kind"
 " AND e.source=m.source AND e.tick=m.created_tick AND m.created_tick<?2"
 " AND substr(m.source,1,length(?3)+12)=?3||'observation:' AND json_extract(e.payload_json,'$.text')=m.text"
 " AND EXISTS(SELECT 1 FROM main.conclave_readings fresh WHERE fresh.context_key=?1"
 " AND fresh.state='generated' AND fresh.source_kind='world_verified'"
 " AND EXISTS(SELECT 1 FROM main.events fe JOIN main.memories fm ON fm.source_event_id=fe.id"
 " JOIN temp.rt10_memory_owned fo ON fo.id=fm.id"
 " WHERE fe.id=fresh.source_event_id AND fm.active=1 AND fm.external=0 AND fe.external=0"
 " AND fm.evidence_class='lived_runtime_memory' AND fe.evidence_class=fm.evidence_class"
 " AND fm.kind='virtual_world_observation' AND fe.kind=fm.kind"
 " AND fe.source=fm.source AND fe.tick=fm.created_tick AND fm.created_tick<=?2 AND m.created_tick<fm.created_tick"
 " AND substr(fm.source,1,length(?3)+12)=?3||'observation:' AND json_extract(fe.payload_json,'$.text')=fm.text"
 /* An explicitly linked present observation can reopen its prior reading
  * even if the new symbolic draft has a different key or tradition.
  * The same authenticated observation guards apply to either route. */
 " AND ((fresh.tradition_id=old.tradition_id AND fresh.proposition_key=old.proposition_key)"
 " OR (fm.created_tick=?2 AND EXISTS(SELECT 1 FROM main.conclave_support direct"
 " WHERE direct.reading_id=old.id AND direct.evidence_ref=fe.id"
 " AND direct.source_kind='world_verified' AND direct.direction IN ('for','against'))))))"
 /* Repeated identical questions do not erase earlier evidence. Aggregate
  * only eligible copies of the same exact interpretation; keep each
  * support direction independently, not a new factual assertion. */
 "), ranked AS (SELECT e.*,row_number() OVER(PARTITION BY e.tradition_id,e.proposition_key"
 " ORDER BY (e.support & 4) DESC,e.created_tick DESC,e.id) rn FROM eligible e)"
 " SELECT r.proposition,r.question,(SELECT max(e.support & 1)+max(e.support & 2)"
 " FROM eligible e WHERE e.tradition_id=r.tradition_id AND e.proposition_key=r.proposition_key"
 " AND e.proposition=r.proposition AND e.question=r.question)"
 " FROM ranked r WHERE r.rn=1 ORDER BY (r.support & 4) DESC,r.created_tick DESC,r.id LIMIT 3",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,context)||!INT(2,wake)||!TEXT(3,prefix))goto done;
 /* Newly acquired evidence precedes ordinary recurring interpretations
  * within the existing bounded three-reading budget. */
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *p=col_text(q,0),*question=col_text(q,1);
  int support=sqlite3_column_int(q,2);
  if(!p||!*p||!question||!*question||support<0||support>3)goto done;
  if(strlen(p)<=350&&strlen(question)<=350){
   static const char lead[]=" I reconsider an earlier possible interpretation: ",ask[]=" I still ask myself: ";
   const char *status=support==1?" I have later evidence in its favor, but it remains an interpretation.":support==2?" I have later evidence against it; I should reconsider it.":support==3?" I have later evidence both for and against it; the conflict remains unresolved.":"";
   size_t need=sizeof lead-1+strlen(p)+sizeof ask-1+strlen(question)+strlen(status);
   if(need>remaining)continue;
   sqlite3_str_appendf(builder,"%s%s%s%s%s",lead,p,ask,question,status);remaining-=need;
  }
 }
 ok=rc==SQLITE_DONE&&sqlite3_str_errcode(builder)==SQLITE_OK;
 done:sqlite3_finalize(q);sqlite3_free(prefix);return ok;
}

/* V1.0 situated Conclave participant. Enabled by default during differential
 * qualification: original bounded cue order, only actual owned observation,
 * no claim of factual truth, no additional clock or action authority. */
static int co_situated_conclave(sqlite3 *db,const char *memory,const char *observation,const char *epoch,sqlite3_int64 wake,sqlite3_str *builder,const HearingTime *stamp){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_SITUATED_CONCLAVE"),*v;
 sqlite3_stmt *q=NULL;char digest[65],context[40],*event=NULL;int count=0,rc,ok=0;size_t n;
 if(mode&&strcmp(mode,"1"))return 1;
 if(sqlite3_prepare_v2(db,"SELECT e.id FROM main.memories m JOIN temp.rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id WHERE m.id=?1 AND m.text=?2 AND m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND m.kind='virtual_world_observation' AND e.source=m.source AND e.external=0 AND e.evidence_class=m.evidence_class AND e.kind=m.kind AND e.tick=m.created_tick AND m.created_tick=?3 AND substr(m.source,1,length('virtual-world:small-tower:'||?4||':'))='virtual-world:small-tower:'||?4||':' AND json_extract(e.payload_json,'$.text')=m.text",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,memory)||!TEXT(2,observation)||!INT(3,wake)||!TEXT(4,epoch)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(event=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 hex_digest((const unsigned char*)event,strlen(event),digest);
 snprintf(context,sizeof context,"tower:%.32s",digest);
 if(strlen(observation)>2000||!co_conclave_readings(db,event,context,observation,stamp,&count,1))goto done;
 if(!co_situated_conclave_prior(db,context,epoch,wake,builder))goto done;
 /* Admit bounded possible interpretations and questions, not just keywords.
  * Match the existing owned reflection phrasing; never promote a reading to
  * factual evidence or let it supply an offer. Keep complete pairs only. */
 if(sqlite3_prepare_v2(db,"SELECT proposition,question FROM main.conclave_readings WHERE context_key=?1 AND state NOT IN ('withdrawn','ignored') ORDER BY tradition_id,id LIMIT 5",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,context))goto done;
 {size_t remaining=1200;
  while((rc=sqlite3_step(q))==SQLITE_ROW){
   const char *p=col_text(q,0),*question=col_text(q,1);
   static const char lead[]=" I consider this possible interpretation: ", ask[]=" I ask myself: ";
   size_t need;
   if(!p||!*p||!question||!*question||strlen(p)>2239||strlen(question)>2239)goto done;
   need=sizeof lead-1+strlen(p)+sizeof ask-1+strlen(question);
   if(need>remaining)continue;
   sqlite3_str_appendf(builder,"%s%s%s%s",lead,p,ask,question);remaining-=need;
  }
  if(rc!=SQLITE_DONE||sqlite3_str_errcode(builder)!=SQLITE_OK)goto done;
 }
 sqlite3_finalize(q);q=NULL;
 /* Python donor Conclave.cues: order by reading id, then array index,
  * stable deduplication, first 12, excluding withdrawn and ignored. */
 if(sqlite3_prepare_v2(db,"WITH ordered AS (SELECT j.value cue,row_number() OVER(ORDER BY r.id,CAST(j.key AS INTEGER)) ord FROM main.conclave_readings r,json_each(r.memory_cues_json) j WHERE r.context_key=?1 AND r.state NOT IN ('withdrawn','ignored') AND j.type='text') SELECT cue FROM ordered GROUP BY cue ORDER BY min(ord) LIMIT 12",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,context))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  v=col_text(q,0);if(!v||!(n=strlen(v))||n>2200)goto done;
  while(n&&v[n-1]=='.')n--;
  if(n)sqlite3_str_appendf(builder," I associate this impression with %.*s.",(int)n,v);
 }
 ok=rc==SQLITE_DONE&&sqlite3_str_errcode(builder)==SQLITE_OK;
 done:sqlite3_finalize(q);sqlite3_free(event);return ok;
}

/* Compact waking fancy continuity, not full donor fidelity. The canonical
 * history has already passed custody verification at the request boundary.
 * Only the latest same-epoch, earlier, owned action may supply a cue. */
static int co_situated_fancy(sqlite3 *db,const char *epoch,sqlite3_int64 wake,sqlite3_str *builder){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_WAKING_FANCY"),*v;
 sqlite3_stmt *q=NULL;char *prefix=NULL;int ok=0,rc;
 if(mode&&strcmp(mode,"1"))return 1;
 prefix=sqlite3_mprintf("virtual-world:small-tower:%s:action:",epoch);
 if(!prefix)goto done;
 if(sqlite3_prepare_v2(db,
 /* Meta also holds non-JSON tick/history/identity values. Materialization
  * is required here, not just a WHERE filter on a reordered join. */
 "WITH journals AS MATERIALIZED (SELECT key,value FROM main.meta "
 "WHERE key>='phantasmagorium:minimus-event:' AND key<'phantasmagorium:minimus-event;'), "
 "admissions AS MATERIALIZED (SELECT key,value FROM main.meta "
 "WHERE key>='" PREFIX "imagination:' AND key<'" PREFIX "imagination;') "
 "SELECT json_extract(j.value,'$.report'),m.source,json_extract(j.value,'$.source_sha256') FROM journals j "
 "JOIN main.memories m ON m.id=json_extract(j.value,'$.source_memory_id') "
 "JOIN temp.rt10_memory_owned o ON o.id=m.id "
 "JOIN admissions h ON h.key='" PREFIX "imagination:'||json_extract(j.value,'$.source_sha256') "
 "WHERE j.key='phantasmagorium:minimus-event:'||json_extract(j.value,'$.source_sha256') "
 "AND json_extract(j.value,'$.version')='minimus-compact-native-v1' "
 "AND json_extract(j.value,'$.operation') IN ('read','rest') "
 "AND m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' "
 "AND substr(m.source,1,length(?1))=?1 AND m.created_tick<?2 "
 "AND json_extract(j.value,'$.epistemic_status')='hypothetical_only' "
 "AND json_type(j.value,'$.factual_memory_eligible')='false' "
 "AND json_type(j.value,'$.world_authority')='false' AND json_type(j.value,'$.motor_authority')='false' "
 "AND json_extract(h.value,'$.phase')='imagination' "
 "AND json_array_length(h.value,'$.content')=1 "
 "AND json_extract(h.value,'$.content[0].organ')='Phantasmagorium' "
 "AND json_extract(h.value,'$.content[0].attribution')='imagined' "
 "AND json_extract(h.value,'$.content[0].mode')='internal_thought' "
 "AND json_type(h.value,'$.content[0].external')='true' "
 "AND json_array_length(h.value,'$.content[0].source_refs')=1 "
 "AND (json_extract(h.value,'$.content[0].source_refs[0]')=j.key OR json_extract(h.value,'$.content[0].source_refs[0]')=m.id) "
 "AND json_extract(h.value,'$.content[0].text')=json_extract(j.value,'$.report') "
 "ORDER BY m.created_tick DESC,m.id DESC LIMIT 1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,prefix)||!INT(2,wake))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_DONE){ok=1;goto done;}
 if(rc!=SQLITE_ROW||!(v=col_text(q,0))||strlen(v)>1000||strncmp(v,"I imagine ",10))goto done;
 {const char *source=col_text(q,1),*sealed=col_text(q,2);char digest[65];
  if(!source||!sealed||strlen(sealed)!=64)goto done;
  hex_digest((const unsigned char*)source,strlen(source),digest);
  if(strcmp(digest,sealed))goto done;
 }
 sqlite3_str_appendf(builder," %s",v);
 ok=sqlite3_step(q)==SQLITE_DONE&&sqlite3_str_errcode(builder)==SQLITE_OK;
 done:if(!ok)fprintf(stderr,"waking fancy context rejected: sqlite code %d\n",sqlite3_errcode(db));sqlite3_finalize(q);sqlite3_free(prefix);return ok;
}
/* Recall is an owned but nonfactual cue. Only a sealed same-epoch sleep
 * completion and its actual recalled journal may enter waking appraisal.
 * Default to owned recall; retain explicit disabling and motor authority. */
static int co_situated_dream_owned(sqlite3 *db,const char *epoch,sqlite3_int64 wake,sqlite3_str *builder, char **recall_id){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_DREAM_ASSOCIATION"),*v;
 sqlite3_stmt *q=NULL;char *prefix=NULL;int rc,ok=0;
 if(mode&&strcmp(mode,"1"))return 1;
 prefix=sqlite3_mprintf("virtual-world:small-tower:%s:action:",epoch);
 if(!prefix)goto done;
 if(sqlite3_prepare_v2(db,
 "WITH journals AS MATERIALIZED (SELECT key,value FROM main.meta WHERE key>='phantasmagorium:minimus-event:' AND key<'phantasmagorium:minimus-event;') "
 "SELECT m.text,s.source,json_extract(j.value,'$.source_sha256'),p.source,json_extract(r.value,'$.source_sha256'),m.id FROM journals j "
 "JOIN journals r ON r.key=json_extract(j.value,'$.recalled_event_key') "
 "JOIN main.memories m ON m.id=json_extract(j.value,'$.recollection_memory_id') "
 "JOIN temp.rt10_memory_owned mo ON mo.id=m.id "
 "JOIN main.memories s ON s.id=json_extract(j.value,'$.source_memory_id') JOIN temp.rt10_memory_owned so ON so.id=s.id "
 "JOIN main.memories p ON p.id=json_extract(r.value,'$.source_memory_id') JOIN temp.rt10_memory_owned po ON po.id=p.id "
 "WHERE j.key>='phantasmagorium:minimus-event:' AND j.key<'phantasmagorium:minimus-event;' AND r.key>='phantasmagorium:minimus-event:' AND r.key<'phantasmagorium:minimus-event;' AND j.key='phantasmagorium:minimus-event:'||json_extract(j.value,'$.source_sha256') "
 "AND r.key='phantasmagorium:minimus-event:'||json_extract(r.value,'$.source_sha256') "
 "AND json_extract(j.value,'$.version')='minimus-compact-native-v1' AND json_extract(r.value,'$.version')='minimus-compact-native-v1' "
 "AND json_extract(j.value,'$.operation')='sleep' AND json_extract(r.value,'$.operation')='sleep' "
 "AND json_extract(j.value,'$.epistemic_status')='dreamed_not_lived' AND json_extract(r.value,'$.epistemic_status')='dreamed_not_lived' "
 "AND json_type(j.value,'$.factual_memory_eligible')='false' AND json_type(r.value,'$.factual_memory_eligible')='false' "
 "AND json_type(j.value,'$.world_authority')='false' AND json_type(j.value,'$.motor_authority')='false' "
 "AND json_type(r.value,'$.world_authority')='false' AND json_type(r.value,'$.motor_authority')='false' "
 "AND m.active=1 AND m.external=1 AND m.kind='dream_recollection' AND m.evidence_class='dreamed_not_lived' "
 "AND m.source='phantasmagorium:dream-recollection:'||json_extract(j.value,'$.source_sha256') "
 "AND m.text='I recall a dream: '||json_extract(r.value,'$.report') "
 "AND json_extract(j.value,'$.recalled_source_memory_id')=p.id "
 "AND s.active=1 AND p.active=1 AND s.external=0 AND p.external=0 "
 "AND s.evidence_class='lived_runtime_memory' AND p.evidence_class='lived_runtime_memory' "
 "AND substr(s.source,1,length(?1))=?1 AND substr(p.source,1,length(?1))=?1 "
 /* The original compact recall selector includes the just-completed night.
  * Same-journal recall is legitimate; distinct sleep sources must be earlier. */
 "AND json_type(j.value,'$.night')='integer' AND json_type(r.value,'$.night')='integer' "
 "AND json_type(j.value,'$.recalled_night')='integer' "
 "AND json_extract(j.value,'$.recalled_night')=json_extract(r.value,'$.night') "
 "AND ((r.key=j.key AND p.id=s.id) OR (r.key<>j.key AND p.id<>s.id "
 "AND p.created_tick<s.created_tick AND json_extract(r.value,'$.night')<json_extract(j.value,'$.night'))) "
 "AND s.created_tick<=m.created_tick AND m.created_tick<?2 "
 "ORDER BY m.created_tick DESC,m.id DESC LIMIT 1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,prefix)||!INT(2,wake))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_DONE){ok=1;goto done;}
 if(rc!=SQLITE_ROW||!(v=col_text(q,0))||strlen(v)>1000||strncmp(v,"I recall a dream: ",18))goto done;
 {int i;for(i=1;i<=3;i+=2){
  const char *source=col_text(q,i),*sealed=col_text(q,i+1);char digest[65];
  if(!source||!sealed||strlen(sealed)!=64)goto done;
  hex_digest((const unsigned char*)source,strlen(source),digest);
  if(strcmp(digest,sealed))goto done;
 }}
 sqlite3_str_appendf(builder," %s",v);
 if(recall_id){const char *rid=col_text(q,5);if(!rid||!(*recall_id=sqlite3_mprintf("%s",rid)))goto done;}
 ok=sqlite3_step(q)==SQLITE_DONE&&sqlite3_str_errcode(builder)==SQLITE_OK;
 done:sqlite3_finalize(q);sqlite3_free(prefix);return ok;
}
#define co_situated_dream(db,epoch,wake,builder) co_situated_dream_owned(db,epoch,wake,builder,NULL)
/* Recall the actor of a previously authenticated social encounter when
 * the current observation names that actor. This is private context, not
 * a claim that the actor is present or that any prior statement was true.
 * Keep the actual utterance out of the cue. */
static int co_situated_social_recall(sqlite3 *db,const char *epoch,const char *observation,sqlite3_int64 wake,char **cue,char **mid){
 sqlite3_stmt *q=NULL,*r=NULL;char *prefix=sqlite3_mprintf("virtual-world:small-tower:%s:observation:",epoch),request[71];int rc,ok=0;
 char *authored_prefix=NULL;
#ifdef MINIMUS_EXPERIMENT_AUTHORED_VISITOR
 authored_prefix=sqlite3_mprintf("virtual-world:small-tower:%s:authored-visitor:",epoch);
 if(!authored_prefix)goto done;
#endif
#ifdef MINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION
 const char *switch_value=getenv("MINIMUS_EXPERIMENT_PREFER_HEARD_CONTEXT");
 int prefer=switch_value&&!strcmp(switch_value,"1");
 char selected_actor[81]="";sqlite3_int64 selected_tick=0;
#else
 int prefer=0;
#endif
 if(!prefix)goto done;
 if(sqlite3_prepare_v2(db,
 "WITH encounters AS (SELECT m.id,m.source,m.created_tick,json_extract(e.payload_json,'$.actor') actor,m.text,e.id event_id"
 " FROM main.memories m JOIN temp.rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id"
 " WHERE m.kind='social' AND e.kind=m.kind AND m.active=1 AND m.external=0 AND e.external=0"
 " AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class"
 " AND e.source=m.source AND e.tick=m.created_tick AND m.created_tick<?2"
 " AND (substr(m.source,1,length(?1))=?1 OR (?5 IS NOT NULL AND substr(m.source,1,length(?5))=?5)) AND json_extract(e.payload_json,'$.text')=m.text"
 " AND json_type(e.payload_json,'$.actor')='text'"
 " AND NOT EXISTS(SELECT 1 FROM json_each(m.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))),"
 " named AS (SELECT * FROM encounters WHERE length(actor) BETWEEN 1 AND 80)"
 " SELECT id,source,actor,created_tick,text,CASE WHEN ?4=1 THEN (SELECT json_extract(h.value,'$.content_sha256')"
 " FROM main.meta h WHERE h.key='expression:heard-moves:'||named.id"
 " AND json_extract(h.value,'$.memory_id')=named.id AND json_extract(h.value,'$.event_id')=named.event_id"
 " AND json_extract(h.value,'$.source')=named.source AND json_extract(h.value,'$.actor')=named.actor"
 " AND json_extract(h.value,'$.tick')=named.created_tick AND json_extract(h.value,'$.status')='segmented'"
 " AND json_extract(h.value,'$.authority')='lexical_only') END FROM named WHERE EXISTS("
 " WITH RECURSIVE positions(pos) AS (SELECT instr(lower(?3),lower(actor))"
 " UNION ALL SELECT CASE WHEN instr(substr(lower(?3),pos+1),lower(actor))>0"
 " THEN pos+instr(substr(lower(?3),pos+1),lower(actor)) ELSE 0 END FROM positions WHERE pos>0)"
 " SELECT 1 FROM positions WHERE pos>0"
 " AND (pos=1 OR substr(?3,pos-1,1) NOT GLOB '[A-Za-z0-9_-]')"
 " AND substr(?3,pos+length(actor),1) NOT GLOB '[A-Za-z0-9_-]')"
 " ORDER BY created_tick DESC,id DESC",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,prefix)||!INT(2,wake)||!TEXT(3,observation)||sqlite3_bind_int(q,4,prefer)!=SQLITE_OK||sqlite3_bind_text(q,5,authored_prefix,-1,SQLITE_TRANSIENT)!=SQLITE_OK)goto done;
 if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.minimus_native_requests WHERE id=?1 AND final_tick=prior_tick+1",-1,&r,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *id=col_text(q,0),*source=col_text(q,1),*actor=col_text(q,2);
  int rr;
  if(!id||!source||!actor||!sensory_actor(actor)||!sensory_request(source,request)||sqlite3_bind_text(r,1,request,-1,SQLITE_TRANSIENT)!=SQLITE_OK)goto done;
  rr=sqlite3_step(r);
  if(rr==SQLITE_ROW){
   if(!*mid&&(!(*cue=sqlite3_mprintf(" I recall an earlier social encounter with %s.",actor))||!(*mid=sqlite3_mprintf("%s",id))))goto done;
#ifdef MINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION
   if(prefer){
    sqlite3_int64 tick=sqlite3_column_int64(q,3);
    const char *body=col_text(q,4),*digest=col_text(q,5);char hash[65];
    /* The existing newest valid encounter selects the actor. Only replace
     * its exact evidence pointer, not which person nor the policy cue. */
    if(!selected_actor[0]){snprintf(selected_actor,sizeof selected_actor,"%s",actor);selected_tick=tick;}
    if(tick<selected_tick-1){ok=1;goto done;}
    if(!strcmp(selected_actor,actor)&&body&&digest){
     hex_digest((const unsigned char*)body,strlen(body),hash);
     if(!strcmp(hash,digest)){
      char *heard=sqlite3_mprintf("%s",id);
      if(!heard)goto done;
      sqlite3_free(*mid);*mid=heard;ok=1;goto done;
     }
    }
    if(sqlite3_reset(r)!=SQLITE_OK)goto done;
    continue;
   }
#endif
   ok=1;goto done;
  }
  if(rr!=SQLITE_DONE||sqlite3_reset(r)!=SQLITE_OK)goto done;
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_finalize(r);sqlite3_free(prefix);sqlite3_free(authored_prefix);return ok;
}

#include "certified_prospective.h"
/* Dream association is attention, not expected utility or factual support.
 * Only an already admitted lived cue that overlaps the actual offer (not
 * the shared observation, dream report or rival offers) can favor it.
 * Take the strongest cue rather than stacking correlated recollections.
 * The original weighting-only lesion zeros dream_bonus upstream. */
static int co_offer_dream_attention(sqlite3 *db,const char *offer,double *pressure,char **memory){
 sqlite3_stmt *q=NULL;int rc,ok=0;const char *id;double bonus;
 *pressure=0.;*memory=NULL;
 /* Independent causal control: preserve retrieval and remove only the
  * candidate-specific dream attention contribution at the action boundary. */
 {const char *lesion=getenv("PRETORIUS_EXPERIMENTAL_DREAM_ATTENTION_LESION");if(lesion&&!strcmp(lesion,"1"))return 1;}
 if(sqlite3_prepare_v2(db,"SELECT id,dream_bonus FROM co_policy_history WHERE dream_bonus>0 AND access>0 AND external=0 AND (rt10_exact_overlap(text,?1) OR EXISTS(SELECT 1 FROM json_each(tags_json) j WHERE j.type='text' AND rt10_exact_overlap(CAST(j.value AS TEXT),?1))) ORDER BY dream_bonus DESC,id LIMIT 1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,offer))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_DONE){ok=1;goto done;}
 if(rc!=SQLITE_ROW||!(id=col_text(q,0))||!isfinite(bonus=sqlite3_column_double(q,1))||bonus<=0.||bonus>.100000001||!(*memory=sqlite3_mprintf("%s",id)))goto done;
 *pressure=fmin(.01,.10*bonus);
 ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}
static int co_situated(sqlite3 *db,Current *c,const Boundary *b,const char *id,const char *type,const char *event,const Bytes *raw,const char *token_path,int tower){
 sqlite3_stmt *q=NULL;sqlite3_str *builder=NULL;Boundary mid={0},after={0};Bytes token={0};
 CoOffer offers[32]={{0}};TxAppraisal experiences[TX_OFFERS]={{0}};const char *experience_keys[TX_OFFERS];HearingTime stamp;void *fp=NULL;
 char *source=NULL,*secret=NULL,*mem=NULL,*observation=NULL,*message=NULL,*query=NULL,*abstract=NULL,*appraisal=NULL,*direct=NULL,*candidate=NULL,*selected=NULL,*audit_json=NULL,*bases=NULL,*finals=NULL,*intention=NULL,*content=NULL,*result=NULL,*history_key=NULL,*development_ids=NULL,*procedure_ids=NULL,*supply_audit=NULL,*prospective_audit=NULL,*fancy_context=NULL,*conclave_context=NULL,*dream_recall_id=NULL,*social_context=NULL,*social_recall_id=NULL,*dream_attention_id=NULL;
 double prospective_scores[32]={0};int prospective_added=0;
 char source_request[71],request[81],pid[40],tid[41],hash[65],digest[65],check[65],expected[65],abstract_hash[65];
 const char *v;sqlite3_int64 wake,rev,midrev,end;double base,specific,score,dream_attention=0.,best=0.;int n=0,i,winner=-1,ok=0;
 /* Do not silently substitute for the still-unported Tower capture and
  * receipt-driven developmental, prospective and procedural families. */
 if(!b->world||(tower?!*b->world:*b->world)||!valid_int(b->wake,&wake)||!valid_int(b->rev,&rev)||rev>LLONG_MAX-6||c->generation==LLONG_MAX||!(source=tower?co_tower_observation_source(id,event):sensory_source(id,type,event))||!sensory_request(source,source_request)||!co_situated_identity(source,request,pid,tid)||!(fp=minimus_fp_new())||!co_offer_packet(db,raw,offers,&n,fp)||!read_file(token_path,&token,64)||token.n!=64)goto done;
 if(tower){
  if(strcmp(type,"observation")||sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.epoch'),json_extract(?1,'$.source')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,b->world)||sqlite3_step(q)!=SQLITE_ROW||!eq(q,0,id)||!eq(q,1,"2e2ffb0658dea77da4b6cece1b783ad236bf30ff"))goto done;
  sqlite3_finalize(q);q=NULL;
 }
 if(sqlite3_prepare_v2(db,"SELECT source_type,key_hex FROM minimus_native_sources WHERE source_id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,tower?"small-tower":id)||sqlite3_step(q)!=SQLITE_ROW||!eq(q,0,tower?"world":type)||!(v=col_text(q,1))||strlen(v)!=64||!(secret=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!minimus_state_digest(db,digest))goto done;
 builder=sqlite3_str_new(db);if(!builder)goto done;
 sqlite3_str_appendf(builder,"%s\npretorius\n%s\n%s\n%s\n%s\n%s\n%s\n%s\n",tower?"MINIMUS:AS004:tower-situated:v1":"MINIMUS:AS004:situated:v1",id,type,event,b->wake,b->rev,c->hash,digest);
 sqlite3_str_append(builder,(const char*)raw->bytes,(int)raw->n);
 if(sqlite3_str_errcode(builder)!=SQLITE_OK)goto done;
 message=sqlite3_str_finish(builder);builder=NULL;
 if(!message||!sensory_hmac(secret,message,strlen(message),expected)||!sensory_equal(token.bytes,expected,64))goto done;
 hex_digest((const unsigned char*)message,strlen(message),hash);
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM minimus_native_requests WHERE id=?1)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0))goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_clear_scratch(db)||!rt10_scope(db,fp,1))goto done;
 if(sqlite3_prepare_v2(db,"SELECT m.id,m.text FROM main.memories m JOIN rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id JOIN minimus_native_requests r ON r.id=?1 WHERE m.source=?2 AND e.source=m.source AND m.active=1 AND m.external=0 AND e.external=0 AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class AND m.kind=?5 AND e.kind=m.kind AND json_extract(e.payload_json,'$.text')=m.text AND e.tick=?3 AND m.created_tick=?3 AND r.final_tick=?4",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,source_request)||!TEXT(2,source)||!INT(3,wake)||!INT(4,c->tick)||!TEXT(5,tower?"virtual_world_observation":"observation")||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(mem=sqlite3_mprintf("%s",v))||!(v=col_text(q,1))||!(observation=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(tower){
  if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM commitments WHERE status IN ('open','overdue') AND substr(source,1,length('telos:native:tower:'))='telos:native:tower:')",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0))goto done;
  sqlite3_finalize(q);q=NULL;
  if(!co_tower_regulate(db,id,wake,observation,offers,n,&supply_audit))goto done;
  for(i=0;i<n;i++)experience_keys[i]=offers[i].key;
  if(!co_tower_experience(db,id,wake,observation,experience_keys,(size_t)n,experiences))goto done;
 }
 builder=sqlite3_str_new(db);if(!builder||!hearing_time(db,&stamp)||sqlite3_extension_init(db,NULL,NULL)!=SQLITE_OK)goto done;
 sqlite3_str_appendall(builder,observation);
 if(tower){
  if(!co_situated_social_recall(db,id,observation,wake,&social_context,&social_recall_id))goto done;
  if(social_context)sqlite3_str_appendall(builder,social_context);
 }
 for(i=0;i<n;i++){sqlite3_str_appendchar(builder,1,' ');sqlite3_str_appendall(builder,offers[i].text);}
 if(tower){
  sqlite3_str *interpretation=sqlite3_str_new(db);int admitted;
  if(!interpretation)goto done;
  admitted=co_situated_conclave(db,mem,observation,id,wake,interpretation,&stamp);
  if(sqlite3_str_errcode(interpretation)!=SQLITE_OK)admitted=0;
  conclave_context=sqlite3_str_finish(interpretation);
  if(!admitted)goto done;
  if(conclave_context)sqlite3_str_appendall(builder,conclave_context);
 }
 if(tower){
  sqlite3_str *fancy=sqlite3_str_new(db);int admitted;
  if(!fancy)goto done;
  admitted=co_situated_fancy(db,id,wake,fancy);
   if(admitted)admitted=co_situated_dream_owned(db,id,wake,fancy,&dream_recall_id);
  if(sqlite3_str_errcode(fancy)!=SQLITE_OK)admitted=0;
  fancy_context=sqlite3_str_finish(fancy);
  if(!admitted)goto done;
  /* Empty SQLite builders may finish with NULL; preserve an absent cue. */
  if(fancy_context)sqlite3_str_appendall(builder,fancy_context);
 }
 if(sqlite3_str_errcode(builder)!=SQLITE_OK)goto done;
 query=sqlite3_str_finish(builder);builder=NULL;
 if(!query)goto done;
 {char *intent=sqlite3_mprintf("MINIMUS:AS004:situated-abstract:v1:%s",hash);if(!intent)goto done;hex_digest((const unsigned char*)intent,strlen(intent),abstract_hash);sqlite3_free(intent);}
 if(!co_context_think(db,c,wake,rev,query,"situated-context",abstract_hash,&stamp,&abstract)||!co_quiet_boundary(db,&mid)||!valid_int(mid.rev,&midrev)||midrev!=rev+3||!minimus_state_digest(db,digest))goto done;
 rt_fault("situated-abstract");
 {double mod[4]={1.,0.,0.,1.};int weather=0;
  if(!co_clear_scratch(db)||!co_weather_modulation(db,mod,&weather)||!rt10_certified_retrieve_mod(db,fp,wake,(const unsigned char*)query,strlen(query),48,mod[3]))goto done;
 }
 /* Freeze the actual policy input before any other candidate appraisal.
  * The audit and every offer must consume this identical scored population. */
 if(!co_policy_state(db)||!co_policy_cues(db)||!EXEC("CREATE TEMP TABLE co_policy_direct AS SELECT * FROM rt10_direct ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC LIMIT 48"))goto done;
 if(tower&&!cp_assess(db,id,wake,observation,abstract,supply_audit,offers,n,prospective_scores,&prospective_audit))goto done;
 builder=sqlite3_str_new(db);if(!builder||!rt_scores_json(db,builder,"SELECT id,score FROM co_policy_direct ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC"))goto done;
 direct=sqlite3_str_finish(builder);builder=NULL;if(!direct)goto done;
 if(!EXEC("CREATE TEMP TABLE co_situated_offers(key TEXT PRIMARY KEY,tendency TEXT,text TEXT,regulatory REAL,base REAL,specific REAL,score REAL,appraisal TEXT,development REAL,procedure REAL,development_ids TEXT,procedure_ids TEXT,supply_applied INTEGER NOT NULL,dream_attention REAL NOT NULL,dream_attention_id TEXT)"))goto done;
 for(i=0;i<n;i++){
  const char *t=names[offers[i].tendency];
  /* Reuse the authenticated hypothetical context for offer-specific Noesis,
   * not just the shared abstract tendency. Never change the signed offer. */
  {
   /* Ground each candidate in the current observation as well as recalled
    * context. The signed offer remains unchanged and other offers are not
    * included in this candidate's appraisal. */
   char *offer_context=sqlite3_mprintf("%s%s%s%s%s%s",tower?observation:"",social_context?social_context:"",tower?" ":"",offers[i].text,conclave_context?conclave_context:"",fancy_context?fancy_context:"");int assessed;
   if(!offer_context)goto done;
   /* State, fixed cue dictionary and shared direct ranking are identical
     * for every offer in this transaction; keep only those three tables.
     * The digest check below still guards the complete persistent state. */
    assessed=co_policy_core_snapshot(db,&mid,(const unsigned char*)offer_context,strlen(offer_context),&appraisal,2,1,1,NULL);
   sqlite3_free(offer_context);if(!assessed)goto done;
  }
  if(sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.action_scores.'||?3),max(json_extract(?2,'$.state_pressure.families.commitments.'||?3),json_extract(?2,'$.state_pressure.families.commitments.persist'))+json_extract(?2,'$.state_pressure.families.history.'||?3)+json_extract(?2,'$.state_pressure.families.relationships.'||?3)+json_extract(?2,'$.state_pressure.families.concerns.'||?3)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,abstract)||!TEXT(2,appraisal)||!TEXT(3,t)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_type(q,0)==SQLITE_NULL||sqlite3_column_type(q,1)==SQLITE_NULL)goto done;
  base=.20*sqlite3_column_double(q,0);specific=fmax(-.05,fmin(.05,sqlite3_column_double(q,1)));
  sqlite3_finalize(q);q=NULL;
  dream_attention=0.;
  if(tower&&!co_offer_dream_attention(db,offers[i].text+8,&dream_attention,&dream_attention_id))goto done;
  score=base+offers[i].reg+specific+experiences[i].development+experiences[i].procedure+prospective_scores[i]+dream_attention;
  if(!isfinite(base)||!isfinite(score))goto done;
  development_ids=co_tx_ids(db,experiences[i].development_ids,experiences[i].development_count);
  procedure_ids=co_tx_ids(db,experiences[i].procedure_ids,experiences[i].procedure_count);
  if(!development_ids||!procedure_ids||sqlite3_prepare_v2(db,"INSERT INTO co_situated_offers VALUES(?1,?2,?3,?4,?5,?6,?7,json_extract(?8,'$.state_pressure'),?9,?10,?11,?12,?13,?14,?15)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,offers[i].key)||!TEXT(2,t)||!TEXT(3,offers[i].text)||sqlite3_bind_double(q,4,offers[i].reg)!=SQLITE_OK||sqlite3_bind_double(q,5,base)!=SQLITE_OK||sqlite3_bind_double(q,6,specific)!=SQLITE_OK||sqlite3_bind_double(q,7,score)!=SQLITE_OK||!TEXT(8,appraisal)||sqlite3_bind_double(q,9,experiences[i].development)!=SQLITE_OK||sqlite3_bind_double(q,10,experiences[i].procedure)!=SQLITE_OK||!TEXT(11,development_ids)||!TEXT(12,procedure_ids)||!INT(13,offers[i].supply_applied)||sqlite3_bind_double(q,14,dream_attention)!=SQLITE_OK||sqlite3_bind_text(q,15,dream_attention_id,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;sqlite3_free(appraisal);appraisal=NULL;sqlite3_free(development_ids);development_ids=NULL;sqlite3_free(procedure_ids);procedure_ids=NULL;sqlite3_free(dream_attention_id);dream_attention_id=NULL;
  if(winner<0||score>best||(score==best&&strcmp(offers[i].key,offers[winner].key)<0)){winner=i;best=score;}
 }
 if(winner<0||!minimus_state_digest(db,check)||strcmp(digest,check))goto done;
 if(sqlite3_prepare_v2(db,"WITH supply_refs(value) AS (SELECT json_extract(?7,'$.source_memory_id') WHERE json_type(?7,'$.source_memory_id')='text' UNION SELECT value FROM json_each(?7,'$.completed_memory_ids') WHERE type='text' UNION SELECT json_extract(?7,'$.last_garden_memory_id') WHERE json_type(?7,'$.source_memory_id')='text' AND json_type(?7,'$.last_garden_memory_id')='text') SELECT json_object('version','native-situated-source-v1','observation_memory_id',?1,'abstract_policy_id',json_extract(?2,'$.policy_id'),'abstract_action_scores',json_extract(?2,'$.action_scores'),'shared_direct_memory_scores',json(?3),'offer_appraisals',json((SELECT json_group_object(key,json_object('tendency',tendency,'text',text,'regulatory',regulatory,'base',base,'specific_pressure',specific,'final_score',score,'state_pressure',json(appraisal),'developmental_pressure',development,'procedural_pressure',procedure,'developmental_memory_ids',json(development_ids),'procedural_memory_ids',json(procedure_ids),'dream_attention_pressure',dream_attention,'dream_attention_memory_id',dream_attention_id)) FROM (SELECT * FROM co_situated_offers ORDER BY key))),'source_packet_sha256',?4,'physical_authority','none','tower_appraisals',CASE WHEN ?6 IS NULL THEN 'not_implemented_in_laboratory_scope' ELSE 'native_regulation_supply_route_cadence_attested_consequence_procedure_prospective_pending' END,'developmental_history',CASE WHEN ?6 IS NULL THEN NULL ELSE json_object('version','tower-contextual-consequence-v1','native_receipts_only',json('true')) END,'procedural_memory',CASE WHEN ?6 IS NULL THEN NULL ELSE json_object('version','tower-contextual-procedure-v1','native_receipts_only',json('true')) END,'remembered_supply',json(CASE WHEN ?7 IS NULL THEN NULL ELSE json_set(?7,'$.applied_offer_keys',json((SELECT json_group_array(key) FROM (SELECT key FROM co_situated_offers WHERE supply_applied=1 ORDER BY key)))) END),'tower_revision',?6,'tower_dispatch_steps',CASE WHEN ?6 IS NULL THEN NULL ELSE 100 END),(SELECT json_group_object(key,base) FROM (SELECT * FROM co_situated_offers ORDER BY key)),(SELECT json_group_object(key,score) FROM (SELECT * FROM co_situated_offers ORDER BY key)),(SELECT json_group_array(value) FROM (SELECT ?1 value UNION SELECT j.value FROM co_situated_offers o,json_each(o.appraisal,'$.source_ids.history') j UNION SELECT j.value FROM co_situated_offers o,json_each(o.development_ids) j UNION SELECT j.value FROM co_situated_offers o,json_each(o.procedure_ids) j UNION SELECT value FROM supply_refs)),(SELECT json_group_array(value) FROM (SELECT ?1 value UNION SELECT j.value FROM co_situated_offers o,json_each(o.appraisal,'$.source_ids.history') j WHERE o.key=?5 UNION SELECT j.value FROM co_situated_offers o,json_each(o.development_ids) j WHERE o.key=?5 UNION SELECT j.value FROM co_situated_offers o,json_each(o.procedure_ids) j WHERE o.key=?5 UNION SELECT value FROM supply_refs WHERE EXISTS(SELECT 1 FROM co_situated_offers WHERE key=?5 AND supply_applied=1)))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mem)||!TEXT(2,abstract)||!TEXT(3,direct)||!TEXT(4,hash)||!TEXT(5,offers[winner].key)||sqlite3_bind_text(q,6,tower?event:NULL,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(q,7,supply_audit,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 if(!(v=col_text(q,0))||!(audit_json=sqlite3_mprintf("%s",v))||!(v=col_text(q,1))||!(bases=sqlite3_mprintf("%s",v))||!(v=col_text(q,2))||!(finals=sqlite3_mprintf("%s",v))||!(v=col_text(q,3))||!(candidate=sqlite3_mprintf("%s",v))||!(v=col_text(q,4))||!(selected=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(dream_recall_id){
  char *updated=NULL;
  if(sqlite3_prepare_v2(db,"SELECT json_set(?1,'$.dream_context',json_object('memory_id',?2,'epistemic_status','dreamed_not_lived','role','appraisal_context'))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,audit_json)||!TEXT(2,dream_recall_id)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(updated=sqlite3_mprintf("%s",v)))goto done;
  sqlite3_finalize(q);q=NULL;sqlite3_free(audit_json);audit_json=updated;
 }
 if(social_recall_id){
  char *updated=NULL;
  if(sqlite3_prepare_v2(db,"SELECT json_set(?1,'$.social_context',json_object('memory_id',?2,'role','attributed_encounter_context','statement_truth_verified',json('false')))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,audit_json)||!TEXT(2,social_recall_id)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(updated=sqlite3_mprintf("%s",v)))goto done;
  sqlite3_finalize(q);q=NULL;sqlite3_free(audit_json);audit_json=updated;
 }
 if(prospective_audit){
  char *updated=NULL;
  if(sqlite3_prepare_v2(db,"SELECT json_set(?1,'$.prospective_goals',json(?2),'$.tower_appraisals','native_regulation_supply_route_cadence_attested_consequence_procedure_prospective')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,audit_json)||!TEXT(2,prospective_audit)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(updated=sqlite3_mprintf("%s",v)))goto done;
  sqlite3_finalize(q);q=NULL;sqlite3_free(audit_json);audit_json=updated;
 }
 intention=sqlite3_mprintf("I intend to %s",offers[winner].text+8);history_key=sqlite3_mprintf(PREFIX "decision:%s",pid);
 if(!intention||!history_key||minimus_fp_subject_v2(fp,(const unsigned char*)intention,strlen(intention),0)!=1)goto done;
 if(sqlite3_prepare_v2(db,"INSERT INTO main.policy_decisions(id,tick,created_at,trigger,selected_action,base_action_scores_json,state_pressure_json,action_scores_json,candidate_record_ids_json,selected_record_ids_json,neural_tick,neural_checkpoint_sha256,policy_version) VALUES(?1,?2,?3,'native_situated_source_choice',?4,?5,?6,?7,?8,?9,?10,?11,'native-situated-source-v1')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,pid)||!INT(2,wake)||!TEXT(3,stamp.utc)||!TEXT(4,offers[winner].key)||!TEXT(5,bases)||!TEXT(6,audit_json)||!TEXT(7,finals)||!TEXT(8,candidate)||!TEXT(9,selected)||!INT(10,c->tick)||!TEXT(11,c->hash)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO main.thoughts(id,tick,text,trigger,generated_by,source_record_ids_json,action_tendencies_json) VALUES(?1,?2,?3,'native_situated_source_choice','native_situated_source_choice:'||?4,?5,?6)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,tid)||!INT(2,wake)||!TEXT(3,intention)||!TEXT(4,pid)||!TEXT(5,selected)||!TEXT(6,finals)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT json_array(json_object('attribution','self_observed','external',json('false'),'mode','intention','organ','Noesis','source_refs',json_array(?1,?2),'text',?3))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,pid)||!TEXT(2,tid)||!TEXT(3,intention)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(content=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_append_entry(db,history_key,"decision",content,NULL,wake)||(tower&&tt_reserve(db,pid,offers[winner].key,wake)!=1)||(tower&&!cp_reserve(db,pid,offers[winner].key,prospective_audit,wake,&prospective_added))||sqlite3_prepare_v2(db,"SELECT minimus_clock(0)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=rev+5+prospective_added)goto done;
 sqlite3_finalize(q);q=NULL;
 if(tower&&!strcmp(offers[winner].key,"converse")&&!expression_prepare_conversation(db,pid,id,wake,c->tick))goto done;
 rt_fault("situated-decision");
 if(!co_quiet_boundary(db,&after)||!valid_int(after.rev,&end)||end!=rev+5+prospective_added||after.count!=b->count+3+prospective_added||strcmp(after.wake,b->wake)||strcmp(after.world,b->world))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE minimus_native_checkpoint SET revision=?1,history_head=?2,generation=?3 WHERE id=1 AND generation=?4 AND neural_tick=?5",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,after.rev)||!TEXT(2,after.head)||!INT(3,c->generation+1)||!INT(4,c->generation)||!INT(5,c->tick)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO minimus_native_requests VALUES(?1,?2,?3,?3,?4,?5)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request)||!TEXT(2,hash)||!INT(3,c->tick)||!TEXT(4,c->hash)||!INT(5,c->generation+1)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_situated_result(db,request,pid,tid,&result)||!custody_write(db,0,NULL))goto done;
 rt_fault("situated-before-commit");if(!EXEC("COMMIT"))goto done;rt_fault("situated-after-commit");
 puts(result);ok=1;
 done:sqlite3_finalize(q);co_free_offers(offers);minimus_fp_free(fp);release_boundary(&mid);release_boundary(&after);release_bytes(&token);
 if(builder)sqlite3_free(sqlite3_str_finish(builder));
 sqlite3_free(source);sqlite3_free(secret);sqlite3_free(mem);sqlite3_free(observation);sqlite3_free(message);sqlite3_free(query);sqlite3_free(abstract);sqlite3_free(appraisal);sqlite3_free(direct);sqlite3_free(candidate);sqlite3_free(selected);sqlite3_free(audit_json);sqlite3_free(bases);sqlite3_free(finals);sqlite3_free(intention);sqlite3_free(content);sqlite3_free(result);sqlite3_free(history_key);sqlite3_free(development_ids);sqlite3_free(procedure_ids);sqlite3_free(supply_audit);sqlite3_free(prospective_audit);sqlite3_free(fancy_context);sqlite3_free(conclave_context);sqlite3_free(dream_recall_id);sqlite3_free(social_context);sqlite3_free(social_recall_id);sqlite3_free(dream_attention_id);return ok;
}
#endif
