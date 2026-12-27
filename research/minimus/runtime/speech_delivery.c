/* EX-N03: build this translation unit instead of separately linking speech_native.c. */
#include "speech_delivery.h"
#include "speech_native.c"

static bytes span(min_span s){return (bytes){s.p,s.n};}
static int metadata(sqlite3_stmt *s,int i,char *out,int *n,int optional){
    bytes b;
    if(sqlite3_column_type(s,i)==SQLITE_NULL){if(!optional)return 0;*n=-1;out[0]=0;return 1;}
    if(sqlite3_column_type(s,i)!=SQLITE_TEXT)return 0;
    b=col(s,i);if(b.n>320||!valid(b,80,1))return 0;
    memcpy(out,b.p,(size_t)b.n);out[b.n]=0;*n=b.n;return 1;
}
int min_speech_inspect_snapshot(sqlite3 *db,min_span key,min_receipt *out){
    sqlite3_stmt *s=NULL;min_receipt r; speech payload;int rc=DBFAIL,state,i;
    if(!db||sqlite3_get_autocommit(db)||!out||!valid(span(key),INT_MAX,0))return INVALID;
    memset(&r,0,sizeof r);r.sink_n=r.utc_n=r.bmt_n=r.beat_n=-1;
    state=row(db,span(key),&payload);if(state<=0){rc=state;goto done;}
    if(sqlite3_prepare_v2(db,"SELECT before_tick,before_neural_tick,sink_id,emitted_utc,emitted_bmt_date,emitted_beat FROM emissions WHERE delivery_key=?",-1,&s,NULL)!=SQLITE_OK||!bind(s,1,span(key))||sqlite3_step(s)!=SQLITE_ROW)goto done;
    rc=UNCERTAIN;
    if(sqlite3_column_type(s,0)!=SQLITE_INTEGER||sqlite3_column_type(s,1)!=SQLITE_INTEGER)goto done;
    r.tick=sqlite3_column_int64(s,0);r.neural_tick=sqlite3_column_int64(s,1);
    if(r.tick<0||r.neural_tick<0)goto done;
    if(state==3){
        if(!metadata(s,2,r.sink,&r.sink_n,0)||!metadata(s,3,r.utc,&r.utc_n,1)||!metadata(s,4,r.bmt,&r.bmt_n,1)||!metadata(s,5,r.beat,&r.beat_n,1))goto done;
    }else for(i=2;i<6;i++)if(sqlite3_column_type(s,i)!=SQLITE_NULL)goto done;
    r.text_n=payload.n;memcpy(r.text,payload.text,(size_t)payload.n+1);memcpy(r.digest,payload.digest,65);rc=state;
done:
    sqlite3_finalize(s);
    if(rc>0)*out=r;
    return rc;
}
int min_speech_inspect(const char *path,min_span key,min_receipt *out){
    sqlite3 *db=NULL;min_receipt r;int rc=DBFAIL;
    if(!path||!out||!valid(span(key),INT_MAX,0))return INVALID;
    if(sqlite3_open_v2(path,&db,SQLITE_OPEN_READONLY,NULL)!=SQLITE_OK)goto done;
    sqlite3_busy_timeout(db,10000);
    if(!exec(db,"BEGIN"))goto done;
    rc=min_speech_inspect_snapshot(db,key,&r);
    if(rc>=0&&!exec(db,"COMMIT"))rc=DBFAIL;
done:
    sqlite3_close(db);
    if(rc>0)*out=r;
    return rc;
}
int min_speech_deliver(const char *path,min_span key,min_sink_fn sink,void *context,min_receipt *out){
    min_receipt before,after;speech begun;min_attestation ack;int rc;
    if(!out)return INVALID;
    rc=min_speech_inspect(path,key,&before);
    if(rc==3){*out=before;return 3;}
    if(rc!=1)return rc<0?rc:UNCERTAIN;
    if(!sink)return INVALID;
    rc=speech_begin_guarded(path,span(key),&begun,1,before.tick,before.neural_tick);
    if(rc==3){rc=min_speech_inspect(path,key,&after);if(rc==3&&after.tick==before.tick&&after.neural_tick==before.neural_tick&&after.text_n==before.text_n&&!memcmp(after.text,before.text,(size_t)before.text_n)&&!strcmp(after.digest,before.digest)){*out=after;return 3;}return UNCERTAIN;}
    if(rc!=1)return rc<0?rc:UNCERTAIN;
    if(begun.n!=before.text_n||memcmp(begun.text,before.text,(size_t)begun.n)||strcmp(begun.digest,before.digest))return UNCERTAIN;
    memset(&ack,0,sizeof ack);
    if(sink(context,key,(min_span){begun.text,begun.n},(min_span){begun.digest,64},&ack)!=0)return UNCERTAIN;
    rc=speech_ack_guarded(path,span(key),span(ack.key),span(ack.digest),span(ack.sink),span(ack.utc),span(ack.bmt),span(ack.beat),1,before.tick,before.neural_tick);
    if(rc!=0)return UNCERTAIN;
    rc=min_speech_inspect(path,key,&after);
    if(rc!=3||after.tick!=before.tick||after.neural_tick!=before.neural_tick||after.text_n!=begun.n||memcmp(after.text,begun.text,(size_t)begun.n)||strcmp(after.digest,begun.digest))return UNCERTAIN;
    *out=after;return 1;
}
