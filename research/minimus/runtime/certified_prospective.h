/* V1.0 prospective appraisal on one canonical Tower cartridge.
 * Existing signed outcome/cadence receipts and protected ownership only.
 * Temporary appraisal tables are not a second intention authority.
 * Opt-in until native longitudinal qualification passes. */
#ifndef MINIMUS_CERTIFIED_PROSPECTIVE_H
#define MINIMUS_CERTIFIED_PROSPECTIVE_H
int minimus_tower_prospective_defer(const char *,const char *,const char *,const char *,int,int,int,uint64_t,int,int,uint64_t,const char *,int);
int minimus_tower_prospective_step(const char *,const char *,const char *,const char *const *,size_t,const char *const *,size_t);
int pf_reserve(sqlite3 *,const char *,const char *,const char *,const char *,const char *);
static const char *cp_rooms[]={"bedchamber","garden","kitchen","laboratory","library"};
static const char *cp_labels[]={"I am in my bedchamber.","I am in my garden path.","I am in my kitchen and hearth.","I am in my laboratory.","I am in my library."};
static int cp_room(const char *text){
 int i;if(!text)return -1;for(i=0;i<5;i++)if(!strncmp(text,cp_labels[i],strlen(cp_labels[i])))return i;return -1;
}
static int cp_action(const char *action){
 static const char *const tasks[]={"read","work","study","inspect","diary","tea","cook","eat","rest","sleep","tend","prepare","gather_fuel","draw_water","preserve"};
 size_t i;if(!action)return 0;for(i=0;i<sizeof tasks/sizeof tasks[0];i++)if(!strcmp(action,tasks[i]))return 1;return 0;
}
static int cp_offer(const CoOffer *offers,int n,const char *key){
 int i;for(i=0;i<n;i++)if(!strcmp(offers[i].key,key))return i;return -1;
}
/* Reuse the exact verified terminal stream used by Noesis development.
 * Only current owned outcomes and origin observations may change a goal.
 * This is connection-local evidence, not a new commitment or source ledger. */
static int cp_verified_outcomes(sqlite3 *db,const char *prefix,sqlite3_int64 wake,const char *observation){
 sqlite3_stmt *q=NULL,*ins=NULL;TxEpisode episode;const char *pid;int rc,ok=0;
 if(!EXEC("CREATE TEMP TABLE cp_verified(pid TEXT PRIMARY KEY,memory_id TEXT NOT NULL UNIQUE,status TEXT NOT NULL,tick INTEGER NOT NULL,proof_snapshot BLOB NOT NULL,outcome_snapshot BLOB NOT NULL)")||
    !co_tx_query(db,&q,prefix,wake)||
    /* Keep the exact receipts verified in this transaction, including fields
     * that are not projected into the candidate. Never persist a second copy. */
    sqlite3_prepare_v2(db,"INSERT INTO cp_verified VALUES(?1,?2,?3,?4,"
     "(SELECT CAST(value AS BLOB) FROM main.meta WHERE key='small-tower:native-verified-outcome:'||?1),"
     "(SELECT CAST(value AS BLOB) FROM main.meta WHERE key='telos:tower-outcome:'||?1))",-1,&ins,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  if(!co_tx_episode(q,observation,&episode))goto done;
  if(!episode.valid)continue;
  if(!(pid=col_text(q,10))||sqlite3_bind_text(ins,1,pid,-1,SQLITE_TRANSIENT)!=SQLITE_OK||
     sqlite3_bind_text(ins,2,episode.memory,-1,SQLITE_TRANSIENT)!=SQLITE_OK||
     sqlite3_bind_text(ins,3,episode.success?"kept":"broken",-1,SQLITE_STATIC)!=SQLITE_OK||
     sqlite3_bind_int64(ins,4,sqlite3_column_int64(q,9))!=SQLITE_OK||
     sqlite3_step(ins)!=SQLITE_DONE||sqlite3_reset(ins)!=SQLITE_OK)goto done;
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_finalize(ins);return ok;
}
/* Last source-owned room decision, actual cadence delta and genuine
 * subsequent physical replenishment. No unseen inventory is consulted.
 * A missing historical cadence anchor conservatively supplies zero. */
static int cp_last(sqlite3 *db,const char *prefix,sqlite3_int64 wake,int dest,const char *action,const char *supply,int *known,int *offered,uint64_t *elapsed,char **observed,int *recheck){
 sqlite3_stmt *q=NULL;const char *v;int rc,ok=0;
 *known=*offered=*recheck=0;*elapsed=0;*observed=NULL;
 if(sqlite3_prepare_v2(db,
 "WITH outcomes AS MATERIALIZED (SELECT key,value FROM main.meta WHERE key>='telos:tower-outcome:' AND key<'telos:tower-outcome;') "
 "SELECT m.text,EXISTS(SELECT 1 FROM json_each(p.state_pressure_json,'$.offer_appraisals') a WHERE a.key=?4),"
 "CASE WHEN json_type(p.state_pressure_json,'$.remembered_supply.cadence_elapsed')='integer' "
 "AND json_type(p.state_pressure_json,'$.remembered_supply.cadence_count')='integer' "
 "AND json_extract(p.state_pressure_json,'$.remembered_supply.cadence_count')<=json_extract(?5,'$.cadence_count') "
 "AND json_extract(p.state_pressure_json,'$.remembered_supply.cadence_elapsed')<=json_extract(?5,'$.cadence_elapsed') "
 "THEN json_extract(?5,'$.cadence_elapsed')-json_extract(p.state_pressure_json,'$.remembered_supply.cadence_elapsed') ELSE 0 END,"
 "EXISTS(SELECT 1 FROM main.memories x JOIN temp.rt10_memory_owned xo ON xo.id=x.id "
 "JOIN outcomes out ON json_extract(out.value,'$.source_memory_id')=x.id "
 "JOIN main.policy_decisions t ON out.key='telos:tower-outcome:'||t.id "
 "JOIN main.meta proof ON proof.key='small-tower:native-verified-outcome:'||t.id "
 "JOIN temp.cp_verified verified ON verified.pid=t.id AND verified.memory_id=x.id AND verified.status='kept' "
 "JOIN main.events xe ON xe.id=x.source_event_id AND xe.source=x.source "
 "WHERE x.active=1 AND x.external=0 AND x.evidence_class='lived_runtime_memory' "
 "AND substr(x.source,1,length(?1)+7)=?1||'action:' AND x.created_tick>m.created_tick AND x.created_tick<=?2 "
 "AND json_extract(out.value,'$.status')='kept' AND json_extract(out.value,'$.origin_policy_id')=t.id "
 "AND json_extract(out.value,'$.source_event_id')=xe.id AND xe.external=0 AND xe.evidence_class=x.evidence_class "
 "AND xe.tick=x.created_tick AND json_extract(xe.payload_json,'$.text')=x.text "
 "AND json_extract(proof.value,'$.status')='kept' AND json_extract(proof.value,'$.memory_id')=x.id "
 "AND length(json_extract(proof.value,'$.source_sha256'))=64 "
 "AND substr(json_extract(proof.value,'$.source_sha256'),1,32)=substr(x.source,-32) "
 "AND ((?4='tea' AND x.text IN ('I traded provisions with the caller on terms I chose.','I opened a package delivered through the post.','I gathered fallen wood for the hearth.','I drew a measured supply of water.')) "
 "OR (?4='preserve' AND x.text IN ('I tended the patch beside the tower.','I opened a package delivered through the post.','I gathered fallen wood for the hearth.','I ate from the preserved provisions.','I cooked a modest meal from finite stores.','I traded provisions with the caller on terms I chose.')))) "
 "FROM main.policy_decisions p JOIN main.memories m ON m.id=json_extract(p.state_pressure_json,'$.observation_memory_id') "
 "JOIN temp.rt10_memory_owned o ON o.id=m.id WHERE p.trigger='native_situated_source_choice' "
 "AND m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' "
 "AND substr(m.source,1,length(?1)+12)=?1||'observation:' AND m.created_tick=p.tick AND p.tick<=?2 "
 "AND substr(m.text,1,length(?3))=?3 ORDER BY p.tick DESC,p.id DESC LIMIT 1",
 -1,&q,NULL)!=SQLITE_OK||!TEXT(1,prefix)||!INT(2,wake)||!TEXT(3,cp_labels[dest])||!TEXT(4,action)||!TEXT(5,supply))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_DONE){ok=1;goto done;}
 if(rc!=SQLITE_ROW||!(v=col_text(q,0))||!(*observed=sqlite3_mprintf("%s",v))||sqlite3_column_int64(q,2)<0)goto done;
 *known=1;*offered=sqlite3_column_int(q,1);*elapsed=(uint64_t)sqlite3_column_int64(q,2);*recheck=sqlite3_column_int(q,3);
 ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}
static int cp_defer(sqlite3 *db,const char *prefix,sqlite3_int64 wake,const char *observation,const char *store,const char *supply,const CoOffer *offers,int n,int dest,const char *action){
 char *garden=NULL,*observed=NULL;int gk,go,k,o,gr,r,result=-1;uint64_t ge,e;
 if(!cp_last(db,prefix,wake,1,action,supply,&gk,&go,&ge,&garden,&gr)||
    !cp_last(db,prefix,wake,dest,action,supply,&k,&o,&e,&observed,&r))goto done;
 result=minimus_tower_prospective_defer(action,cp_rooms[dest],observation,store,cp_offer(offers,n,action)>=0,gk,go,ge,k,o,e,observed,r);
 done:sqlite3_free(garden);sqlite3_free(observed);return result;
}
static int cp_destination(const char *s){int i;if(!s)return -1;for(i=0;i<5;i++)if(!strcmp(s,cp_rooms[i]))return i;return -1;}
/* Reuse only the verified terminal stream and an actual linked attempt
 * made after this owned intention originated. The latest linked outcome
 * governs retry pressure; unlinked failures, superseded receipts and hidden
 * physical state cannot grant it. No completion or motor authority. */
static int cp_retry(sqlite3 *db,const char *rid,const char *target,sqlite3_int64 wake,char **policy){
 sqlite3_stmt *q=NULL;const char *id,*status;int rc,ok=0;
 *policy=NULL;
 if(sqlite3_prepare_v2(db,
  "SELECT p.id,v.status FROM temp.cp_verified v JOIN main.policy_decisions p ON p.id=v.pid "
  "JOIN main.commitments c ON c.id=?1 "
  "WHERE p.trigger='native_situated_source_choice' AND p.selected_action=?2 "
  "AND c.status='open' AND p.tick>=c.created_tick AND v.tick>=p.tick AND v.tick<?3 "
  "AND json_type(p.state_pressure_json,'$.prospective_goals.links.'||?2)='array' "
  "AND EXISTS(SELECT 1 FROM json_each(p.state_pressure_json,'$.prospective_goals.links.'||?2) j WHERE j.type='text' AND j.value=c.id) "
  "ORDER BY v.tick DESC,p.id DESC LIMIT 1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,rid)||!TEXT(2,target)||!INT(3,wake))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_DONE){ok=1;goto done;}
 if(rc!=SQLITE_ROW||!(id=col_text(q,0))||!(status=col_text(q,1)))goto done;
 if(!strcmp(status,"broken")){if(!(*policy=sqlite3_mprintf("%s",id)))goto done;}
 else if(strcmp(status,"kept"))goto done;
 ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);if(!ok){sqlite3_free(*policy);*policy=NULL;}return ok;
}
/* Build original prospective candidates and links after abstract Noesis,
 * before action-specific appraisal. Candidate formation does not change a
 * journey's score; only already-owned, non-deferred intentions add pressure. */
static int cp_assess(sqlite3 *db,const char *epoch,sqlite3_int64 wake,const char *observation,const char *abstract,const char *supply,const CoOffer *offers,int n,double scores[32],char **audit){
 const char *flag=getenv("PRETORIUS_EXPERIMENTAL_PROSPECTIVE"),*v,*rid,*target,*pid,*memory,*prior,*tendency,*label,*keys[32],*prior_text[128];
 const char *reasons[]={NULL,"appetite_satisfied","last_observed_supply_not_low","recently_observed_unavailable","currently_unavailable","awaiting_observed_replenishment"};
 sqlite3_stmt *q=NULL,*ins=NULL;char *prefix=NULL,*store=NULL,*retry_policy=NULL,*history[128]={0};int count=0,active=0,rc,ok=0,i,dest,reason,step,current=cp_room(observation);double importance,strength;
 if(!flag||strcmp(flag,"1"))return 1;
 if(current<0||!supply||!(prefix=sqlite3_mprintf("virtual-world:small-tower:%s:",epoch)))goto done;
 for(i=0;i<n;i++)keys[i]=offers[i].key;
 if(!cp_verified_outcomes(db,prefix,wake,observation))goto done;
 if(!EXEC("CREATE TEMP TABLE cp_active(id TEXT PRIMARY KEY,room TEXT,target TEXT,reason TEXT,retry_policy TEXT);CREATE TEMP TABLE cp_links(key TEXT,id TEXT,PRIMARY KEY(key,id));CREATE TEMP TABLE cp_candidates(key TEXT PRIMARY KEY,value TEXT,strength REAL);CREATE TEMP TABLE cp_scores(key TEXT PRIMARY KEY,score REAL)"))goto done;
 if(sqlite3_prepare_v2(db,"SELECT m.text FROM main.memories m JOIN temp.rt10_memory_owned o ON o.id=m.id WHERE m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND substr(m.source,1,length(?1)+12)=?1||'observation:' AND m.created_tick<=?2 ORDER BY m.created_tick DESC,m.id DESC LIMIT 128",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,prefix)||!INT(2,wake))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  if(count>=128||!(v=col_text(q,0))||!(history[count]=sqlite3_mprintf("%s",v)))goto done;
  prior_text[count]=history[count];if(!store&&strstr(v,"I can see Stores shelf.")){store=sqlite3_mprintf("%s",v);if(!store)goto done;}count++;
 }
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT c.id,json_extract(g.value,'$.target'),json_extract(g.value,'$.room'),c.importance FROM main.commitments c JOIN main.meta g ON g.key='telos:tower-prospective:'||c.id JOIN temp.rt10_owned o ON o.id=c.id JOIN main.meta h ON h.key='" PREFIX "prospective:'||c.id WHERE c.status='open' AND substr(c.source,1,length('telos:native:tower-prospective:'))='telos:native:tower-prospective:' AND json_extract(g.value,'$.epoch')=?1 AND json_extract(g.value,'$.id')=c.id AND c.source='telos:native:tower-prospective:'||json_extract(g.value,'$.origin_policy_id') AND c.description=json_extract(g.value,'$.description') AND c.importance=json_extract(g.value,'$.importance') AND c.outcome IS NULL AND json_extract(h.value,'$.phase')='intention' AND json_extract(h.value,'$.content[0].organ')='Telos' AND json_extract(h.value,'$.content[0].mode')='intention' AND json_extract(h.value,'$.content[0].source_refs[0]')=c.id AND json_extract(h.value,'$.content[0].attribution')='self_observed' AND json_type(h.value,'$.content[0].external')='false' AND json_extract(h.value,'$.content[0].source_refs[1]')=json_extract(g.value,'$.origin_policy_id') AND json_extract(h.value,'$.content[0].source_refs[3]')=json_extract(g.value,'$.prior_memory_id') AND json_extract(h.value,'$.content[0].text')='I intend to '||c.description||'.' ORDER BY c.created_tick,c.id",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,epoch))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  if(++active>3||!(rid=col_text(q,0))||!(target=col_text(q,1))||!cp_action(target)||(dest=cp_destination(col_text(q,2)))<0)goto done;
  importance=sqlite3_column_double(q,3);if((sqlite3_column_type(q,3)!=SQLITE_INTEGER&&sqlite3_column_type(q,3)!=SQLITE_FLOAT)||!isfinite(importance)||importance<0||importance>1)goto done;
  reason=cp_defer(db,prefix,wake,observation,store,supply,offers,n,dest,target);if(reason<0||reason>5)goto done;
  if(sqlite3_prepare_v2(db,"INSERT INTO cp_active(id,room,target,reason) VALUES(?1,?2,?3,?4)",-1,&ins,NULL)!=SQLITE_OK||sqlite3_bind_text(ins,1,rid,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,2,cp_rooms[dest],-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,3,target,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,4,reasons[reason],-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(ins)!=SQLITE_DONE)goto done;
  sqlite3_finalize(ins);ins=NULL;
  if(reason)continue;
  step=minimus_tower_prospective_step(observation,cp_rooms[dest],target,keys,(size_t)n,prior_text,(size_t)count);if(step< -1||step>=n)goto done;if(step<0)continue;
  if(!cp_retry(db,rid,target,wake,&retry_policy))goto done;
  /* A failed goal can use the existing maximum prospective pressure only
   * after its next route/task is feasible. The unchanged cap keeps Noesis,
   * Corpus, Affectus and competing commitments free to win appraisal. */
  if(retry_policy){
   if(sqlite3_prepare_v2(db,"UPDATE cp_active SET retry_policy=?1 WHERE id=?2",-1,&ins,NULL)!=SQLITE_OK||sqlite3_bind_text(ins,1,retry_policy,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,2,rid,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(ins)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
   sqlite3_finalize(ins);ins=NULL;
  }
  scores[step]=fmin(.065,scores[step]+(retry_policy?.065:.065*importance));
  sqlite3_free(retry_policy);retry_policy=NULL;
  if(sqlite3_prepare_v2(db,"INSERT INTO cp_links VALUES(?1,?2)",-1,&ins,NULL)!=SQLITE_OK||sqlite3_bind_text(ins,1,keys[step],-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,2,rid,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(ins)!=SQLITE_DONE)goto done;
  sqlite3_finalize(ins);ins=NULL;
 }
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 /* Fail closed rather than silently skipping unowned/foreign open goals. */
 if(sqlite3_prepare_v2(db,"SELECT count(*) FROM main.commitments WHERE status='open' AND substr(source,1,length('telos:native:tower-prospective:'))='telos:native:tower-prospective:'",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0)!=active)goto done;
 sqlite3_finalize(q);q=NULL;
 if(active<3){
  /* A previously kept activity is a candidate only while its latest
   * observed outcome has not contradicted that expectation. */
  /* co_tower_experience has already validated the same sealed source
   * ledger in this transaction. Reuse exact proof/memory/observation joins. */
  {
  char *candidate_sql=sqlite3_mprintf("%s%s",
   "WITH past AS (SELECT p.id,p.selected_action,p.state_pressure_json,p.tick,c.updated_tick FROM main.policy_decisions p JOIN main.commitments c ON c.source='telos:native:tower:'||p.id WHERE c.status='kept' AND p.trigger='native_situated_source_choice' AND p.tick<?2 AND c.updated_tick<?2 AND c.updated_tick>=p.tick ORDER BY c.updated_tick DESC,c.id DESC LIMIT 32) "
   "SELECT p.id,p.selected_action,m.id,origin.text,json_extract(p.state_pressure_json,'$.offer_appraisals.'||p.selected_action||'.tendency'),json_extract(p.state_pressure_json,'$.offer_appraisals.'||p.selected_action||'.text') "
   "FROM past p JOIN main.meta out ON out.key='telos:tower-outcome:'||p.id JOIN main.meta proof ON proof.key='small-tower:native-verified-outcome:'||p.id "
   "JOIN main.memories m ON m.id=json_extract(out.value,'$.source_memory_id') JOIN temp.rt10_memory_owned mo ON mo.id=m.id "
   "JOIN temp.cp_verified v ON v.pid=p.id AND v.memory_id=m.id AND v.status='kept' AND v.tick=p.updated_tick "
   "JOIN main.memories origin ON origin.id=json_extract(p.state_pressure_json,'$.observation_memory_id') JOIN temp.rt10_memory_owned oo ON oo.id=origin.id "
   "WHERE m.active=1 AND origin.active=1 AND m.external=0 AND origin.external=0 AND m.evidence_class='lived_runtime_memory' AND origin.evidence_class=m.evidence_class "
   "AND substr(m.source,1,length(?1)+7)=?1||'action:' AND substr(origin.source,1,length(?1)+12)=?1||'observation:' "
   "AND origin.created_tick=p.tick AND p.tick<?2 AND m.created_tick>=p.tick AND m.created_tick=p.updated_tick AND m.created_tick<?2 "
   "AND NOT EXISTS (SELECT 1 FROM main.policy_decisions newer JOIN main.meta newer_out ON newer_out.key='telos:tower-outcome:'||newer.id JOIN main.meta newer_proof ON newer_proof.key='small-tower:native-verified-outcome:'||newer.id JOIN main.memories newer_origin ON newer_origin.id=json_extract(newer.state_pressure_json,'$.observation_memory_id') JOIN temp.rt10_memory_owned newer_owned ON newer_owned.id=newer_origin.id JOIN temp.cp_verified nv ON nv.pid=newer.id AND nv.status='broken' WHERE newer.trigger='native_situated_source_choice' AND newer.selected_action=p.selected_action AND newer.tick>=p.updated_tick AND newer.tick>p.tick AND newer.tick<?2 AND nv.tick<?2 AND newer_origin.active=1 AND newer_origin.external=0 AND newer_origin.evidence_class='lived_runtime_memory' AND substr(newer_origin.source,1,length(?1)+12)=?1||'observation:' AND newer_origin.created_tick=newer.tick AND instr(origin.text,'.')>0 AND substr(newer_origin.text,1,instr(newer_origin.text,'.'))=substr(origin.text,1,instr(origin.text,'.')) AND json_extract(newer_out.value,'$.origin_policy_id')=newer.id AND json_extract(newer_proof.value,'$.operation')=newer.selected_action AND json_extract(newer_out.value,'$.status')='broken' AND json_extract(newer_proof.value,'$.status')='broken' "
   , "AND NOT EXISTS (SELECT 1 FROM main.policy_decisions recovery JOIN main.meta ro ON ro.key='telos:tower-outcome:'||recovery.id JOIN main.meta rp ON rp.key='small-tower:native-verified-outcome:'||recovery.id JOIN main.memories rm ON rm.id=json_extract(ro.value,'$.source_memory_id') JOIN temp.rt10_memory_owned rmo ON rmo.id=rm.id JOIN main.memories rr ON rr.id=json_extract(recovery.state_pressure_json,'$.observation_memory_id') JOIN temp.rt10_memory_owned rro ON rro.id=rr.id JOIN temp.cp_verified rv ON rv.pid=recovery.id AND rv.memory_id=rm.id AND rv.status='kept' WHERE recovery.trigger='native_situated_source_choice' AND recovery.selected_action=p.selected_action AND recovery.tick>newer.tick AND recovery.tick<?2 AND rm.created_tick>=recovery.tick AND rm.created_tick<?2 AND rr.created_tick=recovery.tick AND rr.active=1 AND rr.external=0 AND rr.evidence_class='lived_runtime_memory' AND substr(rr.source,1,length(?1)+12)=?1||'observation:' AND instr(rr.text,'.')>0 AND substr(rr.text,1,instr(rr.text,'.'))=substr(origin.text,1,instr(origin.text,'.')) AND rm.active=1 AND rm.external=0 AND rm.evidence_class='lived_runtime_memory' AND substr(rm.source,1,length(?1)+7)=?1||'action:' AND json_extract(ro.value,'$.origin_policy_id')=recovery.id AND json_extract(ro.value,'$.status')='kept' AND json_extract(ro.value,'$.source_event_id')=rm.source_event_id AND json_extract(rp.value,'$.status')='kept' AND json_extract(rp.value,'$.memory_id')=rm.id AND json_extract(rp.value,'$.operation')=recovery.selected_action AND length(json_extract(rp.value,'$.source_sha256'))=64 AND substr(json_extract(rp.value,'$.source_sha256'),1,32)=substr(rm.source,-32))) "
   "AND json_extract(out.value,'$.origin_policy_id')=p.id AND json_extract(out.value,'$.status')='kept' AND json_extract(out.value,'$.source_event_id')=m.source_event_id "
   "AND json_extract(proof.value,'$.status')='kept' AND json_extract(proof.value,'$.memory_id')=m.id AND json_extract(proof.value,'$.operation')=p.selected_action "
   "AND length(json_extract(proof.value,'$.source_sha256'))=64 AND substr(json_extract(proof.value,'$.source_sha256'),1,32)=substr(m.source,-32) "
   "ORDER BY p.updated_tick DESC,p.id DESC");
  if(!candidate_sql)goto done;
  rc=sqlite3_prepare_v2(db,candidate_sql,-1,&q,NULL);
  sqlite3_free(candidate_sql);
  if(rc!=SQLITE_OK||!TEXT(1,prefix)||!INT(2,wake))goto done;
  }
  while((rc=sqlite3_step(q))==SQLITE_ROW){
   char move_key[32];
   if(!(pid=col_text(q,0))||!(target=col_text(q,1))||!(memory=col_text(q,2))||!(prior=col_text(q,3)))goto done;
   if(!cp_action(target)||(dest=cp_room(prior))<0||dest==current)continue;
   snprintf(move_key,sizeof move_key,"move_%s",cp_rooms[dest]);if(cp_offer(offers,n,move_key)<0)continue;
   reason=cp_defer(db,prefix,wake,observation,store,supply,offers,n,dest,target);if(reason<0)goto done;if(reason)continue;
   tendency=col_text(q,4);label=col_text(q,5);if(!tendency||!label||strncmp(label,"I could ",8))goto done;
   if(sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.action_scores.'||?2),EXISTS(SELECT 1 FROM cp_active WHERE room=?3 AND target=?4)",-1,&ins,NULL)!=SQLITE_OK||sqlite3_bind_text(ins,1,abstract,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,2,tendency,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,3,cp_rooms[dest],-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,4,target,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(ins)!=SQLITE_ROW)goto done;
   /* Missing Noesis appraisal is not a neutral or negative judgment. */
   i=sqlite3_column_int(ins,1);
   if(i){sqlite3_finalize(ins);ins=NULL;continue;}
   if(sqlite3_column_type(ins,0)!=SQLITE_INTEGER&&sqlite3_column_type(ins,0)!=SQLITE_FLOAT)goto done;
   strength=sqlite3_column_double(ins,0);sqlite3_finalize(ins);ins=NULL;
   if(!isfinite(strength))goto done;
   if(strength<=0)continue;
   if(sqlite3_prepare_v2(db,"INSERT INTO cp_candidates VALUES(?1,json_object('target',?2,'room',?3,'epoch',?4,'prior_policy_id',?5,'prior_memory_id',?6,'description',rtrim(substr(?7,9),'.'),'importance',?8,'appraisal',?9),?9) ON CONFLICT(key) DO UPDATE SET value=excluded.value,strength=excluded.strength WHERE excluded.strength>cp_candidates.strength",-1,&ins,NULL)!=SQLITE_OK||
    sqlite3_bind_text(ins,1,move_key,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,2,target,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,3,cp_rooms[dest],-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,4,epoch,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,5,pid,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,6,memory,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,7,label,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_double(ins,8,fmin(.85,.45+strength))!=SQLITE_OK||sqlite3_bind_double(ins,9,strength)!=SQLITE_OK||sqlite3_step(ins)!=SQLITE_DONE)goto done;
   sqlite3_finalize(ins);ins=NULL;
  }
  if(rc!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
 }
 for(i=0;i<n;i++){
  if(sqlite3_prepare_v2(db,"INSERT INTO cp_scores VALUES(?1,?2)",-1,&ins,NULL)!=SQLITE_OK||sqlite3_bind_text(ins,1,keys[i],-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_double(ins,2,scores[i])!=SQLITE_OK||sqlite3_step(ins)!=SQLITE_DONE)goto done;
  sqlite3_finalize(ins);ins=NULL;
 }
 /* Remove only deferred goals from action-specific temporary access, not
  * their persistent ownership. The next abstract capture can see them. */
 if(!EXEC("DELETE FROM temp.rt10_owned WHERE id IN (SELECT id FROM cp_active WHERE reason IS NOT NULL)"))goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_object('room',?1,'scores',json((SELECT json_group_object(key,score) FROM cp_scores)),'links',json((SELECT json_group_object(key,json((SELECT json_group_array(id) FROM cp_links l WHERE l.key=s.key))) FROM cp_scores s)),'candidates',json((SELECT json_group_object(key,json(value)) FROM cp_candidates)),'active_ids',json((SELECT json_group_array(id) FROM cp_active)),'deferred_owned_goals',json((SELECT json_group_object(id,reason) FROM cp_active WHERE reason IS NOT NULL)),'retry_policy_ids',json((SELECT json_group_object(id,retry_policy) FROM cp_active WHERE retry_policy IS NOT NULL)))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,cp_rooms[current])||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(*audit=sqlite3_mprintf("%s",v)))goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_finalize(ins);sqlite3_free(prefix);sqlite3_free(store);sqlite3_free(retry_policy);for(i=0;i<count;i++)sqlite3_free(history[i]);return ok;
}
/* Selected journey creates the original durable goal, thought and owning
 * Telos admission via the existing PF-T01 writer. No separate commit. */
static int cp_reserve(sqlite3 *db,const char *pid,const char *choice,const char *audit,sqlite3_int64 wake,int *added){
 sqlite3_stmt *q=NULL;char *rid=NULL,*tid=NULL,*raw=NULL,*prior=NULL,*content=NULL,*key=NULL;const char *v;int rc,ok=0;
 *added=0;if(!audit)return 1;
 if(!(rid=sqlite3_mprintf("telos_prospective_%s",pid))||!(tid=sqlite3_mprintf("thought_prospective_%s",pid)))goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_set(c.value,'$.id',?3,'$.origin_policy_id',?4,'$.description','return to '||json_extract(c.value,'$.room')||' to '||replace(json_extract(c.value,'$.target'),'_',' ')),json_array(json_extract(c.value,'$.prior_memory_id')) FROM json_each(?1,'$.candidates') c WHERE c.key=?2 AND json_array_length(json_extract(?1,'$.links.'||?2))=0",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,audit)||!TEXT(2,choice)||!TEXT(3,rid)||!TEXT(4,pid))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_DONE){ok=1;goto done;}
 if(rc!=SQLITE_ROW||!(v=col_text(q,0))||!(raw=sqlite3_mprintf("%s",v))||!(v=col_text(q,1))||!(prior=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 /* The decision, PF-T01 thought and protected append must share one wake. */
 if(sqlite3_prepare_v2(db,"SELECT origin.text,json_extract(?3,'$.room') FROM main.policy_decisions p JOIN main.meta m ON m.key='tick' "
    /* Recheck the appraised outcome before writing the protected intention. */
    "JOIN main.meta binding ON binding.key='small-tower:world-binding-v1' "
    "AND json_type(binding.value,'$.epoch')='text' AND json_extract(binding.value,'$.epoch')=json_extract(?3,'$.epoch') "
    "JOIN temp.cp_verified v ON v.pid=json_extract(?3,'$.prior_policy_id') AND v.status='kept' "
    "JOIN main.policy_decisions prior ON prior.id=v.pid AND prior.trigger='native_situated_source_choice' "
    "AND prior.selected_action=json_extract(?3,'$.target') AND prior.tick<=v.tick "
    "JOIN main.memories origin ON origin.id=json_extract(prior.state_pressure_json,'$.observation_memory_id') "
    "AND origin.created_tick=prior.tick AND origin.active=1 AND origin.external=0 "
    "AND origin.evidence_class='lived_runtime_memory' AND origin.kind='virtual_world_observation' "
    "JOIN temp.rt10_memory_owned owner ON owner.id=origin.id "
    "JOIN main.memories x ON x.id=v.memory_id AND x.id=json_extract(?3,'$.prior_memory_id') "
    "JOIN temp.rt10_memory_owned o ON o.id=x.id "
    "JOIN main.events e ON e.id=x.source_event_id AND e.source=x.source "
    "JOIN main.meta proof ON proof.key='small-tower:native-verified-outcome:'||v.pid "
    "AND json_extract(proof.value,'$.status')=v.status AND json_extract(proof.value,'$.memory_id')=x.id "
    "AND json_extract(proof.value,'$.operation')=prior.selected_action "
    "JOIN main.meta outcome ON outcome.key='telos:tower-outcome:'||v.pid "
    "AND json_extract(outcome.value,'$.origin_policy_id')=v.pid AND json_extract(outcome.value,'$.status')=v.status "
    "AND json_extract(outcome.value,'$.source_memory_id')=x.id AND json_extract(outcome.value,'$.source_event_id')=e.id "
    "AND CAST(proof.value AS BLOB)=v.proof_snapshot AND CAST(outcome.value AS BLOB)=v.outcome_snapshot "
    "WHERE p.id=?1 AND p.tick=?2 AND typeof(p.tick)='integer' "
    "AND x.active=1 AND x.external=0 AND e.external=0 AND x.kind='virtual_world_observation' AND e.kind=x.kind "
    "AND x.evidence_class='lived_runtime_memory' AND e.evidence_class=x.evidence_class "
    "AND instr(origin.source,'virtual-world:small-tower:'||json_extract(?3,'$.epoch')||':observation:')=1 "
    "AND instr(x.source,'virtual-world:small-tower:'||json_extract(?3,'$.epoch')||':action:')=1 "
    "AND e.tick=x.created_tick AND e.tick=v.tick AND v.tick<?2 AND json_extract(e.payload_json,'$.text')=x.text "
    "AND typeof(m.value) IN ('integer','text') AND CAST(m.value AS BLOB)=CAST(CAST(?2 AS TEXT) AS BLOB)",
    -1,&q,NULL)!=SQLITE_OK||!TEXT(1,pid)||!INT(2,wake)||!TEXT(3,raw)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 /* Reuse the appraisal parser so a changed observation cannot redirect a goal. */
 if(!(v=col_text(q,0))||(rc=cp_room(v))<0||rc!=cp_destination(col_text(q,1))||
    sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(pf_reserve(db,pid,choice,raw,tid,prior)!=1)goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_array(json_object('attribution','self_observed','external',json('false'),'mode','intention','organ','Telos','source_refs',json_array(?1,?2,t.id,json_extract(?3,'$.prior_memory_id')),'text',t.text)) FROM main.thoughts t WHERE t.id=?4",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,rid)||!TEXT(2,pid)||!TEXT(3,raw)||!TEXT(4,tid)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(content=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 key=sqlite3_mprintf(PREFIX "prospective:%s",rid);
 if(!key||!co_append_entry(db,key,"intention",content,NULL,wake))goto done;
 *added=1;ok=1;
 done:sqlite3_finalize(q);sqlite3_free(rid);sqlite3_free(tid);sqlite3_free(raw);sqlite3_free(prior);sqlite3_free(content);sqlite3_free(key);return ok;
}
#endif
