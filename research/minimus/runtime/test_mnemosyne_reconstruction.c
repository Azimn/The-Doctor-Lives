/* Controlled native integration of actual history acquisition, ownership,
 * selected P4 candidate and thought persistence. No external provider claim. */
#define MINIMUS_MN_DETAIL_TEST
#define MINIMUS_CLI_ENTRY minimus_production_main
#include "lifecycle.c"
#include <assert.h>
static unsigned checks;
static void check(int yes,const char *label){if(!yes){fprintf(stderr,"FAIL: %s\n",label);exit(1);}printf("PASS: %s\n",label);checks++;}
static void sql(sqlite3 *db,const char *s){char *error=NULL;if(sqlite3_exec(db,s,NULL,NULL,&error)!=SQLITE_OK){fprintf(stderr,"SQL: %s\n%s\n",error,s);sqlite3_free(error);exit(1);}}
static int truth(sqlite3 *db,const char *s){sqlite3_stmt *q=NULL;int result;assert(sqlite3_prepare_v2(db,s,-1,&q,NULL)==SQLITE_OK);assert(sqlite3_step(q)==SQLITE_ROW);result=sqlite3_column_int(q,0);sqlite3_finalize(q);return result;}
#define RAW "I found a blue folio. I heard the evening bell. I saw a candle. I examined a brass telescope. I drank tea."
#define SEL "{\"selected_record_ids\":[\"m\"],\"candidate_record_ids\":[\"m\"],\"selected_action\":\"explore\",\"base_action_scores\":{},\"state_pressure\":{},\"action_scores\":{}}"
static void scope(sqlite3 *db){void *fp=minimus_fp_new();assert(fp);sql(db,"DROP TABLE IF EXISTS temp.rt10_allowed;DROP TABLE IF EXISTS temp.rt10_scope;DROP TABLE IF EXISTS temp.rt10_memory_owned;");check(rt10_scope(db,fp,1),"authenticated ownership scope rebuilt");minimus_fp_free(fp);}
static char *project(sqlite3 *db,const char *selection,const char *cue,int mode){char *s=sqlite3_mprintf("%s",selection);assert(s);check(mn_project(db,&s,cue,2,mode),"native selected-memory projection succeeds");return s;}
static int has(const char *s,const char *part){return strstr(s,part)!=NULL;}
/* Two independently bound current perceptions can occupy both original render slots. */
static void current_percept(sqlite3 *db,const char *mid,const char *eid,const char *text){
 Boundary b={0};char *statement=sqlite3_mprintf("INSERT INTO events VALUES(%Q,%Q,'observation','lived_runtime_memory',0,json_object('text',%Q));INSERT INTO memories VALUES(%Q,%Q,%Q,'observation','lived_runtime_memory',0,%Q,.9,0,.6,'[]',1,2,2,0,NULL);INSERT INTO memory_classifications VALUES(%Q,'lived_runtime_memory',NULL);",eid,mid,text,mid,text,mid,eid,mid);
 assert(statement);sql(db,statement);sqlite3_free(statement);
 assert(get(db,HEAD,&b.head)==SQLITE_OK);b.world=sqlite3_mprintf("fixture-world");
 check(co_sensory_history(db,&b,(const unsigned char*)text,strlen(text),2,eid,mid),"current perception has protected source binding");
 sqlite3_free(b.head);sqlite3_free(b.world);
}
#define LATE "{\"selected_record_ids\":[\"now1\",\"now2\",\"m\"],\"candidate_record_ids\":[\"now1\",\"now2\",\"m\"],\"selected_action\":\"explore\",\"base_action_scores\":{},\"state_pressure\":{},\"action_scores\":{}}"
#define ABSENT "{\"selected_record_ids\":[\"now1\",\"now2\"],\"candidate_record_ids\":[\"now1\",\"now2\",\"m\"],\"selected_action\":\"explore\",\"base_action_scores\":{},\"state_pressure\":{},\"action_scores\":{}}"
static void late_selection(sqlite3 *db){
 char *s,*thought,*base;
 sql(db,"BEGIN IMMEDIATE");current_percept(db,"now1","event1","I see an open window.");current_percept(db,"now2","event2","I hear rain.");scope(db);
 check(truth(db,"SELECT count(*)=3 FROM rt10_memory_owned"),"all three selected memories are authenticated");
 base=project(db,LATE,"brass telescope",0);check(!strcmp(base,LATE),"disabled late source leaves selection unchanged");sqlite3_free(base);
 s=project(db,ABSENT,"brass telescope",1);check(!strcmp(s,ABSENT),"unselected older candidate is not promoted into thought");sqlite3_free(s);
 s=project(db,LATE,"brass telescope",1);check(has(s,"protected_fingerprint")&&has(s,"source_event_id\":\"e\""),"actual third selected owned source activates P4");
 thought=rt11_thought(db,s,1);check(thought&&has(thought,"open window")&&has(thought,"hear rain")&&has(thought,"I have a recollection of an experience")&&has(thought,"brass telescope"),"third selected recollection reaches genuine thought without displacing present perception");
 sqlite3_free(thought);sqlite3_free(s);sql(db,"ROLLBACK");
}
/* Controlled scratch ranking: repeatedly rehearsed founder accounts
 * must not monopolize contextual attention against an actual recent source.
 * Rows here are fixture scores, not authenticated provider observations. */
static void contextual_attention(sqlite3 *db){
 sql(db,"BEGIN IMMEDIATE");scope(db);
 sql(db,"CREATE TEMP TABLE rt10_direct(id TEXT PRIMARY KEY,score REAL,access REAL,query_hits INTEGER,concern_hit INTEGER,tags_json TEXT);CREATE TEMP TABLE rt10_query(word TEXT PRIMARY KEY);INSERT INTO rt10_query VALUES('window'),('rain'),('garden'),('path');"
 "INSERT INTO memories SELECT 'founder',text,source,kind,'reconstructed_preawakening_memory',0,NULL,confidence,1,base_salience,'[\"pinned\"]',1,0,50,30,50 FROM memories WHERE id='m';"
 "INSERT INTO memories SELECT 'relevant',text,source,kind,'reconstructed_preawakening_memory',0,NULL,confidence,1,base_salience,'[\"pinned\"]',1,0,50,30,50 FROM memories WHERE id='m';"
 "INSERT INTO memories SELECT 'unowned',text,source,kind,'reconstructed_preawakening_memory',0,NULL,confidence,1,base_salience,'[\"pinned\"]',1,0,50,30,50 FROM memories WHERE id='m';"
 "INSERT INTO rt10_memory_owned VALUES('founder'),('relevant');"
 "INSERT INTO rt10_direct VALUES('founder',1.75,1,0,0,'[\"pinned\"]'),('relevant',1.75,1,4,0,'[\"pinned\"]'),('m',1.2,1,3,0,'[]'),('unowned',1.75,1,0,0,'[\"pinned\"]');");
 check(identity_balance_apply(db)&&habituation_apply(db,52),"existing scratch attention mechanisms accept contextual cues");
 if(getenv("PRETORIUS_EXPERIMENTAL_CONTEXT_ATTENTION_LESION"))
  check(truth(db,"SELECT abs((SELECT score FROM rt10_direct WHERE id='founder')-1.75)<1e-12"),"context-attention lesion restores exact original ranking");
 else
  check(truth(db,"SELECT (SELECT score FROM rt10_direct WHERE id='founder')<(SELECT score FROM rt10_direct WHERE id='m')"),"unsupported repetitive founder material no longer outranks relevant lived record");
 check(truth(db,"SELECT abs((SELECT score FROM rt10_direct WHERE id='relevant')-1.75)<1e-12"),"fully cue-matched founder account retains its original score");
 check(truth(db,"SELECT abs((SELECT score FROM rt10_direct WHERE id='unowned')-1.75)<1e-12"),"unowned source receives no experimental attention modification");
 check(truth(db,"SELECT abs((SELECT score FROM rt10_direct WHERE id='m')-1.2)<1e-12"),"unrehearsed lived memory retains original score");
 sql(db,"ROLLBACK");
}
static void fixture(sqlite3 *db,const char *raw){Boundary b={0};char *statement;
 sql(db,"CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);CREATE TABLE memories(id TEXT PRIMARY KEY,text TEXT,source TEXT,kind TEXT,evidence_class TEXT,external INTEGER,source_event_id TEXT,confidence REAL,authored INTEGER,base_salience REAL,tags_json TEXT,active INTEGER,created_tick INTEGER,updated_tick INTEGER,rehearsal_count INTEGER,last_rehearsed_tick INTEGER);CREATE TABLE events(id TEXT PRIMARY KEY,source TEXT,kind TEXT,evidence_class TEXT,external INTEGER,payload_json TEXT);CREATE TABLE conflict_resolutions(id TEXT,conflict_key TEXT,created_at TEXT,winner_memory_id TEXT,candidate_memory_ids_json TEXT);CREATE TABLE memory_classifications(memory_id TEXT PRIMARY KEY,autobiographical_class TEXT,material_category TEXT);CREATE TABLE policy_decisions(id TEXT PRIMARY KEY,tick INTEGER,created_at TEXT,trigger TEXT,selected_action TEXT,base_action_scores_json TEXT,state_pressure_json TEXT,action_scores_json TEXT,candidate_record_ids_json TEXT,selected_record_ids_json TEXT,neural_tick INTEGER,neural_checkpoint_sha256 TEXT,policy_version TEXT);CREATE TABLE thoughts(id TEXT PRIMARY KEY,tick INTEGER,text TEXT,trigger TEXT,generated_by TEXT,source_record_ids_json TEXT,action_tendencies_json TEXT);INSERT INTO meta VALUES('state_version','0'),('" HEAD "','{\"sequence\":0,\"sha256\":null}'),('ipseity:laboratory-ownership-required:v1','1');");
 statement=sqlite3_mprintf("INSERT INTO events VALUES('e','fixture','observation','lived_runtime_memory',0,json_object('text',%Q));INSERT INTO memories VALUES('m',%Q,'fixture','observation','lived_runtime_memory',0,'e',.9,0,.6,'[]',1,1,1,0,NULL);INSERT INTO memory_classifications VALUES('m','lived_runtime_memory',NULL);",raw,raw);assert(statement);sql(db,statement);sqlite3_free(statement);
 sql(db,"BEGIN IMMEDIATE");assert(get(db,HEAD,&b.head)==SQLITE_OK);b.world=sqlite3_mprintf("fixture-world");check(co_sensory_history(db,&b,(const unsigned char*)raw,strlen(raw),1,"e","m"),"production source-acquisition history admitted");sqlite3_free(b.head);sqlite3_free(b.world);sql(db,"COMMIT");
}
/* Authenticated action and preceding observations using the production
 * episode representation, without the test-only detail driver override. */
static void episode_acquire(sqlite3 *db,const char *mid,const char *source,const char *text,int tick,const char *utc,const char *beat){
 Boundary b={0};char *statement=sqlite3_mprintf("INSERT INTO events(id,source,kind,evidence_class,external,payload_json,tick,created_at) VALUES(%Q,%Q,'virtual_world_observation','lived_runtime_memory',0,json_object('text',%Q),%d,%Q);INSERT INTO memories VALUES(%Q,%Q,%Q,'virtual_world_observation','lived_runtime_memory',0,%Q,.9,0,.6,'[]',1,%d,%d,0,NULL);INSERT INTO memory_classifications VALUES(%Q,'lived_runtime_memory',NULL);INSERT INTO memory_timecodes VALUES(%Q,%d,%Q,'2026-12-18',%Q,'runtime_recorded','unknown');",mid,source,text,tick,utc,mid,text,source,mid,tick,tick,mid,mid,tick,utc,beat);
 assert(statement);sql(db,statement);sqlite3_free(statement);
 assert(get(db,HEAD,&b.head)==SQLITE_OK);b.world=sqlite3_mprintf("fixture-world");
 check(co_sensory_history(db,&b,(const unsigned char*)text,strlen(text),tick,mid,mid),"episode acquisition source protected");
 sqlite3_free(b.head);sqlite3_free(b.world);
}
static void episode_trial(int lesion,const char *basepath){
 sqlite3 *db=NULL;Current c={0};Boundary b={0};HearingTime stamp={0};MnTrace trace;int i;char finger[65],id[24],*s,*thought,*path=sqlite3_mprintf("%s.episode",basepath);sqlite3_stmt *q=NULL;
 const char *sel="{\"selected_record_ids\":[\"a1\"],\"candidate_record_ids\":[\"a1\"],\"selected_action\":\"explore\",\"base_action_scores\":{},\"state_pressure\":{},\"action_scores\":{}}";
 assert(path&&sqlite3_open(path,&db)==SQLITE_OK);assert(sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);
 fixture(db,"I watch the garden.");
 sql(db,"ALTER TABLE events ADD COLUMN tick INTEGER;ALTER TABLE events ADD COLUMN created_at TEXT;CREATE TABLE memory_timecodes(memory_id TEXT PRIMARY KEY,recorded_tick INTEGER,recorded_utc TEXT,recorded_bmt_date TEXT,recorded_beat TEXT,recording_status TEXT,event_time_basis TEXT);BEGIN IMMEDIATE");
 episode_acquire(db,"o1","virtual-world:small-tower:trial:observation:one","I see a brass telescope and blue folio.",2,"2026-12-18T11:00:00Z","@500");
 episode_acquire(db,"a1","virtual-world:small-tower:trial:action:one","I reached the adjoining room.",3,"2026-12-18T11:00:00Z","@500");
 episode_acquire(db,"o2","virtual-world:small-tower:trial:observation:two","I see a kettle and stove.",4,"2026-12-18T12:00:00Z","@541");
 episode_acquire(db,"a2","virtual-world:small-tower:trial:action:two","I reached the adjoining room.",5,"2026-12-18T12:00:00Z","@541");
 check(co_memory_fingerprint(db,"a1",finger),"source fingerprint for temporal slot");sql(db,"COMMIT");
 /* Exact synthetic cue matching is separate from the autonomous result.
  * The same actual predecessor can help retrieve its action without
  * importing any timecode or substituting another root. */
 sql(db,"BEGIN IMMEDIATE");scope(db);check(rt10_register_retrieval(db),"association uses existing token matcher");
 sql(db,"CREATE TEMP TABLE rt10_direct AS SELECT id,text,tags_json,0.5 score,1.0 access,0 query_hits,0.0 episode_context_bonus FROM memories;CREATE TEMP TABLE rt10_query(word TEXT PRIMARY KEY);INSERT INTO rt10_query VALUES('brass'),('telescope'),('500')");
 /* Controlled visible projections only. Roll back before source tests. */
 sql(db,"SAVEPOINT contrast;INSERT OR REPLACE INTO mn_visible VALUES('o1','brass window'),('o2','kettle window');DELETE FROM rt10_query;INSERT INTO rt10_query VALUES('window'),('brass')");
 check(rt10_episode_context_mode(db,6,1,0)&&truth(db,"SELECT count(*)=2 FROM rt10_direct WHERE id IN ('a1','a2') AND score>0.5"),"shared context activates both visits in baseline");
 sql(db,"UPDATE rt10_direct SET score=0.5,query_hits=0,episode_context_bonus=0");
 check(rt10_episode_context_mode(db,6,1,1)&&truth(db,"SELECT abs(score-0.64)<1e-12 AND query_hits=1 FROM rt10_direct WHERE id='a1'")&&truth(db,"SELECT score=0.5 AND query_hits=0 FROM rt10_direct WHERE id='a2'"),"only distinctive evidence survives same-action contrast");
 sql(db,"UPDATE rt10_direct SET score=0.5,query_hits=0,episode_context_bonus=0;UPDATE rt10_query SET word='kettle' WHERE word='brass'");
 check(rt10_episode_context_mode(db,6,1,1)&&truth(db,"SELECT score=0.5 FROM rt10_direct WHERE id='a1'")&&truth(db,"SELECT abs(score-0.64)<1e-12 FROM rt10_direct WHERE id='a2'"),"cue reversal reverses contextual preference");
 sql(db,"ROLLBACK TO contrast;RELEASE contrast");
 check(rt10_episode_context(db,6,0)&&truth(db,"SELECT count(*)=2 FROM rt10_direct WHERE id IN ('a1','a2') AND score=0.5"),"association lesion preserves original scores");
 check(rt10_episode_context(db,6,1)&&truth(db,"SELECT score>0.5 AND score<=0.78 AND query_hits=2 AND episode_context_bonus>0 FROM rt10_direct WHERE id='a1'")&&truth(db,"SELECT score=0.5 AND query_hits=0 FROM rt10_direct WHERE id='a2'"),"actual preceding context distinguishes identical action roots without time cue");
 sql(db,"UPDATE rt10_direct SET score=0.5,query_hits=0;DELETE FROM rt10_query;INSERT INTO rt10_query VALUES('500')");
 check(rt10_episode_context(db,6,1)&&truth(db,"SELECT count(*)=2 FROM rt10_direct WHERE id IN ('a1','a2') AND score=0.5 AND query_hits=0"),"exact recording beat cannot contribute via context");
 sql(db,"DELETE FROM rt10_query;INSERT INTO rt10_query VALUES('brass'),('telescope');DELETE FROM rt10_allowed WHERE id='o1'");
 check(rt10_episode_context(db,6,1)&&truth(db,"SELECT score=0.5 AND query_hits=0 FROM rt10_direct WHERE id='a1'"),"excluded preceding source supplies no associative cue");
 sql(db,"INSERT INTO rt10_allowed VALUES('o1');DELETE FROM rt10_allowed WHERE id='o2'");
 check(rt10_episode_context(db,6,1)&&truth(db,"SELECT score=0.5 AND query_hits=0 FROM rt10_direct WHERE id='a2'"),"excluded immediate context cannot substitute an older observation");
 sql(db,"ROLLBACK");
 strcpy(stamp.utc,"2026-12-18T13:00:00Z");
 for(i=0;i<11;i++){
  const char *cue=i<10?"garden":"500";c.tick=i+6;snprintf(id,sizeof id,"episode%d",i);
  sql(db,"BEGIN IMMEDIATE");scope(db);s=sqlite3_mprintf("%s",sel);
  check(mn_project(db,&s,cue,c.tick,1)&&has(s,"\"competitor\":\"a2\"")&&has(s,"I reached the adjoining room"),"distinct lived episodes contest timing without deleting action");
  thought=rt11_thought(db,s,1);
  check(thought&&rt11_persist_thought(db,&c,&b,c.tick,"fixture",id,id,s,thought,&stamp,1,cue,co_append_entry),"native episode successor admitted");
  check(mn_trace_load(db,"a1",finger,&trace)&&trace.episode_slot==1&&trace.episode_broad==(!lesion&&i==10),"temporal slot generalizes only on uncertain included recall");
  sqlite3_free(s);sqlite3_free(thought);sql(db,"COMMIT");
  if(i==9||i==10){
   assert(sqlite3_close(db)==SQLITE_OK);db=NULL;assert(sqlite3_open(path,&db)==SQLITE_OK);assert(sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);
   check(mn_trace_load(db,"a1",finger,&trace)&&trace.episode_broad==(!lesion&&i==10),"cold reopen preserves exact or generalized temporal state");
  }
 }
 check(trace.detail[0][0]==1.&&trace.detail[0][1]==1.&&trace.detail[0][2]==1.&&trace.detail[1][1]<=.35&&trace.detail[1][2]<=.35,"all drift axes act on temporal slot rather than the action");
 sql(db,"BEGIN IMMEDIATE");scope(db);s=sqlite3_mprintf("%s",sel);
 check(mn_project(db,&s,"500",20,1),"later exact beat cue reaches episode recall");
 if(lesion)check(has(s,"\"representation\":\"2026-12-18 @500\""),"representation lesion preserves exact time");
 else{
  check(has(s,"\"representation\":\"afternoon\"")&&!has(s,"@500"),"generalized episode cannot reuse exact beat");
  check(sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.state_pressure.mnemosyne_p4.detail_metrics[1].overlap')",-1,&q,NULL)==SQLITE_OK&&sqlite3_bind_text(q,1,s,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_step(q)==SQLITE_ROW&&sqlite3_column_double(q,0)==0.,"hidden exact beat contributes zero retrieval overlap");
  sqlite3_finalize(q);q=NULL;
 }
 sqlite3_free(s);
 /* Both action roots actually appear in the policy selection. Donor
  * confidence, not root ID or temporal threshold, arbitrates. */
 {const char *both="{\"selected_record_ids\":[\"a2\",\"a1\"],\"candidate_record_ids\":[\"a2\",\"a1\"],\"selected_action\":\"explore\",\"base_action_scores\":{},\"state_pressure\":{},\"action_scores\":{}}";
  s=sqlite3_mprintf("%s",both);
  check(mn_project_mode(db,&s,"adjoining room",20,1,0)&&has(s,"\"memory_id\":\"a2\""),"arbitration lesion preserves selected rank order");sqlite3_free(s);
  s=sqlite3_mprintf("%s",both);
  check(mn_project_mode(db,&s,"adjoining room",20,1,1)&&has(s,"\"memory_id\":\"a1\"")&&has(s,"donor-content-confidence-v1"),"stronger actually selected trace wins donor confidence arbitration");sqlite3_free(s);
 }
 check(truth(db,"SELECT recorded_beat='@500' FROM memory_timecodes WHERE memory_id='a1'"),"original Swatch acquisition record unchanged");
 sql(db,"UPDATE memory_timecodes SET recorded_beat='@501' WHERE memory_id='a1'");
 s=sqlite3_mprintf("%s",sel);check(!mn_project(db,&s,"500",20,1),"corrupt timecode cannot regain exact representation");sqlite3_free(s);
 sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE");scope(db);
 sql(db,"UPDATE memory_timecodes SET recorded_utc='2026-12-18T12:00:00Z',recorded_beat='@541' WHERE memory_id='a1';UPDATE events SET created_at='2026-12-18T12:00:00Z' WHERE id='a1'");
 s=sqlite3_mprintf("%s",sel);check(!mn_project(db,&s,"541",20,1),"coherent metadata rewrite cannot change sealed temporal origin");sqlite3_free(s);
 sql(db,"ROLLBACK");assert(sqlite3_close(db)==SQLITE_OK);assert(remove(path)==0);sqlite3_free(path);
}
static void clock_trial(int lesion){
 sqlite3 *db=NULL;Current c={0};Boundary b={0};HearingTime stamp={0};MnTrace t;
 char finger[65],*s,*thought,id[20];int i;
 assert(sqlite3_open(":memory:",&db)==SQLITE_OK);assert(sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);
 fixture(db,"I examined the apparatus at 8:15 PM.");
 {char *broader=mn_broaden("I examined the apparatus at @500.");
  check(broader&&!strcmp(broader,"I examined the apparatus sometime that afternoon."),"literal Swatch time supports exact to general form");sqlite3_free(broader);
  check(!mn_broaden("I examined the apparatus at @1000."),"out-of-range Swatch text is not transformed");}

 sql(db,"BEGIN IMMEDIATE");scope(db);
 check(co_memory_fingerprint(db,"m",finger),"clock source protected");
 s=project(db,SEL,"garden",1);check(has(s,"8:15 PM"),"uncontested clock remains exact");sqlite3_free(s);
 current_percept(db,"fixture","later","I examined the apparatus at 9:30 AM.");
 sql(db,"COMMIT");
 strcpy(stamp.utc,"2026-12-18T00:00:00Z");
 for(i=0;i<11;i++){
  const char *cue=i<10?"garden":"apparatus";
  if(i==0)strcpy(stamp.utc,"2026-12-31T22:59:59Z");
  if(i==1)strcpy(stamp.utc,"2026-12-31T23:00:00Z");
  if(i==2)strcpy(stamp.utc,"2027-01-01T11:00:00Z");
  c.tick=i+3;snprintf(id,sizeof id,"clock%d",i);
  sql(db,"BEGIN IMMEDIATE");scope(db);s=sqlite3_mprintf("%s",SEL);
  check(mn_project(db,&s,cue,c.tick,1),"project competing readings");
  thought=rt11_thought(db,s,1);
  check(thought&&rt11_persist_thought(db,&c,&b,c.tick,"fixture",id,id,s,thought,&stamp,1,cue,co_append_entry),"persist matched clock recall");
  check(mn_trace_load(db,"m",finger,&t)&&t.broad==(!lesion&&i==10),"only included uncertain time generalizes");
  sqlite3_free(s);sqlite3_free(thought);sql(db,"COMMIT");
 }
 sql(db,"BEGIN IMMEDIATE");scope(db);
 check(truth(db,"SELECT count(*)=3 FROM policy_decisions WHERE json_extract(state_pressure_json,'$.recall_bmt_date')||json_extract(state_pressure_json,'$.recall_beat')=CASE id WHEN 'clock0' THEN '2026-12-31@999' WHEN 'clock1' THEN '2027-01-01@000' WHEN 'clock2' THEN '2027-01-01@500' END"),"Swatch recall clock rolls over at 23 UTC and retains BMT date");
 s=project(db,SEL,"8 15 PM",1);
 if(lesion)check(has(s,"8:15 PM"),"P6D lesion retains exact representation");
 else check(has(s,"sometime that evening")&&!has(s,"8:15 PM")&&has(s,"\"overlap\":0."),"exact cue no longer scores or renders");
 if(!lesion){
  thought=rt11_thought(db,SEL,1);
  check(thought&&has(thought,"sometime that evening")&&!has(thought,"8:15"),"fallback rendering respects sealed representation");
  sqlite3_free(thought);
  check(truth(db,"SELECT count(*)=1 FROM mn_visible WHERE id='m' AND instr(body,'8:15')=0"),"retrieval projection excludes exact clock");
 }
 check(truth(db,"SELECT text='I examined the apparatus at 8:15 PM.' FROM memories WHERE id='m'"),"clock evidence remains exact");
 sqlite3_free(s);sql(db,"ROLLBACK");assert(sqlite3_close(db)==SQLITE_OK);
}
/* Original donor controls: capacity omissions affect accessibility only;
 * meaningful omissions may affect each independent axis; included details
 * and low drivers are sham controls. Typed fixture, not provider evidence. */
static void detail_controls(sqlite3 *db){
 MnTrace old={0},next,restored;char *audit=NULL,*again=NULL;double drive[]={1.,1.,1.},zero[]={0.,0.,0.};int i,j;
 const char *p4="{\"detail_metrics\":[{\"omission_cause\":0},{\"omission_cause\":1},{\"omission_cause\":2},{\"omission_cause\":3}]}";
 for(i=0;i<MN_DETAIL_MAX;i++)for(j=0;j<3;j++)old.detail[i][j]=1.;
 check(mn_detail_step(db,p4,&old,drive,&next,&audit),"original P6B/C typed detail transition");
 check(next.detail[0][0]==1.&&next.detail[0][1]==1.&&next.detail[0][2]==1.,"included detail unchanged");
 check(next.detail[1][0]==.88&&next.detail[1][1]==1.&&next.detail[1][2]==1.,"capacity omission affects only accessibility");
 check(next.detail[2][0]==.88&&next.detail[2][1]==.9&&next.detail[2][2]==.9&&next.detail[3][1]==.9,"meaningful omissions permit distinct drift axes");
 check(mn_detail_step(db,p4,&old,zero,&restored,&again)&&!memcmp(old.detail,restored.detail,sizeof old.detail),"zero-driver sham preserves all axes");sqlite3_free(again);
 check(mn_detail_step(db,p4,&old,drive,&restored,&again)&&!strcmp(audit,again),"restored donor transition exactly reproduces audit");sqlite3_free(again);sqlite3_free(audit);
 for(i=0;i<100;i++){assert(mn_detail_step(db,p4,&next,drive,&restored,&audit));next=restored;sqlite3_free(audit);}
 check(next.detail[2][0]>=.05&&next.detail[2][1]>=.2&&next.detail[2][2]>=.2&&next.detail[2][0]<.051&&next.detail[2][1]<.201,"100 repeated operations approach but never cross donor floors");
 {MnInput in={"detail-2",0,0,1,{.6,next.detail[2][0],.6,1.,.5,next.detail[2][2],next.detail[2][1]}};
  MnOutput out;uint32_t selected,count;int vivid,flags;double confidence,quality[]={.6,.6,.5};
  check(!mn_rank(&in,1,quality,1,1,.5,&out,&selected,&count,&confidence,&vivid,&flags)&&!count&&out.cause==2,"weakened detail omitted under mismatched cue");
  in.common=1;
  check(!mn_rank(&in,1,quality,1,1,.5,&out,&selected,&count,&confidence,&vivid,&flags)&&count==1&&out.temporal==0&&out.association==0,"matching cue recovers retained detail with uncertain timing and weak context");
 }
}
/* P5/P6 integrated via the same selected policy, private thought, and
 * canonical history transaction. No new episode or evidence row. */
static void p5_p6(sqlite3 **connection,const char *path){
 sqlite3 *db=*connection;Current c={0};Boundary b={0};HearingTime stamp={0};char *s,*thought,*again,finger[65];MnTrace t;double cues[16]={0},scores[6];int source,certainty,p6=mn_p6_enabled();
 detail_controls(db);
 check(mn_source_score(cues,scores,&source,&certainty)&&source==6&&certainty==0,"zero subjective cues remain unknown");
 cues[15]=1.;check(mn_source_score(cues,scores,&source,&certainty)&&source==5&&certainty==0,"dream signature independent of objective provenance");
 cues[15]=0.;cues[12]=1.;cues[0]=1.;cues[5]=1.;check(mn_source_score(cues,scores,&source,&certainty)&&source==1,"social cues favor told source");
 cues[12]=0.;cues[13]=1.;check(mn_source_score(cues,scores,&source,&certainty)&&source==2,"textual cues favor read source");
 cues[13]=0.;cues[1]=1.;cues[2]=1.;cues[3]=1.;cues[4]=1.;cues[6]=1.;cues[7]=1.;cues[11]=1.;check(mn_source_score(cues,scores,&source,&certainty)&&source==0&&certainty==3,"rich coherent cues favor lived with high certainty");
 sql(db,"BEGIN IMMEDIATE");scope(db);check(co_memory_fingerprint(db,"m",finger),"protected root source");
 if(p6){
  s=project(db,SEL,"brass telescope",1);
  check(has(s,"detail_state")&&mn_trace_load(db,"m",finger,&t)&&t.detail[0][0]==1.,"routine projection does not invent a drift driver");
  sqlite3_free(s);
  mn_detail_fixture[0]=1.;mn_detail_fixture[1]=1.;mn_detail_fixture[2]=1.;
 }
 s=project(db,SEL,"brass telescope",1);check(has(s,"mnemosyne_p5")&&has(s,"subjective_source\":\"unknown\"")&&has(s,"finalized_text"),"P5 finalizes actual selected P4 with fallible attribution");
 check(has(s,"MN-N03:P6A")==p6,"P6 is independently lesionable");
 thought=rt11_thought(db,s,1);check(thought&&has(thought,"I can call to mind the following:")&&has(thought,"brass telescope"),"finalized P5 text actually reaches private thought");
 check(mn_trace_load(db,"m",finger,&t)&&t.version==0,"projection alone does not persist a trace");
 strcpy(stamp.utc,"2026-12-18T00:00:00Z");c.tick=2;
 check(!rt11_persist_thought(db,&c,&b,2,"fixture","bad","bad",s,"altered",&stamp,1,"brass telescope",co_append_entry),"reject substituted thought");
 sql(db,"SAVEPOINT evidence;UPDATE memories SET text='altered' WHERE id='m'");
 check(!rt11_persist_thought(db,&c,&b,2,"fixture","changed","changed",s,thought,&stamp,1,"brass telescope",co_append_entry),"reject altered evidence after projection");
 sql(db,"ROLLBACK TO evidence;RELEASE evidence");
 again=sqlite3_mprintf("%s",s);assert(again);
 {char *label=strstr(again,"unknown");assert(label);memcpy(label,"dreamed",7);}
 check(!rt11_persist_thought(db,&c,&b,2,"fixture","forged","forged",again,thought,&stamp,1,"brass telescope",co_append_entry),"reject altered source attribution");
 sqlite3_free(again);
 check(rt11_persist_thought(db,&c,&b,2,"fixture","p5a","t5a",s,thought,&stamp,1,"brass telescope",co_append_entry),"P5 admission and version receipt share native transaction");
 check(mn_trace_load(db,"m",finger,&t)&&t.version==p6,"same transaction admits only eligible successor");
 sql(db,"ROLLBACK");check(mn_trace_load(db,"m",finger,&t)&&t.version==0,"rollback removes version along with thought");
 sql(db,"BEGIN IMMEDIATE");scope(db);again=project(db,SEL,"brass telescope",1);check(!strcmp(s,again),"restoration exact projection");
 check(rt11_persist_thought(db,&c,&b,2,"fixture","p5a","t5a",again,thought,&stamp,1,"brass telescope",co_append_entry),"replay after rollback admits one occurrence");sql(db,"COMMIT");sqlite3_free(again);
 check(sqlite3_close(db)==SQLITE_OK,"close native store");db=NULL;assert(sqlite3_open(path,&db)==SQLITE_OK);assert(sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);*connection=db;
 memset(mn_detail_fixture,0,sizeof mn_detail_fixture);
 check(mn_trace_load(db,"m",finger,&t)&&t.version==p6,"cold reopen validates lineage independent of current context");
 if(p6)mn_detail_fixture[0]=mn_detail_fixture[1]=mn_detail_fixture[2]=1.;
 check((t.quality[0]>.6)==p6,"donor strengthening changes only enabled trace");
 check((t.detail[0][0]<1.)==p6&&t.detail[0][1]==1.&&t.detail[0][2]==1.,"typed capacity interference survives cold reopen without richer drift");
 sql(db,"BEGIN IMMEDIATE");scope(db);again=project(db,SEL,"brass telescope",1);check((strcmp(s,again)!=0)==p6,"next recall consumes persisted trace quality");
 if(p6){
 char *recovery=project(db,SEL,"blue folio",1);
 check(has(recovery,"candidate_text\":\"I have a recollection of an experience. I found a blue folio"),"later strong cue recovers weakened protected detail");
 sqlite3_free(recovery);
 }
 if(p6)check(!rt11_persist_thought(db,&c,&b,3,"fixture","stale","stale",s,thought,&stamp,1,"brass telescope",co_append_entry),"reject stale parent under fresh identifiers after restart");
 sqlite3_free(thought);thought=rt11_thought(db,again,1);check(thought!=NULL,"second recall renders");check(rt11_persist_thought(db,&c,&b,3,"fixture","p5b","t5b",again,thought,&stamp,1,"brass telescope",co_append_entry),"second recall admits next version");
 check(mn_trace_load(db,"m",finger,&t)&&t.version==2*p6,"second successor chains to exact parent");
 check(!rt11_persist_thought(db,&c,&b,3,"fixture","p5b","t5b",again,thought,&stamp,1,"brass telescope",co_append_entry),"duplicate occurrence refused");sql(db,"COMMIT");
 if(p6){sql(db,"BEGIN IMMEDIATE;UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.mnemosyne_p6.detail_state.details[0][2]',0.5) WHERE id='p5b'");check(!mn_trace_load(db,"m",finger,&t),"tampered detail axes break sealed lineage");sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE policy_decisions SET state_pressure_json=json_remove(state_pressure_json,'$.mnemosyne_p6.detail_state') WHERE id='p5b'");check(!mn_trace_load(db,"m",finger,&t),"missing detail state cannot masquerade as legacy P6A");sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.mnemosyne_p6.parent','forged') WHERE id='p5b'");check(!mn_trace_load(db,"m",finger,&t),"forged lineage rejected");sql(db,"ROLLBACK");check(mn_trace_load(db,"m",finger,&t)&&t.version==2,"restored lineage validates");
 sql(db,"BEGIN IMMEDIATE;DELETE FROM policy_decisions WHERE id='p5b'");check(!mn_trace_load(db,"m",finger,&t),"missing successor cannot reset protected lineage");sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.mnemosyne_p5.subjective_source','lived') WHERE id='p5b'");check(!mn_trace_load(db,"m",finger,&t),"changed subjective attribution breaks sealed receipt");sql(db,"ROLLBACK");}
 check(truth(db,"SELECT count(*)=1 FROM memories")&&truth(db,"SELECT count(*)=1 FROM events"),"no extra memory, world event or fact created");
 sql(db,"BEGIN");check(co_memory_fingerprint(db,"m",c.hash)&&!strcmp(c.hash,finger),"protected original bytes unchanged");sql(db,"ROLLBACK");
 sqlite3_free(s);sqlite3_free(again);sqlite3_free(thought);
}
/* Controlled adapter scope. Scratch ownership tables are deliberate fixtures,
 * not evidence of spontaneous concerns or a real signed provider acquisition. */
static int ep_gap_test(sqlite3 *db,const char *epoch,int expect){
 char *id=NULL,*entry=NULL,*source=NULL,*question=NULL,*world=sqlite3_mprintf("{\"epoch\":\"%s\"}",epoch);double u=0.,importance=0.;
 int ok=mn_ep_gap(db,world,&id,&entry,&source,&question,&u,&importance);
 int result=ok&&((id!=NULL)==expect)&&(!expect||(question&&strstr(question,"brass telescope")&&u==.9&&importance==.8));
 sqlite3_free(id);sqlite3_free(entry);sqlite3_free(source);sqlite3_free(question);sqlite3_free(world);return result;
}
static void epistemic_source_controls(void){
 sqlite3 *db=NULL;char request[71],*statement;
 assert(sqlite3_open(":memory:",&db)==SQLITE_OK);
 sql(db,"CREATE TABLE memories(id TEXT,source TEXT,source_event_id TEXT,active INTEGER,external INTEGER,evidence_class TEXT,kind TEXT,text TEXT,created_tick INTEGER);CREATE TABLE events(id TEXT,external INTEGER,evidence_class TEXT,kind TEXT,source TEXT,payload_json TEXT);CREATE TABLE concern_events(concern_id TEXT,transition TEXT,source TEXT,tick INTEGER,outcome TEXT);CREATE TABLE minimus_native_requests(id TEXT);CREATE TEMP TABLE co_policy_state(k TEXT,entry TEXT,family TEXT,val TEXT);CREATE TEMP TABLE rt10_allowed(id TEXT);CREATE TEMP TABLE rt10_memory_owned(id TEXT);");
 sql(db,"INSERT INTO memories VALUES('memory','virtual-world:small-tower:trial:observation:one','event',1,0,'lived_runtime_memory','virtual_world_observation','I see a brass telescope.',5);INSERT INTO events VALUES('event',0,'lived_runtime_memory','virtual_world_observation','virtual-world:small-tower:trial:observation:one',json_object('text','I see a brass telescope.'));INSERT INTO concern_events VALUES('gap','opened','virtual-world:small-tower:trial:observation:one',5,'I see a brass telescope.');INSERT INTO co_policy_state VALUES('gap','owned-state','concerns',json_object('source','virtual-world:small-tower:trial:observation:one','status','open','description','I see a brass telescope.','uncertainty',.9,'importance',.8));INSERT INTO rt10_allowed VALUES('memory');INSERT INTO rt10_memory_owned VALUES('memory');");
 check(ep_gap_test(db,"trial",0),"epistemic candidate requires committed source receipt");
 assert(sensory_request("virtual-world:small-tower:trial:observation:one",request));statement=sqlite3_mprintf("INSERT INTO minimus_native_requests VALUES(%Q)",request);sql(db,statement);sqlite3_free(statement);
 check(ep_gap_test(db,"trial",1),"source-qualified owned gap supplies inquiry without target memory");
 check(ep_gap_test(db,"other",0),"different world epoch cannot supply concern");
 sql(db,"BEGIN;DELETE FROM rt10_memory_owned");check(ep_gap_test(db,"trial",0),"unowned source excluded");sql(db,"ROLLBACK");
 sql(db,"BEGIN;DELETE FROM rt10_allowed");check(ep_gap_test(db,"trial",0),"suppressed source excluded");sql(db,"ROLLBACK");
 sql(db,"BEGIN;UPDATE co_policy_state SET val=json_set(val,'$.status','resolved')");check(ep_gap_test(db,"trial",0),"resolved concern excluded");sql(db,"ROLLBACK");
 sql(db,"BEGIN;UPDATE co_policy_state SET val=json_set(val,'$.description','invented concern')");check(ep_gap_test(db,"trial",0),"invented concern description excluded");sql(db,"ROLLBACK");
 sql(db,"BEGIN;UPDATE events SET external=1");check(ep_gap_test(db,"trial",0),"external testimony excluded");sql(db,"ROLLBACK");
 sql(db,"BEGIN;DELETE FROM concern_events");check(ep_gap_test(db,"trial",0),"absent opening event excluded");sql(db,"ROLLBACK");
 check(sqlite3_close(db)==SQLITE_OK,"epistemic controlled source fixture closed");
}
#ifndef MINIMUS_MN_TEST_ENTRY
#define MINIMUS_MN_TEST_ENTRY main
#endif
int MINIMUS_MN_TEST_ENTRY(int argc,char **argv){sqlite3 *db=NULL;char *base,*intact,*restored,*thought,*original,*s,*finger=NULL;uint32_t common,count;const char *parts[8];size_t lengths[8];Current c={0};Boundary b={0};HearingTime stamp={0};void *fp;assert(argc==2);assert(sqlite3_open(argv[1],&db)==SQLITE_OK);assert(sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);fixture(db,RAW);epistemic_source_controls();if(mn_p6_enabled()){episode_trial(mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6D_LESION"),argv[1]);clock_trial(mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6D_LESION"));}if(mn_p5_enabled()){p5_p6(&db,argv[1]);assert(sqlite3_close(db)==SQLITE_OK);printf("%u native P5/P6 integration checks passed\n",checks);return 0;}late_selection(db);contextual_attention(db);
 sql(db,"BEGIN IMMEDIATE");scope(db);check(truth(db,"SELECT count(*)=1 FROM rt10_memory_owned WHERE id='m'"),"real history fingerprint admits lived source");
 check(mn_overlap("tea TEA folio", "I drank tea.",12,&common,&count)&&common==1&&count==2,"donor set overlap deduplicates cues case-insensitively");
 check(mn_overlap("brass", "brass's",7,&common,&count)&&common==1&&count==1,"root cue terms recover embedded letters");
 s=sqlite3_mprintf("%s",SEL);check(mn_project(db,&s,"brass telescope",1,1)&&!strcmp(s,SEL),"current percept cannot be relabeled as past recollection");sqlite3_free(s);
 check(mn_parts("I heard someone say: \"I saw a ghost. I shouted.\"",parts,lengths)==1,"quoted testimony stays whole rather than losing attribution");
 base=project(db,SEL,"brass telescope",0);check(!strcmp(base,SEL),"disabled and sham leave selection byte-identical");original=rt11_thought(db,base,1);check(original&&has(original,"blue folio")&&has(original,"brass telescope"),"baseline thought retains full source");
 intact=project(db,SEL,"brass telescope",1);check(has(intact,"protected_fingerprint")&&has(intact,"source_event_id\":\"e\"")&&has(intact,"not_finalized"),"candidate binds actual source and remains nonfinal P4");
 thought=rt11_thought(db,intact,1);check(thought&&has(thought,"brass telescope")&&!has(thought,"blue folio")&&strcmp(thought,original),"cue-selected capacity-limited candidate changes actual waking thought");
 s=project(db,SEL,"blue folio",1);check(has(s,"candidate_text\":\"I have a recollection of an experience. I found a blue folio"),"different cue ranks different recollection first");sqlite3_free(s);
 restored=project(db,SEL,"brass telescope",1);check(!strcmp(restored,intact),"restoration exactly reproduces intact P4 projection");sqlite3_free(restored);
 check(co_memory_fingerprint(db,"m",c.hash),"retrieve actual protected fingerprint");finger=sqlite3_mprintf("%s",c.hash);check(has(intact,finger),"receipt contains canonical source fingerprint");
 strcpy(stamp.utc,"2026-12-18T00:00:00Z");c.tick=2;
 check(rt11_persist_thought(db,&c,&b,2,"fixture","p","t",intact,thought,&stamp,1,"brass telescope",co_append_entry),"production thought persists policy receipt, rehearsal, and conscious history");
 check(truth(db,"SELECT count(*)=1 FROM thoughts WHERE id='t' AND json_extract(source_record_ids_json,'$[0]')='m' AND instr(text,'brass telescope')>0"),"thought traces to selected record");
 check(truth(db,"SELECT json_extract(state_pressure_json,'$.mnemosyne_p4.world_fact_created')=0 FROM policy_decisions WHERE id='p'"),"policy stores non-world-fact receipt");
 check(truth(db,"SELECT rehearsal_count=1 AND last_rehearsed_tick=2 FROM memories WHERE id='m'"),"selected canonical trace rehearsed once");
 check(co_memory_fingerprint(db,"m",c.hash)&&!strcmp(c.hash,finger),"reconstruction and rehearsal do not rewrite protected evidence");
 sql(db,"ROLLBACK");check(truth(db,"SELECT count(*)=0 FROM thoughts")&&truth(db,"SELECT rehearsal_count=0 FROM memories WHERE id='m'"),"transaction rollback removes thought and rehearsal together");
 sql(db,"BEGIN IMMEDIATE");scope(db);restored=project(db,SEL,"brass telescope",1);check(!strcmp(restored,intact),"rollback replay reproduces exact candidate");
 check(rt11_persist_thought(db,&c,&b,2,"fixture","p","t",restored,thought,&stamp,1,"brass telescope",co_append_entry),"retry persists same occurrence");sql(db,"COMMIT");sqlite3_free(restored);assert(sqlite3_close(db)==SQLITE_OK);db=NULL;assert(sqlite3_open(argv[1],&db)==SQLITE_OK);assert(sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);
 check(truth(db,"SELECT count(*)=1 FROM thoughts")&&truth(db,"SELECT rehearsal_count=1 FROM memories WHERE id='m'"),"restart preserves one persisted thought and rehearsal");
 sql(db,"BEGIN IMMEDIATE");scope(db);check(!rt11_persist_thought(db,&c,&b,2,"fixture","p","t",intact,thought,&stamp,1,"brass telescope",co_append_entry),"duplicate thought occurrence refused");sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE memories SET active=0 WHERE id='m';");scope(db);s=project(db,SEL,"brass telescope",1);check(!strcmp(s,SEL),"inactive memory cannot reconstruct");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE memories SET text='I fabricated a source.' WHERE id='m';");scope(db);s=project(db,SEL,"fabricated",1);check(!strcmp(s,SEL),"tampered protected evidence cannot reconstruct");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE events SET payload_json='{\"text\":\"I altered the event.\"}' WHERE id='e';");scope(db);s=project(db,SEL,"brass",1);check(!strcmp(s,SEL),"mismatched event cannot reconstruct");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE memories SET evidence_class='dreamed_not_lived',external=1 WHERE id='m';");scope(db);s=project(db,SEL,"brass",1);check(!strcmp(s,SEL),"dream is not reconstructed as lived experience");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE memories SET evidence_class='external_statement',external=1 WHERE id='m';");scope(db);s=project(db,SEL,"brass",1);check(!strcmp(s,SEL),"testimony is not reconstructed as lived experience");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;INSERT INTO memories SELECT 'winner',text,source,kind,evidence_class,external,source_event_id,confidence,authored,base_salience,tags_json,active,created_tick,updated_tick,rehearsal_count,last_rehearsed_tick FROM memories WHERE id='m';INSERT INTO conflict_resolutions VALUES('c','family','now','winner','[\"m\",\"winner\"]');");scope(db);s=project(db,SEL,"brass",1);check(!strcmp(s,SEL),"suppressed conflict candidate cannot reconstruct");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE");fp=minimus_fp_new();check(fp!=NULL&&minimus_fp_subject_v2(fp,(const unsigned char*)thought,strlen(thought),0)==1,"actual candidate thought passes first-person gate");minimus_fp_free(fp);sql(db,"ROLLBACK");
 sqlite3_free(base);sqlite3_free(intact);sqlite3_free(thought);sqlite3_free(original);sqlite3_free(finger);assert(sqlite3_close(db)==SQLITE_OK);printf("%u native Mnemosyne integration checks passed\n",checks);return 0;}
