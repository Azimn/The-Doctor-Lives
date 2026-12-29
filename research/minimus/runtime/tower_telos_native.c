/* Native immediate Tower Telos transaction participant.
 * Caller must verify original provider event, canonical custody and subject
 * history before entry. Never an externally callable motor grant.
 * Prospective reserve/admission and state-version bump remain outer-owned;
 * completion reuses PF-T01 on the same write transaction. */
#include <sqlite3.h>
#include <string.h>
#include <stdint.h>
#include <limits.h>
#include <stdlib.h>
#define T_PREFIX "telos:native:tower:"
#define T_RID "telos_tower_"
#define T_OUT "telos:tower-outcome:"
int pf_complete(sqlite3 *,const char *,const char *);
static const char *tt_text(sqlite3_stmt *s,int i){
 const unsigned char *p=sqlite3_column_text(s,i);
 return sqlite3_column_type(s,i)==SQLITE_TEXT&&p&&strlen((const char*)p)==(size_t)sqlite3_column_bytes(s,i)?(const char*)p:NULL;
}
static int tt_eq(sqlite3_stmt *s,int i,const char *v){const char *p=tt_text(s,i);return p&&v&&!strcmp(p,v);}
static int tt_exec(sqlite3 *db,const char *sql){return sqlite3_exec(db,sql,NULL,NULL,NULL)==SQLITE_OK;}
static int tt_start(sqlite3 *db){return db&&!sqlite3_get_autocommit(db)&&sqlite3_txn_state(db,"main")==SQLITE_TXN_WRITE&&tt_exec(db,"SAVEPOINT tt_immediate");}
static int tt_end(sqlite3 *db,int rc){if(rc>=0&&tt_exec(db,"RELEASE tt_immediate"))return rc;tt_exec(db,"ROLLBACK TO tt_immediate");tt_exec(db,"RELEASE tt_immediate");return -1;}
static int tt_id(const char *s,size_t limit){
 size_t i,n;if(!s||!(n=strlen(s))||n>limit)return 0;
 for(i=0;i<n;i++)if(!((s[i]>='a'&&s[i]<='z')||(s[i]>='A'&&s[i]<='Z')||(s[i]>='0'&&s[i]<='9')||s[i]=='_'||s[i]=='-'))return 0;
 return 1;
}
/* SQLite path lookup alone accepts the first of conflicting bindings. */
#define TT_REVISION "(SELECT count(*) FROM json_each(p.state_pressure_json) WHERE key='tower_revision')=1 " \
 "AND json_type(p.state_pressure_json,'$.tower_revision')='text' " \
 "AND length(json_extract(p.state_pressure_json,'$.tower_revision'))=64 " \
 "AND json_extract(p.state_pressure_json,'$.tower_revision') NOT GLOB '*[^0-9a-f]*'"
#define TT_BINDING " (SELECT count(*) FROM json_each(b.value) WHERE key='epoch')=1 " \
 "AND (SELECT count(*) FROM json_each(b.value) WHERE key='source')=1 " \
 "AND json_type(b.value,'$.epoch')='text' AND length(json_extract(b.value,'$.epoch'))>0 " \
 "AND json_extract(b.value,'$.source')='2e2ffb0658dea77da4b6cece1b783ad236bf30ff' "
#define PREP(sql) (sqlite3_prepare_v2(db,(sql),-1,&q,NULL)==SQLITE_OK)
#define B(i,v) (sqlite3_bind_text(q,(i),(v),-1,SQLITE_TRANSIENT)==SQLITE_OK)
#define N(i,v) (sqlite3_bind_int64(q,(i),(v))==SQLITE_OK)
#define CLEAR do {sqlite3_finalize(q);q=NULL;} while(0)
/* Returns 1 for a new reservation, 0 for an identical existing open
 * intention, -1 for conflict. Does not reserve a physical motor request. */
int tt_reserve(sqlite3 *db,const char *pid,const char *choice,sqlite3_int64 tick){
 sqlite3_stmt *q=NULL;char *rid=NULL,*source=NULL,*description=NULL;const char *v;size_t n;sqlite3_int64 created;int rc=-1,changed;
 if(!tt_id(pid,100)||!tt_id(choice,64)||tick<0||!tt_start(db))return -1;
 rid=sqlite3_mprintf(T_RID "%s",pid);source=sqlite3_mprintf(T_PREFIX "%s",pid);
 if(!rid||!source||!PREP("SELECT p.tick,t.text,t.tick FROM policy_decisions p JOIN thoughts t ON t.generated_by=p.trigger||':'||p.id AND t.trigger=p.trigger JOIN meta h ON h.key='ipseity:tower-history:decision:'||p.id WHERE p.id=?1 AND p.selected_action=?2 AND ((p.trigger='noesis_world_affordance' AND json_type(p.state_pressure_json,'$.ipseity.required')='true') OR (p.trigger='native_situated_source_choice' AND " TT_REVISION " AND json_extract(h.value,'$.content[0].organ')='Noesis' AND json_extract(h.value,'$.content[0].mode')='intention' AND json_extract(h.value,'$.content[0].source_refs[0]')=p.id AND json_extract(h.value,'$.content[0].source_refs[1]')=t.id AND json_type(h.value,'$.content[0].external')='false')) AND json_extract(h.value,'$.phase')='decision' AND json_extract(h.value,'$.content[0].text')=t.text AND EXISTS(SELECT 1 FROM meta b WHERE b.key='small-tower:world-binding-v1' AND " TT_BINDING ") AND EXISTS(SELECT 1 FROM meta WHERE key='tick' AND value=CAST(?3 AS TEXT))")||!B(1,pid)||!B(2,choice)||!N(3,tick)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 /* SQLite integer access truncates fractional clocks and coerces text. */
 /* The intention must originate in this decision, including on replay. */
 if(sqlite3_column_type(q,0)!=SQLITE_INTEGER||sqlite3_column_type(q,2)!=SQLITE_INTEGER||
    sqlite3_column_int64(q,0)!=sqlite3_column_int64(q,2))goto done;
 created=sqlite3_column_int64(q,0);v=tt_text(q,1);
 if(created<0||created>tick||!v||strncmp(v,"I intend to ",12))goto done;
 description=sqlite3_mprintf("%s",v+12);if(!description)goto done;
 n=strlen(description);while(n&&description[n-1]=='.')description[--n]=0;
 if(!n||sqlite3_step(q)!=SQLITE_DONE)goto done;
 CLEAR;
 if(!PREP("INSERT OR IGNORE INTO commitments(id,created_tick,updated_tick,description,status,due_tick,importance,actor,source,outcome) VALUES(?1,?2,?3,?4,'open',NULL,.6,NULL,?5,NULL)")||!B(1,rid)||!N(2,created)||!N(3,tick)||!B(4,description)||!B(5,source)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 changed=sqlite3_changes(db);CLEAR;
 if(!PREP("SELECT source,description,status,outcome,created_tick FROM commitments WHERE id=?1 AND typeof(created_tick)='integer' AND typeof(updated_tick)='integer' AND updated_tick BETWEEN created_tick AND ?2")||!B(1,rid)||!N(2,tick)||sqlite3_step(q)!=SQLITE_ROW||!tt_eq(q,0,source)||!tt_eq(q,1,description)||!tt_eq(q,2,"open")||sqlite3_column_type(q,3)!=SQLITE_NULL||sqlite3_column_int64(q,4)!=created||sqlite3_step(q)!=SQLITE_DONE)goto done;
 rc=changed?1:0;
 done:CLEAR;sqlite3_free(rid);sqlite3_free(source);sqlite3_free(description);return tt_end(db,rc);
}
/* A verified provider event projection and exact admitted memory are required.
 * The host must independently authenticate the FULL source row including pid,
 * kind, operation and epoch. Receipt verification is not implemented here.
 * Returns 1 for first closure, 0 for exact prior closure or absent intention,
 * -1 for conflict. No clock/version change or independent commit. */
int tt_reconcile(sqlite3 *db,const char *pid,const char *kind,const char *op,const char *epoch,const char *event_id,const char *memory_id,const char *text,sqlite3_int64 tick){
 sqlite3_stmt *q=NULL;char *rid=NULL,*source=NULL,*key=NULL,*expected=NULL,*mem_event=NULL,*result=NULL,*action=NULL;const char *status,*v;int rc=-1,step;
 if(!tt_id(pid,100)||!tt_id(op,64)||!tt_id(epoch,63)||!tt_id(event_id,64)||!tt_id(memory_id,100)||!kind||!text||!*text||tick<0)return -1;
 if(!strcmp(kind,"completed"))status="kept";else if(!strcmp(kind,"action_failed"))status="broken";else return -1;
 if(!tt_start(db))return -1;
 rid=sqlite3_mprintf(T_RID "%s",pid);source=sqlite3_mprintf(T_PREFIX "%s",pid);key=sqlite3_mprintf(T_OUT "%s",pid);
 expected=sqlite3_mprintf("virtual-world:small-tower:%s:%s:%s",epoch,!strcmp(status,"kept")?"action":"observation",event_id);
 if(!rid||!source||!key||!expected||!PREP("SELECT c.source,p.selected_action FROM commitments c LEFT JOIN policy_decisions p ON p.id=?2 "
    /* Keep clock checks in the join. A mismatched decision must fail,
     * while an unknown commitment remains a no-op. */
    "AND typeof(p.tick)='integer' AND typeof(c.created_tick)='integer' AND typeof(c.updated_tick)='integer' "
    "AND p.tick=c.created_tick AND p.tick>=0 AND c.updated_tick BETWEEN c.created_tick AND ?3 "
    "AND (p.trigger='noesis_world_affordance' OR (p.trigger='native_situated_source_choice' AND " TT_REVISION ")) WHERE c.id=?1")||!B(1,rid)||!B(2,pid)||!N(3,tick))goto done;
 step=sqlite3_step(q);if(step==SQLITE_DONE){rc=0;goto done;}
 if(step!=SQLITE_ROW||!tt_eq(q,0,source)||!(v=tt_text(q,1))||!(action=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 CLEAR;
 if(strcmp(op,!strncmp(action,"move_",5)?"doctor_move":action))goto done;
 if(!PREP("SELECT m.source_event_id FROM memories m JOIN meta b ON b.key='small-tower:world-binding-v1' WHERE m.id=?1 AND m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND m.source=?2 AND m.text=?3 AND json_extract(b.value,'$.epoch')=?4 AND " TT_BINDING " AND EXISTS(SELECT 1 FROM meta WHERE key='tick' AND value=CAST(?5 AS TEXT))")||!B(1,memory_id)||!B(2,expected)||!B(3,text)||!B(4,epoch)||!N(5,tick)||sqlite3_step(q)!=SQLITE_ROW||!(v=tt_text(q,0))||!*v||!(mem_event=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 CLEAR;
 if(!PREP("SELECT json_object('commitment_id',?1,'origin_policy_id',?2,'status',?3,'source_memory_id',?4,'source_event_id',?5)")||!B(1,rid)||!B(2,pid)||!B(3,status)||!B(4,memory_id)||!B(5,mem_event)||sqlite3_step(q)!=SQLITE_ROW||!(v=tt_text(q,0))||!(result=sqlite3_mprintf("%s",v)))goto done;
 CLEAR;
 if(!PREP("SELECT c.status,c.outcome,h.value,CASE WHEN h.value IS NULL THEN 0 ELSE (SELECT count(*) FROM json_each(h.value))=5 AND NOT EXISTS(SELECT key,type,value FROM json_each(h.value) EXCEPT SELECT key,type,value FROM json_each(?2)) AND NOT EXISTS(SELECT key,type,value FROM json_each(?2) EXCEPT SELECT key,type,value FROM json_each(h.value)) END,"
    /* First closure requires this wake. Replay uses the stored closure tick. */
    "EXISTS(SELECT 1 FROM memories m JOIN events e ON e.id=m.source_event_id "
    "WHERE m.id=?4 AND m.created_tick=CASE WHEN h.value IS NULL THEN ?5 ELSE c.updated_tick END AND e.tick=m.created_tick "
    "AND e.source=m.source AND e.external=0 AND e.evidence_class=m.evidence_class "
    "AND e.kind=m.kind AND m.kind='virtual_world_observation' "
    /* A matching first field cannot authenticate a conflicting outcome. */
    "AND (SELECT count(*) FROM json_each(e.payload_json) WHERE key='text')=1 "
    "AND json_type(e.payload_json,'$.text')='text' AND json_extract(e.payload_json,'$.text')=m.text) "
    "FROM commitments c LEFT JOIN meta h ON h.key=?3 WHERE c.id=?1")||!B(1,rid)||!B(2,result)||!B(3,key)||!B(4,memory_id)||!N(5,tick)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 if(sqlite3_column_int(q,4)!=1)goto done;
 if(sqlite3_column_type(q,2)!=SQLITE_NULL){
  if(!tt_eq(q,0,status)||!tt_eq(q,1,text)||sqlite3_column_int(q,3)!=1)goto done;
  CLEAR;
  /* Legacy stores may predate the index. Never create it during replay.
   * If either identity is indexed, both must own this exact receipt. */
  if(!PREP("SELECT 1 FROM main.sqlite_master WHERE name='telos_provider_receipts' COLLATE NOCASE"))goto done;
  step=sqlite3_step(q);
  if(step==SQLITE_DONE){rc=0;goto done;}
  if(step!=SQLITE_ROW)goto done;
  CLEAR;
  if(!PREP("SELECT ledger_key,source,receipt FROM main.telos_provider_receipts "
           "WHERE ledger_key=?1 OR source=?2")||!B(1,key)||!B(2,expected))goto done;
  step=sqlite3_step(q);
  if(step==SQLITE_DONE){rc=0;goto done;}
  if(step==SQLITE_ROW&&tt_eq(q,0,key)&&tt_eq(q,1,expected)&&tt_eq(q,2,result)&&
     sqlite3_step(q)==SQLITE_DONE)rc=0;
  goto done;
 }
 if(!tt_eq(q,0,"open")||sqlite3_column_type(q,1)!=SQLITE_NULL)goto done;
 CLEAR;
 /* Exact replay returned above. Only a fresh event can close a different
  * immediate policy. Reuse the durable outcome ledger under the writer lock. */
 /* Keep the provider key in the same transaction and store as the receipt.
  * Existing receipts without a matching index entry retain the legacy guard. */
 if(!tt_exec(db,"CREATE TABLE IF NOT EXISTS main.telos_provider_receipts("
                "ledger_key TEXT PRIMARY KEY NOT NULL,source TEXT NOT NULL UNIQUE,receipt TEXT NOT NULL)"))goto done;
 if(!PREP("SELECT 1 FROM main.telos_provider_receipts WHERE source=?1")||
    !B(1,expected)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 CLEAR;
 if(!PREP("SELECT 1 FROM main.meta h "
          "LEFT JOIN main.telos_provider_receipts idx ON idx.ledger_key=h.key AND idx.receipt=h.value "
          "LEFT JOIN main.events e ON e.id=json_extract(h.value,'$.source_event_id') "
          "LEFT JOIN main.memories m ON m.id=json_extract(h.value,'$.source_memory_id') "
          /* If both links were pruned, compare the retained closure.
           * Refuse indistinguishable retries until provenance is restored. */
          "LEFT JOIN main.commitments prior ON prior.id=json_extract(h.value,'$.commitment_id') "
          "WHERE h.key GLOB '" T_OUT "*' AND "
          "(json_extract(h.value,'$.source_event_id')=?1 OR json_extract(h.value,'$.source_memory_id')=?2 "
          "OR e.source=?3 OR m.source=?3 "
          "OR (idx.source IS NULL AND e.source IS NULL AND m.source IS NULL AND "
          "(prior.outcome IS NULL OR (prior.status=?4 AND prior.outcome=?5)))) LIMIT 1")||
    !B(1,mem_event)||!B(2,memory_id)||!B(3,expected)||!B(4,status)||!B(5,text)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 CLEAR;
 if(!PREP("UPDATE commitments SET status=?1,outcome=?2,updated_tick=?3 WHERE id=?4 AND status='open' AND outcome IS NULL")||!B(1,status)||!B(2,text)||!N(3,tick)||!B(4,rid)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 CLEAR;
 if(!PREP("INSERT INTO meta(key,value) VALUES(?1,?2)")||!B(1,key)||!B(2,result)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 CLEAR;
 if(!PREP("INSERT INTO main.telos_provider_receipts(ledger_key,source,receipt) VALUES(?1,?2,?3)")||
    !B(1,key)||!B(2,expected)||!B(3,result)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 CLEAR;
 if(pf_complete(db,pid,result)<0)goto done;
 rc=1;
 done:CLEAR;sqlite3_free(rid);sqlite3_free(source);sqlite3_free(key);sqlite3_free(expected);sqlite3_free(mem_event);sqlite3_free(result);sqlite3_free(action);return tt_end(db,rc);
}
#undef PREP
#undef B
#undef N
#undef CLEAR
