/* Same bounded attention habituation as ANIMUS. Scratch ranking only. */
#ifndef MINIMUS_HABITUATION_H
#define MINIMUS_HABITUATION_H
#include <stdlib.h>
#include <string.h>
#include <sqlite3.h>
static int identity_balance_apply(sqlite3 *db){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_IDENTITY_BALANCE");
 if(!mode||strcmp(mode,"1"))return 1;
 return sqlite3_exec(db,
 "UPDATE temp.rt10_direct AS d SET score=score-.40*d.access "
 "WHERE d.concern_hit=0 AND NOT EXISTS(SELECT 1 FROM temp.rt10_query) "
 /* Canonically admitted reconstructions need not carry the legacy pin tag. */
 "AND (EXISTS(SELECT 1 FROM json_each(d.tags_json) WHERE value='pinned') "
 "OR EXISTS(SELECT 1 FROM main.memories m WHERE m.id=d.id AND m.authored=1 "
 "AND m.external=0 AND m.evidence_class='reconstructed_preawakening_memory')) "
 "AND EXISTS(SELECT 1 FROM temp.rt10_scope WHERE required=1) "
 "AND EXISTS(SELECT 1 FROM temp.rt10_memory_owned o WHERE o.id=d.id)",
 NULL,NULL,NULL)==SQLITE_OK;
}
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
