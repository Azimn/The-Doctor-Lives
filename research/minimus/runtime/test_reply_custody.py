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
 sql(db,"CREATE TABLE meta(key TEXT PRIMARY KEY,value);CREATE TABLE emissions(delivery_key TEXT PRIMARY KEY,content,content_sha256,state);"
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
 sql(db,"UPDATE meta SET value=json_set(value,'$.reply_event_id','wrong') WHERE key='expression:event-intent:r'");
 check("mismatched historical receipt refused",!ack(db,&r,3,"self-m","self-e",1));
 sqlite3_close(db);
 db=fixture(":memory:",&r);
 check("old greeting candidate never consumes incoming question",ack(db,&r,1,"self-m","self-e",1)&&!yes(db,ROSA)&&yes(db,HENRY));
 sqlite3_close(db);printf("%d/%d\n",passed,total);return passed==total?0:1;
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
