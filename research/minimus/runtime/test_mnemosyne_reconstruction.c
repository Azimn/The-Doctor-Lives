/* Controlled native integration of actual history acquisition, ownership,
 * selected P4 candidate and thought persistence. No external provider claim. */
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
static void fixture(sqlite3 *db){Boundary b={0};char *statement;
 sql(db,"CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);CREATE TABLE memories(id TEXT PRIMARY KEY,text TEXT,source TEXT,kind TEXT,evidence_class TEXT,external INTEGER,source_event_id TEXT,confidence REAL,authored INTEGER,base_salience REAL,tags_json TEXT,active INTEGER,created_tick INTEGER,updated_tick INTEGER,rehearsal_count INTEGER,last_rehearsed_tick INTEGER);CREATE TABLE events(id TEXT PRIMARY KEY,source TEXT,kind TEXT,evidence_class TEXT,external INTEGER,payload_json TEXT);CREATE TABLE conflict_resolutions(id TEXT,conflict_key TEXT,created_at TEXT,winner_memory_id TEXT,candidate_memory_ids_json TEXT);CREATE TABLE memory_classifications(memory_id TEXT PRIMARY KEY,autobiographical_class TEXT,material_category TEXT);CREATE TABLE policy_decisions(id TEXT PRIMARY KEY,tick INTEGER,created_at TEXT,trigger TEXT,selected_action TEXT,base_action_scores_json TEXT,state_pressure_json TEXT,action_scores_json TEXT,candidate_record_ids_json TEXT,selected_record_ids_json TEXT,neural_tick INTEGER,neural_checkpoint_sha256 TEXT,policy_version TEXT);CREATE TABLE thoughts(id TEXT PRIMARY KEY,tick INTEGER,text TEXT,trigger TEXT,generated_by TEXT,source_record_ids_json TEXT,action_tendencies_json TEXT);INSERT INTO meta VALUES('state_version','0'),('" HEAD "','{\"sequence\":0,\"sha256\":null}'),('ipseity:laboratory-ownership-required:v1','1');");
 statement=sqlite3_mprintf("INSERT INTO events VALUES('e','fixture','observation','lived_runtime_memory',0,json_object('text',%Q));INSERT INTO memories VALUES('m',%Q,'fixture','observation','lived_runtime_memory',0,'e',.9,0,.6,'[]',1,1,1,0,NULL);INSERT INTO memory_classifications VALUES('m','lived_runtime_memory',NULL);",RAW,RAW);assert(statement);sql(db,statement);sqlite3_free(statement);
 sql(db,"BEGIN IMMEDIATE");assert(get(db,HEAD,&b.head)==SQLITE_OK);b.world=sqlite3_mprintf("fixture-world");check(co_sensory_history(db,&b,(const unsigned char*)RAW,strlen(RAW),1,"e","m"),"production source-acquisition history admitted");sqlite3_free(b.head);sqlite3_free(b.world);sql(db,"COMMIT");
}
int main(int argc,char **argv){sqlite3 *db=NULL;char *base,*intact,*restored,*thought,*original,*s,*finger=NULL;uint32_t common,count;const char *parts[8];size_t lengths[8];Current c={0};Boundary b={0};HearingTime stamp={0};void *fp;assert(argc==2);assert(sqlite3_open(argv[1],&db)==SQLITE_OK);assert(sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);fixture(db);late_selection(db);contextual_attention(db);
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
 check(rt11_persist_thought(db,&c,&b,2,"fixture","p","t",intact,thought,&stamp,1,co_append_entry),"production thought persists policy receipt, rehearsal, and conscious history");
 check(truth(db,"SELECT count(*)=1 FROM thoughts WHERE id='t' AND json_extract(source_record_ids_json,'$[0]')='m' AND instr(text,'brass telescope')>0"),"thought traces to selected record");
 check(truth(db,"SELECT json_extract(state_pressure_json,'$.mnemosyne_p4.world_fact_created')=0 FROM policy_decisions WHERE id='p'"),"policy stores non-world-fact receipt");
 check(truth(db,"SELECT rehearsal_count=1 AND last_rehearsed_tick=2 FROM memories WHERE id='m'"),"selected canonical trace rehearsed once");
 check(co_memory_fingerprint(db,"m",c.hash)&&!strcmp(c.hash,finger),"reconstruction and rehearsal do not rewrite protected evidence");
 sql(db,"ROLLBACK");check(truth(db,"SELECT count(*)=0 FROM thoughts")&&truth(db,"SELECT rehearsal_count=0 FROM memories WHERE id='m'"),"transaction rollback removes thought and rehearsal together");
 sql(db,"BEGIN IMMEDIATE");scope(db);restored=project(db,SEL,"brass telescope",1);check(!strcmp(restored,intact),"rollback replay reproduces exact candidate");
 check(rt11_persist_thought(db,&c,&b,2,"fixture","p","t",restored,thought,&stamp,1,co_append_entry),"retry persists same occurrence");sql(db,"COMMIT");sqlite3_free(restored);assert(sqlite3_close(db)==SQLITE_OK);db=NULL;assert(sqlite3_open(argv[1],&db)==SQLITE_OK);assert(sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);
 check(truth(db,"SELECT count(*)=1 FROM thoughts")&&truth(db,"SELECT rehearsal_count=1 FROM memories WHERE id='m'"),"restart preserves one persisted thought and rehearsal");
 sql(db,"BEGIN IMMEDIATE");scope(db);check(!rt11_persist_thought(db,&c,&b,2,"fixture","p","t",intact,thought,&stamp,1,co_append_entry),"duplicate thought occurrence refused");sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE memories SET active=0 WHERE id='m';");scope(db);s=project(db,SEL,"brass telescope",1);check(!strcmp(s,SEL),"inactive memory cannot reconstruct");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE memories SET text='I fabricated a source.' WHERE id='m';");scope(db);s=project(db,SEL,"fabricated",1);check(!strcmp(s,SEL),"tampered protected evidence cannot reconstruct");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE events SET payload_json='{\"text\":\"I altered the event.\"}' WHERE id='e';");scope(db);s=project(db,SEL,"brass",1);check(!strcmp(s,SEL),"mismatched event cannot reconstruct");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE memories SET evidence_class='dreamed_not_lived',external=1 WHERE id='m';");scope(db);s=project(db,SEL,"brass",1);check(!strcmp(s,SEL),"dream is not reconstructed as lived experience");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;UPDATE memories SET evidence_class='external_statement',external=1 WHERE id='m';");scope(db);s=project(db,SEL,"brass",1);check(!strcmp(s,SEL),"testimony is not reconstructed as lived experience");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE;INSERT INTO memories SELECT 'winner',text,source,kind,evidence_class,external,source_event_id,confidence,authored,base_salience,tags_json,active,created_tick,updated_tick,rehearsal_count,last_rehearsed_tick FROM memories WHERE id='m';INSERT INTO conflict_resolutions VALUES('c','family','now','winner','[\"m\",\"winner\"]');");scope(db);s=project(db,SEL,"brass",1);check(!strcmp(s,SEL),"suppressed conflict candidate cannot reconstruct");sqlite3_free(s);sql(db,"ROLLBACK");
 sql(db,"BEGIN IMMEDIATE");fp=minimus_fp_new();check(fp!=NULL&&minimus_fp_subject_v2(fp,(const unsigned char*)thought,strlen(thought),0)==1,"actual candidate thought passes first-person gate");minimus_fp_free(fp);sql(db,"ROLLBACK");
 sqlite3_free(base);sqlite3_free(intact);sqlite3_free(thought);sqlite3_free(original);sqlite3_free(finger);assert(sqlite3_close(db)==SQLITE_OK);printf("%u native Mnemosyne integration checks passed\n",checks);return 0;}
