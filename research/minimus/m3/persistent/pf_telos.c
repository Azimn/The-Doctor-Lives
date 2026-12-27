/* PF-T01: private participant in the original canonical transaction.
 * The caller retains receipt authentication, subject admission and commit authority.
 * SQLite JSON1 required. All incoming strings are NUL-free trusted host data.
 * Return -1 on rejection, 0 on no-op, positive count on success.
 */
#include <sqlite3.h>
#include <string.h>
#include <stdarg.h>

#define PREFIX "telos:native:tower-prospective:"
#define META "telos:tower-prospective:"
#define DONE "telos:tower-prospective-completion:"
static sqlite3_stmt *query(sqlite3 *db,const char *fmt,...) {
    va_list ap; char *sql; sqlite3_stmt *s=NULL;
    va_start(ap,fmt);sql=sqlite3_vmprintf(fmt,ap);va_end(ap);
    if(sql){if(sqlite3_prepare_v2(db,sql,-1,&s,NULL)!=SQLITE_OK){sqlite3_finalize(s);s=NULL;}sqlite3_free(sql);}return s;
}
static int execq(sqlite3 *db,const char *fmt,...) {
    va_list ap;char *sql;int rc;
    va_start(ap,fmt);sql=sqlite3_vmprintf(fmt,ap);va_end(ap);
    if(!sql)return 0;
    rc=sqlite3_exec(db,sql,NULL,NULL,NULL);sqlite3_free(sql);return rc==SQLITE_OK;
}
static const char *txt(sqlite3_stmt *s,int i){return (const char *)sqlite3_column_text(s,i);}
static int eq(const char *a,const char *b){return a&&b&&!strcmp(a,b);}
/* Only the historical Noesis producer may use the legacy path. */
static int pf_policy_origin(sqlite3_stmt *s,int col,int *native){
    const char *origin;
    if(sqlite3_column_type(s,col)!=SQLITE_TEXT)return 0;
    origin=txt(s,col);
    if(!origin||strlen(origin)!=(size_t)sqlite3_column_bytes(s,col))return 0;
    *native=eq(origin,"native_situated_source_choice");
    return *native||eq(origin,"noesis_world_affordance");
}
static int start(sqlite3 *db){return db&&!sqlite3_get_autocommit(db)&&sqlite3_txn_state(db,"main")==SQLITE_TXN_WRITE&&execq(db,"SAVEPOINT pf_telos");}
static int finish(sqlite3 *db,int result){
    if(result>=0&&execq(db,"RELEASE pf_telos"))return result;
    execq(db,"ROLLBACK TO pf_telos");execq(db,"RELEASE pf_telos");return -1;
}
/* The exact reference goal serialization and prior-ID array are supplied by the
 * host; compare JSON structure against the sealed policy before writing either.
 */
int pf_reserve(sqlite3 *db,const char *pid,const char *choice,const char *raw,const char *thought,const char *prior_json){
    sqlite3_stmt *s=NULL;char *rid=NULL,*desc=NULL,*candidate=NULL;sqlite3_int64 created,tick;double importance;int result=-1,native=0;
    if(!pid||!*pid||!choice||!start(db))return -1;
    s=query(db,"SELECT tick,selected_action,json_extract(state_pressure_json,'$.prospective_goals'),"
      "(SELECT value FROM json_each(state_pressure_json,'$.prospective_goals.candidates') WHERE key=selected_action),"
      "(SELECT value FROM json_each(state_pressure_json,'$.prospective_goals.links') WHERE key=selected_action),trigger "
      "FROM policy_decisions WHERE id=%Q",pid);
    if(!s||sqlite3_step(s)!=SQLITE_ROW)goto done;
    if(sqlite3_column_type(s,2)==SQLITE_NULL){result=0;goto done;}
    if(!eq(txt(s,1),choice))goto done;
    if(sqlite3_column_type(s,3)==SQLITE_NULL|| (txt(s,4)&&!eq(txt(s,4),"[]"))){result=0;goto done;}
    if(!pf_policy_origin(s,5,&native))goto done;
    created=sqlite3_column_int64(s,0);candidate=sqlite3_mprintf("%s",txt(s,3));sqlite3_finalize(s);s=NULL;
    rid=sqlite3_mprintf("telos_prospective_%s",pid);
    if(!candidate||!rid||!raw||!thought||!*thought||!prior_json)goto done;
    s=query(db,"WITH c(v) AS (VALUES(%Q)),g(v) AS (VALUES(%Q)),e(v) AS (SELECT json_set(c.v,'$.id',%Q,'$.origin_policy_id',%Q,'$.description','return to '||json_extract(c.v,'$.room')||' to '||replace(json_extract(c.v,'$.target'),'_',' ')) FROM c) "
      "SELECT json_extract(e.v,'$.description'),json_extract(e.v,'$.importance'),CAST((SELECT value FROM meta WHERE key='tick') AS INTEGER) FROM c,g,e "
      "WHERE json_type(g.v)='object' AND json_type(c.v)='object' AND json_type(%Q)='array' AND json_array_length(%Q)=1 "
      "AND json_extract(%Q,'$[0]')=json_extract(c.v,'$.prior_memory_id') "
      "AND json_extract(c.v,'$.room') IN ('bedchamber','library','kitchen','laboratory','garden') "
      "AND json_extract(c.v,'$.target') IN ('read','work','study','inspect','diary','tea','cook','eat','rest','sleep','tend','prepare','gather_fuel','draw_water','preserve') "
      "AND %Q='move_'||json_extract(c.v,'$.room') AND json_extract(c.v,'$.importance') BETWEEN 0 AND 1 "
      "AND (SELECT count(*) FROM json_each(g.v))=(SELECT count(*) FROM json_each(e.v)) "
      "AND NOT EXISTS(SELECT key,type,value FROM json_each(g.v) EXCEPT SELECT key,type,value FROM json_each(e.v)) "
      "AND NOT EXISTS(SELECT key,type,value FROM json_each(e.v) EXCEPT SELECT key,type,value FROM json_each(g.v)) "
      "AND (SELECT count(*) FROM commitments WHERE source LIKE '" PREFIX "%%' AND status='open')<3 "
      "AND EXISTS(SELECT 1 FROM memories WHERE id=json_extract(c.v,'$.prior_memory_id') AND active=1 AND external=0 AND evidence_class='lived_runtime_memory' AND source_event_id IS NOT NULL) "
      "AND (%d=0 OR NOT EXISTS(SELECT 1 FROM commitments a JOIN meta m ON m.key='" META "'||a.id WHERE a.status='open' AND substr(a.source,1,length('" PREFIX "'))='" PREFIX "' AND json_extract(m.value,'$.epoch')=json_extract(c.v,'$.epoch') AND json_extract(m.value,'$.room')=json_extract(c.v,'$.room') AND json_extract(m.value,'$.target')=json_extract(c.v,'$.target')))",candidate,raw,rid,pid,prior_json,prior_json,prior_json,choice,native);
    if(!s||sqlite3_step(s)!=SQLITE_ROW)goto done;
    desc=sqlite3_mprintf("%s",txt(s,0));importance=sqlite3_column_double(s,1);tick=sqlite3_column_int64(s,2);sqlite3_finalize(s);s=NULL;
    if(!desc||tick<created)goto done;
    s=query(db,"INSERT INTO commitments(id,created_tick,updated_tick,description,status,due_tick,importance,actor,source,outcome) VALUES(%Q,%lld,%lld,%Q,'open',NULL,?1,NULL,'" PREFIX "'||%Q,NULL)",rid,created,tick,desc,pid);
    if(!s||sqlite3_bind_double(s,1,importance)!=SQLITE_OK||sqlite3_step(s)!=SQLITE_DONE)goto done;
    sqlite3_finalize(s);s=NULL;
    if(!execq(db,"INSERT INTO meta(key,value) VALUES('" META "'||%Q,%Q)",rid,raw))goto done;
    if(!execq(db,"INSERT INTO thoughts(id,tick,text,trigger,generated_by,source_record_ids_json,action_tendencies_json) VALUES(%Q,%lld,'I intend to '||%Q||'.','ipseity_prospective_intention','ipseity_prospective:'||%Q,%Q,'{}')",thought,tick,desc,pid,prior_json))goto done;
    result=1;
done:sqlite3_finalize(s);sqlite3_free(rid);sqlite3_free(desc);sqlite3_free(candidate);return finish(db,result);
}
/* The native Tower has already admitted the outcome and updated its immediate
 * commitment inside the caller's transaction. Reconcile that exact current
 * event, rather than trusting a previous or merely similar memory. Historical
 * reference-host calls retain their original PF-T01 interface. */
static int native_effect(sqlite3 *db,const char *pid,const char *outcome,sqlite3_int64 tick){
    sqlite3_stmt *s=query(db,
      "SELECT 1 FROM policy_decisions p JOIN commitments c ON c.id='telos_tower_'||p.id "
      "JOIN memories m ON m.id=json_extract(%Q,'$.source_memory_id') "
      "JOIN events e ON e.id=m.source_event_id JOIN meta b ON b.key='small-tower:world-binding-v1' "
      "WHERE p.id=%Q AND p.trigger='native_situated_source_choice' "
      "AND c.id=json_extract(%Q,'$.commitment_id') AND c.source='telos:native:tower:'||p.id "
      "AND c.status='kept' AND c.outcome=m.text AND c.updated_tick=%lld "
      "AND c.created_tick=p.tick AND p.tick<=m.created_tick AND m.created_tick=%lld "
      "AND m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' "
      "AND e.id=json_extract(%Q,'$.source_event_id') AND e.source=m.source AND e.kind=m.kind "
      "AND e.tick=m.created_tick AND e.external=0 AND e.evidence_class=m.evidence_class "
      "AND json_extract(e.payload_json,'$.text')=m.text "
      "AND substr(m.source,1,length('virtual-world:small-tower:'||json_extract(b.value,'$.epoch')||':action:'))="
      "'virtual-world:small-tower:'||json_extract(b.value,'$.epoch')||':action:'",
      outcome,pid,outcome,tick,tick,outcome);
    int ok=s&&sqlite3_step(s)==SQLITE_ROW&&sqlite3_step(s)==SQLITE_DONE;
    sqlite3_finalize(s);return ok;
}
/* Recheck the same owned intention at the fulfillment boundary. A selected
 * link is not a new grant to change a mismatching or superseded goal. */
static int native_goal(sqlite3 *db,const char *rid,const char *pid){
    sqlite3_stmt *s=query(db,
      "SELECT 1 FROM commitments c JOIN meta g ON g.key='" META "'||c.id "
      "JOIN meta h ON h.key='ipseity:tower-history:prospective:'||c.id "
      "JOIN thoughts t ON t.id=json_extract(h.value,'$.content[0].source_refs[2]') "
      "JOIN policy_decisions origin ON origin.id=json_extract(g.value,'$.origin_policy_id') "
      "JOIN policy_decisions p ON p.id=%Q JOIN meta b ON b.key='small-tower:world-binding-v1' "
      "WHERE c.id=%Q AND c.status='open' AND c.outcome IS NULL AND c.id=json_extract(g.value,'$.id') "
      "AND c.source='" PREFIX "'||origin.id AND c.description=json_extract(g.value,'$.description') "
      "AND c.importance=json_extract(g.value,'$.importance') AND c.created_tick=origin.tick "
      "AND c.updated_tick<=p.tick AND origin.tick<=p.tick "
      "AND origin.trigger IN ('native_situated_source_choice','noesis_world_affordance') AND origin.selected_action='move_'||json_extract(g.value,'$.room') "
      "AND json_extract(g.value,'$.epoch')=json_extract(b.value,'$.epoch') "
      "AND (SELECT count(DISTINCT field.key) FROM json_each(g.value) field WHERE field.key IN ('epoch','room','target','prior_policy_id','prior_memory_id','importance','appraisal') AND field.type<>'null')=7 "
      "AND NOT EXISTS(SELECT 1 FROM json_each(g.value) field WHERE field.key IN ('epoch','room','target','prior_policy_id','prior_memory_id','importance','appraisal') "
      "AND field.value IS NOT json_extract(origin.state_pressure_json,'$.prospective_goals.candidates.'||origin.selected_action||'.'||field.key)) "
      "AND json_extract(g.value,'$.room')=json_extract(p.state_pressure_json,'$.prospective_goals.room') "
      "AND json_extract(g.value,'$.target')=p.selected_action "
      "AND json_extract(h.value,'$.phase')='intention' "
      "AND json_extract(h.value,'$.content[0].organ')='Telos' AND json_extract(h.value,'$.content[0].mode')='intention' "
      "AND json_extract(h.value,'$.content[0].attribution')='self_observed' AND json_type(h.value,'$.content[0].external')='false' "
      "AND json_extract(h.value,'$.content[0].source_refs[0]')=c.id "
      "AND json_extract(h.value,'$.content[0].source_refs[1]')=origin.id "
      "AND t.tick BETWEEN origin.tick AND p.tick "
      "AND (origin.trigger<>'native_situated_source_choice' OR t.id='thought_prospective_'||origin.id) "
      "AND t.trigger='ipseity_prospective_intention' AND t.generated_by='ipseity_prospective:'||origin.id "
      "AND t.text=json_extract(h.value,'$.content[0].text') "
      "AND json_array_length(t.source_record_ids_json)=1 AND json_extract(t.source_record_ids_json,'$[0]')=json_extract(g.value,'$.prior_memory_id') "
      "AND json_extract(h.value,'$.content[0].source_refs[3]')=json_extract(g.value,'$.prior_memory_id') "
      "AND json_extract(h.value,'$.content[0].text')='I intend to '||c.description||'.'",
      pid,rid);
    int ok=s&&sqlite3_step(s)==SQLITE_ROW&&sqlite3_step(s)==SQLITE_DONE;
    sqlite3_finalize(s);return ok;
}
/* Called only after the original provider has authenticated the receipt and
 * original admitted outcome. No independent source verifier exists here. */
int pf_complete(sqlite3 *db,const char *pid,const char *outcome){
    sqlite3_stmt *s=NULL;char *action=NULL,*room=NULL,*memory=NULL,*ids[3]={NULL,NULL,NULL};int n=0,i,rc,result=-1,closed=0,native=0;sqlite3_int64 tick;
    if(!pid||!*pid||!outcome||!start(db))return -1;
    s=query(db,"SELECT json_extract(%Q,'$.status'),json_extract(%Q,'$.origin_policy_id')",outcome,outcome);
    if(!s||sqlite3_step(s)!=SQLITE_ROW||!eq(txt(s,1),pid))goto done;
    if(eq(txt(s,0),"broken")){result=0;goto done;}if(!eq(txt(s,0),"kept"))goto done;
    sqlite3_finalize(s);s=NULL;
    s=query(db,"SELECT selected_action,json_extract(state_pressure_json,'$.prospective_goals.room'),json_extract(state_pressure_json,'$.prospective_goals'),trigger FROM policy_decisions WHERE id=%Q",pid);
    if(!s||sqlite3_step(s)!=SQLITE_ROW)goto done;
    if(sqlite3_column_type(s,2)==SQLITE_NULL||!strncmp(txt(s,0),"move_",5)){result=0;goto done;}
    if(!txt(s,1))goto done;
    if(!pf_policy_origin(s,3,&native))goto done;
    action=sqlite3_mprintf("%s",txt(s,0));room=sqlite3_mprintf("%s",txt(s,1));sqlite3_finalize(s);s=NULL;
    if(!action||!room)goto done;
    s=query(db,"SELECT m.text,CAST((SELECT value FROM meta WHERE key='tick') AS INTEGER) FROM memories m WHERE m.id=json_extract(%Q,'$.source_memory_id') AND m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND m.source_event_id=json_extract(%Q,'$.source_event_id')",outcome,outcome);
    if(!s||sqlite3_step(s)!=SQLITE_ROW)goto done;
    memory=sqlite3_mprintf("%s",txt(s,0));tick=sqlite3_column_int64(s,1);sqlite3_finalize(s);s=NULL;
    if(!memory)goto done;
    s=query(db,"SELECT j.value FROM policy_decisions p,json_each(p.state_pressure_json,'$.prospective_goals.links') l,json_each(l.value) j WHERE p.id=%Q AND l.key=%Q",pid,action);
    if(!s)goto done;
    while((rc=sqlite3_step(s))==SQLITE_ROW){if(n==3||!txt(s,0))goto done;for(i=0;i<n;i++)if(eq(ids[i],txt(s,0)))goto done;ids[n]=sqlite3_mprintf("%s",txt(s,0));if(!ids[n])goto done;n++;}
    if(rc!=SQLITE_DONE)goto done;
    sqlite3_finalize(s);s=NULL;
    if(native&&n&&!native_effect(db,pid,outcome,tick))goto done;
    for(i=0;i<n;i++){
        if(native&&!native_goal(db,ids[i],pid))goto done;
        s=query(db,"SELECT json_extract(value,'$.target'),json_extract(value,'$.room'),json_extract(value,'$.origin_policy_id') FROM meta WHERE key='" META "'||%Q",ids[i]);
        if(!s||sqlite3_step(s)!=SQLITE_ROW)goto done;
        if(!eq(txt(s,0),action)||!eq(txt(s,1),room)){sqlite3_finalize(s);s=NULL;continue;}
        if(!txt(s,2))goto done;
        if(!execq(db,"UPDATE commitments SET status='kept',updated_tick=%lld,outcome=%Q WHERE id=%Q AND status='open' AND source='" PREFIX "'||%Q AND outcome IS NULL",tick,memory,ids[i],txt(s,2))||sqlite3_changes(db)!=1)goto done;
        sqlite3_finalize(s);s=NULL;
        if(!execq(db,"INSERT INTO meta(key,value) VALUES('" DONE "'||%Q,json_set(%Q,'$.prospective_id',%Q))",ids[i],outcome,ids[i]))goto done;
        closed++;
    }
    result=closed;
done:sqlite3_finalize(s);sqlite3_free(action);sqlite3_free(room);sqlite3_free(memory);for(i=0;i<n;i++)sqlite3_free(ids[i]);return finish(db,result);
}
