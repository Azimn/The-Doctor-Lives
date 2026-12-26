#ifndef MINIMUS_SENSUS_OBSERVATIONS_H
#define MINIMUS_SENSUS_OBSERVATIONS_H
#include "../m3/weather_sensus.h"
#include <string.h>
#ifndef PROBE_SQLITE_ABI
#include <sqlite3.h>
#endif

/* Caller owns the connection, snapshot, eligibility filter and statement.
 * Supply an unstepped query returning object ID, attribute ID, value ID,
 * observed flag and confidence. Include both cue and prior rows.
 * Reset or finalize after use. No result pointers borrow SQLite storage.
 * An empty query is not evidence of a match. Use m3_group_observations
 * directly for an intentionally empty record. */
static inline int mn_sensus_read_observations(sqlite3_stmt *q,const char *id,
                                              M3EvidenceBuffer *buffer,M3ObjectEvidence *out){
    M3Observation items[M3_OBSERVATION_LIMIT];
    size_t n=0;
    int rc;
    /* A cursor already positioned on a row would silently omit evidence
     * on the next step. Leave it positioned for the caller to reset. */
    if(!q || sqlite3_stmt_busy(q) || !id || !*id || !buffer || !out || sqlite3_column_count(q)!=5 ||
       !sqlite3_stmt_readonly(q))return -3;
    while((rc=sqlite3_step(q))==SQLITE_ROW){
        /* SQLite may recompile SELECT * on the first step after DDL.
         * Validate the actual projection before reading any columns. */
        if(!n && sqlite3_column_count(q)!=5)return -3;
        if(n==M3_OBSERVATION_LIMIT || sqlite3_column_type(q,0)!=SQLITE_TEXT)return -3;
        const char *owner=(const char *)sqlite3_column_text(q,0);
        if(!owner || (size_t)sqlite3_column_bytes(q,0)!=strlen(id) || strcmp(owner,id))return -3;
        for(int i=1;i<=3;i++)if(sqlite3_column_type(q,i)!=SQLITE_INTEGER)return -3;
        int type=sqlite3_column_type(q,4);
        if(type!=SQLITE_INTEGER && type!=SQLITE_FLOAT)return -3;
        sqlite3_int64 attr=sqlite3_column_int64(q,1),value=sqlite3_column_int64(q,2);
        sqlite3_int64 observed=sqlite3_column_int64(q,3);
        if(attr<1 || attr>UINT32_MAX || value<1 || value>UINT32_MAX ||
           (observed!=0 && observed!=1))return -3;
        items[n++]=(M3Observation){(uint32_t)attr,(uint32_t)value,(int)observed,
                                  sqlite3_column_double(q,4)};
    }
    if(rc!=SQLITE_DONE || !n)return -3;
    return m3_group_observations(id,items,n,buffer,out);
}
#endif
