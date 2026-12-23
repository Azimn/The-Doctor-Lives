static int mn_visible_scope(sqlite3 *db);
/* Common RT-N10 eligibility and graph boundary. Certified scope is explicit;
 * the old reviewer-kit lifecycle remains a separately labelled legacy path. */
static int rt10_scope(sqlite3 *db,void *fp,int certified){
 sqlite3_stmt *q=NULL;int required=0,ok=0;
 if(certified){if(!rt10_owned_memory_ids(db,fp,&required))return 0;}
 else if(!EXEC("CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY)"))return 0;
 if(!EXEC("CREATE TEMP TABLE rt10_scope(required INTEGER NOT NULL)"))return 0;
 if(sqlite3_prepare_v2(db,"INSERT INTO rt10_scope VALUES(?1)",-1,&q,NULL)!=SQLITE_OK||!INT(1,required)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!EXEC("CREATE TEMP TABLE rt10_allowed(id TEXT PRIMARY KEY);INSERT INTO rt10_allowed WITH latest AS (SELECT *,row_number() OVER(PARTITION BY conflict_key ORDER BY created_at DESC,id DESC) rn FROM main.conflict_resolutions), suppressed AS (SELECT DISTINCT j.value id FROM latest l JOIN main.memories w ON w.id=l.winner_memory_id AND w.active=1,json_each(l.candidate_memory_ids_json) j WHERE l.rn=1 AND j.value<>l.winner_memory_id) SELECT m.id FROM main.memories m WHERE m.active=1 AND NOT EXISTS(SELECT 1 FROM suppressed s WHERE s.id=m.id) AND ((SELECT required FROM rt10_scope)=0 OR EXISTS(SELECT 1 FROM rt10_memory_owned o WHERE o.id=m.id))"))goto done;
 ok=mn_visible_scope(db);
 done:sqlite3_finalize(q);return ok;
}
/* Ownership filtering is before dream accessibility: inaccessible owned
 * memories may still be lawful transit nodes in the original graph. */
static int rt10_graph_scope(sqlite3 *db){
 return EXEC("CREATE TEMP VIEW rt10_graph_edges AS SELECT e.* FROM main.history_edges e WHERE (SELECT required FROM rt10_scope)=0 OR (EXISTS(SELECT 1 FROM main.history_nodes n JOIN rt10_allowed a ON a.id=n.memory_id WHERE n.node_id=e.source_node_id) AND EXISTS(SELECT 1 FROM main.history_nodes n JOIN rt10_allowed a ON a.id=n.memory_id WHERE n.node_id=e.target_node_id))");
}
#include "emotional_charge.h"
#include "attention_habituation.h"
/* Default certified recall cues actual lived memories, never creates evidence.
 * Explicit disable remains available for matched lesion controls. */
static int dream_association_apply(sqlite3 *db,sqlite3_int64 tick){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_DREAM_ASSOCIATION");
 const char *lesion=getenv("PRETORIUS_EXPERIMENTAL_DREAM_RETRIEVAL_LESION");
 sqlite3_stmt *q=NULL;int ok=0;
 /* Isolate weighting without removing the dream from situated Noesis. */
 if((mode&&strcmp(mode,"1"))||(lesion&&!strcmp(lesion,"1")))return 1;
 /* Keep each translation-time literal within the ISO C99 limit. */
 const char *sql_parts[]={
 "WITH journals AS MATERIALIZED (SELECT key,value FROM main.meta "
 "WHERE key>='phantasmagorium:minimus-event:' AND key<'phantasmagorium:minimus-event;'), "
 "recent AS (SELECT j.key,j.value,m.created_tick,d.access,m.text recall_text,s.id sleep_id,s.created_tick sleep_tick "
 "FROM journals j JOIN main.memories m ON m.id=json_extract(j.value,'$.recollection_memory_id') "
 "JOIN temp.rt10_direct d ON d.id=m.id JOIN temp.rt10_memory_owned o ON o.id=m.id "
 "JOIN main.memories s ON s.id=json_extract(j.value,'$.source_memory_id') "
 "JOIN temp.rt10_memory_owned so ON so.id=s.id "
 "WHERE j.key='phantasmagorium:minimus-event:'||json_extract(j.value,'$.source_sha256') "
 "AND json_extract(j.value,'$.version')='minimus-compact-native-v1' "
 "AND json_extract(j.value,'$.operation')='sleep' AND json_extract(j.value,'$.epistemic_status')='dreamed_not_lived' "
 "AND json_type(j.value,'$.factual_memory_eligible')='false' "
 "AND json_type(j.value,'$.world_authority')='false' AND json_type(j.value,'$.motor_authority')='false' "
 "AND s.active=1 AND s.external=0 AND s.evidence_class='lived_runtime_memory' "
 "AND s.created_tick<=m.created_tick "
 "AND m.source='phantasmagorium:dream-recollection:'||substr(j.key,length('phantasmagorium:minimus-event:')+1) "
 "AND m.active=1 AND m.kind='dream_recollection' AND m.evidence_class='dreamed_not_lived' AND m.external=1 "
 /* Retrieval previews run at the current sealed tick, after recall is committed. */
 "AND m.created_tick<=?1 AND m.created_tick>?1-24 AND d.access>0 "
 /* A relevant lived cue can retrieve its associated dream even when the
  * dream narrative itself does not repeat the current query vocabulary. */
 "AND (d.query_hits>0 OR NOT EXISTS(SELECT 1 FROM temp.rt10_query) "
 "OR EXISTS(SELECT 1 FROM json_each(j.value,'$.recalled_cue_ids') jc "
 "JOIN temp.rt10_direct cd ON cd.id=jc.value JOIN temp.rt10_memory_owned co ON co.id=cd.id "
 "JOIN main.memories cm ON cm.id=cd.id WHERE jc.type='text' AND cd.query_hits>0 "
 "AND cm.active=1 AND cm.external=0 AND cm.evidence_class='lived_runtime_memory' "
 "AND cm.created_tick<=s.created_tick AND cd.access>0 AND NOT EXISTS(SELECT 1 FROM json_each(cm.tags_json) "
 "WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld')))) "
 "AND EXISTS(SELECT 1 FROM temp.rt10_scope WHERE required=1) "
 "ORDER BY m.created_tick DESC,j.key DESC LIMIT 8), ",
 "cues AS (SELECT c.value id,max(.10*r.access*(1.0-(?1-r.created_tick)/24.0)) bonus "
 "FROM recent r JOIN journals p ON p.key=json_extract(r.value,'$.recalled_event_key') "
 "JOIN main.memories pm ON pm.id=json_extract(p.value,'$.source_memory_id') "
 "JOIN temp.rt10_memory_owned po ON po.id=pm.id, "
 "json_each(r.value,'$.recalled_cue_ids') c "
 "WHERE p.key='phantasmagorium:minimus-event:'||json_extract(p.value,'$.source_sha256') "
 "AND json_extract(p.value,'$.version')='minimus-compact-native-v1' "
 "AND json_extract(p.value,'$.epistemic_status')='dreamed_not_lived' "
 "AND json_type(p.value,'$.factual_memory_eligible')='false' "
 "AND json_type(p.value,'$.world_authority')='false' AND json_type(p.value,'$.motor_authority')='false' "
 "AND pm.active=1 AND pm.external=0 AND pm.evidence_class='lived_runtime_memory' AND pm.created_tick<=r.created_tick "
 "AND json_type(r.value,'$.night')='integer' AND json_type(p.value,'$.night')='integer' "
 "AND json_type(r.value,'$.recalled_night')='integer' "
 "AND ((p.key=r.key AND pm.id=r.sleep_id) OR (p.key<>r.key AND pm.id<>r.sleep_id "
 "AND pm.created_tick<r.sleep_tick AND json_extract(p.value,'$.night')<json_extract(r.value,'$.night'))) "

 "AND r.recall_text='I recall a dream: '||json_extract(p.value,'$.report') "
 "AND json_extract(p.value,'$.operation')='sleep' AND json_extract(p.value,'$.night')=json_extract(r.value,'$.recalled_night') "
 "AND json_extract(p.value,'$.source_memory_id')=json_extract(r.value,'$.recalled_source_memory_id') "
 "AND json_type(p.value,'$.cue_ids')='array' AND json_array_length(p.value,'$.cue_ids')=2 "
 "AND json_extract(p.value,'$.cue_ids')=json_extract(r.value,'$.recalled_cue_ids') "
 ,
 /* A recalled older night must not be activated by a cue acquired
  * after that original night, even if it predates the current recall. */
 "AND (NOT EXISTS(SELECT 1 FROM temp.rt10_query) OR EXISTS(SELECT 1 FROM temp.rt10_direct rd "
 "WHERE rd.id=json_extract(r.value,'$.recollection_memory_id') AND rd.query_hits>0) "
 "OR EXISTS(SELECT 1 FROM json_each(p.value,'$.cue_ids') jc "
 "JOIN temp.rt10_direct cd ON cd.id=jc.value JOIN temp.rt10_memory_owned co ON co.id=cd.id "
 "JOIN main.memories cm ON cm.id=cd.id WHERE jc.type='text' AND cd.query_hits>0 AND cd.access>0 "
 "AND cm.active=1 AND cm.external=0 AND cm.evidence_class='lived_runtime_memory' AND cm.created_tick<=pm.created_tick "
 "AND NOT EXISTS(SELECT 1 FROM json_each(cm.tags_json) WHERE lower(value) IN "
 "('protected','private_only','do_not_disclose','confidential','content_withheld')))) "
 "AND c.type='text' AND EXISTS(SELECT 1 FROM main.memories cm WHERE cm.id=c.value AND cm.created_tick<=pm.created_tick) GROUP BY c.value) "
 "UPDATE temp.rt10_direct AS d SET score=score+c.bonus*d.access,dream_bonus=c.bonus*d.access FROM cues c "
 "JOIN main.memories m ON m.id=c.id JOIN temp.rt10_memory_owned o ON o.id=c.id "
 "WHERE d.id=c.id AND m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND m.created_tick<=?1 "
 "AND NOT EXISTS(SELECT 1 FROM json_each(m.tags_json) WHERE lower(value) IN "
 "('protected','private_only','do_not_disclose','confidential','content_withheld'))"
 };
 char *sql=sqlite3_mprintf("%s%s%s",sql_parts[0],sql_parts[1],sql_parts[2]);
 if(!sql)return 0;
 if(sqlite3_prepare_v2(db,sql,-1,&q,NULL)==SQLITE_OK&&sqlite3_bind_int64(q,1,tick)==SQLITE_OK&&sqlite3_step(q)==SQLITE_DONE)ok=1;
 sqlite3_finalize(q);sqlite3_free(sql);return ok;
}
/* Episodic context association: the same cue matching and bounded spreading
 * contribution used by native retrieval. Evidence must be in the same owned
 * Tower family, and the nearest preceding observation is not copied into
 * the action representation. Only alphabetic context terms contribute;
 * a recording beat or date cannot be recovered through this association.
 * This is a scratch score, not a recall grant or persistent replay. */
static int rt10_episode_context_mode(sqlite3 *db,sqlite3_int64 tick,int enabled,int contrast){
 sqlite3_stmt *q=NULL;int ok=0;
 if(!enabled)return 1;
 if(sqlite3_prepare_v2(db,"SELECT required FROM rt10_scope",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW){sqlite3_finalize(q);return 0;}
 ok=sqlite3_column_int(q,0);sqlite3_finalize(q);q=NULL;if(!ok)return 1;ok=0;
 if(sqlite3_prepare_v2(db,
 "WITH owned AS (SELECT m.id,m.source,m.created_tick,m.text,m.kind FROM main.memories m JOIN rt10_allowed a ON a.id=m.id JOIN rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id WHERE m.external=0 AND m.evidence_class='lived_runtime_memory' AND e.external=0 AND e.evidence_class=m.evidence_class AND m.kind='virtual_world_observation' AND e.kind=m.kind AND e.source=m.source AND json_extract(e.payload_json,'$.text')=m.text AND m.created_tick=e.tick AND m.created_tick<?1),"
 "actions AS (SELECT *,substr(source,1,instr(source,':action:')-1) family FROM owned WHERE source LIKE 'virtual-world:small-tower:%:action:%'),"
 "links AS (SELECT r.id,(SELECT p.id FROM main.memories p WHERE substr(p.source,1,length(r.family)+13)=r.family||':observation:' AND p.created_tick<r.created_tick ORDER BY p.created_tick DESC,p.id LIMIT 1) prior FROM actions r),"
 /* Compare only allowed observations for identical actions in this epoch.
  * Count shared evidence before removing action/tag duplicates. */
 "matches AS (SELECT l.id,t.word,count(*) OVER(PARTITION BY r.family,r.text,t.word) peers FROM links l JOIN actions r ON r.id=l.id JOIN owned p ON p.id=l.prior LEFT JOIN mn_visible v ON v.id=p.id CROSS JOIN rt10_query t WHERE length(t.word)>=4 AND t.word NOT GLOB '*[^a-z]*' AND rt10_token_hit(coalesce(v.body,p.text),t.word)),"
 "hits AS (SELECT d.id,count(*) additional,(SELECT count(*) FROM rt10_query) total FROM matches m JOIN rt10_direct d ON d.id=m.id WHERE (?2=0 OR m.peers=1) AND NOT rt10_token_hit(d.text,m.word) AND NOT EXISTS(SELECT 1 FROM json_each(d.tags_json) j WHERE rt10_tag_hit(CAST(j.value AS TEXT),m.word)) GROUP BY d.id)"
 "UPDATE rt10_direct AS d SET episode_context_bonus=min(0.28,0.28*1.0*h.additional/h.total)*d.access,score=score+min(0.28,0.28*1.0*h.additional/h.total)*d.access,query_hits=min(h.total,d.query_hits+h.additional) FROM hits h WHERE d.id=h.id AND h.additional>0 AND h.total>0",-1,&q,NULL)==SQLITE_OK&&INT(1,tick)&&INT(2,contrast)&&sqlite3_step(q)==SQLITE_DONE)ok=1;
 sqlite3_finalize(q);return ok;
}
static int rt10_episode_context(sqlite3 *db,sqlite3_int64 tick,int enabled){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_CONTEXT_CONTRAST");
 const char *lesion=getenv("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_CONTEXT_CONTRAST_LESION");
 return rt10_episode_context_mode(db,tick,enabled,mode&&!strcmp(mode,"1")&&!(lesion&&!strcmp(lesion,"1")));
}
static int rt10_episode_context_enabled(void){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_EPISODE_CONTEXT");
 const char *lesion=getenv("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_EPISODE_CONTEXT_LESION");
 return mode&&!strcmp(mode,"1")&&(!lesion||strcmp(lesion,"1"));
}
/* Experimental lesion removes only compact dream-impact weighting from
 * the ordinary scratch ranking and accessibility calculation. No archive,
 * authority, or clock mutation; default retrieval is unchanged. */
static int rt10_direct_rows_mod(sqlite3 *db,sqlite3_int64 tick,const char *terms,const unsigned char *query,size_t length,double decay){
 sqlite3_stmt *q=NULL;int ok=0;
 const char *lesion=getenv("PRETORIUS_EXPERIMENTAL_DREAM_IMPACT_LESION");
 if(!rt10_query_terms(db,query,length))return 0;
 if(sqlite3_prepare_v2(db,"CREATE TEMP TABLE rt10_direct AS WITH hits AS (SELECT m.*,coalesce(v.body,m.text) visible_body, CASE WHEN ?4=1 AND m.kind='dream_recollection' AND m.evidence_class='dreamed_not_lived' AND substr(m.source,1,length('phantasmagorium:dream-recollection:'))='phantasmagorium:dream-recollection:' THEN 0.35 ELSE m.base_salience END AS effective_base_salience, (SELECT count(*) FROM rt10_query t WHERE rt10_token_hit(coalesce(v.body,m.text),t.word) OR v.body IS NULL AND EXISTS(SELECT 1 FROM json_each(m.tags_json) j WHERE rt10_tag_hit(CASE j.type WHEN 'true' THEN 'True' WHEN 'false' THEN 'False' WHEN 'null' THEN 'None' ELSE CAST(j.value AS TEXT) END,t.word))) query_hits FROM main.memories m JOIN rt10_allowed a ON a.id=m.id LEFT JOIN mn_visible v ON v.id=m.id), ranked AS (SELECT m.id,m.updated_tick,m.created_tick,m.kind,m.visible_body AS text,m.tags_json,m.external,m.query_hits,rt10_exact_overlap(m.visible_body,?2) concern_hit,rt10_access(?1,m.created_tick,m.effective_base_salience,m.rehearsal_count,m.last_rehearsed_tick,m.kind,m.evidence_class) access,rt09_salience(?1,m.created_tick,m.updated_tick,m.effective_base_salience,m.rehearsal_count,m.last_rehearsed_tick,m.confidence,rt10_exact_overlap(m.visible_body,?2),EXISTS(SELECT 1 FROM json_each(m.tags_json) WHERE value='pinned'),m.kind,m.evidence_class,coalesce(1.0*m.query_hits/nullif((SELECT count(*) FROM rt10_query),0),0.0),?3) score FROM hits m) SELECT *,0.0 AS dream_bonus,0.0 AS episode_context_bonus FROM ranked WHERE score IS NOT NULL",-1,&q,NULL)==SQLITE_OK&&INT(1,tick)&&TEXT(2,terms)&&sqlite3_bind_double(q,3,decay)==SQLITE_OK&&sqlite3_bind_int(q,4,lesion&&!strcmp(lesion,"1"))==SQLITE_OK&&sqlite3_step(q)==SQLITE_DONE)ok=1;
 sqlite3_finalize(q);return ok&&rt10_episode_context(db,tick,rt10_episode_context_enabled())&&ec_apply(db,tick)&&identity_balance_apply(db)&&habituation_apply(db,tick)&&dream_association_apply(db,tick);
}
static int rt10_direct_rows(sqlite3 *db,sqlite3_int64 tick,const char *terms,const unsigned char *query,size_t length){return rt10_direct_rows_mod(db,tick,terms,query,length,1.);}
/* Original certified no-query open terms: only owned concerns and intentions
 * when the subject is bound. Never infer concerns from unowned SQL rows. */
static char *rt10_certified_terms(sqlite3 *db,void *fp){
 sqlite3_stmt *q=NULL;int required,ok=0;char *terms=NULL;const char *s0;
 if(sqlite3_prepare_v2(db,"SELECT required FROM rt10_scope",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 required=sqlite3_column_int(q,0);sqlite3_finalize(q);q=NULL;
 if(required){
  if(sqlite3_prepare_v2(db,"SELECT value FROM main.meta WHERE key='ipseity:owned-state-initialized:v1'",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!(s0=col_text(q,0))||!*s0)goto done;
  sqlite3_finalize(q);q=NULL;
  if(!rt10_owned(db,fp))goto done;
  if(sqlite3_prepare_v2(db,"WITH lines AS (SELECT json_extract(i.value,'$.state.key') k,json_extract(i.value,'$.state.values') val,row_number() OVER(PARTITION BY json_extract(i.value,'$.state.key') ORDER BY json_extract(m.value,'$.sequence') DESC,CAST(i.key AS INTEGER) DESC) rn FROM main.meta m,json_each(m.value,'$.content') i WHERE substr(m.key,1,length('ipseity:tower-history:'))='ipseity:tower-history:' AND json_extract(m.value,'$.phase')='state_line' AND json_extract(i.value,'$.state.family')='concerns') SELECT coalesce(group_concat(line,' '),'') FROM (SELECT json_extract(val,'$.description') line FROM lines WHERE rn=1 AND json_extract(val,'$.status')='open' UNION ALL SELECT line FROM rt10_owned)",-1,&q,NULL)!=SQLITE_OK)goto done;
 }else if(sqlite3_prepare_v2(db,"SELECT coalesce(group_concat(line,' '),'') FROM (SELECT description line FROM main.concerns WHERE status='open' UNION ALL SELECT description FROM main.commitments WHERE status IN ('open','overdue'))",-1,&q,NULL)!=SQLITE_OK)goto done;
 if(sqlite3_step(q)!=SQLITE_ROW||!(s0=col_text(q,0))||!(terms=sqlite3_mprintf("%s",s0)))goto done;
 ok=1;
 done:sqlite3_finalize(q);if(!ok){sqlite3_free(terms);terms=NULL;}return terms;
}
static int rt10_register_retrieval(sqlite3 *db){
 return sqlite3_create_function(db,"rt10_access",7,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,rt10_access,NULL,NULL)==SQLITE_OK&&sqlite3_create_function(db,"rt09_overlap",2,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,bridge_sql_overlap,NULL,NULL)==SQLITE_OK&&sqlite3_create_function(db,"rt10_token_hit",2,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,rt10_token_hit,NULL,NULL)==SQLITE_OK&&sqlite3_create_function(db,"rt10_tag_hit",2,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,rt10_tag_hit,NULL,NULL)==SQLITE_OK&&sqlite3_create_function(db,"rt10_exact_overlap",2,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,rt10_overlap_exact,NULL,NULL)==SQLITE_OK&&sqlite3_create_function(db,"rt09_salience",12,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,bridge_sql_salience,NULL,NULL)==SQLITE_OK&&sqlite3_create_function(db,"rt09_salience",13,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,bridge_sql_salience,NULL,NULL)==SQLITE_OK;
}
static int rt10_certified_retrieve_mod(sqlite3 *db,void *fp,sqlite3_int64 tick,const unsigned char *query,size_t length,sqlite3_int64 limit,double decay){
 char *terms=NULL;int ok=0;
 if(!rt10_scope(db,fp,1)||!rt10_register_retrieval(db)||!(terms=rt10_certified_terms(db,fp))||!rt10_graph_scope(db)||!rt10_direct_rows_mod(db,tick,terms,query,length,decay)||!rt10_spread(db,limit))goto done;
 ok=1;
 done:sqlite3_free(terms);return ok;
}

static int rt10_certified_retrieve(sqlite3 *db,void *fp,sqlite3_int64 tick,const unsigned char *query,size_t length,sqlite3_int64 limit){return rt10_certified_retrieve_mod(db,fp,tick,query,length,limit,1.);}
