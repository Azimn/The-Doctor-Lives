/* Controlled participant test. Receipt and ownership are fixture inputs. */
#include <limits.h>
#include <sqlite3.h>
#include "../m3/conclave.c"
typedef struct { long long tick; char digest[65]; } min_receipt;
#define TEXT(i,v) (sqlite3_bind_text(q,i,v,-1,SQLITE_TRANSIENT)==SQLITE_OK)
#define INT(i,v) (sqlite3_bind_int64(q,i,v)==SQLITE_OK)
#define CHECK(x) do { if (!(x)) { fprintf(stderr,"failed line %d\n",__LINE__); return 1; } } while (0)
static const char *col_text(sqlite3_stmt *s,int i){
    return (const char *)sqlite3_column_text(s,i);
}
static int eq(sqlite3_stmt *s,int i,const char *v){
    return col_text(s,i) && !strcmp(col_text(s,i),v);
}
static void hex_digest(const unsigned char *p,size_t n,char *out){
    unsigned char hash[32];
    m3_sha256(p,n,hash);
    hex(hash,32,out);
}
#include "certified_reply.h"
#define SQL(s) CHECK(sqlite3_exec(db,s,NULL,NULL,NULL)==SQLITE_OK)
#define ACK(state) co_reply_intention(db,"p","k",&receipt,state,"self","echo")
int main(int argc,char **argv){
    sqlite3 *db=NULL;
    min_receipt receipt={9,""};
    int writes;
    const char *expected=argc==3?argv[2]:co_answers[CO_TIRED];
    sqlite3_stmt *q=NULL;
    CHECK((argc==2||argc==3) && sqlite3_open(argv[1],&db)==SQLITE_OK);
    SQL("CREATE TEMP TABLE rt10_memory_owned AS SELECT id FROM memories; BEGIN IMMEDIATE");
    CHECK(co_reply_realize(db,"p","k"));
    CHECK(sqlite3_prepare_v2(db,"SELECT content,content_sha256 FROM emissions WHERE delivery_key='k'",-1,&q,NULL)==SQLITE_OK);
    CHECK(sqlite3_step(q)==SQLITE_ROW && eq(q,0,expected));
    CHECK(!ACK(1));
    hex_digest((const unsigned char *)expected,strlen(expected),receipt.digest);
    CHECK(eq(q,1,receipt.digest) && sqlite3_step(q)==SQLITE_DONE);
    sqlite3_finalize(q);
    SQL("SAVEPOINT interrupted");
    CHECK(ACK(1));
    SQL("ROLLBACK TO interrupted; RELEASE interrupted");
    CHECK(ACK(1));
    CHECK(!ACK(1));
    /* Stand in for the caller recording self-hearing references. */
    SQL("UPDATE meta SET value=json_set(value,'$.self_heard_memory_id','self','$.self_heard_event_id','echo') WHERE key='expression:tower-intent:p'; COMMIT");
    CHECK(sqlite3_close(db)==SQLITE_OK);
    CHECK(sqlite3_open(argv[1],&db)==SQLITE_OK);
    writes=sqlite3_total_changes(db);
    CHECK(ACK(3));
    CHECK(!ACK(1));
    CHECK(sqlite3_total_changes(db)==writes);
    CHECK(sqlite3_close(db)==SQLITE_OK);
    puts("bad receipt rejected, rollback retried, duplicate refused, replay writes=0");
    return 0;
}
