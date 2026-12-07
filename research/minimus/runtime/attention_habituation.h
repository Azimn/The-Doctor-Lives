/* Same bounded attention habituation as ANIMUS. Scratch ranking only. */
#ifndef MINIMUS_HABITUATION_H
#define MINIMUS_HABITUATION_H
#include <stdlib.h>
#include <string.h>
#include <sqlite3.h>
static int habituation_apply(sqlite3 *db,sqlite3_int64 tick){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_HABITUATION");
 sqlite3_stmt *q=NULL;int ok=0;
 if(!mode||strcmp(mode,"1"))return 1;
 if(sqlite3_prepare_v2(db,
 "UPDATE temp.rt10_direct AS d SET score=max(0.,score-.60*(1.0-(?1-m.last_rehearsed_tick)/24.0)*d.access) "
 "FROM main.memories m WHERE d.id=m.id AND m.rehearsal_count>0 "
 "AND m.last_rehearsed_tick<=?1 AND m.last_rehearsed_tick>?1-24 "
 "AND d.concern_hit=0 AND NOT EXISTS(SELECT 1 FROM temp.rt10_query) "
 "AND EXISTS(SELECT 1 FROM temp.rt10_scope WHERE required=1) "
 "AND EXISTS(SELECT 1 FROM temp.rt10_memory_owned o WHERE o.id=d.id)",
 -1,&q,NULL)==SQLITE_OK&&sqlite3_bind_int64(q,1,tick)==SQLITE_OK&&sqlite3_step(q)==SQLITE_DONE)ok=1;
 sqlite3_finalize(q);return ok;
}
#endif
