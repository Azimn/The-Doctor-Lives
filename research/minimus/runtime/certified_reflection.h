/* Source-bound Conclave reflection: the existing five qualified spokes,
 * one canonical BrainStore, existing original schema, and one Noesis writer.
 * This explicitly invoked laboratory observation reflection is not the
 * original completed-reading scheduler trigger or a motor authority. */
#ifndef MINIMUS_CERTIFIED_REFLECTION_H
#define MINIMUS_CERTIFIED_REFLECTION_H
#include "mn_epistemic_native.h"
/* Keep the qualified donor implementation unchanged; identical C99 ABI. */
typedef struct {char id[42],key[2240],proposition[2240],question[2240],scope[32],cues[3][2240],observation[2240],suggestion[2240],trace[2240];unsigned cue_count;} Draft;
extern int m3_conclave(int,int,const char*,const char*,const unsigned char*,size_t,Draft*);
static const char co_conclave_schema[]=
 "CREATE TABLE IF NOT EXISTS conclave_meta ( "
 "  key TEXT PRIMARY KEY, value TEXT NOT NULL "
 "); "
 "CREATE TABLE IF NOT EXISTS conclave_readings ( "
 "  id TEXT PRIMARY KEY, tradition_id TEXT NOT NULL, context_key TEXT NOT NULL, "
 "  proposition_key TEXT NOT NULL, proposition TEXT NOT NULL, question TEXT NOT NULL, "
 "  claim_scope TEXT NOT NULL, source_event_id TEXT NOT NULL, "
 "  source_kind TEXT NOT NULL, source_work TEXT NOT NULL, "
 "  state TEXT NOT NULL, method_trace TEXT NOT NULL, "
 "  memory_cues_json TEXT NOT NULL, observations_json TEXT NOT NULL, "
 "  suggestions_json TEXT NOT NULL, utc_time TEXT NOT NULL, "
 "  beat_time TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 0 "
 "); "
 "CREATE TABLE IF NOT EXISTS conclave_support ( "
 "  reading_id TEXT NOT NULL, evidence_ref TEXT NOT NULL, direction TEXT NOT NULL, "
 "  source_kind TEXT NOT NULL, note TEXT NOT NULL, utc_time TEXT NOT NULL, "
 "  PRIMARY KEY(reading_id, evidence_ref, direction), "
 "  FOREIGN KEY(reading_id) REFERENCES conclave_readings(id) "
 "); "
 "CREATE TABLE IF NOT EXISTS conclave_conflicts ( "
 "  reading_a TEXT NOT NULL, reading_b TEXT NOT NULL, "
 "  conflict_type TEXT NOT NULL, context_key TEXT NOT NULL, note TEXT NOT NULL, "
 "  PRIMARY KEY(reading_a, reading_b, conflict_type, context_key), "
 "  FOREIGN KEY(reading_a) REFERENCES conclave_readings(id), "
 "  FOREIGN KEY(reading_b) REFERENCES conclave_readings(id) "
 "); "
 "CREATE TABLE IF NOT EXISTS conclave_transitions ( "
 "  reading_id TEXT NOT NULL, revision INTEGER NOT NULL, "
 "  old_state TEXT NOT NULL, new_state TEXT NOT NULL, reason TEXT NOT NULL, "
 "  utc_time TEXT NOT NULL, PRIMARY KEY(reading_id, revision), "
 "  FOREIGN KEY(reading_id) REFERENCES conclave_readings(id) "
 "); ";
static const char *co_spokes[]={"agrippan-wheel","llullian-ars","brunian-memory","ficinian-temperament","geomantic-shield"};
static const char *co_works[]={"H. C. Agrippa, De occulta philosophia, Books I-III","Ramon Llull, Ars generalis ultima","Giordano Bruno, De umbris idearum","Marsilio Ficino, De vita libri tres","Traditional geomantic shield method (edition unpinned)"};
static char *co_string_array(sqlite3 *db,const char *a,const char *b,const char *c){
 sqlite3_str *out=sqlite3_str_new(db);const char *vals[]={a,b,c};int i,n=0,ok=0;char *s0;
 if(!out)return NULL;
 sqlite3_str_appendchar(out,1,'[');
 for(i=0;i<3;i++)if(vals[i]&&*vals[i]){
  if(n++)sqlite3_str_appendall(out,", ");
  if(!hearing_json_text(out,(const unsigned char*)vals[i],strlen(vals[i])))goto done;
 }
 sqlite3_str_appendchar(out,1,']');ok=1;
 done:s0=sqlite3_str_finish(out);if(!ok){sqlite3_free(s0);return NULL;}return s0;
}
static int co_conclave_readings(sqlite3 *db,const char *event,const char *context,const char *stimulus,const HearingTime *stamp,int *count,int allow_silence){
 sqlite3_stmt *q=NULL;Draft *draft=NULL;char *cues=NULL,*observations=NULL,*suggestions=NULL;int k,rc,ok=0;
 if(!EXEC(co_conclave_schema)||!EXEC("INSERT OR IGNORE INTO conclave_meta(key,value) VALUES('version','conclave.kernel.v1')")||sqlite3_prepare_v2(db,"SELECT value FROM conclave_meta WHERE key='version'",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!eq(q,0,"conclave.kernel.v1"))goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM conclave_readings WHERE context_key=?1)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,context)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0))goto done;
 sqlite3_finalize(q);q=NULL;
 if(!(draft=malloc(sizeof *draft)))goto done;
 *count=0;
 for(k=0;k<5;k++){
  rc=m3_conclave(k,0,event,context,(const unsigned char*)stimulus,strlen(stimulus),draft);
  if(rc==0)continue;
  if(rc!=1||draft->cue_count>3)goto done;
  cues=co_string_array(db,draft->cue_count>0?draft->cues[0]:NULL,draft->cue_count>1?draft->cues[1]:NULL,draft->cue_count>2?draft->cues[2]:NULL);
  observations=co_string_array(db,draft->observation,NULL,NULL);suggestions=co_string_array(db,draft->suggestion,NULL,NULL);
  if(!cues||!observations||!suggestions)goto done;
  if(sqlite3_prepare_v2(db,"INSERT INTO conclave_readings(id,tradition_id,context_key,proposition_key,proposition,question,claim_scope,source_event_id,source_kind,source_work,state,method_trace,memory_cues_json,observations_json,suggestions_json,utc_time,beat_time) VALUES(?1,?2,?3,?4,?5,?6,?7,?8,'world_verified',?9,'generated',?10,?11,?12,?13,?14,?15)",-1,&q,NULL)!=SQLITE_OK||
   !TEXT(1,draft->id)||!TEXT(2,co_spokes[k])||!TEXT(3,context)||!TEXT(4,draft->key)||!TEXT(5,draft->proposition)||!TEXT(6,draft->question)||!TEXT(7,draft->scope)||!TEXT(8,event)||!TEXT(9,co_works[k])||!TEXT(10,draft->trace)||!TEXT(11,cues)||!TEXT(12,observations)||!TEXT(13,suggestions)||!TEXT(14,stamp->utc)||!TEXT(15,stamp->beat)||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;sqlite3_free(cues);cues=NULL;sqlite3_free(observations);observations=NULL;sqlite3_free(suggestions);suggestions=NULL;(*count)++;
 }
 /* Ordinary interpretation may legitimately find no applicable spoke. */
 ok=allow_silence||*count>0;
 done:sqlite3_finalize(q);free(draft);sqlite3_free(cues);sqlite3_free(observations);sqlite3_free(suggestions);return ok;
}
/* Same owned contextual thought writer for admitted perception and reflection.
 * Caller holds the single transaction and verifies source authority. */
static int co_context_think(sqlite3 *db,Current *c,sqlite3_int64 wake,sqlite3_int64 rev,const char *query,const char *trigger,const char *hash,const HearingTime *stamp,char **projection){
 sqlite3_stmt *q=NULL;Boundary mid={0};void *fp=minimus_fp_new();
 char pid[40],tid[41],aid[43],context_entry[160],status_key[128],query_hash[65],digest[65],check[65];
 char *content=NULL,*selection=NULL,*text=NULL,*context_sha=NULL,*new_selection=NULL,*expanded=NULL,*epistemic=NULL;
 const char *v;int ok=0;
 if(!fp||rev>LLONG_MAX-3)goto done;
 if(mn_ep_enabled()&&!strcmp(trigger,"situated-context")){
  if(!co_quiet_boundary(db,&mid))goto done;
  if(mid.world&&*mid.world&&(!minimus_state_digest(db,digest)||!mn_ep_prepare(db,&mid,wake,query,&expanded,&epistemic)||!minimus_state_digest(db,check)||strcmp(digest,check)))goto done;
  release_boundary(&mid);memset(&mid,0,sizeof mid);
  if(expanded)query=expanded;
 }
 snprintf(pid,sizeof pid,"policy_%.32s",hash);snprintf(tid,sizeof tid,"thought_%.32s",hash);snprintf(aid,sizeof aid,"retrieval_%.32s",hash);
 snprintf(context_entry,sizeof context_entry,PREFIX "thought-context_%.32s",hash);
 if(minimus_fp_subject_v2(fp,(const unsigned char*)query,strlen(query),0)!=1)goto done;
 hex_digest((const unsigned char*)query,strlen(query),query_hash);
 if(sqlite3_prepare_v2(db,"SELECT json_array(json_object('attribution','unknown','external',json('false'),'mode','internal_thought','organ','Noesis','source_refs',json(CASE WHEN json_extract(?2,'$.action')='recall' THEN json_array(json_extract(?2,'$.candidate_gap_id')) ELSE '[]' END),'text',?1))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,query)||sqlite3_bind_text(q,2,epistemic,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(content=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_append_entry(db,context_entry,"thought_context",content,NULL,wake))goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_extract(value,'$.sha256') FROM main.meta WHERE key=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,context_entry)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||strlen(v)!=64||!(context_sha=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 snprintf(status_key,sizeof status_key,"ipseity:deliberation:v1:%s",context_sha);
 if(sqlite3_prepare_v2(db,"INSERT INTO main.meta(key,value) VALUES(?1,printf('{\"input_sha256\": \"%s\", \"status\": \"pending\"}',?2))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,status_key)||!TEXT(2,query_hash)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 rt_fault(!strcmp(trigger,"event")?"event-thought-context":"reflection-context");
 if(!co_quiet_boundary(db,&mid)||!minimus_state_digest(db,digest)||!co_policy_core(db,&mid,(const unsigned char*)query,strlen(query),&selection,1)||!minimus_state_digest(db,check)||strcmp(digest,check))goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_set(?1,'$.state_pressure.ipseity_context',json_object('key',?2,'sha256',?3),'$.state_pressure.raw_decision_text_sha256',?4)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,selection)||!TEXT(2,context_entry)||!TEXT(3,context_sha)||!TEXT(4,query_hash)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(new_selection=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(epistemic){
  if(sqlite3_prepare_v2(db,"SELECT json_set(?1,'$.state_pressure.mnemosyne_epistemic',json(?2))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,new_selection)||!TEXT(2,epistemic)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0)))goto done;
  sqlite3_free(new_selection);new_selection=sqlite3_mprintf("%s",v);if(!new_selection)goto done;
  sqlite3_finalize(q);q=NULL;
 }
 if(!mn_project(db,&new_selection,query,wake,mn_enabled())||!(text=rt11_thought(db,new_selection,1))||!rt11_audit(db,aid,wake,new_selection,digest,stamp->utc,1,query)||!rt11_persist_thought(db,c,&mid,wake,trigger,pid,tid,new_selection,text,stamp,1,query,co_append_entry))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE main.meta SET value=printf('{\"input_sha256\": \"%s\", \"policy_id\": \"%s\", \"status\": \"completed\", \"thought_id\": \"%s\"}',?2,?3,?4) WHERE key=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,status_key)||!TEXT(2,query_hash)||!TEXT(3,pid)||!TEXT(4,tid)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT minimus_clock(0)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=rev+3)goto done;
 sqlite3_finalize(q);q=NULL;
 if(projection){
  if(sqlite3_prepare_v2(db,"SELECT json_set(?1,'$.thought_id',?2,'$.policy_id',?3,'$.retrieval_id',?4)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,new_selection)||!TEXT(2,tid)||!TEXT(3,pid)||!TEXT(4,aid)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(*projection=sqlite3_mprintf("%s",v)))goto done;
 }
 ok=1;
 done:sqlite3_finalize(q);release_boundary(&mid);minimus_fp_free(fp);sqlite3_free(content);sqlite3_free(selection);sqlite3_free(text);sqlite3_free(context_sha);sqlite3_free(new_selection);sqlite3_free(expanded);sqlite3_free(epistemic);return ok;
}
static int co_reflect(sqlite3 *db,Current *c,const Boundary *b,const char *memory,sqlite3_int64 expected){
 sqlite3_stmt *q=NULL;void *fp=NULL;Boundary after={0};HearingTime stamp;
 char request[121],source_request[71],hash[65],pid[40],tid[41],aid[43],context_key[121];
 char *intent=NULL,*source=NULL,*event=NULL,*stimulus=NULL,*query=NULL;
 const char *v;const unsigned char *raw;size_t n,at=0,start=0,stop=0,old,count_chars=0;uint32_t cp;
 sqlite3_int64 wake,rev,newrev;int rc,ok=0,count=0,num,seen=0;
 if(!request_id(memory)||strlen(memory)>80||!valid_int(b->wake,&wake)||!valid_int(b->rev,&rev)||rev>LLONG_MAX-3)goto done;
 num=snprintf(request,sizeof request,"certified-reflect:%s",memory);if(num<0||(size_t)num>=sizeof request)goto done;
 num=snprintf(context_key,sizeof context_key,"reflection:%s",memory);if(num<0||(size_t)num>=sizeof context_key)goto done;
 intent=sqlite3_mprintf("MINIMUS:AS004:reflection:v1:%s:%lld",memory,(long long)expected);if(!intent)goto done;
 hex_digest((const unsigned char*)intent,strlen(intent),hash);
 snprintf(pid,sizeof pid,"policy_%.32s",hash);snprintf(tid,sizeof tid,"thought_%.32s",hash);snprintf(aid,sizeof aid,"retrieval_%.32s",hash);
 if(sqlite3_prepare_v2(db,"SELECT input_sha,prior_tick,final_tick FROM minimus_native_requests WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){
  if(!eq(q,0,hash)||sqlite3_column_int64(q,1)!=sqlite3_column_int64(q,2))goto done;
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_prepare_v2(db,"SELECT count(*) FROM conclave_readings WHERE context_key=?1 AND EXISTS(SELECT 1 FROM thoughts t JOIN policy_decisions p ON t.generated_by='neural_policy:'||p.id JOIN retrieval_audits a ON a.id=?2 WHERE t.id=?3 AND p.id=?4 AND t.tick=?5 AND p.tick=?5 AND a.tick=?5)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,context_key)||!TEXT(2,aid)||!TEXT(3,tid)||!TEXT(4,pid)||!INT(5,expected)||sqlite3_step(q)!=SQLITE_ROW||(count=sqlite3_column_int(q,0))<1||count>5)goto done;
  sqlite3_finalize(q);q=NULL;if(!EXEC("COMMIT"))goto done;
  printf("{\"scope\":\"certified_source_reflection\",\"memory_id\":\"%s\",\"thought_id\":\"%s\",\"policy_id\":\"%s\",\"retrieval_id\":\"%s\",\"reading_count\":%d,\"waking_tick\":%lld,\"replayed\":true,\"motor_authority\":false}\n",memory,tid,pid,aid,count,(long long)expected);ok=1;goto done;
 }
 if(rc!=SQLITE_DONE||expected!=wake||c->generation==LLONG_MAX||!(fp=minimus_fp_new())||!co_clear_scratch(db)||!rt10_scope(db,fp,1))goto done;
 sqlite3_finalize(q);q=NULL;
 /* Read actual active, typed-owned native acquisition; no arbitrary input
  * text or asserted interpretation enters the owning subject. */
 if(sqlite3_prepare_v2(db,"SELECT m.text,e.id,m.source FROM main.memories m JOIN rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id WHERE m.id=?1 AND m.active=1 AND m.external=0 AND e.external=0 AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class AND e.kind='observation' AND m.kind=e.kind AND e.source=m.source AND json_extract(e.payload_json,'$.text')=m.text AND substr(m.source,1,length('laboratory-home:sensory:'))='laboratory-home:sensory:'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,memory)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 raw=sqlite3_column_text(q,0);n=(size_t)sqlite3_column_bytes(q,0);
 if(!raw||memchr(raw,0,n)||!(v=col_text(q,1))||!(event=sqlite3_mprintf("%s",v))||!(v=col_text(q,2))||!(source=sqlite3_mprintf("%s",v)))goto done;
 while(at<n&&count_chars<2000){old=at;if(!sd_utf8(raw,n,&at,&cp))goto done;count_chars++;if(!rt11_space(cp)){if(!seen)start=old;stop=at;seen=1;}}
 if(!seen||!(stimulus=sqlite3_mprintf("%.*s",(int)(stop-start),raw+start))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!sensory_request(source,source_request)||sqlite3_prepare_v2(db,"SELECT 1 FROM minimus_native_requests WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,source_request)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!hearing_time(db,&stamp)||sqlite3_extension_init(db,NULL,NULL)!=SQLITE_OK||!co_conclave_readings(db,event,context_key,stimulus,&stamp,&count,0))goto done;
 rt_fault("reflection-readings");
 if(sqlite3_prepare_v2(db,"SELECT group_concat(line,' ') FROM (SELECT 'I consider this possible interpretation: '||proposition||' I ask myself: '||question line FROM conclave_readings WHERE context_key=?1 AND state NOT IN ('withdrawn','ignored') ORDER BY tradition_id,id)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,context_key)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(query=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_context_think(db,c,wake,rev,query,context_key,hash,&stamp,NULL))goto done;
 if(!co_quiet_boundary(db,&after)||!valid_int(after.rev,&newrev)||newrev!=rev+3||after.count!=b->count+2||strcmp(after.wake,b->wake)||strcmp(after.world,b->world))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE minimus_native_checkpoint SET revision=?1,history_head=?2,generation=?3 WHERE id=1 AND generation=?4 AND neural_tick=?5",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,after.rev)||!TEXT(2,after.head)||!INT(3,c->generation+1)||!INT(4,c->generation)||!INT(5,c->tick)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO minimus_native_requests VALUES(?1,?2,?3,?3,?4,?5)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request)||!TEXT(2,hash)||!INT(3,c->tick)||!TEXT(4,c->hash)||!INT(5,c->generation+1)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!custody_write(db,0,NULL))goto done;
 rt_fault("reflection-before-commit");if(!EXEC("COMMIT"))goto done;rt_fault("reflection-after-commit");
 printf("{\"scope\":\"certified_source_reflection\",\"memory_id\":\"%s\",\"thought_id\":\"%s\",\"policy_id\":\"%s\",\"retrieval_id\":\"%s\",\"reading_count\":%d,\"waking_tick\":%lld,\"replayed\":false,\"motor_authority\":false}\n",memory,tid,pid,aid,count,(long long)wake);ok=1;
 done:sqlite3_finalize(q);minimus_fp_free(fp);release_boundary(&after);
 sqlite3_free(intent);sqlite3_free(source);sqlite3_free(event);sqlite3_free(stimulus);sqlite3_free(query);return ok;
}
#endif

/* Native reading completion already authenticates and admits the source.
 * Reuse the existing Conclave and owned Noesis writer before that same
 * transaction publishes. No host-selected reflection or second clock. */
static int co_tower_read_reflection(sqlite3 *db,Current *c,sqlite3_int64 tick,const char *event,const char *memory,const unsigned char *text,size_t n,const HearingTime *stamp,int *performed){
 sqlite3_stmt *q=NULL;Boundary mid={0};char context[121],hash[65],*stimulus=NULL,*query=NULL;const char *v;
 sqlite3_int64 rev;int count=0,ok=0,k;
 *performed=0;
 k=snprintf(context,sizeof context,"reflection:%s",memory);
 if(k<0||(size_t)k>=sizeof context||n>2000||memchr(text,0,n)||!(stimulus=sqlite3_mprintf("%.*s",(int)n,text)))goto done;
 if(!co_quiet_boundary(db,&mid)||!valid_int(mid.rev,&rev)||!co_conclave_readings(db,event,context,stimulus,stamp,&count,0))goto done;
 if(sqlite3_prepare_v2(db,"SELECT group_concat(line,' ') FROM (SELECT 'I consider this possible interpretation: '||proposition||' I ask myself: '||question line FROM conclave_readings WHERE context_key=?1 AND state NOT IN ('withdrawn','ignored') ORDER BY tradition_id,id)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,context)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(query=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 hex_digest((const unsigned char*)context,strlen(context),hash);
 if(!co_context_think(db,c,tick,rev,query,context,hash,stamp,NULL))goto done;
 *performed=1;ok=1;
 done:sqlite3_finalize(q);release_boundary(&mid);sqlite3_free(stimulus);sqlite3_free(query);return ok;
}
