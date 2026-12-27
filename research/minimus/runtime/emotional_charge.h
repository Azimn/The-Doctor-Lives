/* Experimental event-bound retrieval pressure, same formula as ANIMUS.
 * Only called after certified memory scope. Updates scratch ranking only. */
#ifndef MINIMUS_EMOTIONAL_CHARGE_H
#define MINIMUS_EMOTIONAL_CHARGE_H
#include <stdlib.h>
#include <string.h>
#include <sqlite3.h>

static const char ec_query[] =
"WITH appraised AS ( "
" SELECT m.id,m.created_tick, "
"       CASE WHEN json_type(e.payload_json,'$.scalars.valence') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.valence'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.valence')) ELSE 0.0 END AS valence, "
"       CASE WHEN json_type(e.payload_json,'$.scalars.arousal') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.arousal'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.arousal')) ELSE 0.0 END AS arousal, "
"       CASE WHEN json_type(e.payload_json,'$.scalars.achievement') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.achievement'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.achievement')) ELSE 0.0 END AS achievement, "
"       CASE WHEN json_type(e.payload_json,'$.scalars.threat') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.threat'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.threat')) ELSE 0.0 END AS threat, "
"       CASE WHEN json_type(e.payload_json,'$.scalars.intimacy') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.intimacy'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.intimacy')) ELSE 0.0 END AS intimacy, "
"       CASE WHEN json_type(e.payload_json,'$.scalars.autonomy') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.autonomy'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.autonomy')) ELSE 0.0 END AS autonomy, "
"       CASE WHEN json_type(e.payload_json,'$.scalars.control') IN ('integer','real') AND abs(json_extract(e.payload_json,'$.scalars.control'))<=1 THEN abs(json_extract(e.payload_json,'$.scalars.control')) ELSE 0.0 END AS control "
" FROM temp.rt10_direct d JOIN temp.rt10_memory_owned o ON o.id=d.id "
" JOIN main.memories m ON m.id=d.id JOIN main.events e ON e.id=m.source_event_id "
" WHERE (SELECT required FROM temp.rt10_scope)=1 "
" AND d.access>0 AND (d.query_hits>0 OR NOT EXISTS(SELECT 1 FROM temp.rt10_query)) "
" AND m.active=1 AND m.authored=0 AND m.created_tick<=?1 "
" AND m.evidence_class IN ('lived_runtime_memory','external_statement') "
" AND e.evidence_class=m.evidence_class AND e.external=m.external "
" AND e.source=m.source AND e.kind=m.kind AND e.tick=m.created_tick "
" AND json_extract(e.payload_json,'$.text')=m.text "
" AND NOT EXISTS (SELECT 1 FROM json_each(m.tags_json) "
"                 WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld')) "
") "
"SELECT id,0.30*(0.50*valence+0.25*arousal+0.25*max(achievement,threat,intimacy,autonomy,control)) "
"          /(1.0+max(0,?1-created_tick)/120.0) AS charge "
"FROM appraised "
;

static int ec_apply(sqlite3 *db, sqlite3_int64 tick){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_CHARGE");
 const char *significance=getenv("PRETORIUS_EXPERIMENTAL_SIGNIFICANCE");
 sqlite3_stmt *q=NULL,*u=NULL;
 int rc,ok=0;
 if(!mode||strcmp(mode,"1"))return 1;
 /* Ownership is enforced again by membership in the scratch relations. */
 /* Index the existing transient candidate set, not the durable archive.
  * Only already-owned eligible candidates are appraised; a neutral or
  * unrelated archive entry never needs an UPDATE. */
 if(sqlite3_exec(db,"CREATE INDEX IF NOT EXISTS temp.rt10_charge_id ON rt10_direct(id)",
    NULL,NULL,NULL)!=SQLITE_OK||
    sqlite3_prepare_v2(db,ec_query,-1,&q,NULL)!=SQLITE_OK||
    sqlite3_bind_int64(q,1,tick)!=SQLITE_OK)goto done;
 if(sqlite3_prepare_v2(db,
    "UPDATE temp.rt10_direct SET score=score+min(0.45,?1*"
    "CASE WHEN ?3=1 AND concern_hit=1 THEN 1.5 ELSE 1.0 END)*access*"
    "CASE WHEN NOT EXISTS(SELECT 1 FROM temp.rt10_query) THEN 0.4 "
    "WHEN query_hits>0 THEN 1.0 ELSE 0.0 END WHERE id=?2 "
    "AND EXISTS(SELECT 1 FROM temp.rt10_scope WHERE required=1) "
    "AND EXISTS(SELECT 1 FROM temp.rt10_memory_owned WHERE id=?2)",
    -1,&u,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const unsigned char *id=sqlite3_column_text(q,0);
  double bonus=sqlite3_column_double(q,1);
  if(!id)goto done;
  if(bonus<=0.)continue;
  if(sqlite3_bind_double(u,1,bonus)!=SQLITE_OK||
     sqlite3_bind_text(u,2,(const char*)id,-1,SQLITE_TRANSIENT)!=SQLITE_OK||
     sqlite3_bind_int(u,3,significance&&!strcmp(significance,"1"))!=SQLITE_OK||
     sqlite3_step(u)!=SQLITE_DONE||sqlite3_reset(u)!=SQLITE_OK)goto done;
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(u);sqlite3_finalize(q);return ok;
}
#endif
