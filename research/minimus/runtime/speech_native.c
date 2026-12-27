/* EX-N02: UTF-8, length-aware native journal. Trusted sink remains external. */
#include <sqlite3.h>
#ifdef MINIMUS_RUNTIME_SHA256
#include <stddef.h>
extern void minimus_runtime_sha256(const unsigned char *,size_t,char [65]);
#else
#include <openssl/sha.h>
#endif
#include <stdint.h>
#include <string.h>
#include <limits.h>

/* Status: 0 success, 1 begin committed, 3 acknowledged replay,
 * -1 database failure, -2 uncertain/conflict, -3 invalid argument. */
#define DBFAIL (-1)
#define UNCERTAIN (-2)
#define INVALID (-3)
typedef struct { const char *p; int n; } bytes;
typedef struct { char text[16001], digest[65]; int n; } speech;
static int space(uint32_t c){return (c>=9&&c<=13)||(c>=28&&c<=32)||c==0x85||c==0xa0||c==0x1680||(c>=0x2000&&c<=0x200a)||c==0x2028||c==0x2029||c==0x202f||c==0x205f||c==0x3000;}
static int valid(bytes b,int max,int nonblank){
    int i=0,count=0,visible=0;if(!b.p||b.n<=0)return 0;
    while(i<b.n){uint32_t c=(unsigned char)b.p[i++],lo;int k;
        if(c<128){k=0;lo=0;}else if(c>=0xc2&&c<=0xdf){c&=31;k=1;lo=0x80;}
        else if(c>=0xe0&&c<=0xef){c&=15;k=2;lo=0x800;}
        else if(c>=0xf0&&c<=0xf4){c&=7;k=3;lo=0x10000;}else return 0;
        if(k>b.n-i)return 0;
        while(k--){unsigned x=(unsigned char)b.p[i++];if((x&192)!=128)return 0;c=(c<<6)|(x&63);}
        if(c<lo||c>0x10ffff||(c>=0xd800&&c<=0xdfff)||++count>max)return 0;
        if(!space(c))visible=1;
    }return !nonblank||visible;
}
#ifdef MINIMUS_RUNTIME_SHA256
static void digest(bytes b,char out[65]){minimus_runtime_sha256((const unsigned char*)b.p,(size_t)b.n,out);}
#else
static void digest(bytes b,char out[65]){unsigned char h[32];int i;static const char hex[]="0123456789abcdef";SHA256((const unsigned char*)b.p,(size_t)b.n,h);for(i=0;i<32;i++){out[2*i]=hex[h[i]>>4];out[2*i+1]=hex[h[i]&15];}out[64]=0;}
#endif
static int exec(sqlite3 *db,const char *sql){return sqlite3_exec(db,sql,0,0,0)==SQLITE_OK;}
static int bind(sqlite3_stmt *s,int i,bytes b){return sqlite3_bind_text(s,i,b.p,b.n,SQLITE_TRANSIENT)==SQLITE_OK;}
static bytes col(sqlite3_stmt *s,int i){bytes b;b.p=(const char*)sqlite3_column_text(s,i);b.n=sqlite3_column_bytes(s,i);return b;}
static int equal(bytes a,bytes b){return a.p&&b.p&&a.n==b.n&&!memcmp(a.p,b.p,(size_t)a.n);}
static int open_journal(const char *path,sqlite3 **db,int create){
    int flags=SQLITE_OPEN_READWRITE|(create?SQLITE_OPEN_CREATE:0);*db=NULL;
    if(sqlite3_open_v2(path,db,flags,0)!=SQLITE_OK)goto fail;
    sqlite3_busy_timeout(*db,10000);
    if(!exec(*db,"PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL"))goto fail;
    if(create&&!exec(*db,"CREATE TABLE IF NOT EXISTS emissions(delivery_key TEXT PRIMARY KEY,content TEXT NOT NULL,content_sha256 TEXT NOT NULL,state TEXT NOT NULL CHECK(state IN ('prepared','emitting','acknowledged')),sink_id TEXT,before_tick INTEGER NOT NULL,before_neural_tick INTEGER NOT NULL,emitted_utc TEXT,emitted_bmt_date TEXT,emitted_beat TEXT)"))goto fail;
    return 1;
fail:sqlite3_close(*db);*db=NULL;return 0;
}
int min_speech_init(const char *path){sqlite3 *db;if(!path)return INVALID;if(!open_journal(path,&db,1))return DBFAIL;return sqlite3_close(db)==SQLITE_OK?0:DBFAIL;}
/* Caller holds a transaction. No text is returned until commit succeeds. */
static int row(sqlite3 *db,bytes key,speech *out){
    sqlite3_stmt *s=NULL;int rc=DBFAIL,step;bytes t,h,state;char check[65];
    if(sqlite3_prepare_v2(db,"SELECT content,content_sha256,state FROM emissions WHERE delivery_key=?",-1,&s,0)!=SQLITE_OK||!bind(s,1,key))goto done;
    step=sqlite3_step(s);if(step==SQLITE_DONE){rc=0;goto done;}if(step!=SQLITE_ROW)goto done;
    if(sqlite3_column_type(s,0)!=SQLITE_TEXT||sqlite3_column_type(s,1)!=SQLITE_TEXT||sqlite3_column_type(s,2)!=SQLITE_TEXT){rc=UNCERTAIN;goto done;}
    t=col(s,0);h=col(s,1);state=col(s,2);if(!valid(t,4000,1)||t.n>16000){rc=UNCERTAIN;goto done;}digest(t,check);
    if(!equal(h,(bytes){check,64})){rc=UNCERTAIN;goto done;}
    if(equal(state,(bytes){"prepared",8}))rc=1;else if(equal(state,(bytes){"emitting",8}))rc=2;else if(equal(state,(bytes){"acknowledged",12}))rc=3;else{rc=UNCERTAIN;goto done;}
    memcpy(out->text,t.p,(size_t)t.n);out->text[t.n]=0;out->n=t.n;memcpy(out->digest,check,65);
done:sqlite3_finalize(s);return rc;
}
static int start(const char *path,sqlite3 **db){if(!open_journal(path,db,0))return 0;if(exec(*db,"BEGIN IMMEDIATE"))return 1;sqlite3_close(*db);return 0;}
static int finish(sqlite3 *db,sqlite3_stmt *s,int rc){sqlite3_finalize(s);if(rc>=0&&!exec(db,"COMMIT"))rc=DBFAIL;if(rc<0)exec(db,"ROLLBACK");sqlite3_close(db);return rc;}
int min_speech_prepare(const char *path,bytes key,bytes text,int64_t tick,int64_t neural){
    sqlite3 *db;sqlite3_stmt *s=NULL;speech old;char hash[65];int rc;
    if(!path||!valid(key,INT_MAX,0)||!valid(text,4000,1)||tick<0||neural<0)return INVALID;
    if(!start(path,&db))return DBFAIL;
    rc=row(db,key,&old);if(rc>0)return finish(db,s,equal(text,(bytes){old.text,old.n})?0:UNCERTAIN);if(rc<0)return finish(db,s,rc);
    digest(text,hash);rc=DBFAIL;
    if(sqlite3_prepare_v2(db,"INSERT INTO emissions(delivery_key,content,content_sha256,state,sink_id,before_tick,before_neural_tick) VALUES(?,?,?,'prepared',NULL,?,?)",-1,&s,0)==SQLITE_OK&&bind(s,1,key)&&bind(s,2,text)&&bind(s,3,(bytes){hash,64})&&sqlite3_bind_int64(s,4,tick)==SQLITE_OK&&sqlite3_bind_int64(s,5,neural)==SQLITE_OK&&sqlite3_step(s)==SQLITE_DONE)rc=0;
    return finish(db,s,rc);
}
static int speech_begin_guarded(const char *path,bytes key,speech *out,int guard,int64_t tick,int64_t neural){
    sqlite3 *db;sqlite3_stmt *s=NULL;speech old;int rc;
    if(!path||!valid(key,INT_MAX,0)||!out)return INVALID;
    if(!start(path,&db))return DBFAIL;
    rc=row(db,key,&old);if(rc==1){rc=UNCERTAIN;if(sqlite3_prepare_v2(db,"UPDATE emissions SET state='emitting' WHERE delivery_key=? AND state='prepared' AND content_sha256=?",-1,&s,0)==SQLITE_OK&&bind(s,1,key)&&bind(s,2,(bytes){old.digest,64})&&sqlite3_step(s)==SQLITE_DONE&&sqlite3_changes(db)==1)rc=1;}else if(rc>=0&&rc!=3)rc=UNCERTAIN;
    if(guard&&(rc==1||rc==3)){
        sqlite3_finalize(s);s=NULL;
        if(sqlite3_prepare_v2(db,"SELECT 1 FROM emissions WHERE delivery_key=? AND typeof(before_tick)='integer' AND typeof(before_neural_tick)='integer' AND before_tick=? AND before_neural_tick=?",-1,&s,0)!=SQLITE_OK||!bind(s,1,key)||sqlite3_bind_int64(s,2,tick)!=SQLITE_OK||sqlite3_bind_int64(s,3,neural)!=SQLITE_OK||sqlite3_step(s)!=SQLITE_ROW)rc=UNCERTAIN;
    }
    rc=finish(db,s,rc);if(rc==1||rc==3)*out=old;return rc;
}
int min_speech_begin(const char *path,bytes key,speech *out){return speech_begin_guarded(path,key,out,0,0,0);}
/* ACK is accepted only from the trusted sink boundary, after actual output. */
static int speech_ack_guarded(const char *path,bytes key,bytes ack_key,bytes hash,bytes sink,bytes utc,bytes bmt,bytes beat,int guard,int64_t tick,int64_t neural){
    sqlite3 *db;sqlite3_stmt *s=NULL;speech old;int rc=UNCERTAIN;
    if(!path||!valid(key,INT_MAX,0)||!equal(key,ack_key)||hash.n!=64||!hash.p||!valid(sink,80,1)||!valid(utc,80,1)||!valid(bmt,80,1)||!valid(beat,80,1))return INVALID;
    if(!start(path,&db))return DBFAIL;
    if(row(db,key,&old)!=2||!equal(hash,(bytes){old.digest,64}))return finish(db,s,rc);
    if(sqlite3_prepare_v2(db,"UPDATE emissions SET state='acknowledged',sink_id=?,emitted_utc=?,emitted_bmt_date=?,emitted_beat=? WHERE delivery_key=? AND state='emitting' AND content_sha256=? AND (?=0 OR (typeof(before_tick)='integer' AND typeof(before_neural_tick)='integer' AND before_tick=? AND before_neural_tick=?))",-1,&s,0)==SQLITE_OK&&bind(s,1,sink)&&bind(s,2,utc)&&bind(s,3,bmt)&&bind(s,4,beat)&&bind(s,5,key)&&bind(s,6,hash)&&sqlite3_bind_int(s,7,guard)==SQLITE_OK&&sqlite3_bind_int64(s,8,tick)==SQLITE_OK&&sqlite3_bind_int64(s,9,neural)==SQLITE_OK&&sqlite3_step(s)==SQLITE_DONE&&sqlite3_changes(db)==1)rc=0;
    /* AFTER UPDATE triggers can change the row after the guarded WHERE matched.
     * Validate the committed intent and receipt inside the same transaction. */
    if(guard&&rc==0){
        sqlite3_finalize(s);s=NULL;
        rc=UNCERTAIN;
        if(row(db,key,&old)==3&&equal(hash,(bytes){old.digest,64})&&
           sqlite3_prepare_v2(db,"SELECT 1 FROM emissions WHERE delivery_key=? AND typeof(before_tick)='integer' AND typeof(before_neural_tick)='integer' AND before_tick=? AND before_neural_tick=? AND sink_id=? AND emitted_utc=? AND emitted_bmt_date=? AND emitted_beat=?",-1,&s,0)==SQLITE_OK&&
           bind(s,1,key)&&sqlite3_bind_int64(s,2,tick)==SQLITE_OK&&sqlite3_bind_int64(s,3,neural)==SQLITE_OK&&
           bind(s,4,sink)&&bind(s,5,utc)&&bind(s,6,bmt)&&bind(s,7,beat)&&sqlite3_step(s)==SQLITE_ROW)rc=0;
    }
    return finish(db,s,rc);
}

int min_speech_ack(const char *path,bytes key,bytes ack_key,bytes hash,bytes sink,bytes utc,bytes bmt,bytes beat){
    return speech_ack_guarded(path,key,ack_key,hash,sink,utc,bmt,beat,0,0,0);
}
