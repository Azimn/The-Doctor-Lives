"""Compile actual reply helper and intention validator against synthetic SQLite
rows. This is not an authenticated host or full-brain test."""
import argparse, pathlib, subprocess, tempfile
P = r'''
#include <sqlite3.h>
#include <openssl/sha.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <stdint.h>
#include <assert.h>
typedef struct {char digest[65];int64_t tick,neural_tick;} min_receipt;
#define TEXT(i,v) (sqlite3_bind_text(q,(i),(v),-1,SQLITE_TRANSIENT)==SQLITE_OK)
#define INT(i,v) (sqlite3_bind_int64(q,(i),(v))==SQLITE_OK)
static const char *col_text(sqlite3_stmt *q,int n){return (const char*)sqlite3_column_text(q,n);}
static int eq(sqlite3_stmt *q,int n,const char *v){const char *s=col_text(q,n);return s&&v&&!strcmp(s,v);}
static void hex_digest(const unsigned char *s,size_t n,char out[65]){unsigned char h[32];size_t i;SHA256(s,n,h);for(i=0;i<32;i++)sprintf(out+i*2,"%02x",h[i]);}
'''
S = r'''
static int passed,total;
static void check(const char *label,int ok){total++;passed+=!!ok;printf("%s: %s\n",label,ok?"PASS":"FAIL");}
static void sql(sqlite3 *db,const char *s){char *err=NULL;if(sqlite3_exec(db,s,NULL,NULL,&err)!=SQLITE_OK){fprintf(stderr,"%s\n",err);sqlite3_free(err);abort();}}
static int yes(sqlite3 *db,const char *s){sqlite3_stmt *q=NULL;int result;assert(sqlite3_prepare_v2(db,s,-1,&q,NULL)==SQLITE_OK);assert(sqlite3_step(q)==SQLITE_ROW);result=sqlite3_column_int(q,0);sqlite3_finalize(q);return result;}
static sqlite3 *fixture(const char *file,min_receipt *r){
 sqlite3 *db=NULL;char *s;assert(sqlite3_open(file,&db)==SQLITE_OK);
 sql(db,"CREATE TABLE meta(key TEXT PRIMARY KEY,value);CREATE TABLE emissions(delivery_key TEXT PRIMARY KEY,content,content_sha256,state);CREATE TABLE memories(id TEXT PRIMARY KEY,source_event_id,source,created_tick,kind,active,external,evidence_class,text,tags_json);CREATE TABLE events(id TEXT PRIMARY KEY,source,tick,kind,external,evidence_class,payload_json);CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);"
 "INSERT INTO meta VALUES('expression:event-intent:r','{\"event_id\":\"r\",\"actor\":\"Rosa\",\"memory_id\":\"mr\",\"content_sha256\":\"rhash\",\"intent\":\"consider_reply\",\"status\":\"unresolved\"}');"
 "INSERT INTO meta VALUES('expression:event-intent:h','{\"event_id\":\"h\",\"actor\":\"Henry\",\"memory_id\":\"mh\",\"content_sha256\":\"hhash\",\"intent\":\"consider_reply\",\"status\":\"unresolved\"}');");
 r->tick=10;r->neural_tick=8;hex_digest((const unsigned char*)"Good day.",9,r->digest);
 s=sqlite3_mprintf("INSERT INTO emissions VALUES('k','Good day.','%q','prepared');INSERT INTO meta VALUES('expression:tower-intent:p',json_object('intent','greeting','lifecycle_version',1,'status','prepared','delivery_key','k','content_sha256','%q','prepared_tick',10,'prepared_neural_tick',8,'reply_candidate',json_object('event_id','r','actor','Rosa','memory_id','mr','content_sha256','rhash')));",r->digest,r->digest);sql(db,s);sqlite3_free(s);return db;
}
static int ack(sqlite3 *db,min_receipt *r,int state,const char *m,const char *e,int commit){int ok;sql(db,"BEGIN");ok=co_expression_intention(db,"p","k",r,state,m,e);sql(db,ok&&commit?"COMMIT":"ROLLBACK");return ok;}
static void realize(sqlite3 *db,min_receipt *r){
#ifdef CANDIDATE
 sql(db,"BEGIN");assert(co_reply_realize(db,"p","k"));sql(db,"COMMIT");hex_digest((const unsigned char*)co_reply_uncertainty_text,strlen(co_reply_uncertainty_text),r->digest);
#else
 (void)db;(void)r;
#endif
}
#define ROSA "SELECT json_extract(value,'$.status')='responded' FROM meta WHERE key='expression:event-intent:r'"
#define HENRY "SELECT json_extract(value,'$.status')='unresolved' AND json_extract(value,'$.actor')='Henry' FROM meta WHERE key='expression:event-intent:h'"
#ifdef CANDIDATE
/* Actual source-bound query and realization controls, not a mocked answer. */
static void tired_fixture(sqlite3 *db){
 sql(db,"UPDATE meta SET value=json_set(value,'$.observation_memory_id','obs') WHERE key='expression:tower-intent:p';"
 "UPDATE meta SET value=json_set(value,'$.question_spans',json('[{\"flags\":1}]')) WHERE key='expression:event-intent:r';"
 "INSERT INTO memories VALUES('mr','er','src-r',4,'social',1,0,'lived_runtime_memory','I hear Rosa say: Are you tired?','[]');"
 "INSERT INTO memories VALUES('obs','eo','src-o',10,'virtual_world_observation',1,0,'lived_runtime_memory','I feel worn out','[]');"
 "INSERT INTO events VALUES('eo','src-o',10,'virtual_world_observation',0,'lived_runtime_memory','{\"text\":\"I feel worn out\"}');"
 "INSERT INTO rt10_memory_owned VALUES('mr'),('obs');");
}
static void grounded_case(const char *label,const char *change,int expected){
 min_receipt r;sqlite3 *db=fixture(":memory:",&r);
 tired_fixture(db);if(change)sql(db,change);
 sql(db,"BEGIN");assert(co_reply_realize(db,"p","k"));sql(db,"COMMIT");
 check(label,yes(db,expected==3?"SELECT content='No, I am not tired.' FROM emissions":expected==2?"SELECT content='Yes, I am hungry.' FROM emissions":expected?"SELECT content='Yes, I am tired.' FROM emissions":"SELECT content='I heard your question, but I cannot give you a reliable answer.' FROM emissions"));
 if(expected){
  sqlite3_stmt *q=NULL;
  assert(sqlite3_prepare_v2(db,"SELECT content_sha256 FROM emissions",-1,&q,NULL)==SQLITE_OK&&sqlite3_step(q)==SQLITE_ROW);
  memcpy(r.digest,col_text(q,0),65);sqlite3_finalize(q);
  check("reply ACK resolves only Rosa (condition case)",ack(db,&r,1,"self-m","self-e",1)&&yes(db,ROSA)&&yes(db,HENRY));
  check("reply ACK replay (condition case)",ack(db,&r,3,"self-m","self-e",1)&&yes(db,ROSA)&&yes(db,HENRY));
  check("grounded condition establishes an answer",yes(db,"SELECT json_extract(value,'$.answer_outcome')='established' FROM meta WHERE key='expression:event-intent:r'"));
 }
 sqlite3_close(db);
}
#endif
int main(int argc,char **argv){
 sqlite3 *db;min_receipt r;assert(argc==2);db=fixture(argv[1],&r);
 realize(db,&r);
 check("reply replaces generic greeting",yes(db,"SELECT content='I heard your question, but I cannot give you a reliable answer.' FROM emissions WHERE delivery_key='k'"));
 check("preview leaves both pending",ack(db,&r,1,NULL,NULL,1)&&!yes(db,ROSA)&&yes(db,HENRY));
 check("rollback leaves both pending",ack(db,&r,1,"self-m","self-e",0)&&!yes(db,ROSA)&&yes(db,HENRY));
 sql(db,"UPDATE meta SET value=json_set(value,'$.actor','Henry') WHERE key='expression:event-intent:r'");
 check("actor mismatch refused",!ack(db,&r,1,NULL,NULL,1));
 sql(db,"UPDATE meta SET value=json_set(value,'$.actor','Rosa','$.status','superseded') WHERE key='expression:event-intent:r'");
 check("superseded question refused",!ack(db,&r,1,NULL,NULL,1));
 sql(db,"UPDATE meta SET value=json_set(value,'$.status','unresolved','$.intent','defer') WHERE key='expression:event-intent:r'");
 check("deferred question refused",!ack(db,&r,1,NULL,NULL,1));
 sql(db,"UPDATE meta SET value=json_set(value,'$.intent','consider_reply') WHERE key='expression:event-intent:r'");
 check("ACK resolves only Rosa",ack(db,&r,1,"self-m","self-e",1)&&yes(db,ROSA)&&yes(db,HENRY));
 check("resolution links exact self hearing",yes(db,"SELECT json_extract(value,'$.reply_memory_id')='self-m' AND json_extract(value,'$.reply_event_id')='self-e' AND json_extract(value,'$.reply_delivery_key')='k' AND json_extract(value,'$.resolved_tick')=11 FROM meta WHERE key='expression:event-intent:r'"));
 sqlite3_close(db);assert(sqlite3_open(argv[1],&db)==SQLITE_OK);
 check("cold acknowledged replay",ack(db,&r,3,"self-m","self-e",1)&&yes(db,ROSA)&&yes(db,HENRY));
 check("second prepared ACK refused",!ack(db,&r,1,"self-m","self-e",1));
#ifdef CANDIDATE
 check("uncertainty did not establish an answer",yes(db,"SELECT json_extract(value,'$.answer_outcome')='not_established' FROM meta WHERE key='expression:event-intent:r'"));
 sql(db,"UPDATE meta SET value=json_set(value,'$.answer_outcome','established') WHERE key='expression:event-intent:r'");
 check("upgraded uncertainty does not replay as fact",!ack(db,&r,3,"self-m","self-e",1));
 sql(db,"UPDATE meta SET value=json_remove(value,'$.answer_outcome') WHERE key='expression:event-intent:r'");
 check("new receipt missing disposition rejected",!ack(db,&r,3,"self-m","self-e",1));
 sql(db,"UPDATE meta SET value=json_set(value,'$.answer_outcome','not_established') WHERE key='expression:event-intent:r'");
 sql(db,"UPDATE meta SET value=json_set(value,'$.reply_outcome_version',99) WHERE key='expression:tower-intent:p'");
 check("unknown disposition version rejected",!ack(db,&r,3,"self-m","self-e",1));
 sql(db,"UPDATE meta SET value=json_set(value,'$.reply_outcome_version',1) WHERE key='expression:tower-intent:p'");
 check("correct disposition remains replayable",ack(db,&r,3,"self-m","self-e",1));
#endif
 sql(db,"UPDATE meta SET value=json_set(value,'$.reply_event_id','wrong') WHERE key='expression:event-intent:r'");
 check("mismatched historical receipt refused",!ack(db,&r,3,"self-m","self-e",1));
 sqlite3_close(db);
 db=fixture(":memory:",&r);
 check("old greeting candidate never consumes incoming question",ack(db,&r,1,"self-m","self-e",1)&&!yes(db,ROSA)&&yes(db,HENRY));
 sqlite3_close(db);
#ifdef CANDIDATE
 grounded_case("known current fatigue",NULL,1);
 grounded_case("fatigue boundary 1","UPDATE memories SET text='I am in my laboratory. I feel worn out. I see Rosa.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I am in my laboratory. I feel worn out. I see Rosa.') WHERE id='eo'",1);
 grounded_case("original provider severe exhaustion","UPDATE memories SET text='I am in my laboratory. I feel worn out and find it hard to concentrate.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I am in my laboratory. I feel worn out and find it hard to concentrate.') WHERE id='eo'",1);
 grounded_case("original provider quoted severe exhaustion","UPDATE memories SET text='Rosa said: I feel worn out and find it hard to concentrate.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','Rosa said: I feel worn out and find it hard to concentrate.') WHERE id='eo'",0);
 grounded_case("original provider exhaustion conflict","UPDATE memories SET text='I feel worn out and find it hard to concentrate. I am not tired.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I feel worn out and find it hard to concentrate. I am not tired.') WHERE id='eo'",0);
 grounded_case("fatigue boundary 2","UPDATE memories SET text='Rosa said: I feel worn out.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','Rosa said: I feel worn out.') WHERE id='eo'",0);
 grounded_case("fatigue boundary 3","UPDATE memories SET text='I feel worn out only in my dreams.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I feel worn out only in my dreams.') WHERE id='eo'",0);
 grounded_case("fatigue boundary 4","UPDATE memories SET text='I recall the phrase I am getting tired.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I recall the phrase I am getting tired.') WHERE id='eo'",0);
 grounded_case("hunger","UPDATE memories SET text='I hear Rosa say: Are you hungry?' WHERE id='mr';UPDATE memories SET text='I am painfully hungry.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I am painfully hungry.') WHERE id='eo'",2);
 grounded_case("appetite paraphrase","UPDATE memories SET text='I hear Rosa say: Do you need food?' WHERE id='mr';UPDATE memories SET text='I could do with something to eat.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I could do with something to eat.') WHERE id='eo'",2);
 grounded_case("combined room and hunger observation","UPDATE memories SET text='I hear Rosa say: Are you hungry?' WHERE id='mr';UPDATE memories SET text='I am in my laboratory. I am painfully hungry. I see Rosa Brandl.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I am in my laboratory. I am painfully hungry. I see Rosa Brandl.') WHERE id='eo'",2);
 grounded_case("combined room and appetite observation","UPDATE memories SET text='I hear Rosa say: Do you need food?' WHERE id='mr';UPDATE memories SET text='I am in my laboratory. I could do with something to eat.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I am in my laboratory. I could do with something to eat.') WHERE id='eo'",2);
 grounded_case("embedded appetite claim","UPDATE memories SET text='I hear Rosa say: Are you hungry?' WHERE id='mr';UPDATE memories SET text='I recall the phrase I am painfully hungry. It was not my experience.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I recall the phrase I am painfully hungry. It was not my experience.') WHERE id='eo'",0);
 grounded_case("explicit absence of fatigue","UPDATE memories SET text='I am in my laboratory. I am not tired.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I am in my laboratory. I am not tired.') WHERE id='eo'",3);
 grounded_case("fatigue contradiction","UPDATE memories SET text='I hear Rosa say: Are you tired?' WHERE id='mr';UPDATE memories SET text='I feel worn out. I am not tired.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I feel worn out. I am not tired.') WHERE id='eo'",0);
 grounded_case("hunger contradiction","UPDATE memories SET text='I hear Rosa say: Are you hungry?' WHERE id='mr';UPDATE memories SET text='I am painfully hungry. I am not hungry.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I am painfully hungry. I am not hungry.') WHERE id='eo'",0);
 grounded_case("independent negation","UPDATE memories SET text='I hear Rosa say: Are you tired?' WHERE id='mr';UPDATE memories SET text='I feel worn out. I am not hungry.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I feel worn out. I am not hungry.') WHERE id='eo'",1);
 grounded_case("wrong condition","UPDATE memories SET text='I hear Rosa say: Are you hungry?' WHERE id='mr';UPDATE memories SET text='I feel worn out' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I feel worn out') WHERE id='eo'",0);
 grounded_case("hunger alone is not fatigue","UPDATE memories SET text='I hear Rosa say: Are you tired?' WHERE id='mr';UPDATE memories SET text='I am painfully hungry.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I am painfully hungry.') WHERE id='eo'",0);
 grounded_case("reported appetite","UPDATE memories SET text='I hear Rosa say: Are you hungry?' WHERE id='mr';UPDATE memories SET text='Rosa said: I am painfully hungry.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','Rosa said: I am painfully hungry.') WHERE id='eo'",0);
 grounded_case("different speaker","UPDATE memories SET text='I hear Rosa say: Henry asks: Are you hungry?' WHERE id='mr';UPDATE memories SET text='I am painfully hungry.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I am painfully hungry.') WHERE id='eo'",0);
 grounded_case("fatigue paraphrase","UPDATE memories SET text='I hear Rosa say: Are you worn out?' WHERE id='mr';UPDATE memories SET text='I am getting tired.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I am getting tired.') WHERE id='eo'",1);
 grounded_case("other question","UPDATE memories SET text='I hear Rosa say: Is the flask sealed?' WHERE id='mr'",0);
 grounded_case("no fatigue evidence","UPDATE memories SET text='I feel well.' WHERE id='obs';UPDATE events SET payload_json=json_object('text','I feel well.') WHERE id='eo'",0);
 grounded_case("stale observation","UPDATE memories SET created_tick=9 WHERE id='obs';UPDATE events SET tick=9 WHERE id='eo'",0);
 grounded_case("unowned observation","DELETE FROM rt10_memory_owned WHERE id='obs'",0);
 grounded_case("unowned question","DELETE FROM rt10_memory_owned WHERE id='mr'",0);
 grounded_case("protected observation","UPDATE memories SET tags_json='[\"private_only\"]' WHERE id='obs'",0);
 grounded_case("quoted question","UPDATE meta SET value=json_set(value,'$.question_spans[0].flags',3) WHERE key='expression:event-intent:r'",0);
 grounded_case("contradictory event text","UPDATE events SET payload_json=json_object('text','I feel well.') WHERE id='eo'",0);
 grounded_case("dream not bodily observation","UPDATE memories SET kind='dream' WHERE id='obs';UPDATE events SET kind='dream' WHERE id='eo'",0);
 {
  min_receipt rr;sqlite3 *cx=fixture(":memory:",&rr);char *update;
  hex_digest((const unsigned char*)co_reply_clarification_text,strlen(co_reply_clarification_text),rr.digest);
  update=sqlite3_mprintf("UPDATE meta SET value=json_set(value,'$.intent','agreement_clarification_reply','$.reply_condition',0,'$.reply_outcome_version',1,'$.content_sha256','%q') WHERE key='expression:tower-intent:p';UPDATE emissions SET content='%q',content_sha256='%q' WHERE delivery_key='k'",rr.digest,co_reply_clarification_text,rr.digest);
  sql(cx,update);sqlite3_free(update);
  sql(cx,"UPDATE meta SET value=json_remove(value,'$.reply_outcome_version') WHERE key='expression:tower-intent:p'");
  check("clarification missing outcome version rejected",!ack(cx,&rr,1,NULL,NULL,1));
  sql(cx,"UPDATE meta SET value=json_set(value,'$.reply_outcome_version',1,'$.reply_condition',1) WHERE key='expression:tower-intent:p'");
  check("clarification cannot masquerade as condition",!ack(cx,&rr,1,NULL,NULL,1));
  sql(cx,"UPDATE meta SET value=json_set(value,'$.reply_condition',0) WHERE key='expression:tower-intent:p'");
  check("clarification ACK resolves only Rosa",ack(cx,&rr,1,"clarify-m","clarify-e",1)&&yes(cx,ROSA)&&yes(cx,HENRY));
  check("clarification outcome remains unestablished",yes(cx,"SELECT json_extract(value,'$.answer_outcome')='not_established' FROM meta WHERE key='expression:event-intent:r'"));
  check("clarification exact ACK replay",ack(cx,&rr,3,"clarify-m","clarify-e",1));
  sql(cx,"UPDATE meta SET value=json_set(value,'$.answer_outcome','established') WHERE key='expression:event-intent:r'");
  check("clarification falsely established rejected",!ack(cx,&rr,3,"clarify-m","clarify-e",1));
  sqlite3_close(cx);
 }
#endif
 printf("%d/%d\n",passed,total);return passed==total?0:1;
}
'''
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('situated',type=pathlib.Path);p.add_argument('--helper',type=pathlib.Path);p.add_argument('--cc',default='gcc');a=p.parse_args()
 src=a.situated.read_text();start=src.index('static int co_expression_intention(');end=src.index('\n}',start)+2
 with tempfile.TemporaryDirectory() as d:
  path=pathlib.Path(d);c=path/'test.c';exe=path/'test';db=path/'cartridge.sqlite3'
  c.write_text(P+(('#define CANDIDATE\n'+a.helper.read_text()) if a.helper else '')+src[start:end]+S)
  subprocess.run([a.cc,'-std=c99','-Wall','-Wextra','-Werror','-pedantic',str(c),'-lsqlite3','-lcrypto','-o',str(exe)],check=True)
  raise SystemExit(subprocess.run([str(exe),str(db)]).returncode)
