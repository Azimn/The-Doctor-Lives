"""Compile the actual lookup function against synthetic SQLite rows; no full-brain claim."""
import argparse, pathlib, subprocess, tempfile
PREFIX=r'''
#include <sqlite3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
#include <assert.h>
typedef struct {const char *world,*wake;} Boundary;
typedef struct {const char *ptr;int n;} min_span;
typedef struct {sqlite3_int64 tick,neural_tick;} min_receipt;
#define TEXT(i,v) (sqlite3_bind_text(q,(i),(v),-1,SQLITE_TRANSIENT)==SQLITE_OK)
#define INT(i,v) (sqlite3_bind_int64(q,(i),(v))==SQLITE_OK)
static int valid_int(const char *s,sqlite3_int64 *v){char *end;*v=strtoll(s,&end,10);return *s&&!*end;}
static int sensory_id(const char *s){return *s!=0;}
static int expression_schema(sqlite3 *db){return db!=NULL;}
static int receipt_state=1;
static int min_speech_inspect_snapshot(sqlite3 *db,min_span key,min_receipt *r){assert(db&&key.ptr&&key.n>0);r->tick=10;r->neural_tick=8;return receipt_state;}
static int co_expression_intention(sqlite3 *db,const char *p,const char *k,const min_receipt *r,int state,const char *m,const char *e){assert(db&&p&&k&&r&&!m&&!e);return state==1||state==3;}
'''
SUFFIX=r'''
static void sql(sqlite3 *db,const char *s){assert(sqlite3_exec(db,s,NULL,NULL,NULL)==SQLITE_OK);}
int main(void){
 sqlite3 *db=NULL;Boundary b={"{\"epoch\":\"e\"}","10"};min_receipt r;char k[100];
 const char *p="policy_0123456789abcdef0123456789abcdef";
 assert(sqlite3_open(":memory:",&db)==SQLITE_OK);
 sql(db,"CREATE TABLE policy_decisions(id,trigger,selected_action,state_pressure_json);CREATE TABLE commitments(source,status);CREATE TABLE memories(id,source_event_id,kind,external,source,created_tick);CREATE TABLE events(id,external,source,tick);CREATE TABLE minimus_native_checkpoint(id INTEGER PRIMARY KEY,neural_tick INTEGER);"
 "INSERT INTO policy_decisions VALUES('policy_0123456789abcdef0123456789abcdef','native_situated_source_choice','converse','{\"observation_memory_id\":\"m\"}');"
 "INSERT INTO commitments VALUES('telos:native:tower:policy_0123456789abcdef0123456789abcdef','open');"
 "INSERT INTO memories VALUES('m','v','virtual_world_observation',0,'virtual-world:small-tower:e:observation:1',10);"
 "INSERT INTO events VALUES('v',0,'virtual-world:small-tower:e:observation:1',10);INSERT INTO minimus_native_checkpoint VALUES(1,8);");
 int passed=0,total=0;sqlite3_int64 tick;assert(valid_int(b.wake,&tick)&&tick==10);
 #define CHECK(label,expected) do {int got=co_expression_lookup(db,&b,"e",p,k,&r);total++;passed+=got==(expected);printf("%s: %s (got %d, expected %d)\n",label,got==(expected)?"PASS":"FAIL",got,expected);} while(0)
 CHECK("fresh prepared",1);
 b.wake="11";CHECK("stale waking clock",-1);b.wake="10";
 sql(db,"UPDATE minimus_native_checkpoint SET neural_tick=9");CHECK("stale neural clock",-1);
 sql(db,"UPDATE minimus_native_checkpoint SET neural_tick=8;UPDATE commitments SET status='kept'");CHECK("closed commitment",-1);
 sql(db,"UPDATE commitments SET status='broken'");CHECK("broken commitment",-1);
 sql(db,"UPDATE commitments SET status='overdue'");CHECK("overdue still eligible",1);
 receipt_state=3;b.wake="12";sql(db,"UPDATE minimus_native_checkpoint SET neural_tick=10;UPDATE commitments SET status='kept'");CHECK("historical ACK",3);
 sql(db,"CREATE TABLE meta(key,value)");
 receipt_state=0;CHECK("missing emission is not withheld",0);
 sql(db,"INSERT INTO meta VALUES('expression:tower-withheld:wrong-policy','already_acknowledged_testimony')");CHECK("wrong policy rejected",0);
 sql(db,"INSERT INTO meta VALUES('expression:tower-withheld:policy_0123456789abcdef0123456789abcdef','already_acknowledged_testimony')");CHECK("explicit withholding",4);
 b.world="{\"epoch\":\"wrong\"}";CHECK("wrong epoch rejected",-1);b.world="{\"epoch\":\"e\"}";
 receipt_state=3;CHECK("recorded ACK outranks withholding",3);
 sqlite3_close(db);printf("%d/%d\n",passed,total);return passed==total?0:1;
}
'''
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('--cc',default='gcc');a=p.parse_args()
 s=a.source.read_text();start=s.index('static int co_expression_lookup(');end=s.index('\n}',start)+2
 with tempfile.TemporaryDirectory() as t:
  c=pathlib.Path(t)/'preview.c';exe=pathlib.Path(t)/'preview';c.write_text(PREFIX+s[start:end]+SUFFIX)
  subprocess.run([a.cc,'-DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION','-std=c99','-Wall','-Wextra','-Werror','-pedantic',str(c),'-lsqlite3','-o',str(exe)],check=True)
  raise SystemExit(subprocess.run([str(exe)]).returncode)
