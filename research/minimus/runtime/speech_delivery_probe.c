/* Test-only native process and scratch-file sink, not autonomous speech. */
#include "speech_delivery.h"
#include "speech_delivery.c"
#include <stdio.h>
#include <stdlib.h>
static min_span s(const char *p){return (min_span){p,(int)strlen(p)};}
typedef struct {const char *path,*mode,*db;} probe;
static int emit(void *ctx,min_span key,min_span text,min_span hash,min_attestation *ack){
    probe *p=ctx;FILE *f=fopen(p->path,"ab");int ok;
    if(!f)return -1;
    ok=fwrite(text.p,1,(size_t)text.n,f)==(size_t)text.n;
    if(fclose(f)!=0)ok=0;
    if(!ok)return -1;
    if(!strcmp(p->mode,"crash"))exit(91);
    if(!strcmp(p->mode,"lost"))return -1;
    if(!strcmp(p->mode,"retick")){
        sqlite3 *db=NULL;
        int changed=sqlite3_open(p->db,&db)==SQLITE_OK&&
            sqlite3_exec(db,"UPDATE emissions SET before_tick=before_tick+1 WHERE delivery_key='retick'",NULL,NULL,NULL)==SQLITE_OK;
        sqlite3_close(db);
        if(!changed)exit(92);
    }
    *ack=(min_attestation){key,hash,s("native-sink"),s("utc"),s("bmt"),s("beat")};
    if(!strcmp(p->mode,"bad"))ack->digest=s("0000000000000000000000000000000000000000000000000000000000000000");
    return 0;
}
int main(int argc,char **argv){min_receipt r;int rc;probe p;
    if(argc==3&&!strcmp(argv[1],"init"))rc=min_speech_init(argv[2]);
    else if(argc==5&&!strcmp(argv[1],"prepare"))rc=min_speech_prepare(argv[2],span(s(argv[3])),span(s(argv[4])),7,11);
    else if(argc==4&&!strcmp(argv[1],"inspect"))rc=min_speech_inspect(argv[2],s(argv[3]),&r);
    else if(argc==6&&!strcmp(argv[1],"deliver")){p=(probe){argv[4],argv[5],argv[2]};rc=min_speech_deliver(argv[2],s(argv[3]),emit,&p,&r);}
    else return 2;
    printf("%d\n",rc);
    if(rc==3&&(!strcmp(argv[1],"inspect")||!strcmp(argv[1],"deliver")))printf("%lld %lld %d %d %d %d\n",(long long)r.tick,(long long)r.neural_tick,r.sink_n,r.utc_n,r.bmt_n,r.beat_n);
    return 0;
}
