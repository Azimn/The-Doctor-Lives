/* Native participant integration on controlled canonical-shaped SQLite rows.
 * No provider, HMAC admission, neural step or full sealed-cartridge claim. */
#define MINIMUS_CLI_ENTRY minimus_production_main
#include "lifecycle.c"
#include <assert.h>
int tt_reconcile(sqlite3 *,const char *,const char *,const char *,const char *,
                 const char *,const char *,const char *,sqlite3_int64);
static unsigned checks;
static void check(int passed,const char *label){
 if(!passed){fprintf(stderr,"FAIL: %s\n",label);exit(1);}
 printf("PASS: %s\n",label);checks++;
}
static void sql(sqlite3 *db,const char *statement){
 char *error=NULL;
 if(sqlite3_exec(db,statement,NULL,NULL,&error)!=SQLITE_OK){
  fprintf(stderr,"SQL: %s\n%s\n",error,statement);sqlite3_free(error);exit(1);
 }
}
static int truth(sqlite3 *db,const char *statement){
 sqlite3_stmt *q=NULL;int yes;
 assert(sqlite3_prepare_v2(db,statement,-1,&q,NULL)==SQLITE_OK);
 assert(sqlite3_step(q)==SQLITE_ROW);yes=sqlite3_column_int(q,0);
 sqlite3_finalize(q);return yes;
}
#define TEST_EPOCH "virtual-world:small-tower:epoch:"
#define TEST_DIGEST "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
#define TEST_SUFFIX "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
#define TEST_OBS "I am in my library."
#define TEST_DONE "I consulted a folio."
#define TEST_FAILED "I could not complete my intended activity."
static void scratch(sqlite3 *db){
 sql(db,"DROP TABLE IF EXISTS temp.cp_verified;DROP TABLE IF EXISTS temp.cp_active;"
        "DROP TABLE IF EXISTS temp.cp_links;DROP TABLE IF EXISTS temp.cp_candidates;"
        "DROP TABLE IF EXISTS temp.cp_scores;DROP TABLE IF EXISTS temp.rt10_memory_owned;"
        "DROP TABLE IF EXISTS temp.rt10_owned;"
        "CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);"
        "CREATE TEMP TABLE rt10_owned(id TEXT PRIMARY KEY);"
        "INSERT INTO rt10_memory_owned SELECT id FROM memories WHERE active=1;"
        "INSERT INTO rt10_owned SELECT id FROM commitments WHERE status='open' AND source LIKE 'telos:native:tower-prospective:%';");
}
static void fixture(sqlite3 *db){
 sql(db,"CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);"
        "CREATE TABLE policy_decisions(id TEXT PRIMARY KEY,selected_action TEXT,state_pressure_json TEXT,tick INTEGER,trigger TEXT);"
        "CREATE TABLE commitments(id TEXT PRIMARY KEY,created_tick INTEGER,updated_tick INTEGER,description TEXT,status TEXT,due_tick INTEGER,importance REAL,actor TEXT,source TEXT,outcome TEXT);"
        "CREATE TABLE memories(id TEXT PRIMARY KEY,text TEXT,active INTEGER,external INTEGER,evidence_class TEXT,source TEXT,created_tick INTEGER,source_event_id TEXT,kind TEXT);"
        "CREATE TABLE events(id TEXT PRIMARY KEY,source TEXT,tick INTEGER,kind TEXT,external INTEGER,evidence_class TEXT,payload_json TEXT);"
        "CREATE TABLE thoughts(id TEXT PRIMARY KEY,tick INTEGER,text TEXT,trigger TEXT,generated_by TEXT,source_record_ids_json TEXT,action_tendencies_json TEXT);"
        "INSERT INTO meta VALUES('tick','100'),('state_version','0'),('" HEAD "','{\"sequence\":0,\"sha256\":null}'),"
        "('small-tower:world-binding-v1','{\"epoch\":\"epoch\",\"source\":\"2e2ffb0658dea77da4b6cece1b783ad236bf30ff\"}');");
}
static void episode(sqlite3 *db,int id,int tick,int kept){
 char *statement;const char *status=kept?"kept":"broken",*kind=kept?"action":"observation",*text=kept?TEST_DONE:TEST_FAILED;
 statement=sqlite3_mprintf(
  "INSERT INTO policy_decisions VALUES('p%d','read',json_object('observation_memory_id','o%d','offer_appraisals',json_object('read',json_object('tendency','explore','text','I could read.'))),%d,'native_situated_source_choice');"
  "INSERT INTO memories VALUES('o%d',%Q,1,0,'lived_runtime_memory','" TEST_EPOCH "observation:" TEST_DIGEST "',%d,'oe%d','virtual_world_observation');"
  "INSERT INTO memories VALUES('m%d',%Q,1,0,'lived_runtime_memory','" TEST_EPOCH "%s:L%d-" TEST_SUFFIX "',%d,'e%d','virtual_world_observation');"
  "INSERT INTO events VALUES('e%d','" TEST_EPOCH "%s:L%d-" TEST_SUFFIX "',%d,'virtual_world_observation',0,'lived_runtime_memory',json_object('text',%Q));"
  "INSERT INTO commitments VALUES('telos_tower_p%d',%d,%d,'read',%Q,NULL,.6,NULL,'telos:native:tower:p%d',%Q);"
  "INSERT INTO meta VALUES('telos:tower-outcome:p%d',json_object('commitment_id','telos_tower_p%d','origin_policy_id','p%d','status',%Q,'source_memory_id','m%d','source_event_id','e%d')),"
  "('small-tower:native-verified-outcome:p%d',json_object('source_sha256','" TEST_DIGEST "','event_id','L%d-" TEST_SUFFIX "','operation','read','memory_id','m%d','status',%Q));",
  id,id,tick,id,TEST_OBS,tick,id,id,text,kind,id,tick+1,id,id,kind,id,tick+1,text,id,tick,tick+1,status,id,text,id,id,id,status,id,id,id,id,id,status);
 assert(statement);sql(db,statement);sqlite3_free(statement);
}
static char *assess_at(sqlite3 *db,sqlite3_int64 wake,const char *observation,const char *offer,int expect_ok,double *score){
 CoOffer offers[1]={{0}};double scores[32]={0.};char *audit=NULL;
 scratch(db);
 offers[0].key=(char *)offer;offers[0].text="I could act.";
 check(cp_assess(db,"epoch",wake,observation,"{\"action_scores\":{\"explore\":0.4}}",
 "{\"cadence_count\":0,\"cadence_elapsed\":0}",offers,1,scores,&audit)==expect_ok,
 expect_ok?"native Telos appraisal succeeds":"inconsistent active goal refuses");
 *score=scores[0];return audit;
}
static char *assess(sqlite3 *db,const char *observation,const char *offer,int expect_ok,double *score){
 return assess_at(db,100,observation,offer,expect_ok,score);
}
static int audit_has(sqlite3 *db,const char *audit,const char *path,const char *expected){
 sqlite3_stmt *q=NULL;int yes;
 assert(sqlite3_prepare_v2(db,"SELECT json_extract(?1,?2) IS ?3",-1,&q,NULL)==SQLITE_OK);
 assert(sqlite3_bind_text(q,1,audit,-1,SQLITE_TRANSIENT)==SQLITE_OK);
 assert(sqlite3_bind_text(q,2,path,-1,SQLITE_TRANSIENT)==SQLITE_OK);
 assert(sqlite3_bind_text(q,3,expected,-1,SQLITE_TRANSIENT)==SQLITE_OK);
 assert(sqlite3_step(q)==SQLITE_ROW);yes=sqlite3_column_int(q,0);sqlite3_finalize(q);return yes;
}
static void policy(sqlite3 *db,const char *id,const char *action,const char *audit){
 char *statement=sqlite3_mprintf("INSERT INTO policy_decisions VALUES(%Q,%Q,json_object('prospective_goals',json(%Q),'tower_revision','" TEST_DIGEST "'),100,'native_situated_source_choice')",id,action,audit);
 assert(statement);sql(db,statement);sqlite3_free(statement);
}
static void check_failure_reuse(sqlite3 *db){
 int writes;
 sql(db,"SAVEPOINT reuse;"
        "INSERT INTO policy_decisions SELECT 'retry',selected_action,state_pressure_json,tick,trigger FROM policy_decisions WHERE id='task_fail';"
        "INSERT INTO thoughts SELECT 'intent_retry',tick,text,trigger,trigger||':retry',source_record_ids_json,action_tendencies_json "
        "FROM thoughts WHERE id='intent_task_fail';"
        "INSERT INTO meta SELECT 'ipseity:tower-history:decision:retry',value FROM meta "
        "WHERE key='ipseity:tower-history:decision:task_fail'");
 check(tt_reserve(db,"retry","read",100)==-1,"retry cannot borrow failed attempt intention references");
 sql(db,"UPDATE meta SET value=json_set(value,'$.content[0].source_refs',json_array('retry','intent_retry')) "
        "WHERE key='ipseity:tower-history:decision:retry'");
 sql(db,"SAVEPOINT ambiguous_revision;UPDATE policy_decisions SET state_pressure_json="
        "substr(state_pressure_json,1,length(state_pressure_json)-1)||',\"tower_revision\":null}' WHERE id='retry'");
 writes=sqlite3_total_changes(db);
 check(tt_reserve(db,"retry","read",100)==-1,"ambiguous revision cannot reserve a retry");
 check(sqlite3_total_changes(db)==writes,"ambiguous retry writes nothing");
 sql(db,"ROLLBACK TO ambiguous_revision; RELEASE ambiguous_revision");
 check(tt_reserve(db,"retry","read",100)==1,"retry reserves through its own situated intention");
 check(tt_reserve(db,"retry","read",100)==0,"retry reservation remains unique");
 writes=sqlite3_total_changes(db);
 check(tt_reconcile(db,"retry","action_failed","read","epoch","L5-" TEST_SUFFIX,"failed",TEST_FAILED,100)==-1,
       "one failed action cannot close a second policy");
 check(sqlite3_total_changes(db)==writes,"receipt reuse writes nothing");
 sql(db,"INSERT INTO memories SELECT 'alias',text,active,external,evidence_class,source,created_tick,source_event_id,kind FROM memories WHERE id='failed'");
 writes=sqlite3_total_changes(db);
 check(tt_reconcile(db,"retry","action_failed","read","epoch","L5-" TEST_SUFFIX,"alias",TEST_FAILED,100)==-1,
       "a second memory cannot spend the same event twice");
 check(sqlite3_total_changes(db)==writes,"aliased receipt leaves retry open");
 /* Reimporting a provider observation can allocate both local IDs anew. */
 sql(db,"INSERT INTO events SELECT 'reimport_event',source,tick,kind,external,evidence_class,payload_json FROM events WHERE id='failed_event';"
        "INSERT INTO memories SELECT 'reimport_mem',text,active,external,evidence_class,source,created_tick,'reimport_event',kind FROM memories WHERE id='failed'");
 writes=sqlite3_total_changes(db);
 check(tt_reconcile(db,"retry","action_failed","read","epoch","L5-" TEST_SUFFIX,"reimport_mem",TEST_FAILED,100)==-1,
       "new local identifiers cannot spend the same provider observation twice");
 check(sqlite3_total_changes(db)==writes,"reimport leaves retry untouched");
 /* With neither original row, the old receipt cannot exclude reuse. */
 sql(db,"SAVEPOINT missing_origin;DELETE FROM memories WHERE id='failed';"
        "DELETE FROM events WHERE id='failed_event'");
 writes=sqlite3_total_changes(db);
 check(tt_reconcile(db,"retry","action_failed","read","epoch","L5-" TEST_SUFFIX,"reimport_mem",TEST_FAILED,100)==-1,
       "missing origin cannot authorize a reimport");
 check(sqlite3_total_changes(db)==writes,"missing origin writes nothing");
 sql(db,"UPDATE memories SET text='changed' WHERE id='reimport_mem';"
        "UPDATE events SET payload_json=json_object('text','changed') WHERE id='reimport_event'");
 writes=sqlite3_total_changes(db);
 check(tt_reconcile(db,"retry","action_failed","read","epoch","L5-" TEST_SUFFIX,"reimport_mem","changed",100)==-1,
       "altered wording cannot recycle a pruned provider event");
 check(sqlite3_total_changes(db)==writes,"changed reimport writes nothing");
 sql(db,"INSERT INTO memories VALUES('retry_mem','" TEST_FAILED "',1,0,'lived_runtime_memory','" TEST_EPOCH "observation:L7-" TEST_SUFFIX "',100,'retry_event','virtual_world_observation');"
        "INSERT INTO events SELECT source_event_id,source,created_tick,kind,external,evidence_class,json_object('text',text) FROM memories WHERE id='retry_mem'");
 sql(db,"SAVEPOINT legacy;DELETE FROM telos_provider_receipts WHERE ledger_key='telos:tower-outcome:task_fail'");
 check(tt_reconcile(db,"retry","action_failed","read","epoch","L7-" TEST_SUFFIX,"retry_mem",TEST_FAILED,100)==-1,
       "legacy receipt retains conservative wording guard");
 sql(db,"ROLLBACK TO legacy; RELEASE legacy");
 check(tt_reconcile(db,"retry","action_failed","read","epoch","L7-" TEST_SUFFIX,"retry_mem",TEST_FAILED,100)==1,
       "distinct event with identical wording closes retry after pruning");
 sql(db,"ROLLBACK TO missing_origin; RELEASE missing_origin");
 check(truth(db,"SELECT count(*)=0 FROM telos_provider_receipts WHERE ledger_key='telos:tower-outcome:retry'"),
       "rollback removes provider reservation");
 check(truth(db,"SELECT count(*)=1 FROM telos_provider_receipts WHERE ledger_key='telos:tower-outcome:task_fail'"),
       "prior provider identity survives rollback");
 sql(db,"ROLLBACK TO reuse; RELEASE reuse");
}
int main(int argc,char **argv){
 sqlite3 *db=NULL;char *audit=NULL;double score;int added;
 assert(argc==2);
 {FILE *existing=fopen(argv[1],"rb");if(existing){fclose(existing);fprintf(stderr,"Refusing existing test database\n");return 1;}}
 assert(sqlite3_open(argv[1],&db)==SQLITE_OK);
 assert(sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);
 fixture(db);episode(db,1,10,1);
 audit=assess(db,"I am in my laboratory.","move_library",1,&score);
 check(audit_has(db,audit,"$.candidates.move_library.prior_memory_id","m1")&&score==0.,
       "verified prior action creates candidate without forcing movement");
 sqlite3_free(audit);
 episode(db,2,20,0);
 audit=assess(db,"I am in my laboratory.","move_library",1,&score);
 check(!strstr(audit,"prior_memory_id"),"verified failure suppresses stale candidate");sqlite3_free(audit);
 sql(db,"UPDATE memories SET active=0 WHERE id='m2'");
 audit=assess(db,"I am in my laboratory.","move_library",1,&score);
 check(audit_has(db,audit,"$.candidates.move_library.prior_memory_id","m1"),"archived failed memory cannot suppress owned goal");sqlite3_free(audit);
 sql(db,"UPDATE memories SET active=1 WHERE id='m2'");
 audit=assess(db,"I am in my laboratory.","move_library",1,&score);
 check(!strstr(audit,"prior_memory_id"),"restored failed memory restores suppression");sqlite3_free(audit);
 episode(db,3,30,1);
 audit=assess(db,"I am in my laboratory.","move_library",1,&score);
 check(audit_has(db,audit,"$.candidates.move_library.prior_memory_id","m3"),"verified recovery renews goal using latest outcome");sqlite3_free(audit);
 sql(db,"UPDATE memories SET active=0 WHERE id='m3'");
 audit=assess(db,"I am in my laboratory.","move_library",1,&score);
 check(!strstr(audit,"prior_memory_id"),"unowned recovery cannot restore suppressed candidate");sqlite3_free(audit);
 sql(db,"UPDATE memories SET active=1 WHERE id='m3'");
 audit=assess(db,"I am in my laboratory.","move_library",1,&score);
 sql(db,"BEGIN IMMEDIATE");policy(db,"journey","move_library",audit);
 {
  const char *changes[]={"UPDATE policy_decisions SET tick=99 WHERE id='journey'",
                         "UPDATE meta SET value='101' WHERE key='tick'",
                         "UPDATE meta SET value='100suffix' WHERE key='tick'",
                         "SELECT 1"};
  const char *cases[]={"stale policy","advanced store","malformed store clock","wrong wake"};
  int i;
  for(i=0;i<4;i++){
   sql(db,"SAVEPOINT skew");sql(db,changes[i]);
   check(!cp_reserve(db,"journey","move_library",audit,i==3?99:100,&added)&&!added,cases[i]);
   check(truth(db,"SELECT NOT EXISTS(SELECT 1 FROM commitments WHERE id='telos_prospective_journey') "
                  "AND NOT EXISTS(SELECT 1 FROM thoughts WHERE id='thought_prospective_journey') "
                  "AND json_extract(value,'$.sequence')=0 FROM meta WHERE key='" HEAD "'"),
         "clock refusal leaves commitment, thought and history untouched");
   sql(db,"ROLLBACK TO skew; RELEASE skew");
  }
 }
 {
  const char *mutations[]={
   "UPDATE meta SET value=json_set(value,'$.event_id','L9-" TEST_SUFFIX "') WHERE key='small-tower:native-verified-outcome:p3'",
   "UPDATE meta SET value=json_set(value,'$.source_sha256',substr(json_extract(value,'$.source_sha256'),1,32)||hex(zeroblob(16))) WHERE key='small-tower:native-verified-outcome:p3'",
   "UPDATE meta SET value=json_set(value,'$.commitment_id','telos_tower_p2') WHERE key='telos:tower-outcome:p3'",
   "DELETE FROM meta WHERE key='small-tower:native-verified-outcome:p3'",
   "UPDATE meta SET value=json_set(value,'$.status','broken') WHERE key='small-tower:native-verified-outcome:p3'",
   "UPDATE meta SET value=json_set(value,'$.memory_id','m2') WHERE key='small-tower:native-verified-outcome:p3'",
   "DELETE FROM meta WHERE key='telos:tower-outcome:p3'",
   "UPDATE meta SET value=json_set(value,'$.source_event_id','e2') WHERE key='telos:tower-outcome:p3'",
   "UPDATE memories SET text='I am in my kitchen and hearth.' WHERE id='o3'",
   "UPDATE policy_decisions SET selected_action='eat' WHERE id='p3'",
   "UPDATE policy_decisions SET trigger='other' WHERE id='p3'",
   "UPDATE memories SET active=0 WHERE id='o3'",
   "UPDATE memories SET external=1 WHERE id='o3'",
   "DELETE FROM rt10_memory_owned WHERE id='o3'",
   "UPDATE meta SET value=json_set(value,'$.epoch','rotated') WHERE key='small-tower:world-binding-v1'",
   "DELETE FROM meta WHERE key='small-tower:world-binding-v1'",
   "UPDATE memories SET source=replace(source,':epoch:',':epoch2:') WHERE id='o3'",
   "UPDATE memories SET source=replace(source,':observation:',':action:') WHERE id='o3'",
   "UPDATE memories SET source=replace(source,':epoch:',':foreign:') WHERE id='m3';"
   "UPDATE events SET source=replace(source,':epoch:',':foreign:') WHERE id='e3'",
   "UPDATE memories SET source=replace(source,':action:',':observation:') WHERE id='m3';"
   "UPDATE events SET source=replace(source,':action:',':observation:') WHERE id='e3'",
   "DELETE FROM events WHERE id='e3'",
   "UPDATE events SET external=1 WHERE id='e3'",
   "UPDATE events SET payload_json=json_object('text','different') WHERE id='e3'",
   "UPDATE events SET tick=99 WHERE id='e3'",
   "DELETE FROM rt10_memory_owned WHERE id='m3'"};
  size_t k;
  for(k=0;k<sizeof mutations/sizeof mutations[0];k++){
   sql(db,"SAVEPOINT evidence");sql(db,mutations[k]);
   check(!cp_reserve(db,"journey","move_library",audit,100,&added)&&!added,mutations[k]);
   check(truth(db,"SELECT json_extract(value,'$.sequence')=0 AND NOT EXISTS(SELECT 1 FROM commitments WHERE id='telos_prospective_journey') AND NOT EXISTS(SELECT 1 FROM thoughts WHERE id='thought_prospective_journey') FROM meta WHERE key='" HEAD "'"),"invalidated evidence leaves no reservation or history");
   sql(db,"ROLLBACK TO evidence; RELEASE evidence");
  }
 }
 check(cp_reserve(db,"journey","move_library",audit,100,&added)&&added==1,
       "selected journey creates actual PF-T01 goal and protected Telos history");
 check(truth(db,"SELECT count(*)=1 FROM commitments WHERE id='telos_prospective_journey' AND status='open'")&&
       truth(db,"SELECT count(*)=1 FROM thoughts WHERE id='thought_prospective_journey'")&&
       truth(db,"SELECT json_extract(value,'$.sequence')=1 FROM meta WHERE key='" HEAD "'"),"one owned intention and one history append");
 sql(db,"COMMIT");
 /* A previous decision's candidate must not reserve a duplicate open
  * target/room/epoch under a distinct policy identity. */
 sql(db,"BEGIN IMMEDIATE");policy(db,"duplicate","move_library",audit);
 sql(db,"UPDATE policy_decisions SET trigger='unknown_origin' WHERE id='duplicate'");
 check(!cp_reserve(db,"duplicate","move_library",audit,100,&added)&&added==0,
       "unknown policy origin cannot bypass native duplicate guard");
 sql(db,"UPDATE policy_decisions SET trigger='noesis_world_affordance'||char(0)||'suffix' WHERE id='duplicate'");
 check(!cp_reserve(db,"duplicate","move_library",audit,100,&added)&&added==0,
       "embedded NUL cannot impersonate historical policy");
 sql(db,"UPDATE policy_decisions SET trigger='native_situated_source_choice' WHERE id='duplicate'");
 check(!cp_reserve(db,"duplicate","move_library",audit,100,&added)&&added==0,
       "stale candidate cannot reserve a duplicate open goal");
 check(truth(db,"SELECT count(*)=0 FROM commitments WHERE id='telos_prospective_duplicate'")&&
       truth(db,"SELECT json_extract(value,'$.sequence')=1 FROM meta WHERE key='" HEAD "'"),"duplicate refusal produces no intention or history");
 sql(db,"ROLLBACK");sqlite3_free(audit);
 /* Independently reserve a competing eating intention from a distinct
  * verified prior task; it must survive the library goal's closure. */
 episode(db,4,40,1);
 sql(db,"UPDATE policy_decisions SET selected_action='eat',state_pressure_json=json_object('observation_memory_id','o4','offer_appraisals',json_object('eat',json_object('tendency','explore','text','I could eat.'))) WHERE id='p4';"
        "UPDATE memories SET text='I am in my kitchen and hearth.' WHERE id='o4';"
        "UPDATE memories SET text='I ate from the preserved provisions.' WHERE id='m4';"
        "UPDATE events SET payload_json=json_object('text','I ate from the preserved provisions.') WHERE id='e4';"
        "UPDATE commitments SET outcome='I ate from the preserved provisions.' WHERE id='telos_tower_p4';"
        "UPDATE meta SET value=json_set(value,'$.operation','eat') WHERE key='small-tower:native-verified-outcome:p4';");
 audit=assess(db,"I am in my laboratory. I am painfully hungry.","move_kitchen",1,&score);
 check(audit_has(db,audit,"$.candidates.move_kitchen.prior_memory_id","m4"),"different verified task forms competing prospective candidate");
 sql(db,"BEGIN IMMEDIATE");policy(db,"other","move_kitchen",audit);
 check(cp_reserve(db,"other","move_kitchen",audit,100,&added)&&added==1,"reserve second independently owned goal");
 sql(db,"COMMIT");sqlite3_free(audit);assert(sqlite3_close(db)==SQLITE_OK);
 assert(sqlite3_open(argv[1],&db)==SQLITE_OK);
 assert(sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);
 audit=assess(db,TEST_OBS,"rest",1,&score);
 check(audit_has(db,audit,"$.deferred_owned_goals.telos_prospective_journey","currently_unavailable")&&
       audit_has(db,audit,"$.deferred_owned_goals.telos_prospective_other","appetite_satisfied")&&score==0.,
       "cold reopen defers unavailable task without pressure");
 check(truth(db,"SELECT status='open' FROM commitments WHERE id='telos_prospective_journey'")&&
       truth(db,"SELECT count(*)=0 FROM temp.rt10_owned"),"deferral retains durable commitment but removes action-specific pressure");sqlite3_free(audit);
 sql(db,"UPDATE commitments SET importance=.1 WHERE id='telos_prospective_journey'");
 audit=assess(db,TEST_OBS,"read",0,&score);sqlite3_free(audit);
 sql(db,"UPDATE commitments SET importance=.85 WHERE id='telos_prospective_journey'");
 audit=assess(db,TEST_OBS,"read",1,&score);
 check(fabs(score-(.065*.85))<1e-12&&audit_has(db,audit,"$.links.read[0]","telos_prospective_journey"),
       "restored eligible task regains its original bounded pressure and link");
 /* An actually failed, verified attempt linked to this owned goal must
  * retain retry pressure when an authentic offer makes it feasible again. */
 sqlite3_free(audit);sql(db,"BEGIN IMMEDIATE");episode(db,5,101,0);
 audit=assess_at(db,110,TEST_OBS,"read",1,&score);
 check(fabs(score-.065*.85)<1e-12,"unlinked physical failure cannot confer retry pressure");sqlite3_free(audit);
 sql(db,"UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.prospective_goals.links.read',json_array('telos_prospective_journey')) WHERE id='p5'");
 audit=assess_at(db,110,TEST_OBS,"read",1,&score);
 check(fabs(score-.065)<1e-12&&audit_has(db,audit,"$.retry_policy_ids.telos_prospective_journey","p5"),
       "verified currently feasible linked retry receives bounded maximum pressure");sqlite3_free(audit);
 audit=assess_at(db,110,TEST_OBS,"rest",1,&score);
 check(score==0.&&audit_has(db,audit,"$.deferred_owned_goals.telos_prospective_journey","currently_unavailable"),"retry never bypasses current unavailability");sqlite3_free(audit);
 sql(db,"UPDATE memories SET active=0 WHERE id='m5'");
 audit=assess_at(db,110,TEST_OBS,"read",1,&score);
 check(fabs(score-.065*.85)<1e-12,"unowned failed outcome cannot raise retry pressure");sqlite3_free(audit);
 sql(db,"ROLLBACK");
 audit=assess(db,TEST_OBS,"read",1,&score);
 sql(db,"SAVEPOINT reserve_clock;"
        "INSERT INTO policy_decisions VALUES('clocktest','read',json_object('ipseity',json_object('required',json('true'))),100.5,'noesis_world_affordance');"
        "INSERT INTO thoughts VALUES('intent',100,'I intend to read.','noesis_world_affordance','noesis_world_affordance:clocktest','[]','[]');"
        "INSERT INTO meta VALUES('ipseity:tower-history:decision:clocktest',json_object('phase','decision','content',json_array(json_object('text','I intend to read.'))));");
 check(tt_reserve(db,"clocktest","read",100)==-1,"reject fractional future decision before reservation");
 sql(db,"UPDATE policy_decisions SET tick=100 WHERE id='clocktest'");
 {
  int before;
  sql(db,"SAVEPOINT ambiguous_binding;UPDATE meta SET value=substr(value,1,length(value)-1)||',\"epoch\":\"foreign\"}' WHERE key='small-tower:world-binding-v1'");
  before=sqlite3_total_changes(db);
  check(tt_reserve(db,"clocktest","read",100)==-1,"ambiguous epoch cannot reserve");
  check(sqlite3_total_changes(db)==before,"ambiguous reservation writes nothing");
  sql(db,"ROLLBACK TO ambiguous_binding; RELEASE ambiguous_binding");
  const char *bad_ticks[]={"99","101","100.5","NULL","'invalid'"};
  size_t k;
  for(k=0;k<sizeof bad_ticks/sizeof bad_ticks[0];k++){
   char *update=sqlite3_mprintf("UPDATE thoughts SET tick=%s WHERE id='intent'",bad_ticks[k]);
   int writes;
   sql(db,update);sqlite3_free(update);
   writes=sqlite3_total_changes(db);
   check(tt_reserve(db,"clocktest","read",100)==-1,"reject thought outside decision tick");
   check(sqlite3_total_changes(db)==writes,"invalid thought clock writes nothing");
  }
  sql(db,"UPDATE thoughts SET tick=100 WHERE id='intent'");
 }
 check(tt_reserve(db,"clocktest","read",100)==1,"valid decision reserves once");
 check(tt_reserve(db,"clocktest","read",100)==0,"valid reservation replay is idempotent");
 sql(db,"UPDATE thoughts SET tick=99 WHERE id='intent'");
 check(tt_reserve(db,"clocktest","read",100)==-1,"reject stale thought on reservation replay");
 sql(db,"UPDATE thoughts SET tick=100 WHERE id='intent'");
 check(tt_reserve(db,"clocktest","read",100)==0,"restored thought preserves reservation");
 sql(db,"UPDATE commitments SET updated_tick=101 WHERE id='telos_tower_clocktest'");
 check(tt_reserve(db,"clocktest","read",100)==-1,"reject future reservation replay");
 sql(db,"ROLLBACK TO reserve_clock; RELEASE reserve_clock");
 sql(db,"BEGIN IMMEDIATE");policy(db,"task_fail","read",audit);policy(db,"task","read",audit);sqlite3_free(audit);
 /* Exercise native reservation rather than seeding the resulting commitments. */
 sql(db,"INSERT INTO thoughts SELECT 'intent_'||id,tick,'I intend to read.',trigger,trigger||':'||id,'[]','{}' "
        "FROM policy_decisions WHERE id IN ('task','task_fail');"
        "INSERT INTO meta SELECT 'ipseity:tower-history:decision:'||id,"
        "json_object('phase','decision','content',json_array(json_object('organ','Noesis','mode','intention',"
        "'text','I intend to read.','external',json('false'),'source_refs',json_array(id,'intent_'||id)))) "
        "FROM policy_decisions WHERE id IN ('task','task_fail')");
 check(tt_reserve(db,"task_fail","read",100)==1,"reserve situated attempt before failure");
 sql(db,"SAVEPOINT revision;UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,"
        "'$.tower_revision',replace('" TEST_DIGEST "','a','z')) WHERE id='task'");
 check(tt_reserve(db,"task","read",100)==-1,"nonhex revision cannot reserve situated action");
 sql(db,"ROLLBACK TO revision; RELEASE revision");
 check(tt_reserve(db,"task","read",100)==1,"reserve restored situated action before completion");
 check(tt_reserve(db,"task","read",100)==0,"situated reservation replay is idempotent");
 sql(db,"INSERT INTO memories VALUES('failed','" TEST_FAILED "',1,0,'lived_runtime_memory','" TEST_EPOCH "observation:L5-" TEST_SUFFIX "',100,'failed_event','virtual_world_observation'),"
        "('actual','" TEST_DONE "',1,0,'lived_runtime_memory','" TEST_EPOCH "action:L6-" TEST_SUFFIX "',100,'finish','virtual_world_observation');"
        "INSERT INTO events VALUES('finish','" TEST_EPOCH "action:L6-" TEST_SUFFIX "',100,'virtual_world_observation',0,'lived_runtime_memory',json_object('text','" TEST_DONE "'));");
 check(tt_reconcile(db,"absent","action_failed","read","epoch","L5-" TEST_SUFFIX,"failed",TEST_FAILED,100)==0,
       "unknown commitment remains a no-op inside the owning transaction");
 /* Failure must have the same lived provenance as a successful action. */
 check(tt_reconcile(db,"task_fail","action_failed","read","epoch","L5-" TEST_SUFFIX,"failed",TEST_FAILED,100)==-1,
       "orphan failure memory cannot consume the immediate attempt");
 sql(db,"INSERT INTO events SELECT source_event_id,source,created_tick,kind,external,evidence_class,json_object('text',text) FROM memories WHERE id='failed'");
 {
  const char *changes[]={
   "UPDATE policy_decisions SET tick=101 WHERE id='task_fail'",
   "UPDATE commitments SET created_tick=99 WHERE id='telos_tower_task_fail'",
   "UPDATE commitments SET updated_tick=99 WHERE id='telos_tower_task_fail'",
   "UPDATE commitments SET updated_tick=101 WHERE id='telos_tower_task_fail'",
   "UPDATE commitments SET created_tick=99.5 WHERE id='telos_tower_task_fail';UPDATE policy_decisions SET tick=99.5 WHERE id='task_fail'",
   "UPDATE events SET payload_json=json_object('text',json_extract(payload_json,'$.text'),'text','conflict') WHERE id='failed_event'",
   "UPDATE events SET payload_json=json_object('text',json_extract(payload_json,'$.text'),'text',NULL) WHERE id='failed_event'",
   "UPDATE events SET external=1 WHERE id='failed_event'",
   "UPDATE events SET source='other' WHERE id='failed_event'",
   "UPDATE events SET payload_json='{}' WHERE id='failed_event'",
   "UPDATE events SET tick=99 WHERE id='failed_event';UPDATE memories SET created_tick=99 WHERE id='failed'",
   "UPDATE events SET kind='reported' WHERE id='failed_event'"};
  size_t i;
  for(i=0;i<sizeof changes/sizeof changes[0];i++){
   int writes;
   sql(db,"SAVEPOINT failure");sql(db,changes[i]);writes=sqlite3_total_changes(db);
   check(tt_reconcile(db,"task_fail","action_failed","read","epoch","L5-" TEST_SUFFIX,"failed",TEST_FAILED,100)==-1,changes[i]);
   check(sqlite3_total_changes(db)==writes,"invalid failure writes nothing");
   sql(db,"ROLLBACK TO failure; RELEASE failure");
  }
 }
 sql(db,"SAVEPOINT delayed;UPDATE policy_decisions SET tick=97 WHERE id='task_fail';"
        "UPDATE commitments SET created_tick=97,updated_tick=98 WHERE id='telos_tower_task_fail'");
 check(tt_reconcile(db,"task_fail","action_failed","read","epoch","L5-" TEST_SUFFIX,"failed",TEST_FAILED,100)==1,
       "valid delayed reservation can close on a later wake");
 sql(db,"ROLLBACK TO delayed; RELEASE delayed");
 check(tt_reconcile(db,"task_fail","action_failed","read","epoch","L5-" TEST_SUFFIX,"failed",TEST_FAILED,100)==1,
       "physical failure closes immediate attempt but not prospective intention");
 check_failure_reuse(db);
 check(truth(db,"SELECT count(*)=2 FROM commitments WHERE status='open' AND source LIKE 'telos:native:tower-prospective:%'"),"both prospective goals survive failed physical attempt");
 check(tt_reconcile(db,"task","completed","rest","epoch","L6-" TEST_SUFFIX,"actual",TEST_DONE,100)==-1,
       "wrong operation cannot complete owned task");
 check(truth(db,"SELECT status='open' FROM commitments WHERE id='telos_prospective_journey'"),"wrong operation leaves goal open");
 /* Each corrupted authority boundary is isolated and rolled back; neither
  * the immediate attempt nor the prospective goal may be consumed. */
 {
  const char *mutations[]={
   "UPDATE events SET tick=99 WHERE id='finish'",
   "UPDATE memories SET created_tick=99 WHERE id='actual';UPDATE events SET tick=99 WHERE id='finish'",
   "UPDATE events SET payload_json=json_object('text','I did something different.') WHERE id='finish'",
   "UPDATE events SET payload_json=json_object('text',json_extract(payload_json,'$.text'),'text','conflict') WHERE id='finish'",
   "UPDATE events SET payload_json=json_object('text',json_extract(payload_json,'$.text'),'text',NULL) WHERE id='finish'",
   "UPDATE events SET external=1 WHERE id='finish'",
   "UPDATE commitments SET importance=.1 WHERE id='telos_prospective_journey'",
   "UPDATE meta SET value=json_set(value,'$.epoch','foreign') WHERE key='telos:tower-prospective:telos_prospective_journey'",
   "UPDATE meta SET value=json_set(value,'$.prior_policy_id','unrelated') WHERE key='telos:tower-prospective:telos_prospective_journey'",
   "UPDATE meta SET value=json_remove(value,'$.prior_policy_id') WHERE key='telos:tower-prospective:telos_prospective_journey'",
   "UPDATE meta SET value=json_set(value,'$.content[0].source_refs[2]','unrelated') WHERE key='" PREFIX "prospective:telos_prospective_journey'",
   "UPDATE thoughts SET tick=101 WHERE id='thought_prospective_journey'",
   "UPDATE thoughts SET tick=1 WHERE id='thought_prospective_journey'",
   "UPDATE thoughts SET id='alias' WHERE id='thought_prospective_journey';UPDATE meta SET value=json_set(value,'$.content[0].source_refs[2]','alias') WHERE key='" PREFIX "prospective:telos_prospective_journey'",
   "UPDATE thoughts SET generated_by='ipseity_prospective:other' WHERE id='thought_prospective_journey'",
   "UPDATE thoughts SET source_record_ids_json='[]' WHERE id='thought_prospective_journey'",
   "UPDATE thoughts SET text='different intention' WHERE id='thought_prospective_journey'",
   "UPDATE meta SET value=json_set(value,'$.content[0].source_refs[1]','unrelated') WHERE key='" PREFIX "prospective:telos_prospective_journey'",
   "UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.prospective_goals.links.read',json_array('telos_prospective_journey','telos_prospective_other')) WHERE id='task'",
   "UPDATE policy_decisions SET tick=99 WHERE id='task';UPDATE commitments SET created_tick=99 WHERE id='telos_tower_task'",
   "UPDATE policy_decisions SET trigger='unknown_origin' WHERE id='task'",
   "DELETE FROM events WHERE id='finish'"
  };
  const char *labels[]={"event clock mismatch refuses","stale lived outcome refuses","event wording mismatch refuses","conflicting outcome refuses closure","duplicate null outcome refuses closure","external event refuses",
       "changed goal importance refuses closure","foreign goal epoch refuses closure","changed sealed prior outcome refuses closure","missing sealed prior outcome refuses closure","foreign thought reference refuses closure","future intention refuses closure","pre-origin intention refuses closure","relabelled intention refuses closure","foreign thought producer refuses closure","missing thought source refuses closure","altered thought refuses closure","lost owning intention reference refuses closure",
       "mixed invalid link rolls entire closure back","decision predating commitment refuses closure","unknown decision origin refuses closure","missing source event refuses closure"};
  assert(sizeof labels/sizeof labels[0]==sizeof mutations/sizeof mutations[0]);
  size_t i;
  for(i=0;i<sizeof mutations/sizeof mutations[0];i++){
   sql(db,"SAVEPOINT corruption");sql(db,mutations[i]);
   check(tt_reconcile(db,"task","completed","read","epoch","L6-" TEST_SUFFIX,"actual",TEST_DONE,100)==-1,labels[i]);
   check(truth(db,"SELECT status='open' FROM commitments WHERE id='telos_tower_task'")&&
         truth(db,"SELECT count(*)=2 FROM commitments WHERE status='open' AND source LIKE 'telos:native:tower-prospective:%'")&&
         truth(db,"SELECT count(*)=0 FROM meta WHERE key LIKE 'telos:tower-prospective-completion:%'"),"failed transition leaves both goals and immediate attempt intact");
   sql(db,"ROLLBACK TO corruption;RELEASE corruption");
  }
 }
 sql(db,"SAVEPOINT imported_origin");
 sql(db,"UPDATE policy_decisions SET trigger='noesis_world_affordance' WHERE id='journey'");
 check(tt_reconcile(db,"task","completed","read","epoch","L6-" TEST_SUFFIX,"actual",TEST_DONE,100)==1,
       "historical reference origin remains eligible when its owning history and candidate agree");
 sql(db,"ROLLBACK TO imported_origin;RELEASE imported_origin");
 sql(db,"SAVEPOINT interrupted_delivery");
 check(tt_reconcile(db,"task","completed","read","epoch","L6-" TEST_SUFFIX,"actual",TEST_DONE,100)==1,
       "actual native Telos reconciliation closes linked prospective goal");
 sql(db,"ROLLBACK TO interrupted_delivery;RELEASE interrupted_delivery");
 check(truth(db,"SELECT count(*)=2 FROM commitments WHERE status='open' AND source LIKE 'telos:native:tower-prospective:%'")&&
       truth(db,"SELECT count(*)=0 FROM meta WHERE key LIKE 'telos:tower-prospective-completion:%'"),"outer interruption rolls back both closure and receipt");
 check(tt_reconcile(db,"task","completed","read","epoch","L6-" TEST_SUFFIX,"actual",TEST_DONE,100)==1,
       "same actual outcome succeeds after rollback");
 check(truth(db,"SELECT status='kept' AND outcome='I consulted a folio.' FROM commitments WHERE id='telos_prospective_journey'")&&
       truth(db,"SELECT json_extract(value,'$.source_memory_id')='actual' FROM meta WHERE key='telos:tower-prospective-completion:telos_prospective_journey'"),"closure stores exact outcome provenance");
 check(tt_reconcile(db,"task","completed","read","epoch","L6-" TEST_SUFFIX,"actual",TEST_DONE,100)==0,"exact acknowledgment replay is idempotent");
 sql(db,"COMMIT");assert(sqlite3_close(db)==SQLITE_OK);
 assert(sqlite3_open(argv[1],&db)==SQLITE_OK);
 check(truth(db,"SELECT count(*)=1 FROM meta WHERE key='telos:tower-prospective-completion:telos_prospective_journey'"),"cold reopen retains only one completion receipt");
 check(truth(db,"SELECT status='open' FROM commitments WHERE id='telos_prospective_other'"),"competing deferred goal survives failure, rollback, successful closure and restart");
 assert(sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);
 sql(db,"BEGIN IMMEDIATE");
 {
  const char *changes[]={
   "UPDATE meta SET value=substr(value,1,length(value)-1)||',\"epoch\":\"foreign\"}' WHERE key='small-tower:world-binding-v1'",
   "UPDATE meta SET value=substr(value,1,length(value)-1)||',\"source\":\"foreign\"}' WHERE key='small-tower:world-binding-v1'",
   "UPDATE telos_provider_receipts SET source='foreign' WHERE ledger_key='telos:tower-outcome:task'",
   "UPDATE telos_provider_receipts SET receipt='{}' WHERE ledger_key='telos:tower-outcome:task'",
   "UPDATE telos_provider_receipts SET ledger_key='foreign' WHERE ledger_key='telos:tower-outcome:task'",
   "UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.tower_revision',replace('" TEST_DIGEST "','a','z')) WHERE id='task'",
   "UPDATE policy_decisions SET state_pressure_json=substr(state_pressure_json,1,length(state_pressure_json)-1)||',\"tower_revision\":null}' WHERE id='task'",
   "UPDATE policy_decisions SET tick=99 WHERE id='task'",
   "UPDATE commitments SET created_tick=101 WHERE id='telos_tower_task'",
   "DELETE FROM events WHERE id='finish'",
   "UPDATE events SET source='foreign' WHERE id='finish'",
   "UPDATE events SET payload_json=json_object('text',json_extract(payload_json,'$.text'),'text','conflict') WHERE id='finish'",
   "UPDATE events SET payload_json=json_object('text',json_extract(payload_json,'$.text'),'text',NULL) WHERE id='finish'",
   "UPDATE events SET external=1 WHERE id='finish'",
   "UPDATE events SET tick=101 WHERE id='finish'",
   "UPDATE events SET kind='reported' WHERE id='finish'",
   "UPDATE events SET evidence_class='reported' WHERE id='finish'",
   "UPDATE events SET payload_json=json_object('text','other') WHERE id='finish'"};
  size_t i;
  int skew;
  check(tt_reconcile(db,"task_fail","action_failed","read","epoch","L5-" TEST_SUFFIX,"failed",TEST_FAILED,100)==0,
        "verified failure replay remains idempotent after restart");
  check_failure_reuse(db);
  for(i=0;i<sizeof changes/sizeof changes[0];i++){
   int writes;
   sql(db,"SAVEPOINT replay_event");
   sql(db,changes[i]);
   assert(sqlite3_changes(db)==1);
   writes=sqlite3_total_changes(db);
   check(tt_reconcile(db,"task","completed","read","epoch","L6-" TEST_SUFFIX,"actual",TEST_DONE,100)==-1,changes[i]);
   check(sqlite3_total_changes(db)==writes,"invalid cold replay performs no writes");
   sql(db,"ROLLBACK TO replay_event; RELEASE replay_event");
  }
  sql(db,"SAVEPOINT legacy_store;DROP TABLE main.telos_provider_receipts");
  check(tt_reconcile(db,"task","completed","read","epoch","L6-" TEST_SUFFIX,"actual",TEST_DONE,100)==0,
        "legacy replay remains idempotent without provider table");
  check(truth(db,"SELECT count(*)=0 FROM main.sqlite_master WHERE name='telos_provider_receipts'"),
        "legacy replay does not migrate schema");
  sql(db,"ROLLBACK TO legacy_store; RELEASE legacy_store");
  for(skew=-1;skew<=1;skew+=2){
   sql(db,"SAVEPOINT replay_clock");
   sql(db,skew<0?"UPDATE commitments SET updated_tick=99 WHERE id='telos_tower_task'":
                 "UPDATE commitments SET updated_tick=101 WHERE id='telos_tower_task'");
   check(sqlite3_changes(db)==1,"changed exactly one closed task clock");
   check(tt_reconcile(db,"task","completed","read","epoch","L6-" TEST_SUFFIX,"actual",TEST_DONE,100)==-1,
         skew<0?"cold replay rejects stale closure":"cold replay rejects future closure");
   sql(db,"ROLLBACK TO replay_clock; RELEASE replay_clock");
  }
  check(tt_reconcile(db,"task","completed","read","epoch","L6-" TEST_SUFFIX,"actual",TEST_DONE,100)==0,
        "cold replay accepts restored closure exactly once without new writes");
 }
 sql(db,"COMMIT");
 /* A blocked kitchen goal must wait for actual owned replenishment.
  * Cadence alone is insufficient, and removing the receipt restores deferral. */
 {
  CoOffer move={0};
  const char *lab="I am in my laboratory.";
  const char *cadence="{\"cadence_count\":1,\"cadence_elapsed\":100}";
  const char *shelf="I am in my kitchen and hearth. I can see Stores shelf. I can see Kettle. I can see that my tea is running low.";
  move.key="move_kitchen";
  sql(db,"UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.remembered_supply',json_object('cadence_count',0,'cadence_elapsed',0)) WHERE id='p4';"
         "UPDATE memories SET text='I am in my kitchen and hearth. I can see Stores shelf. I can see Kettle. I can see that my tea is running low.' WHERE id='o4';");
  scratch(db);
  check(cp_verified_outcomes(db,TEST_EPOCH,100,lab)&&cp_defer(db,TEST_EPOCH,100,lab,shelf,cadence,&move,1,2,"tea")==5,
        "elapsed cadence alone cannot reactivate blocked kitchen goal");
  episode(db,5,60,1);
  sql(db,"UPDATE policy_decisions SET selected_action='draw_water' WHERE id='p5';"
         "UPDATE memories SET text='I am in my garden path.' WHERE id='o5';"
         "UPDATE memories SET text='I drew a measured supply of water.' WHERE id='m5';"
         "UPDATE events SET payload_json=json_object('text','I drew a measured supply of water.') WHERE id='e5';"
         "UPDATE commitments SET outcome='I drew a measured supply of water.' WHERE id='telos_tower_p5';"
         "UPDATE meta SET value=json_set(value,'$.operation','draw_water') WHERE key='small-tower:native-verified-outcome:p5';");
  scratch(db);
  check(cp_verified_outcomes(db,TEST_EPOCH,100,lab)&&cp_defer(db,TEST_EPOCH,100,lab,shelf,cadence,&move,1,2,"tea")==0,
        "verified replenishment reactivates eligible blocked kitchen goal");
  sql(db,"UPDATE memories SET active=0 WHERE id='m5'");scratch(db);
  check(cp_verified_outcomes(db,TEST_EPOCH,100,lab)&&cp_defer(db,TEST_EPOCH,100,lab,shelf,cadence,&move,1,2,"tea")==5,
        "replenishment lesion restores deferral");
  sql(db,"UPDATE memories SET active=1 WHERE id='m5'");scratch(db);
  check(cp_verified_outcomes(db,TEST_EPOCH,100,lab)&&cp_defer(db,TEST_EPOCH,100,lab,shelf,cadence,&move,1,2,"tea")==0,
        "replenishment restoration recovers reactivation");
  sql(db,"UPDATE meta SET value=json_set(value,'$.event_id','wrong') WHERE key='small-tower:native-verified-outcome:p5'");scratch(db);
  check(!cp_verified_outcomes(db,TEST_EPOCH,100,lab),"receipt event mismatch fails closed");
 }
 assert(sqlite3_close(db)==SQLITE_OK);remove(argv[1]);printf("%u native checks passed\n",checks);return 0;
}
