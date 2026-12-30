#ifndef MN_SENSUS_PERSISTENT_H
#define MN_SENSUS_PERSISTENT_H
#include "sensus_observations.h"
#include <stdlib.h>
#ifdef PROBE_SQLITE_ABI
int sqlite3_get_autocommit(sqlite3*);
int sqlite3_changes(sqlite3*);
int sqlite3_exec(sqlite3*,const char*,int(*)(void*,int,char**,char**),void*,char**);
int sqlite3_bind_int64(sqlite3_stmt*,int,sqlite3_int64);
int sqlite3_bind_double(sqlite3_stmt*,int,double);
int sqlite3_reset(sqlite3_stmt*);
#endif

/* Opt-in adapter on the host connection. Caller authenticates observations,
 * supplies the existing clock and filters excluded candidates before writing.
 * Each frame is complete and immutable through this API. */
typedef struct {
    M3IdentityRow row;
    const M3Observation *items;
    size_t count;
} MnSensusInput;

/* Host authenticates the manifest and supplies the expected object count.
 * Read binary-ordered ID, feature count, observation count and eligibility.
 * Discard scratch names on failure. Rows are assigned only on success. */
static inline int mn_sensus_project_objects(sqlite3_stmt *q,MnSensusInput *rows,
    size_t n,char *names,size_t capacity){
    MnSensusInput staged[64];
    if(!q || !rows || !names || !n || n>64 || sqlite3_column_count(q)!=4 ||
       !sqlite3_stmt_readonly(q) || sqlite3_stmt_busy(q))return 0;
    for(size_t i=0;i<n;i++){
        if(sqlite3_step(q)!=SQLITE_ROW || sqlite3_column_type(q,0)!=SQLITE_TEXT ||
           sqlite3_column_type(q,1)!=SQLITE_INTEGER || sqlite3_column_type(q,2)!=SQLITE_INTEGER ||
           sqlite3_column_type(q,3)!=SQLITE_INTEGER || sqlite3_column_int64(q,3)!=1)return 0;
        sqlite3_int64 nf=sqlite3_column_int64(q,1),no=sqlite3_column_int64(q,2);
        if(nf<1 || nf>256 || no<1 || no>M3_OBSERVATION_LIMIT)return 0;
        const char *id=(const char *)sqlite3_column_text(q,0);
        int len=sqlite3_column_bytes(q,0);
        if(!id || len<=0 || (size_t)len>=capacity || memchr(id,0,(size_t)len) ||
           (i && strcmp(staged[i-1].row.object_id,id)>=0))return 0;
        size_t bytes=(size_t)len+1;
        memcpy(names,id,bytes);
        staged[i]=(MnSensusInput){{names,{NULL,(size_t)nf},1},NULL,(size_t)no};
        names+=bytes;
        capacity-=bytes;
    }
    if(sqlite3_step(q)!=SQLITE_DONE)return 0;
    memcpy(rows,staged,n*sizeof *rows);
    return 1;
}

/* Host supplies authenticated object IDs, features and expected counts in
 * binary ID order. Query columns: id, attribute, value, seen, confidence,
 * zero-based position. Caller owns the statement and observation buffer.
 * On failure discard the buffer. Row pointers change only on success. */
static inline int mn_sensus_project_receipts(sqlite3_stmt *q,MnSensusInput *rows,
    size_t n,M3Observation *buf,size_t capacity){
    if(!q || !rows || !n || n>64 || !buf || sqlite3_column_count(q)!=6 ||
       !sqlite3_stmt_readonly(q) || sqlite3_stmt_busy(q))return 0;
    size_t used=0;
    for(size_t i=0;i<n;i++){
        const char *id=rows[i].row.object_id;
        if(!id || !*id || (i && strcmp(rows[i-1].row.object_id,id)>=0) ||
           !rows[i].count || rows[i].count>M3_OBSERVATION_LIMIT ||
           rows[i].count>capacity-used)return 0;
        for(size_t j=0;j<rows[i].count;j++){
            if(sqlite3_step(q)!=SQLITE_ROW || sqlite3_column_type(q,0)!=SQLITE_TEXT ||
               sqlite3_column_type(q,5)!=SQLITE_INTEGER ||
               sqlite3_column_int64(q,5)!=(sqlite3_int64)j)return 0;
            const char *owner=(const char *)sqlite3_column_text(q,0);
            if(!owner || (size_t)sqlite3_column_bytes(q,0)!=strlen(id) || strcmp(owner,id) ||
               mn_sensus_item(q,buf+used) || !(buf[used].confidence>=0 && buf[used].confidence<=1))return 0;
            used++;
        }
    }
    if(sqlite3_step(q)!=SQLITE_DONE)return 0;
    for(size_t i=0;i<n;i++){
        rows[i].items=buf;
        buf+=rows[i].count;
    }
    return 1;
}

/* Ordered query of object ID, zero-based position and host-interned feature ID.
 * Caller supplies expected counts and scratch storage. Discard storage on
 * failure. Assign feature pointers only after validating the entire query. */
static inline int mn_sensus_project_features(sqlite3_stmt *q,MnSensusInput *rows,
    size_t n,uint32_t *buf,size_t capacity){
    if(!q || !rows || !n || n>64 || !buf || sqlite3_column_count(q)!=3 ||
       !sqlite3_stmt_readonly(q) || sqlite3_stmt_busy(q))return 0;
    size_t used=0;
    for(size_t i=0;i<n;i++){
        const char *id=rows[i].row.object_id;
        if(!id || !*id || (i && strcmp(rows[i-1].row.object_id,id)>=0) ||
           !rows[i].row.features.count || rows[i].row.features.count>256 ||
           rows[i].row.features.count>capacity-used)return 0;
        for(size_t j=0;j<rows[i].row.features.count;j++){
            if(sqlite3_step(q)!=SQLITE_ROW || sqlite3_column_type(q,0)!=SQLITE_TEXT ||
               sqlite3_column_type(q,1)!=SQLITE_INTEGER ||
               sqlite3_column_int64(q,1)!=(sqlite3_int64)j)return 0;
            const char *owner=(const char *)sqlite3_column_text(q,0);
            if(!owner || (size_t)sqlite3_column_bytes(q,0)!=strlen(id) || strcmp(owner,id) ||
               sqlite3_column_type(q,2)!=SQLITE_INTEGER)return 0;
            sqlite3_int64 feature=sqlite3_column_int64(q,2);
            if(feature<1 || feature>UINT32_MAX || (j && feature<=buf[used-1]))return 0;
            buf[used++]=(uint32_t)feature;
        }
    }
    if(sqlite3_step(q)!=SQLITE_DONE)return 0;
    for(size_t i=0;i<n;i++){
        rows[i].row.features.ids=buf;
        buf+=rows[i].row.features.count;
    }
    return 1;
}

static inline int mn_ss_sql(sqlite3 *db,const char *sql){
    return sqlite3_exec(db,sql,NULL,NULL,NULL)==SQLITE_OK;
}
static inline int mn_ss_end(sqlite3 *db,int standalone,int ok){
    if(ok && mn_ss_sql(db,"RELEASE mn_sensus_frame"))return 1;
    /* A busy outer RELEASE can fail again even after ROLLBACK TO. */
    if(standalone){
        if(!sqlite3_get_autocommit(db))mn_ss_sql(db,"ROLLBACK");
    }else if(mn_ss_sql(db,"ROLLBACK TO mn_sensus_frame"))
        mn_ss_sql(db,"RELEASE mn_sensus_frame");
    return 0;
}
static inline int mn_sensus_install(sqlite3 *db){
    int standalone=db && sqlite3_get_autocommit(db);
    if(!db || !mn_ss_sql(db,"SAVEPOINT mn_sensus_frame"))return 0;
    return mn_ss_end(db,standalone,mn_ss_sql(db,
        "CREATE TABLE IF NOT EXISTS main.mn_ss_frames(t INTEGER PRIMARY KEY,n INTEGER NOT NULL);"
        "CREATE TABLE IF NOT EXISTS main.mn_ss_objects(t INTEGER,id TEXT COLLATE BINARY,nf INTEGER,no INTEGER,PRIMARY KEY(t,id)) WITHOUT ROWID;"
        "CREATE TABLE IF NOT EXISTS main.mn_ss_features(t INTEGER,id TEXT,pos INTEGER,f INTEGER,PRIMARY KEY(t,id,pos)) WITHOUT ROWID;"
        "CREATE TABLE IF NOT EXISTS main.mn_ss_obs(t INTEGER,id TEXT,pos INTEGER,a INTEGER,v INTEGER,seen INTEGER,c REAL,PRIMARY KEY(t,id,pos)) WITHOUT ROWID;"));
}
static inline int mn_ss_insert(sqlite3 *db,sqlite3_stmt *q,sqlite3_int64 tick,const char *id,
                               sqlite3_int64 x,sqlite3_int64 y,const M3Observation *o){
    if(sqlite3_reset(q) || sqlite3_bind_int64(q,1,tick) ||
       sqlite3_bind_text(q,2,id,-1,NULL) || sqlite3_bind_int64(q,3,x) ||
       sqlite3_bind_int64(q,4,y))return 0;
    if(o && (sqlite3_bind_int64(q,5,o->value) || sqlite3_bind_int64(q,6,o->observed) ||
             sqlite3_bind_double(q,7,o->confidence)))return 0;
    /* A trigger can ignore a row and still return SQLITE_DONE. */
    return sqlite3_step(q)==SQLITE_DONE && sqlite3_changes(db)==1;
}
static inline int mn_ss_matches(sqlite3 *db,sqlite3_int64 tick,const MnSensusInput *in,size_t n){
    sqlite3_stmt *f=NULL,*o=NULL,*m=NULL;
    int ok=0;
    if(sqlite3_prepare_v2(db,"SELECT x.id,x.nf,x.no,h.n FROM main.mn_ss_objects x "
       "JOIN main.mn_ss_frames h ON h.t=x.t WHERE x.t=? ORDER BY x.id COLLATE BINARY",-1,&m,NULL) ||
       sqlite3_bind_int64(m,1,tick) ||
       sqlite3_prepare_v2(db,"SELECT id,pos,f FROM main.mn_ss_features WHERE t=? ORDER BY id COLLATE BINARY,pos",-1,&f,NULL) ||
       sqlite3_prepare_v2(db,"SELECT id,a,v,seen,c,pos FROM main.mn_ss_obs WHERE t=? ORDER BY id COLLATE BINARY,pos",-1,&o,NULL) ||
       sqlite3_bind_int64(f,1,tick) || sqlite3_bind_int64(o,1,tick))goto done;
    for(size_t i=0;i<n;i++){
        const char *id=in[i].row.object_id;
        M3FeatureSet set=in[i].row.features;
        if(!id || !*id || in[i].row.eligible!=1 || (i && strcmp(in[i-1].row.object_id,id)>=0) ||
           !set.ids || !set.count || set.count>256 || !in[i].items ||
           !in[i].count || in[i].count>M3_OBSERVATION_LIMIT)goto done;
        if(sqlite3_step(m)!=SQLITE_ROW || sqlite3_column_type(m,0)!=SQLITE_TEXT)goto done;
        const char *name=(const char *)sqlite3_column_text(m,0);
        if(!name || (size_t)sqlite3_column_bytes(m,0)!=strlen(id) || strcmp(name,id))goto done;
        for(int col=1;col<=3;col++){
            size_t expected=col==1?set.count:col==2?in[i].count:n;
            if(sqlite3_column_type(m,col)!=SQLITE_INTEGER ||
               sqlite3_column_int64(m,col)!=(sqlite3_int64)expected)goto done;
        }
        for(int pass=0;pass<2;pass++){
            sqlite3_stmt *q=pass?o:f;
            int pos=pass?5:1;
            for(size_t j=0;j<(pass?in[i].count:set.count);j++){
                if(sqlite3_step(q)!=SQLITE_ROW || sqlite3_column_type(q,0)!=SQLITE_TEXT ||
                   sqlite3_column_type(q,pos)!=SQLITE_INTEGER ||
                   sqlite3_column_int64(q,pos)!=(sqlite3_int64)j)goto done;
                const char *owner=(const char *)sqlite3_column_text(q,0);
                if(!owner || (size_t)sqlite3_column_bytes(q,0)!=strlen(id) || strcmp(owner,id))goto done;
                if(pass){
                    M3Observation got;
                    const M3Observation *want=in[i].items+j;
                    if(mn_sensus_item(q,&got) || got.attribute!=want->attribute ||
                       got.value!=want->value || got.observed!=want->observed ||
                       got.confidence!=want->confidence)goto done;
                }else if(sqlite3_column_type(q,2)!=SQLITE_INTEGER ||
                         sqlite3_column_int64(q,2)!=set.ids[j])goto done;
            }
        }
    }
    if(sqlite3_step(f)!=SQLITE_DONE || sqlite3_step(o)!=SQLITE_DONE)goto done;
    ok=sqlite3_step(m)==SQLITE_DONE;
done:
    if(sqlite3_finalize(m))ok=0;
    if(sqlite3_finalize(f))ok=0;
    if(sqlite3_finalize(o))ok=0;
    return ok;
}

static inline int mn_sensus_publish(sqlite3 *db,sqlite3_int64 tick,const MnSensusInput *in,size_t n){
    sqlite3_stmt *head=NULL,*obj=NULL,*feat=NULL,*obs=NULL;
    M3EvidenceBuffer buf;
    M3ObjectEvidence record;
    int ok=0;
    int standalone=db && sqlite3_get_autocommit(db);
    if(!db || tick<1 || !in || !n || n>64 || !mn_ss_sql(db,"SAVEPOINT mn_sensus_frame"))return 0;
    if(sqlite3_prepare_v2(db,"INSERT INTO main.mn_ss_frames SELECT ?1,?2 WHERE ?1>coalesce((SELECT max(t) FROM main.mn_ss_frames),0)",-1,&head,NULL) ||
       sqlite3_bind_int64(head,1,tick) || sqlite3_bind_int64(head,2,n) || sqlite3_step(head)!=SQLITE_DONE ||
       sqlite3_changes(db)!=1 ||
       sqlite3_prepare_v2(db,"INSERT INTO main.mn_ss_objects VALUES(?,?,?,?)",-1,&obj,NULL) ||
       sqlite3_prepare_v2(db,"INSERT INTO main.mn_ss_features VALUES(?,?,?,?)",-1,&feat,NULL) ||
       sqlite3_prepare_v2(db,"INSERT INTO main.mn_ss_obs VALUES(?,?,?,?,?,?,?)",-1,&obs,NULL))goto done;
    for(size_t i=0;i<n;i++){
        const char *id=in[i].row.object_id;
        M3FeatureSet f=in[i].row.features;
        if(!id || !*id || (i && strcmp(in[i-1].row.object_id,id)>=0) ||
           in[i].row.eligible!=1 || !f.ids || !f.count || f.count>256 || !in[i].count ||
           m3_group_observations(id,in[i].items,in[i].count,&buf,&record) ||
           !mn_ss_insert(db,obj,tick,id,f.count,in[i].count,NULL))goto done;
        for(size_t j=0;j<f.count;j++)
            if(!f.ids[j] || (j && f.ids[j]<=f.ids[j-1]) || !mn_ss_insert(db,feat,tick,id,j,f.ids[j],NULL))goto done;
        for(size_t j=0;j<in[i].count;j++)
            if(!mn_ss_insert(db,obs,tick,id,j,in[i].items[j].attribute,in[i].items+j))goto done;
    }
    ok=mn_ss_matches(db,tick,in,n);
done:
    sqlite3_finalize(head);sqlite3_finalize(obj);sqlite3_finalize(feat);sqlite3_finalize(obs);
    return mn_ss_end(db,standalone,ok);
}

/* A savepoint cannot isolate a shared-cache reader in dirty-read mode.
 * Require isolation without changing the caller's connection settings. */
static inline int mn_ss_isolated(sqlite3 *db){
    sqlite3_stmt *q=NULL;
    int ok=sqlite3_prepare_v2(db,"PRAGMA read_uncommitted",-1,&q,NULL)==SQLITE_OK &&
           sqlite3_step(q)==SQLITE_ROW && sqlite3_column_type(q,0)==SQLITE_INTEGER &&
           sqlite3_column_int(q,0)==0 && sqlite3_step(q)==SQLITE_DONE;
    return sqlite3_finalize(q)==SQLITE_OK && ok;
}

/* Match a specific host tick. The returned index follows binary ID order.
 * A nested savepoint preserves the caller's snapshot and transaction. */
static inline int mn_sensus_recall(sqlite3 *db,sqlite3_int64 tick,M3FeatureSet cue,
    double threshold,double margin,double confidence,int *conflict){
    sqlite3_stmt *q=NULL,*obs=NULL;
    M3IdentityRow rows[64];
    uint32_t (*features)[256]=NULL;
    size_t n=0;
    int rc,status=-1,result=-3;
    int standalone=db && sqlite3_get_autocommit(db);
    if(!db || !conflict || tick<1 || !mn_ss_isolated(db) || !mn_ss_sql(db,"SAVEPOINT mn_sensus_frame"))return -3;
    features=calloc(64,sizeof *features);
    if(!features || sqlite3_prepare_v2(db,
       "SELECT o.id,o.nf,o.no,h.n FROM main.mn_ss_objects o JOIN main.mn_ss_frames h ON h.t=o.t "
       "WHERE o.t=?1 AND o.no=(SELECT count(*) FROM main.mn_ss_obs b WHERE b.t=o.t AND b.id=o.id) "
       /* A count alone cannot establish contiguous observation positions.
        * The primary key ensures uniqueness; constrain the integer domain. */
       "AND NOT EXISTS (SELECT 1 FROM main.mn_ss_obs b WHERE b.t=o.t AND b.id=o.id "
       "AND (typeof(b.pos)<>'integer' OR b.pos<0 OR b.pos>=o.no)) "
       "ORDER BY o.id COLLATE BINARY",-1,&q,NULL) || sqlite3_bind_int64(q,1,tick))goto done;
    size_t expected=0;
    while((rc=sqlite3_step(q))==SQLITE_ROW){
        if(n==64 || sqlite3_column_type(q,0)!=SQLITE_TEXT)goto done;
        for(int j=1;j<=3;j++){
            sqlite3_int64 v=sqlite3_column_int64(q,j);
            if(sqlite3_column_type(q,j)!=SQLITE_INTEGER || v<1 || v>(j==3?64:256))goto done;
        }
        expected=sqlite3_column_int(q,3);
        const char *id=(const char *)sqlite3_column_text(q,0);
        if(!id || !*id || strlen(id)!=(size_t)sqlite3_column_bytes(q,0))goto done;
        char *copy=malloc(strlen(id)+1);
        if(!copy)goto done;
        strcpy(copy,id);
        rows[n]=(M3IdentityRow){copy,{features[n],(size_t)sqlite3_column_int(q,1)},1};
        n++;
    }
    if(rc!=SQLITE_DONE || !n || n!=expected)goto done;
    sqlite3_finalize(q);q=NULL;
    if(sqlite3_prepare_v2(db,"SELECT id,pos,f FROM main.mn_ss_features WHERE t=? ORDER BY id COLLATE BINARY,pos",-1,&q,NULL) ||
       sqlite3_bind_int64(q,1,tick))goto done;
    for(size_t i=0;i<n;i++)for(size_t j=0;j<rows[i].features.count;j++){
        if(sqlite3_step(q)!=SQLITE_ROW || sqlite3_column_type(q,0)!=SQLITE_TEXT ||
           sqlite3_column_type(q,1)!=SQLITE_INTEGER || sqlite3_column_type(q,2)!=SQLITE_INTEGER ||
           sqlite3_column_int64(q,1)!=(sqlite3_int64)j)goto done;
        const char *id=(const char *)sqlite3_column_text(q,0);
        sqlite3_int64 value=sqlite3_column_int64(q,2);
        if(!id || strcmp(id,rows[i].object_id) || strlen(id)!=(size_t)sqlite3_column_bytes(q,0) ||
           value<1 || value>UINT32_MAX)goto done;
        features[i][j]=(uint32_t)value;
    }
    if(sqlite3_step(q)!=SQLITE_DONE ||
       sqlite3_prepare_v2(db,"SELECT id,a,v,seen,c FROM main.mn_ss_obs WHERE t=? ORDER BY id COLLATE BINARY,pos",-1,&obs,NULL) ||
       sqlite3_bind_int64(obs,1,tick))goto done;
    result=mn_sensus_match_snapshot(obs,cue,rows,n,threshold,margin,confidence,&status);
done:
    sqlite3_finalize(q);sqlite3_finalize(obs);
    for(size_t i=0;i<n;i++)free((void *)rows[i].object_id);
    free(features);
    if(!mn_ss_end(db,standalone,result!=-3))return -3;
    if(result>=0 || result==-4)*conflict=status;
    return result;
}
/* The host must independently authenticate and project the source receipts
 * for this tick. Return 1 only for a complete eligible frame. Borrowed data
 * must remain valid until publication or recall returns. Do not derive it from mn_ss_*.
 * The reader must preserve the transaction and perform no writes. */
typedef int (*MnSensusSource)(sqlite3 *,sqlite3_int64,void *,
                              const MnSensusInput **,size_t *);

/* Host supplies trusted, tick-filtered SELECTs over authenticated receipts.
 * Header returns exactly one (tick, object count, authorized) row. Remaining
 * queries follow the projection readers' contracts. Bind ?1 to the tick.
 * Use dedicated scratch storage per operation, discard on failure. */
typedef struct {
    const char *header,*objects,*features,*observations;
    MnSensusInput *rows;
    size_t row_capacity;
    char *names;
    size_t name_bytes;
    uint32_t *ids;
    size_t id_capacity;
    M3Observation *items;
    size_t item_capacity;
} MnSensusReceipts;

static inline int mn_sensus_frame_receipts(sqlite3 *db,sqlite3_int64 tick,void *ctx,
    const MnSensusInput **out,size_t *count){
    MnSensusReceipts *s=ctx;
    if(!db || !s || !out || !count || tick<1 || sqlite3_get_autocommit(db) ||
       !mn_ss_isolated(db))return 0;
    const char *sql[]={s->header,s->objects,s->features,s->observations};
    size_t n=0;
    for(int i=0;i<4;i++){
        sqlite3_stmt *q=NULL;
        int ok=sql[i] && !sqlite3_prepare_v2(db,sql[i],-1,&q,NULL) && q &&
               sqlite3_stmt_readonly(q) && !sqlite3_bind_int64(q,1,tick);
        if(ok && i==0){
            ok=sqlite3_column_count(q)==3 && sqlite3_step(q)==SQLITE_ROW &&
               sqlite3_column_type(q,0)==SQLITE_INTEGER && sqlite3_column_int64(q,0)==tick &&
               sqlite3_column_type(q,1)==SQLITE_INTEGER &&
               sqlite3_column_type(q,2)==SQLITE_INTEGER && sqlite3_column_int64(q,2)==1;
            if(ok){
                sqlite3_int64 v=sqlite3_column_int64(q,1);
                ok=v>0 && v<=64 && (size_t)v<=s->row_capacity && sqlite3_step(q)==SQLITE_DONE;
                if(ok)n=(size_t)v;
            }
        }else if(ok && i==1)ok=mn_sensus_project_objects(q,s->rows,n,s->names,s->name_bytes);
        else if(ok && i==2)ok=mn_sensus_project_features(q,s->rows,n,s->ids,s->id_capacity);
        else if(ok)ok=mn_sensus_project_receipts(q,s->rows,n,s->items,s->item_capacity);
        if(sqlite3_finalize(q) || !ok)return 0;
    }
    *out=s->rows;
    *count=n;
    return 1;
}

/* Publication calls the read-only source twice on success. The second
 * read must still authorize the exact stored frame after insert triggers. */
static inline int mn_sensus_publish_bound(sqlite3 *db,sqlite3_int64 tick,
    MnSensusSource source,void *context){
    const MnSensusInput *in=NULL;
    size_t n=0;
    if(!db || tick<1 || !source || !mn_ss_isolated(db))return 0;
    int standalone=sqlite3_get_autocommit(db);
    if(!mn_ss_sql(db,"SAVEPOINT mn_sensus_frame"))return 0;
    int ok=source(db,tick,context,&in,&n)==1 && mn_sensus_publish(db,tick,in,n);
    if(ok){
        in=NULL;
        n=0;
        ok=source(db,tick,context,&in,&n)==1 && in && n && n<=64 &&
           mn_ss_matches(db,tick,in,n);
    }
    return mn_ss_end(db,standalone,ok);
}

enum { MN_SS_REFUSED=0, MN_SS_REBUILT=1, MN_SS_VERIFIED=2 };

/* Explicit restart recovery. Only append missing ticks in clock order.
 * Any surviving row requires a complete match. Never patch a partial frame. */
static inline int mn_sensus_recover_receipts(sqlite3 *db,sqlite3_int64 tick,
                                            MnSensusReceipts *src){
    if(!db || tick<1 || !src || !mn_ss_isolated(db))return MN_SS_REFUSED;
    int standalone=sqlite3_get_autocommit(db);
    if(!mn_ss_sql(db,"SAVEPOINT mn_sensus_frame"))return MN_SS_REFUSED;
    sqlite3_stmt *q=NULL;
    int result=MN_SS_REFUSED;
    int rc=sqlite3_prepare_v2(db,
        "SELECT 1 FROM main.mn_ss_frames WHERE t=?1 UNION ALL "
        "SELECT 1 FROM main.mn_ss_objects WHERE t=?1 UNION ALL "
        "SELECT 1 FROM main.mn_ss_features WHERE t=?1 UNION ALL "
        "SELECT 1 FROM main.mn_ss_obs WHERE t=?1 LIMIT 1",-1,&q,NULL);
    if(rc==SQLITE_OK && !sqlite3_bind_int64(q,1,tick))rc=sqlite3_step(q);
    if(sqlite3_finalize(q)==SQLITE_OK){
        if(rc==SQLITE_DONE){
            if(mn_sensus_publish_bound(db,tick,mn_sensus_frame_receipts,src))
                result=MN_SS_REBUILT;
        }else if(rc==SQLITE_ROW){
            const MnSensusInput *in=NULL;
            size_t n=0;
            if(mn_sensus_frame_receipts(db,tick,src,&in,&n) && mn_ss_matches(db,tick,in,n))
                result=MN_SS_VERIFIED;
        }
    }
    return mn_ss_end(db,standalone,result!=MN_SS_REFUSED)?result:MN_SS_REFUSED;
}

/* Verify existing ticks and append missing suffix frames atomically.
 * The host owns the ordered tick list and any enclosing transaction. */
static inline int mn_sensus_recover_batch(sqlite3 *db,const sqlite3_int64 *ticks,
                                         size_t count,MnSensusReceipts *src){
    if(!db || !src || !ticks || !count || ticks[0]<1 || !mn_ss_isolated(db))return 0;
    for(size_t i=1;i<count;i++)if(ticks[i]<=ticks[i-1])return 0;
    int standalone=sqlite3_get_autocommit(db);
    if(!mn_ss_sql(db,"SAVEPOINT mn_sensus_frame"))return 0;
    int ok=1;
    for(size_t i=0;ok && i<count;i++)
        ok=mn_sensus_recover_receipts(db,ticks[i],src)!=MN_SS_REFUSED;
    /* Later inserts may have changed earlier receipts through triggers. */
    for(size_t i=0;ok && i<count;i++){
        const MnSensusInput *in=NULL;
        size_t n=0;
        ok=mn_sensus_frame_receipts(db,ticks[i],src,&in,&n) &&
           mn_ss_matches(db,ticks[i],in,n);
    }
    return mn_ss_end(db,standalone,ok);
}

/* Trusted host SELECT returns authorized ticks through ?1 in chronological
 * order. Count and endpoints come independently from the host checkpoint.
 * Scratch is private to this call and must not alias receipt buffers. */
static inline int mn_ss_cursor_impl(sqlite3 *db,const char *sql,
    sqlite3_int64 first,sqlite3_int64 last,size_t expected,
    sqlite3_int64 *ticks,size_t capacity,const sqlite3_int64 *checkpoint,MnSensusReceipts *src){
    if(!db || !sql || !src || (!ticks && !checkpoint) || !expected || expected>capacity ||
       first<1 || last<first || !mn_ss_isolated(db))return 0;
    const sqlite3_int64 *sequence=checkpoint ? checkpoint : ticks;
    int standalone=sqlite3_get_autocommit(db);
    if(!mn_ss_sql(db,"SAVEPOINT mn_sensus_frame"))return 0;
    int ok=1;
    for(int pass=0;ok && pass<2;pass++){
        sqlite3_stmt *q=NULL;
        ok=!sqlite3_prepare_v2(db,sql,-1,&q,NULL) && q &&
           sqlite3_stmt_readonly(q) && sqlite3_column_count(q)==1 &&
           !sqlite3_bind_int64(q,1,last);
        for(size_t i=0;ok && i<expected;i++){
            ok=sqlite3_step(q)==SQLITE_ROW && sqlite3_column_type(q,0)==SQLITE_INTEGER;
            if(!ok)break;
            sqlite3_int64 t=sqlite3_column_int64(q,0);
            ok=(i ? t>sequence[i-1] : t==first) && ((!checkpoint && !pass) || sequence[i]==t);
            if(!checkpoint && !pass)ticks[i]=t;
        }
        ok=ok && sequence[expected-1]==last && sqlite3_step(q)==SQLITE_DONE;
        if(sqlite3_finalize(q))ok=0;
        if(ok && !pass)ok=mn_sensus_recover_batch(db,sequence,expected,src);
    }
    return mn_ss_end(db,standalone,ok);
}

static inline int mn_sensus_recover_cursor(sqlite3 *db,const char *sql,
    sqlite3_int64 first,sqlite3_int64 last,size_t expected,
    sqlite3_int64 *ticks,size_t capacity,MnSensusReceipts *src){
    return mn_ss_cursor_impl(db,sql,first,last,expected,ticks,capacity,NULL,src);
}

/* Host owns an independent immutable checkpoint for both passes.
 * Compare every row before recovery and again before releasing the savepoint. */
static inline int mn_sensus_recover_identity(sqlite3 *db,const char *sql,
    const sqlite3_int64 *checkpoint,size_t count,MnSensusReceipts *src){
    if(!checkpoint || !count)return 0;
    return mn_ss_cursor_impl(db,sql,checkpoint[0],checkpoint[count-1],count,
                             NULL,count,checkpoint,src);
}

/* Independent host frames must remain immutable and separate from receipt
 * scratch until release. The host authenticates their provenance. */
typedef struct {
    sqlite3_int64 tick;
    const MnSensusInput *rows;
    size_t count;
} MnSensusCheckpointFrame;

static inline int mn_sensus_recover_content(sqlite3 *db,const char *sql,
    const sqlite3_int64 *ticks,size_t count,MnSensusReceipts *src,
    const MnSensusCheckpointFrame *frames){
    if(!db || !sql || !ticks || !count || !src || !frames || !mn_ss_isolated(db))return 0;
    int standalone=sqlite3_get_autocommit(db);
    if(!mn_ss_sql(db,"SAVEPOINT mn_sensus_frame"))return 0;
    int ok=1;
    for(size_t k=0;ok && k<count;k++){
        const MnSensusInput *in=NULL;
        size_t n=0;
        ok=frames[k].tick==ticks[k] && frames[k].rows &&
           mn_sensus_frame_receipts(db,ticks[k],src,&in,&n) && n==frames[k].count;
        for(size_t i=0;ok && i<n;i++){
            const MnSensusInput *ref=frames[k].rows+i;
            M3FeatureSet f=in[i].row.features;
            ok=ref->row.object_id && !strcmp(ref->row.object_id,in[i].row.object_id) &&
               ref->row.eligible==in[i].row.eligible && ref->row.features.ids &&
               ref->row.features.count==f.count &&
               !memcmp(f.ids,ref->row.features.ids,f.count*sizeof *f.ids) &&
               ref->items && ref->count==in[i].count;
            for(size_t j=0;ok && j<ref->count;j++){
                const M3Observation *a=ref->items+j,*b=in[i].items+j;
                ok=a->attribute==b->attribute && a->value==b->value &&
                   a->observed==b->observed && a->confidence==b->confidence;
            }
        }
    }
    if(ok)ok=mn_sensus_recover_identity(db,sql,ticks,count,src);
    /* A trigger may change a later receipt before it is materialized. */
    for(size_t k=0;ok && k<count;k++)
        ok=mn_ss_matches(db,ticks[k],frames[k].rows,frames[k].count);
    return mn_ss_end(db,standalone,ok);
}

/* Load independent host projections in the same snapshot as recovery.
 * Each checkpoint reader needs separate scratch, disjoint from src. */
static inline int mn_sensus_recover_persisted(sqlite3 *db,const char *sql,
    const sqlite3_int64 *ticks,size_t count,MnSensusReceipts *src,
    MnSensusReceipts *readers,MnSensusCheckpointFrame *frames,size_t capacity){
    if(!db || !sql || !ticks || !count || count>capacity || !src ||
       !readers || !frames || !mn_ss_isolated(db))return 0;
    int standalone=sqlite3_get_autocommit(db);
    if(!mn_ss_sql(db,"SAVEPOINT mn_sensus_frame"))return 0;
    int ok=1;
    for(size_t i=0;ok && i<count;i++){
        frames[i].tick=ticks[i];
        ok=mn_sensus_frame_receipts(db,ticks[i],readers+i,&frames[i].rows,&frames[i].count);
    }
    if(ok)ok=mn_sensus_recover_content(db,sql,ticks,count,src,frames);
    for(size_t i=0;ok && i<count;i++){
        const MnSensusInput *in=NULL;
        size_t n=0;
        ok=mn_sensus_frame_receipts(db,ticks[i],readers+i,&in,&n) &&
           mn_ss_matches(db,ticks[i],in,n);
    }
    return mn_ss_end(db,standalone,ok);
}

static inline int mn_sensus_recall_bound(sqlite3 *db,sqlite3_int64 tick,M3FeatureSet cue,
    double threshold,double margin,double confidence,int *conflict,
    MnSensusSource source,void *context){
    const MnSensusInput *in=NULL;
    size_t n=0;
    int result=-3,status=-1;
    int standalone=db && sqlite3_get_autocommit(db);
    if(!db || tick<1 || !source || !conflict || !mn_ss_isolated(db) || !mn_ss_sql(db,"SAVEPOINT mn_sensus_frame"))return -3;
    if(source(db,tick,context,&in,&n)!=1 || !in || !n || n>64 ||
       !mn_ss_matches(db,tick,in,n))goto done;
    result=mn_sensus_recall(db,tick,cue,threshold,margin,confidence,&status);
done:
    if(!mn_ss_end(db,standalone,result!=-3))return -3;
    if(result>=0 || result==-4)*conflict=status;
    return result;
}
#endif
