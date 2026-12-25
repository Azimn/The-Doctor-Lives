#define MINIMUS_CLI_ENTRY minimus_production_main
#include "lifecycle.c"
#include <assert.h>
static void run_sql(sqlite3 *db,const char *s){char *error=NULL;if(sqlite3_exec(db,s,NULL,NULL,&error)!=SQLITE_OK){fprintf(stderr,"%s\n",error);exit(1);}}
#define SRC "virtual-world:small-tower:epoch:observation:abc"
#define OBS "virtual-world:small-tower:epoch:observation:def"
#define LINE "I heard Rosa Brandl say, “Coal by weight, Doctor. The old account needs no ceremony.”"
static void speech(sqlite3 *db,const char *text){
 char hash[65],request[71],*sql;size_t o,len,n=strlen(text);MdMove m[MD_MAX_MOVES];
 hex_digest((const unsigned char*)text,n,hash);assert(sensory_request(SRC,request));
 assert(md_tower_speech_bounds("Rosa Brandl",(const unsigned char*)text,n,&o,&len)==2);
 int count=md_segment(text+o,len,m);assert(count==2);
 sql=sqlite3_mprintf("INSERT INTO memories VALUES('m','e','%q',15,'social',1,0,'lived_runtime_memory','%q','[]');"
 "INSERT INTO events VALUES('e','%q',15,'social',0,'lived_runtime_memory',json_object('text','%q','actor','Rosa Brandl'));"
 "INSERT INTO meta VALUES('expression:heard-moves:m',json_object('event_id','e','memory_id','m','source','%q','actor','Rosa Brandl','tick',15,'status','segmented','authority','lexical_only','content_sha256','%q','spans',json_array(json_object('offset',%d,'length',%d,'flags',%d),json_object('offset',%d,'length',%d,'flags',%d))));"
 "INSERT INTO minimus_native_requests VALUES('%q',14,15);"
 "INSERT INTO rt10_memory_owned VALUES('m');INSERT INTO rt10_allowed VALUES('m');",SRC,text,SRC,text,SRC,hash,(int)(o+m[0].offset),(int)m[0].length,(int)m[0].flags,(int)(o+m[1].offset),(int)m[1].length,(int)m[1].flags,request);
 run_sql(db,sql);sqlite3_free(sql);
}
static void trial(const char *label,const char *line,const char *change,int expected){
 sqlite3 *db=NULL;char *mem=NULL;
 assert(sqlite3_open(":memory:",&db)==SQLITE_OK);
 run_sql(db,"CREATE TABLE memories(id,source_event_id,source,created_tick,kind,active,external,evidence_class,text,tags_json);"
 "CREATE TABLE events(id,source,tick,kind,external,evidence_class,payload_json);CREATE TABLE meta(key,value);"
 "CREATE TABLE policy_decisions(id,tick,trigger,selected_action,state_pressure_json);CREATE TABLE emissions(delivery_key,state,before_tick,sink_id,content,content_sha256,before_neural_tick);"
 "CREATE TABLE minimus_native_requests(id,prior_tick,final_tick);CREATE TEMP TABLE rt10_memory_owned(id);CREATE TEMP TABLE rt10_allowed(id);"
 "INSERT INTO memories VALUES('pobs','ep','" OBS "',20,'virtual_world_observation',1,0,'lived_runtime_memory','I see Rosa Brandl here with me.','[]');"
 "INSERT INTO events VALUES('ep','" OBS "',20,'virtual_world_observation',0,'lived_runtime_memory',json_object('text','I see Rosa Brandl here with me.'));"
 "INSERT INTO policy_decisions VALUES('p',20,'native_situated_source_choice','converse',json_object('observation_memory_id','pobs','offer_appraisals',json_object('converse',json_object('text','I could speak with Rosa Brandl.'))));"
 "INSERT INTO rt10_memory_owned VALUES('pobs');INSERT INTO rt10_allowed VALUES('pobs');");
 speech(db,line);run_sql(db,change);
 assert(co_declaration_ack(db,"p","epoch",20,12,&mem));printf("%s: %s\n",label,mem?"admitted":"withheld");
 assert((mem!=NULL)==expected);if(mem)assert(!strcmp(mem,"m"));
 sqlite3_free(mem);sqlite3_close(db);
}
static void closure(const char *label,const char *change,int expected){
 sqlite3 *db=NULL;char *mem=NULL,*sql;const char *ack="You have made your terms plain. Coal by weight, and no ceremony.";
 assert(sqlite3_open(":memory:",&db)==SQLITE_OK);
 run_sql(db,"CREATE TABLE memories(id,source_event_id,source,created_tick,kind,active,external,evidence_class,text,tags_json);"
 "CREATE TABLE events(id,source,tick,kind,external,evidence_class,payload_json);CREATE TABLE meta(key,value);"
 "CREATE TABLE policy_decisions(id,tick,trigger,selected_action,state_pressure_json);CREATE TABLE emissions(delivery_key,state,before_tick,sink_id,content,content_sha256,before_neural_tick);"
 "CREATE TABLE minimus_native_requests(id,prior_tick,final_tick);CREATE TEMP TABLE rt10_memory_owned(id);CREATE TEMP TABLE rt10_allowed(id);"
 "INSERT INTO memories VALUES('pobs','ep','" OBS "',20,'virtual_world_observation',1,0,'lived_runtime_memory','I see Rosa Brandl here with me.','[]');"
 "INSERT INTO events VALUES('ep','" OBS "',20,'virtual_world_observation',0,'lived_runtime_memory',json_object('text','I see Rosa Brandl here with me.'));"
 "INSERT INTO policy_decisions VALUES('p',20,'native_situated_source_choice','converse',json_object('observation_memory_id','pobs','offer_appraisals',json_object('converse',json_object('text','I could speak with Rosa Brandl.'))));"
 "INSERT INTO rt10_memory_owned VALUES('pobs');INSERT INTO rt10_allowed VALUES('pobs');");
 speech(db,LINE);
 sql=sqlite3_mprintf("INSERT INTO memories VALUES('old','oe','virtual-world:small-tower:epoch:observation:old',10,'social',1,0,'lived_runtime_memory','%q','[]');"
 "INSERT INTO events VALUES('oe','virtual-world:small-tower:epoch:observation:old',10,'social',0,'lived_runtime_memory',json_object('text','%q','actor','Rosa Brandl'));"
 "INSERT INTO rt10_memory_owned VALUES('old'),('heard');INSERT INTO rt10_allowed VALUES('old');"
 "INSERT INTO emissions VALUES('tower-conversation:prior','acknowledged',12,'local-written-transcript','%q','digest',100);"
 "INSERT INTO meta VALUES('expression:tower-intent:prior',json_object('intent','declaration_ack','status','resolved','content_sha256','digest','delivery_key','tower-conversation:prior','declaration_memory_id','old'));"
 "INSERT INTO minimus_native_requests VALUES('tower-expression:prior',100,101);"
 "INSERT INTO memories VALUES('heard','he','local-emission:tower-conversation:prior',13,'confirmed_written_utterance',1,0,'lived_runtime_memory','%q%q%q','[]');"
 "INSERT INTO events VALUES('he','local-emission:tower-conversation:prior',13,'confirmed_written_utterance',0,'lived_runtime_memory',json_object('text','%q%q%q'));",LINE,LINE,ack,hearing_prefix,ack,hearing_end,hearing_prefix,ack,hearing_end);
 run_sql(db,sql);sqlite3_free(sql);run_sql(db,change);
 assert(co_declaration_close(db,"p","epoch",20,13,&mem));
 printf("%s: %s\n",label,mem?"admitted":"withheld");
 assert((mem!=NULL)==expected);if(mem)assert(!strcmp(mem,"m"));
 sqlite3_free(mem);sqlite3_close(db);
}
int main(void){
 trial("exact witnessed declaration",LINE,"",1);
 trial("unrelated declaration","I heard Rosa Brandl say, “The roses are yellow. The account is closed.”","",0);
 trial("question","I heard Rosa Brandl say, “Coal by weight, Doctor? The old account needs no ceremony.”","",0);
 trial("wrong recipient",LINE,"UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'$.offer_appraisals.converse.text','I could speak with Henry Frankenstein.');",0);
 trial("absent speaker",LINE,"UPDATE memories SET text='I see Henry Frankenstein here with me.' WHERE id='pobs';UPDATE events SET payload_json=json_object('text','I see Henry Frankenstein here with me.') WHERE id='ep';",0);
 trial("not owned",LINE,"DELETE FROM rt10_memory_owned WHERE id='m';",0);
 trial("conflict loser",LINE,"DELETE FROM rt10_allowed WHERE id='m';",0);
 trial("private",LINE,"UPDATE memories SET tags_json='[\"protected\"]' WHERE id='m';",0);
 trial("stale",LINE,"UPDATE memories SET created_tick=10 WHERE id='m';UPDATE events SET tick=10 WHERE id='e';UPDATE meta SET value=json_set(value,'$.tick',10);",0);
 trial("unsealed source",LINE,"DELETE FROM minimus_native_requests;",0);
 trial("tampered lexical digest",LINE,"UPDATE meta SET value=json_set(value,'$.content_sha256','wrong');",0);
 trial("tampered span",LINE,"UPDATE meta SET value=json_set(value,'$.spans[1].length',2);",0);
 trial("different source",LINE,"UPDATE memories SET source='virtual-world:small-tower:other:observation:abc' WHERE id='m';",0);
 trial("already acknowledged",LINE,"INSERT INTO emissions(delivery_key,state,before_tick) VALUES('prior','acknowledged',14);INSERT INTO meta VALUES('expression:tower-intent:prior',json_object('intent','declaration_ack','status','resolved','delivery_key','prior','declaration_memory_id','m'));",0);
 trial("newer speech supersedes",LINE,"INSERT INTO memories VALUES('new','new-e','virtual-world:small-tower:epoch:observation:new',17,'social',1,0,'lived_runtime_memory','I hear Henry say: Another subject.','[]');INSERT INTO events VALUES('new-e','virtual-world:small-tower:epoch:observation:new',17,'social',0,'lived_runtime_memory',json_object('text','I hear Henry say: Another subject.','actor','Henry'));INSERT INTO meta VALUES('expression:heard-moves:new','{}');",0);
 puts("15 native declaration admission checks passed");
 closure("exact repeated statement after verified acknowledgment","",1);
 closure("not delivered","UPDATE emissions SET state='prepared';",0);
 closure("not same speaker","UPDATE events SET payload_json=json_set(payload_json,'$.actor','Henry Frankenstein') WHERE id='oe';",0);
 closure("different prior topic","UPDATE memories SET text='Different subject' WHERE id='old';UPDATE events SET payload_json=json_set(payload_json,'$.text','Different subject') WHERE id='oe';",0);
 closure("missing prior self hearing","DELETE FROM rt10_memory_owned WHERE id='heard';",0);
 closure("missing prior receipt","DELETE FROM minimus_native_requests WHERE id='tower-expression:prior';",0);
 closure("closed intent","UPDATE meta SET value=json_set(value,'$.intent','declaration_close') WHERE key='expression:tower-intent:prior';",0);
 closure("private previous statement","UPDATE memories SET tags_json='[\"protected\"]' WHERE id='old';",0);
 closure("stale prior delivery","UPDATE emissions SET before_tick=1;",0);
 closure("current source not owned","DELETE FROM rt10_memory_owned WHERE id='m';",0);
 closure("current source unrelated","UPDATE memories SET text='Another subject.' WHERE id='m';",0);
 puts("11 native closure admission checks passed");return 0;
}
