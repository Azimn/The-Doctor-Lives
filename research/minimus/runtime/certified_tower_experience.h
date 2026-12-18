#ifndef MINIMUS_CERTIFIED_TOWER_EXPERIENCE_H
#define MINIMUS_CERTIFIED_TOWER_EXPERIENCE_H
#include "tower_experience.h"
/* Re-use the physical source identity parser from the sealed cursor.
 * Current perception and all eligible memory ownership are established
 * by the surrounding co_situated transaction before this read.
 */
static int tsp_tag(const char *,sqlite3_int64 *);
static int tx_copy_text(sqlite3_stmt *q,int column,char *out,size_t max){
 const char *v=col_text(q,column);
 size_t n;
 if(!v||!(n=strlen(v))||n>=max||sqlite3_column_bytes(q,column)!=(int)n)return 0;
 memcpy(out,v,n+1);
 return 1;
}
static size_t tx_room_length(const char *text){
 const char *end;
 if(!text||strncmp(text,"I am in my ",11))return 0;
 end=strpbrk(text+11,".!?");
 return end&&*end=='.'&&end>text+11?(size_t)(end-text)+1:0;
}
static int tx_same_room(const char *a,const char *b){
 size_t n=tx_room_length(a);
 return n&&n==tx_room_length(b)&&!strncmp(a,b,n);
}
/* Stream actual terminal ingress in physical order. A plain action receipt
 * without native Telos linkage is a procedural boundary, never a success
 * for reliability learning. The donor's original Python-only history is
 * retained but not silently certified as newly authenticated native data.
 * Both outcome receipts must agree with the event, protected memory,
 * commitment, policy, original-source hash and selected operation.
 * Rank mirrors the donor's most recent 64 closed commitments.
 */
static int co_tx_query(sqlite3 *db,sqlite3_stmt **q,const char *prefix,sqlite3_int64 wake){
 /* An explicit connection-local index avoids comparing every terminal
  * event with every materialized receipt. Always rebuild for this wake;
  * it stores projections only, not certification or ownership. */
 const char *load=
 "WITH ranked AS (SELECT p.id pid,p.selected_action action,p.tick policy_tick,"
 "c.id cid,c.status status,c.outcome outcome,c.updated_tick updated_tick,"
 "json_extract(p.state_pressure_json,'$.observation_memory_id') origin_id,"
 "row_number() OVER (ORDER BY c.updated_tick DESC,c.id DESC) rank "
 "FROM main.commitments c JOIN main.policy_decisions p ON c.source='telos:native:tower:'||p.id "
 "WHERE c.status IN ('kept','broken') AND c.updated_tick<=?1 "
 "AND p.trigger IN ('native_situated_source_choice','noesis_world_affordance')) "
 "INSERT INTO temp.tx_reports SELECT r.*,o.value,v.value,"
 "json_extract(o.value,'$.source_event_id') event_ref,"
 "json_extract(o.value,'$.source_memory_id') memory_ref "
 "FROM ranked r LEFT JOIN main.meta o ON o.key='telos:tower-outcome:'||r.pid "
 "LEFT JOIN main.meta v ON v.key='small-tower:native-verified-outcome:'||r.pid";
 const char *sql=
 "WITH terminal AS (SELECT e.*,substr(e.source,length(?1)+1) tag "
 "FROM main.events e WHERE substr(e.source,1,length(?1))=?1 AND e.tick<=?2 "
 "AND (substr(e.source,length(?1)+1,8)='action:L' OR "
 "(substr(e.source,length(?1)+1,13)='observation:L' AND "
 "json_extract(e.payload_json,'$.text')='I could not complete my intended activity.'))),"
 "ordered AS (SELECT t.*,CAST(substr(tag,instr(tag,':')+2) AS INTEGER) seq FROM terminal t) "
 "SELECT t.tag,t.seq,r.action,m.id,r.rank,r.status,"
 "CASE WHEN r.pid IS NULL OR r.proof_json IS NULL THEN 0 "
 "WHEN r.cid='telos_tower_'||r.pid AND r.updated_tick=t.tick "
 "AND json_extract(r.outcome_json,'$.commitment_id')=r.cid "
 "AND json_extract(r.outcome_json,'$.origin_policy_id')=r.pid "
 "AND json_extract(r.outcome_json,'$.status')=r.status "
 "AND json_extract(r.proof_json,'$.status')=r.status "
 "AND json_extract(r.proof_json,'$.memory_id')=m.id "
 "AND json_extract(r.proof_json,'$.event_id')=substr(t.tag,instr(t.tag,':')+1) "
 "AND length(json_extract(r.proof_json,'$.source_sha256'))=64 "
 "AND json_extract(r.proof_json,'$.source_sha256') NOT GLOB '*[^0-9a-f]*' "
 "AND substr(json_extract(r.proof_json,'$.source_sha256'),1,32)=substr(t.tag,-32) "
 "AND json_extract(r.proof_json,'$.operation')=CASE WHEN substr(r.action,1,5)='move_' "
 "THEN 'doctor_move' ELSE r.action END "
 "AND ((r.status='kept' AND substr(t.tag,1,8)='action:L') OR "
 "(r.status='broken' AND substr(t.tag,1,13)='observation:L')) "
 "AND m.source=t.source AND m.source_event_id=t.id AND m.kind=t.kind "
 "AND m.external=0 AND t.external=0 "
 "AND m.evidence_class='lived_runtime_memory' AND t.evidence_class=m.evidence_class "
 "AND m.text=r.outcome AND json_extract(t.payload_json,'$.text')=m.text "
 "AND m.created_tick=t.tick THEN 1 ELSE -1 END structural,"
 "CASE WHEN m.active=1 AND own.id IS NOT NULL THEN 1 ELSE 0 END owned,"
 "CASE WHEN origin.active=1 AND oo.id IS NOT NULL AND origin.external=0 "
 "AND origin.evidence_class='lived_runtime_memory' AND origin.created_tick=r.policy_tick "
 "AND substr(origin.source,1,length(?1)+12)=?1||'observation:' "
 "THEN origin.text ELSE NULL END prior,t.tick,r.pid "
 "FROM ordered t LEFT JOIN temp.tx_reports r ON r.event_ref=t.id "
 "LEFT JOIN main.memories m ON m.id=r.memory_ref "
 "LEFT JOIN rt10_memory_owned own ON own.id=m.id "
 "LEFT JOIN main.memories origin ON origin.id=r.origin_id "
 "LEFT JOIN rt10_memory_owned oo ON oo.id=origin.id "
 "ORDER BY t.seq,t.id";
 sqlite3_stmt *projection=NULL;
 int ready;
 if(!EXEC("CREATE TEMP TABLE IF NOT EXISTS tx_reports(pid,action,policy_tick,cid,status,outcome,updated_tick,origin_id,rank,outcome_json,proof_json,event_ref,memory_ref);"
          "CREATE INDEX IF NOT EXISTS temp.tx_reports_event ON tx_reports(event_ref);DELETE FROM temp.tx_reports"))return 0;
 ready=sqlite3_prepare_v2(db,load,-1,&projection,NULL)==SQLITE_OK&&
       sqlite3_bind_int64(projection,1,wake)==SQLITE_OK&&sqlite3_step(projection)==SQLITE_DONE;
 sqlite3_finalize(projection);
 return ready&&sqlite3_prepare_v2(db,sql,-1,q,NULL)==SQLITE_OK&&
  sqlite3_bind_text(*q,1,prefix,-1,SQLITE_TRANSIENT)==SQLITE_OK&&
  sqlite3_bind_int64(*q,2,wake)==SQLITE_OK;
}
static int co_tx_episode(sqlite3_stmt *q,const char *observation,TxEpisode *e){
 const char *tag=col_text(q,0),*prior,*status;
 sqlite3_int64 seq,rank;
 int structural=sqlite3_column_int(q,6);
 memset(e,0,sizeof *e);
 if(!tag||sqlite3_column_bytes(q,0)!=(int)strlen(tag)||!tsp_tag(tag,&seq)||
    seq<1||sqlite3_column_type(q,1)!=SQLITE_INTEGER||sqlite3_column_int64(q,1)!=seq||
    structural<0)return 0;
 e->sequence=(uint64_t)seq;
 /* Archived or non-owned outcomes interrupt procedures without conferring
  * positive/negative causal pressure. Missing context is likewise a gap.
  */
 if(!structural||sqlite3_column_int(q,7)!=1)return 1;
 prior=col_text(q,8);
 if(!tx_copy_text(q,2,e->action,sizeof e->action))return 0;
 if(strncmp(e->action,"move_",5)&&!prior){
  memset(e->action,0,sizeof e->action);
  return 1;
 }
 if(!tx_copy_text(q,3,e->memory,sizeof e->memory))return 0;
 rank=sqlite3_column_int64(q,4);
 status=col_text(q,5);
 if(!status||rank<1||(strcmp(status,"kept")&&strcmp(status,"broken")))return 0;
 e->rank=rank>TX_DEV_LIMIT?TX_DEV_LIMIT+1:(unsigned)rank;
 e->valid=1;
 e->success=!strcmp(status,"kept");
 if(strncmp(e->action,"move_",5)&&prior){
  e->same_room=tx_same_room(prior,observation);
  e->unchanged=e->same_room&&!strcmp(prior,observation);
 }
 return 1;
}
static int co_tower_experience(sqlite3 *db,const char *epoch,sqlite3_int64 wake,
 const char *observation,const char *const *keys,size_t n,TxAppraisal *out){
 sqlite3_stmt *q=NULL;
 TxState *s=NULL;
 TxEpisode e;
 char *prefix=sqlite3_mprintf("virtual-world:small-tower:%s:",epoch);
 int rc,ok=0;
 if(!prefix||!(s=sqlite3_malloc64(sizeof *s))||tx_init(s,keys,n)||
    !co_tx_query(db,&q,prefix,wake))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  if(!co_tx_episode(q,observation,&e)||tx_feed(s,&e))goto done;
 }
 if(rc!=SQLITE_DONE||sqlite3_reset(q)!=SQLITE_OK||tx_begin_procedure(s))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  if(!co_tx_episode(q,observation,&e)||tx_feed_procedure(s,&e))goto done;
 }
 if(rc!=SQLITE_DONE||tx_finish(s,out))goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(prefix);sqlite3_free(s);return ok;
}
/* Public experience report from the existing verified terminal stream.
 * Only non-private activities with an owned successful receipt and origin
 * are eligible. No arbitrary memory text, private thought or testimony is
 * copied into speech. Read-only, same epoch and strictly earlier tick. */
static const char *co_expression_activity_text(const char *operation){
 if(!strcmp(operation,"read"))return "Good day. I have done some reading recently.";
 if(!strcmp(operation,"tend"))return "Good day. I have tended the garden patch recently.";
 if(!strcmp(operation,"gather_fuel"))return "Good day. I have gathered wood for the hearth recently.";
 if(!strcmp(operation,"draw_water"))return "Good day. I have drawn water recently.";
 return NULL;
}
static int co_expression_activity(sqlite3 *db,const char *epoch,sqlite3_int64 wake,sqlite3_int64 after,
 const char **text,TxEpisode *selected){
 sqlite3_stmt *q=NULL;TxEpisode e;sqlite3_int64 tick;int rc,ok=0;
 char *prefix=sqlite3_mprintf("virtual-world:small-tower:%s:",epoch);
 *text=NULL;memset(selected,0,sizeof *selected);
 if(!prefix||after<0||after>=wake||!co_tx_query(db,&q,prefix,wake))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *candidate;
  if(!co_tx_episode(q,"",&e)||sqlite3_column_type(q,9)!=SQLITE_INTEGER)goto done;
  tick=sqlite3_column_int64(q,9);
  if(!e.valid||!e.success||e.rank>TX_DEV_LIMIT||tick<=after||tick>=wake)continue;
  candidate=co_expression_activity_text(e.action);
  if(candidate){*selected=e;*text=candidate;}
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_free(prefix);return ok;
}
static char *co_tx_ids(sqlite3 *db,char (*ids)[TX_ID_SIZE],unsigned count){
 sqlite3_str *s=sqlite3_str_new(db);
 unsigned i;
 char *result;
 if(!s||count>2*TX_RECENT){if(s)sqlite3_free(sqlite3_str_finish(s));return NULL;}
 sqlite3_str_appendchar(s,1,'[');
 for(i=0;i<count;i++){
  if(i)sqlite3_str_appendchar(s,1,',');
  /* IDs have already passed the kernel's restricted identifier check. */
  sqlite3_str_appendf(s,"\"%s\"",ids[i]);
 }
 sqlite3_str_appendchar(s,1,']');
 if(sqlite3_str_errcode(s)!=SQLITE_OK){sqlite3_free(sqlite3_str_finish(s));return NULL;}
 result=sqlite3_str_finish(s);
 return result;
}
#endif
