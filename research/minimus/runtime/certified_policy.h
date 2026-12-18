/* Certified neutral ingress returns contextual action tendencies, exactly as
 * the original ingest's non-deliberative branch does. No thought, audit row,
 * rehearsal, goal or motor effect is granted by this projection. */
#ifndef MINIMUS_CERTIFIED_POLICY_H
#define MINIMUS_CERTIFIED_POLICY_H
static int co_policy_state(sqlite3 *db){
 return EXEC("CREATE TEMP TABLE co_policy_state AS WITH lines AS (SELECT json_extract(i.value,'$.state.family') family,json_extract(i.value,'$.state.key') k,json_extract(i.value,'$.state.values') val,m.key entry,json_extract(m.value,'$.sequence') seq,CAST(i.key AS INTEGER) pos FROM main.meta m,json_each(m.value,'$.content') i WHERE substr(m.key,1,length('ipseity:tower-history:'))='ipseity:tower-history:' AND json_extract(m.value,'$.phase')='state_line'), ranked AS (SELECT *,row_number() OVER(PARTITION BY family,k ORDER BY seq DESC,pos DESC) rn,first_value(seq) OVER(PARTITION BY family,k ORDER BY seq,pos) first_seq,first_value(pos) OVER(PARTITION BY family,k ORDER BY seq,pos) first_pos FROM lines) SELECT family,k,val,entry,first_seq,first_pos FROM ranked WHERE rn=1");
}
static int co_policy_cues(sqlite3 *db){
 sqlite3_stmt *q=NULL;int a,ok=0;const char *start,*end;
 if(!EXEC("CREATE TEMP TABLE co_policy_cues(action INTEGER,word TEXT,PRIMARY KEY(action,word))")||sqlite3_prepare_v2(db,"INSERT INTO co_policy_cues VALUES(?1,?2)",-1,&q,NULL)!=SQLITE_OK)goto done;
 for(a=0;a<A;a++){
  start=rt10_cues[a];while(*start){
   end=strchr(start,' ');if(!end)end=start+strlen(start);
   if(!INT(1,a)||sqlite3_bind_text(q,2,start,(int)(end-start),SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_DONE||sqlite3_reset(q)!=SQLITE_OK)goto done;
   start=*end?end+1:end;
  }
 }
 ok=1;
 done:sqlite3_finalize(q);return ok;
}
static int co_clear_scratch(sqlite3 *db){
 return EXEC("DROP VIEW IF EXISTS temp.rt10_graph_edges;DROP TABLE IF EXISTS temp.co_policy_state;DROP TABLE IF EXISTS temp.co_policy_cues;DROP TABLE IF EXISTS temp.co_policy_rels;DROP TABLE IF EXISTS temp.co_policy_goals;DROP TABLE IF EXISTS temp.co_policy_direct;DROP TABLE IF EXISTS temp.co_policy_history;DROP TABLE IF EXISTS temp.co_policy_concerns;DROP TABLE IF EXISTS temp.rt10_query;DROP TABLE IF EXISTS temp.rt10_allowed;DROP TABLE IF EXISTS temp.rt10_scope;DROP TABLE IF EXISTS temp.rt10_memory_owned;DROP TABLE IF EXISTS temp.rt10_cue;DROP TABLE IF EXISTS temp.rt10_ranked;DROP TABLE IF EXISTS temp.rt10_paths;DROP TABLE IF EXISTS temp.rt10_frontier;DROP TABLE IF EXISTS temp.rt10_bonus;DROP TABLE IF EXISTS temp.rt10_best;DROP TABLE IF EXISTS temp.rt10_direct;DROP TABLE IF EXISTS temp.rt10_owned");
}
static int co_weather_modulation(sqlite3 *db,double mod[4],int *active);
/* Reappraise the current shared retrieval; never retrieve independently
 * for an offered action. The original query's direct scores stay fixed. */
static int co_offer_scratch(sqlite3 *db,const unsigned char *text,size_t length,int reuse_shared){
 /* Only the situated offer loop may reuse its immutable policy snapshot.
  * Query-dependent tables are always rebuilt, including on repeated text. */
 if(!reuse_shared&&!EXEC("DROP TABLE IF EXISTS temp.co_policy_state;DROP TABLE IF EXISTS temp.co_policy_cues;DROP TABLE IF EXISTS temp.co_policy_direct"))return 0;
 return EXEC("DROP TABLE IF EXISTS temp.co_policy_rels;DROP TABLE IF EXISTS temp.co_policy_goals;DROP TABLE IF EXISTS temp.co_policy_history;DROP TABLE IF EXISTS temp.co_policy_concerns;DROP TABLE IF EXISTS temp.rt10_query;DROP TABLE IF EXISTS temp.rt10_cue")&&rt10_query_terms(db,text,length);
}
static int co_policy_core_snapshot(sqlite3 *db,const Boundary *b,const unsigned char *text,size_t length,char **result,int deliberate,int weather_enabled,int reuse_shared,const char *grounded_offer){
 sqlite3_stmt *q=NULL,*v=NULL;sqlite3_str *out=NULL;void *fp=NULL;char *json=NULL;
 sqlite3_int64 tick,rev;double raw[5][A]={{0}},clip[5][A]={{0}},base[A],combined[A]={0},pre[A],adjusted[A],need[6]={0},sum=0.,mod[4]={1.,0.,0.,1.},delta=0.,norm;
 const char *keys[]={"fatigue","curiosity","autonomy","affiliation","competence","continuity"};
 char config_sha[65],decision_sha[65];int i,rc,ok=0,winner=0,weather=0;
 /* Scratch tables belong to the current tick only, including repeated
  * deliberations inside a single native process. */
 if((grounded_offer&&deliberate!=2)||deliberate<0||deliberate>2||(reuse_shared&&deliberate!=2)||sqlite3_get_autocommit(db)||!valid_int(b->wake,&tick)||!valid_int(b->rev,&rev)||(weather_enabled&&!co_weather_modulation(db,mod,&weather)))goto done;
 if(deliberate==2){
  if(!co_offer_scratch(db,text,length,reuse_shared))goto done;
 }else if(!co_clear_scratch(db)||!(fp=minimus_fp_new())||!rt10_certified_retrieve_mod(db,fp,tick,text,length,deliberate?48:14,mod[3]))goto done;
 if(!reuse_shared&&(!co_policy_state(db)||!co_policy_cues(db)))goto done;
 /* The source-bound neutral acquisition gate excludes open concerns.
  * Do not silently score a circumstance that requires an unported thought. */
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM co_policy_state WHERE family='concerns' AND json_extract(val,'$.status')='open'),(SELECT required FROM rt10_scope)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||(!deliberate&&sqlite3_column_int(q,0))||sqlite3_column_int(q,1)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT k,json_extract(val,'$.felt') FROM co_policy_state WHERE family='needs' ORDER BY k",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *key=col_text(q,0);double f=sqlite3_column_double(q,1);
  if(!key||sqlite3_column_type(q,1)==SQLITE_NULL||!isfinite(f)||f<0||f>1)goto done;
  for(i=0;i<6;i++)if(!strcmp(key,keys[i]))need[i]=fmax(0.,f-.5)/.45;
 }
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;bridge_need_pressure(raw,need);
 /* Read the owned, rounded conscious projections, not the hidden SQL
  * relationship scalars. Relevance is exact membership in the query set. */
 if(!EXEC("CREATE TEMP TABLE co_policy_rels AS SELECT * FROM co_policy_state r WHERE family='relationships' AND EXISTS(SELECT 1 FROM rt10_query t WHERE rt10_token_hit(json_extract(r.val,'$.display_name'),t.word))"))goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_extract(val,'$.trust'),json_extract(val,'$.reliability') FROM co_policy_rels ORDER BY json_extract(val,'$.updated_tick') DESC,first_seq,first_pos",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  double trust=sqlite3_column_double(q,0)-.5,reliability=sqlite3_column_double(q,1)-.5,pos,neg;
  if(sqlite3_column_type(q,0)==SQLITE_NULL||sqlite3_column_type(q,1)==SQLITE_NULL||!isfinite(trust)||!isfinite(reliability)||fabs(trust)>.5||fabs(reliability)>.5)goto done;
  pos=fmax(0.,trust)+.5*fmax(0.,reliability);neg=fmax(0.,-trust)+.5*fmax(0.,-reliability);
  raw[1][4]+=.050*pos;raw[1][2]+=.035*pos;raw[1][1]+=.035*neg;raw[1][3]+=.025*neg;
 }
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!EXEC("CREATE TEMP TABLE co_policy_goals AS SELECT c.id,c.importance,c.updated_tick,c.rowid ord,EXISTS(SELECT 1 FROM rt10_query t WHERE c.actor IS NOT NULL AND rt10_token_hit(c.actor,t.word)) actor_hit FROM main.commitments c JOIN rt10_owned o ON o.id=c.id WHERE c.status IN ('open','overdue') AND EXISTS(SELECT 1 FROM rt10_query t WHERE rt10_token_hit(o.line,t.word) OR (c.actor IS NOT NULL AND rt10_token_hit(c.actor,t.word)))"))goto done;
 if(sqlite3_prepare_v2(db,"SELECT importance,actor_hit FROM co_policy_goals ORDER BY importance DESC,updated_tick DESC,ord",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  double importance=sqlite3_column_double(q,0);
  if(!isfinite(importance))goto done;
  importance=fmax(0.,fmin(1.,importance));
  raw[2][7]+=.045*importance;if(sqlite3_column_int(q,1))raw[2][4]+=.018*importance;
 }
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 /* Preserve neutral policy eligibility; situated offers may also consume
  * owned lived cues activated by the validated dream association pathway.
  * Dream narratives themselves remain excluded from factual history. */
 if((!reuse_shared&&!EXEC(deliberate?"CREATE TEMP TABLE co_policy_direct AS SELECT * FROM rt10_direct ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC LIMIT 48":"CREATE TEMP TABLE co_policy_direct AS SELECT * FROM rt10_direct ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC LIMIT 14"))||!EXEC(deliberate==2?"CREATE TEMP TABLE co_policy_history AS SELECT d.* FROM co_policy_direct d JOIN main.memory_classifications c ON c.memory_id=d.id WHERE c.autobiographical_class IS NOT NULL AND d.external=0 AND ((d.dream_bonus>0 AND d.access>0) OR EXISTS(SELECT 1 FROM rt10_query t WHERE rt10_token_hit(d.text,t.word) OR EXISTS(SELECT 1 FROM json_each(d.tags_json) j WHERE rt10_tag_hit(CAST(j.value AS TEXT),t.word)))) ORDER BY d.score DESC,d.updated_tick DESC,d.created_tick DESC,d.id DESC LIMIT 8":deliberate==1?"CREATE TEMP TABLE co_policy_history AS SELECT d.* FROM co_policy_direct d JOIN main.memory_classifications c ON c.memory_id=d.id WHERE c.autobiographical_class IS NOT NULL AND d.external=0 AND (d.query_hits>0 OR (d.dream_bonus>0 AND d.access>0)) ORDER BY d.score DESC,d.updated_tick DESC,d.created_tick DESC,d.id DESC LIMIT 8":"CREATE TEMP TABLE co_policy_history AS SELECT d.* FROM co_policy_direct d JOIN main.memory_classifications c ON c.memory_id=d.id WHERE c.autobiographical_class IS NOT NULL AND d.external=0 AND d.query_hits>0 ORDER BY d.score DESC,d.updated_tick DESC,d.created_tick DESC,d.id DESC LIMIT 8"))goto done;
 /* Opt-in Tower control: an inherited relationship note can still be
  * retrieved or contemplated, but cannot add action pressure solely via
  * commentary or hypothetical words. Compare only signed physical input. */
 if(grounded_offer){
  if(!EXEC("DROP TABLE IF EXISTS temp.co_history_context_held;CREATE TEMP TABLE co_history_context_held(id TEXT PRIMARY KEY)")||
     sqlite3_prepare_v2(db,"INSERT INTO co_history_context_held SELECT id FROM co_policy_history WHERE kind='relationship_history' AND NOT rt10_exact_overlap(text,?1)",-1,&q,NULL)!=SQLITE_OK||
     !TEXT(1,grounded_offer)||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
 }
 if(sqlite3_prepare_v2(db,grounded_offer?
    "SELECT score,text,tags_json FROM co_policy_history h WHERE NOT EXISTS(SELECT 1 FROM co_history_context_held a WHERE a.id=h.id) ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC":
    "SELECT score,text,tags_json FROM co_policy_history ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC",-1,&q,NULL)!=SQLITE_OK||sqlite3_prepare_v2(db,"SELECT action,count(*) FROM co_policy_cues c WHERE rt10_token_hit(?1,c.word) OR EXISTS(SELECT 1 FROM json_each(?2) j WHERE rt10_tag_hit(CAST(j.value AS TEXT),c.word)) GROUP BY action ORDER BY action",-1,&v,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  double score=sqlite3_column_double(q,0),weight;const unsigned char *line=sqlite3_column_text(q,1);const char *tags=col_text(q,2);int rr;
  if(!isfinite(score)||!line||!tags||!hearing_text(v,1,line,(size_t)sqlite3_column_bytes(q,1))||sqlite3_bind_text(v,2,tags,-1,SQLITE_TRANSIENT)!=SQLITE_OK)goto done;
  weight=fmin(1.,fmax(0.,score)/2.);
  while((rr=sqlite3_step(v))==SQLITE_ROW){int action=sqlite3_column_int(v,0),hits=sqlite3_column_int(v,1);if(action<0||action>=A||hits<0)goto done;raw[3][action]+=.006*(double)(hits<3?hits:3)*weight;}
  if(rr!=SQLITE_DONE||sqlite3_reset(v)!=SQLITE_OK)goto done;
 }
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;sqlite3_finalize(v);v=NULL;
 /* Certified no-query concern pressure consumes only admitted projections. */
 if(!EXEC("CREATE TEMP TABLE co_policy_concerns AS SELECT k,entry,json_extract(val,'$.description') description,json_extract(val,'$.importance') importance,json_extract(val,'$.updated_tick') updated_tick FROM co_policy_state WHERE family='concerns' AND json_extract(val,'$.status')='open' AND (NOT EXISTS(SELECT 1 FROM rt10_query) OR EXISTS(SELECT 1 FROM rt10_query t WHERE rt10_token_hit(json_extract(val,'$.description'),t.word)))"))goto done;
 if(sqlite3_prepare_v2(db,"SELECT importance,rt10_exact_overlap(description,'authority coercion control forced order orders'),rt10_exact_overlap(description,'threat danger harm unsafe') FROM co_policy_concerns ORDER BY importance DESC,updated_tick DESC,k",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  double value=sqlite3_column_double(q,0);
  if(!isfinite(value))goto done;
  value=fmax(0.,fmin(1.,value));raw[4][7]+=.025*value;
  if(sqlite3_column_int(q,1)){raw[4][1]+=.025*value;raw[4][9]-=.020*value;}
  if(sqlite3_column_int(q,2))raw[4][3]+=.020*value;
 }
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 winner=bridge_adjust(raw,clip,base,combined,pre,adjusted,&sum);
 if(weather){
  delta=.05*mod[1];
  adjusted[0]=fmax(1e-9,adjusted[0]+delta);
  adjusted[7]=fmax(1e-9,adjusted[7]-delta);
  norm=0.;for(i=0;i<A;i++)norm+=adjusted[i];
  winner=0;for(i=0;i<A;i++){adjusted[i]/=norm;if(adjusted[i]>adjusted[winner])winner=i;}
 }
 hex_digest((const unsigned char*)bridge_config,strlen(bridge_config),config_sha);hex_digest(text,length,decision_sha);
 out=sqlite3_str_new(db);if(!out)goto done;
 sqlite3_str_appendall(out,"{\"base_action_scores\":");bridge_vector(out,base);sqlite3_str_appendall(out,",\"action_scores\":");bridge_vector(out,adjusted);
 sqlite3_str_appendf(out,",\"state_pressure\":{\"version\":\"state-policy-bridge-v0.4\",\"config\":%s,\"config_sha256\":\"%s\",\"source_state_version\":%lld,\"family_cap\":0.05,\"total_cap\":0.12,\"enabled\":true,\"decision_text_sha256\":\"%s\",\"source_ids\":{\"needs\":",bridge_config,config_sha,(long long)rev,decision_sha);
 if(!rt10_ids(db,out,"SELECT DISTINCT entry FROM co_policy_state WHERE family='needs' ORDER BY entry",0))goto done;
 sqlite3_str_appendall(out,",\"relationships\":");if(!rt10_ids(db,out,"SELECT entry FROM co_policy_rels ORDER BY json_extract(val,'$.updated_tick') DESC,first_seq,first_pos",0))goto done;
 sqlite3_str_appendall(out,",\"commitments\":");if(!rt10_ids(db,out,"SELECT id FROM co_policy_goals ORDER BY importance DESC,updated_tick DESC,ord",0))goto done;
 sqlite3_str_appendall(out,",\"history\":");if(!rt10_ids(db,out,"SELECT id FROM co_policy_history ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC",0))goto done;
 sqlite3_str_appendall(out,",\"concerns\":");if(!rt10_ids(db,out,"SELECT entry FROM co_policy_concerns ORDER BY importance DESC,updated_tick DESC,k",0))goto done;
 sqlite3_str_appendall(out,"},\"history_retrieval_ids\":");if(!rt10_ids(db,out,"SELECT id FROM co_policy_direct ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC",0))goto done;
 if(deliberate==2){
  sqlite3_str_appendall(out,",\"history_input_scores\":");
  if(!rt_scores_json(db,out,"SELECT id,score FROM co_policy_history ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC"))goto done;
 }
 if(grounded_offer){
  sqlite3_str_appendall(out,",\"inherited_history_pressure_withheld\":");
  if(!rt10_ids(db,out,"SELECT id FROM co_history_context_held ORDER BY id",0))goto done;
 }
 sqlite3_str_appendall(out,",\"unclipped_families\":");bridge_matrix(out,raw);sqlite3_str_appendall(out,",\"families\":");bridge_matrix(out,clip);sqlite3_str_appendall(out,",\"combined\":");bridge_vector(out,combined);
 sqlite3_str_appendall(out,",\"clipping\":{\"family\":[-0.05,0.05],\"aggregate\":[-0.12,0.12]},\"normalization\":{\"method\":\"positive_floor_then_sum_to_one\",\"positive_floor\":1e-9,\"pre_normalization\":");bridge_vector(out,pre);
 sqlite3_str_appendf(out,",\"denominator\":%!.17g}",sum);
 if(weather)sqlite3_str_appendf(out,",\"lab_experiment_weather\":{\"modulation_consumed\":[\"exploration_bias\",\"decay_multiplier\"],\"exploration_delta\":%!.17g,\"relative_memory_retention\":%!.17g,\"not_subject_visible\":true}",delta,mod[3]);
 sqlite3_str_appendchar(out,1,'}');
 if(deliberate==1){
  sqlite3_str_appendf(out,",\"selected_action\":\"%s\"",names[winner]);
  if(!rt10_selection(db,out,winner))goto done;
 }
 sqlite3_str_appendchar(out,1,'}');
 json=sqlite3_str_finish(out);out=NULL;if(!json)goto done;
 *result=json;json=NULL;ok=1;
 done:sqlite3_finalize(q);sqlite3_finalize(v);minimus_fp_free(fp);if(out)sqlite3_free(sqlite3_str_finish(out));sqlite3_free(json);return ok;
}
/* Other callers always construct a fresh snapshot. No cross-tick cache. */
static int co_policy_core_mode(sqlite3 *db,const Boundary *b,const unsigned char *text,size_t length,char **result,int deliberate,int weather_enabled){return co_policy_core_snapshot(db,b,text,length,result,deliberate,weather_enabled,0,NULL);}
static int co_policy_core(sqlite3 *db,const Boundary *b,const unsigned char *text,size_t length,char **result,int deliberate){return co_policy_core_mode(db,b,text,length,result,deliberate,1);}
static int co_neutral_policy(sqlite3 *db,const Boundary *b,const unsigned char *text,size_t length,char **result){return co_policy_core(db,b,text,length,result,0);}
static int co_waking_policy(sqlite3 *db,const Boundary *b,char **result){return co_policy_core(db,b,(const unsigned char*)"",0,result,1);}
#endif
