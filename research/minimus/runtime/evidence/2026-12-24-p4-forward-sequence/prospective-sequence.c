#define MINIMUS_CLI_ENTRY minimus_production_main
#include "lifecycle.c"
#include <assert.h>
/* Isolated research replay. The input is the current owned observation tick,
 * not a desired retrieval ID, target action, or policy's later reconstruction.
 * This uses the frozen final snapshot's active flags; not a historical full
 * runtime checkpoint. No recall/motor-policy changes. */
static const char *query=
"WITH ev AS (SELECT e.id,e.tick,e.source,json_extract(e.payload_json,'$.text') text,CASE WHEN e.source LIKE 'virtual-world:small-tower:minimus-autonomous-life:observation:%' THEN 'o' ELSE 'a' END role,"
"(SELECT CASE WHEN count(*)=1 THEN min(m.id) ELSE NULL END FROM memories m WHERE m.source_event_id=e.id AND m.created_tick=e.tick AND m.source=e.source AND m.kind=e.kind AND m.external=e.external AND m.evidence_class=e.evidence_class AND m.text=json_extract(e.payload_json,'$.text') AND m.active=1) mid "
"FROM events e WHERE e.tick<=?1 AND e.kind='virtual_world_observation' AND e.external=0 AND e.evidence_class='lived_runtime_memory' AND (e.source LIKE 'virtual-world:small-tower:minimus-autonomous-life:observation:%' OR e.source LIKE 'virtual-world:small-tower:minimus-autonomous-life:action:%')),"
"obs AS (SELECT e.*, (SELECT CASE WHEN count(*)=1 THEN min(a.text) END FROM ev a WHERE a.role='a' AND a.tick=e.tick-1 AND a.mid IS NOT NULL) prior_text,"
"(SELECT CASE WHEN count(*)=1 THEN min(a.mid) END FROM ev a WHERE a.role='a' AND a.tick=e.tick-1) prior_id,"
"(SELECT CASE WHEN count(*)=1 THEN min(a.mid) END FROM ev a WHERE a.role='a' AND a.tick=e.tick+1) next_id,"
"(SELECT CASE WHEN count(*)=1 THEN min(a.text) END FROM ev a WHERE a.role='a' AND a.tick=e.tick+1 AND a.mid IS NOT NULL) next_text FROM ev e WHERE e.role='o'),"
"current AS (SELECT * FROM obs WHERE tick=?1),"
"peers AS (SELECT p.* FROM obs p,current c WHERE p.tick<c.tick AND p.text=c.text),"
"pairs AS (SELECT p.* FROM peers p,current c WHERE p.prior_id IS NOT NULL AND p.prior_text=c.prior_text),"
"unknown AS (SELECT count(*) n FROM peers WHERE mid IS NULL OR (tick>1 AND prior_id IS NULL)) "
"SELECT json_object('tick',?1,'observation_id',c.mid,'observation',c.text,'predecessor_id',c.prior_id,'predecessor',c.prior_text,"
"'obs_peers',(SELECT count(*) FROM peers),'pair_peers',(SELECT count(*) FROM pairs),'unknown_peers',(SELECT n FROM unknown),"
"'obs_candidate',CASE WHEN c.mid IS NOT NULL AND (SELECT count(*) FROM current)=1 AND (SELECT count(*) FROM peers)=1 AND (SELECT count(*) FROM peers WHERE mid IS NOT NULL AND next_id IS NOT NULL)=1 THEN (SELECT next_id FROM peers) END,"
"'pair_candidate',CASE WHEN c.mid IS NOT NULL AND c.prior_id IS NOT NULL AND (SELECT count(*) FROM current)=1 AND (SELECT n FROM unknown)=0 AND (SELECT count(*) FROM pairs)=1 AND (SELECT count(*) FROM pairs WHERE mid IS NOT NULL AND next_id IS NOT NULL)=1 THEN (SELECT next_id FROM pairs) END,"
"'pair_ids',json((SELECT json_group_array(mid) FROM (SELECT mid FROM pairs ORDER BY tick,id)))) FROM current c";
int main(int argc,char **argv){
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL,*v=NULL; char before[65],after[65]; int rc,n=0;
 assert((argc==2||argc==3)&&sqlite3_open_v2(argv[1],&db,SQLITE_OPEN_READONLY,NULL)==SQLITE_OK&&sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK&&EXEC("BEGIN")&&minimus_state_digest(db,before));
 assert(sqlite3_prepare_v2(db,"SELECT DISTINCT tick FROM events WHERE kind='virtual_world_observation' AND external=0 AND evidence_class='lived_runtime_memory' AND source LIKE 'virtual-world:small-tower:minimus-autonomous-life:observation:%' AND tick<=?1 ORDER BY tick",-1,&q,NULL)==SQLITE_OK);
 assert(sqlite3_bind_int64(q,1,argc==3?atoll(argv[2]):INT64_MAX)==SQLITE_OK);
 assert(sqlite3_prepare_v2(db,query,-1,&v,NULL)==SQLITE_OK);
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  assert(sqlite3_bind_int64(v,1,sqlite3_column_int64(q,0))==SQLITE_OK);
  while((rc=sqlite3_step(v))==SQLITE_ROW){puts(col_text(v,0));n++;}
  assert(rc==SQLITE_DONE&&sqlite3_reset(v)==SQLITE_OK&&sqlite3_clear_bindings(v)==SQLITE_OK);
 }
 assert(rc==SQLITE_DONE);sqlite3_finalize(v);sqlite3_finalize(q);
 assert(minimus_state_digest(db,after)&&!strcmp(before,after)&&EXEC("ROLLBACK")&&sqlite3_close(db)==SQLITE_OK);
 fprintf(stderr,"%d source-bound cue rows; digest unchanged\n",n);return 0;
}
