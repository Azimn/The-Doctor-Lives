/* RT-N10: bounded signed two-hop retrieval and owned laboratory Telos
 * provenance. All working relations are TEMP; no alternate persistent brain. */
/* RT-N13: original Tower-origin reacquisition: 0 unowned, 1 owned,
 * -1 inconsistent. This is not goal creation or motor authority. */
static int rt13_tower_owned(sqlite3 *db,const char *id,const char *source,const char *desc){
 sqlite3_stmt *q=NULL;char *policy=NULL,*thought=NULL,*goal=NULL,*expected=NULL;
 const char *pid=strrchr(source,':'),*v;int rc,ok=-1,prospective=!strncmp(source,"telos:native:tower-prospective:",strlen("telos:native:tower-prospective:"));size_t n;
 if(!pid||!*++pid)goto done;
 if(sqlite3_prepare_v2(db,"SELECT p.state_pressure_json,t.text FROM policy_decisions p JOIN thoughts t ON t.generated_by=p.trigger||':'||p.id WHERE p.id=?1 AND (p.trigger='noesis_world_affordance' OR (p.trigger='native_situated_source_choice' AND length(json_extract(p.state_pressure_json,'$.tower_revision'))=64 AND EXISTS(SELECT 1 FROM meta h WHERE h.key='ipseity:tower-history:decision:'||p.id AND json_extract(h.value,'$.phase')='decision' AND json_extract(h.value,'$.content[0].text')=t.text AND json_extract(h.value,'$.content[0].organ')='Noesis' AND json_extract(h.value,'$.content[0].mode')='intention' AND json_extract(h.value,'$.content[0].source_refs[0]')=p.id AND json_extract(h.value,'$.content[0].source_refs[1]')=t.id AND json_type(h.value,'$.content[0].external')='false'))) ORDER BY t.rowid LIMIT 1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,pid))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_DONE){ok=0;goto done;}if(rc!=SQLITE_ROW||!(v=col_text(q,0))||!(policy=sqlite3_mprintf("%s",v))||!(v=col_text(q,1))||!(thought=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(strncmp(thought,"I intend to ",12)){ok=0;goto done;}
 if(!prospective){n=strlen(thought+12);while(n&&thought[12+n-1]=='.')n--;ok=(strlen(desc)==n&&!memcmp(desc,thought+12,n))?1:-1;goto done;}
 if(sqlite3_prepare_v2(db,"SELECT value FROM meta WHERE key='telos:tower-prospective:'||?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(goal=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.origin_policy_id')=?2 AND json_extract(?1,'$.description')=?3 AND json_type(j.value)='object' AND NOT EXISTS(SELECT 1 FROM (SELECT 'target' k UNION ALL SELECT 'room' UNION ALL SELECT 'prior_policy_id' UNION ALL SELECT 'prior_memory_id') f WHERE json_type(?1,'$.'||f.k) IS NULL OR json_type(j.value,'$.'||f.k) IS NULL OR json_type(?1,'$.'||f.k)<>json_type(j.value,'$.'||f.k) OR json_extract(?1,'$.'||f.k) IS NOT json_extract(j.value,'$.'||f.k)) FROM policy_decisions p,json_each(?4,'$.prospective_goals.candidates') j WHERE p.id=?2 AND j.key=p.selected_action",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,goal)||!TEXT(2,pid)||!TEXT(3,desc)||!TEXT(4,policy)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0)!=1||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT text FROM thoughts WHERE generated_by='ipseity_prospective:'||?1 ORDER BY rowid LIMIT 1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,pid))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_ROW){v=col_text(q,0);if(!v||!(expected=sqlite3_mprintf("I intend to %s.",desc))||strcmp(v,expected))goto done;}else if(rc!=SQLITE_DONE)goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(policy);sqlite3_free(thought);sqlite3_free(goal);sqlite3_free(expected);return ok;
}
static int rt10_owned(sqlite3 *db,void *fp){
 sqlite3_stmt *q=NULL,*v=NULL;int rc,ok=0;
 if(!EXEC("CREATE TEMP TABLE rt10_owned(id TEXT PRIMARY KEY,line TEXT NOT NULL)"))return 0;
 if(sqlite3_prepare_v2(db,"SELECT c.id,c.source,c.description,m.value FROM commitments c LEFT JOIN meta m ON m.key='ipseity:tower-history:laboratory-intention:'||c.id WHERE c.status IN ('open','overdue') AND substr(c.source,1,13)='telos:native:'",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *id=col_text(q,0),*source=col_text(q,1),*desc=col_text(q,2),*entry=col_text(q,3);char *line;int valid_entry=0;
  if(!id||!source||!desc)goto done;
  if(!strncmp(source,"telos:native:tower:",strlen("telos:native:tower:"))||!strncmp(source,"telos:native:tower-prospective:",strlen("telos:native:tower-prospective:"))){
   valid_entry=rt13_tower_owned(db,id,source,desc);if(valid_entry<0)goto done;if(!valid_entry)continue;
  }else if(!entry)continue;
  line=sqlite3_mprintf("I still intend to %s.",desc);if(!line)goto done;
  if(minimus_fp_unchanged(fp,(const unsigned char*)line,strlen(line))!=1){sqlite3_free(line);goto done;}
  if(!valid_entry&&sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.phase')='intention' AND json_array_length(?1,'$.content')=1 AND json_extract(?1,'$.content[0].organ')='Telos' AND json_extract(?1,'$.content[0].mode')='intention' AND json_extract(?1,'$.content[0].text')=?2 AND json_type(?1,'$.content[0].external')='false' AND json_extract(?1,'$.content[0].attribution')='self_observed' AND json_extract(?1,'$.content[0].source_refs[0]')=?3 AND json_extract(?1,'$.content[0].source_refs[1]')=?4",-1,&v,NULL)==SQLITE_OK&&sqlite3_bind_text(v,1,entry,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(v,2,line,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(v,3,id,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(v,4,source+strlen("telos:native:"),-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_step(v)==SQLITE_ROW&&sqlite3_column_int(v,0)==1)valid_entry=1;
  sqlite3_finalize(v);v=NULL;
  if(valid_entry&&sqlite3_prepare_v2(db,"INSERT INTO rt10_owned VALUES(?1,?2)",-1,&v,NULL)==SQLITE_OK&&sqlite3_bind_text(v,1,id,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(v,2,line,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_step(v)==SQLITE_DONE)valid_entry=2;
  sqlite3_finalize(v);v=NULL;sqlite3_free(line);if(valid_entry!=2)goto done;
 }
 if(rc==SQLITE_DONE)ok=1;
 done:sqlite3_finalize(v);sqlite3_finalize(q);return ok;
}
static void rt10_access(sqlite3_context *ctx,int argc,sqlite3_value **v){
 sqlite3_int64 now=sqlite3_value_int64(v[0]),created=sqlite3_value_int64(v[1]),rehearsal=sqlite3_value_int64(v[3]);
 double base=sqlite3_value_double(v[2]),access=1.;
 const unsigned char *kind=sqlite3_value_text(v[5]),*evidence=sqlite3_value_text(v[6]);(void)argc;
 if(!kind||!evidence||rehearsal<0||!isfinite(base)){sqlite3_result_error(ctx,"invalid memory",-1);return;}
 if(!strcmp((const char*)kind,"dream_recollection")&&!strcmp((const char*)evidence,"dreamed_not_lived"))
  access=rt_dream_access(now,created,base,rehearsal,sqlite3_value_type(v[4])!=SQLITE_NULL,sqlite3_value_int64(v[4]));
 sqlite3_result_double(ctx,access);
}
static int rt10_edges(sqlite3 *db,const char *node,const char *seed,double product,int depth,const char *nodes,const char *edges,unsigned long *budget){
 sqlite3_stmt *q=NULL,*v=NULL;int rc,ok=0;
 if(sqlite3_prepare_v2(db,"SELECT target,weight,edge_id FROM (SELECT target_node_id target,weight,edge_id FROM rt10_graph_edges WHERE source_node_id=?1 UNION ALL SELECT source_node_id target,weight,edge_id FROM rt10_graph_edges WHERE target_node_id=?1) ORDER BY target,edge_id",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,node))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *target=col_text(q,0),*edge=col_text(q,2);double weight=sqlite3_column_double(q,1),next=product*weight,mag=fabs(next),contribution;int accepted;
  if(!target||!edge||!isfinite(next)||++*budget>1000000UL)goto done;
  if(sqlite3_prepare_v2(db,"INSERT INTO rt10_best VALUES(?1,?2,?3) ON CONFLICT(node,depth) DO UPDATE SET magnitude=excluded.magnitude WHERE excluded.magnitude>magnitude",-1,&v,NULL)!=SQLITE_OK||sqlite3_bind_text(v,1,target,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_int(v,2,depth)!=SQLITE_OK||sqlite3_bind_double(v,3,mag)!=SQLITE_OK||sqlite3_step(v)!=SQLITE_DONE)goto done;
  accepted=sqlite3_changes(db);sqlite3_finalize(v);v=NULL;if(!accepted)continue;
  contribution=fmax(-.28,fmin(.28,.28*pow(.55,depth)*next));
  if(sqlite3_prepare_v2(db,"INSERT INTO rt10_bonus SELECT memory_id,?1 FROM history_nodes WHERE node_id=?2 AND memory_id<>?3 ON CONFLICT(memory) DO UPDATE SET bonus=max(-0.28,min(0.28,bonus+excluded.bonus))",-1,&v,NULL)!=SQLITE_OK||sqlite3_bind_double(v,1,contribution)!=SQLITE_OK||sqlite3_bind_text(v,2,target,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(v,3,seed,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(v)!=SQLITE_DONE)goto done;
  sqlite3_finalize(v);v=NULL;
  if(sqlite3_prepare_v2(db,"INSERT INTO rt10_paths SELECT ?1,memory_id,?2,?3,?4,?5,json_insert(coalesce(?6,json_array(?7)),'$[#]',?8),json_insert(coalesce(?9,'[]'),'$[#]',?10) FROM history_nodes WHERE node_id=?8 AND memory_id<>?1",-1,&v,NULL)!=SQLITE_OK||
   sqlite3_bind_text(v,1,seed,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_int(v,2,depth)!=SQLITE_OK||sqlite3_bind_double(v,3,next)!=SQLITE_OK||sqlite3_bind_double(v,4,weight)!=SQLITE_OK||sqlite3_bind_double(v,5,contribution)!=SQLITE_OK||(nodes?sqlite3_bind_text(v,6,nodes,-1,SQLITE_TRANSIENT):sqlite3_bind_null(v,6))!=SQLITE_OK||sqlite3_bind_text(v,7,node,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(v,8,target,-1,SQLITE_TRANSIENT)!=SQLITE_OK||(edges?sqlite3_bind_text(v,9,edges,-1,SQLITE_TRANSIENT):sqlite3_bind_null(v,9))!=SQLITE_OK||sqlite3_bind_text(v,10,edge,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(v)!=SQLITE_DONE)goto done;
  sqlite3_finalize(v);v=NULL;
  if(depth==1&&weight>0){
   if(sqlite3_prepare_v2(db,"INSERT INTO rt10_frontier(node,product,nodes,edges) VALUES(?1,?2,json_array(?3,?1),json_array(?4))",-1,&v,NULL)!=SQLITE_OK||sqlite3_bind_text(v,1,target,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_double(v,2,next)!=SQLITE_OK||sqlite3_bind_text(v,3,node,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(v,4,edge,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(v)!=SQLITE_DONE)goto done;
   sqlite3_finalize(v);v=NULL;
  }
 }
 if(rc==SQLITE_DONE)ok=1;
 done:sqlite3_finalize(v);sqlite3_finalize(q);return ok;
}
static int rt10_spread(sqlite3 *db,sqlite3_int64 limit){
 sqlite3_stmt *q=NULL,*v=NULL;int rc,rr,ok=0;unsigned long budget=0;
 if(!EXEC("CREATE TEMP TABLE rt10_best(node TEXT,depth INTEGER,magnitude REAL,PRIMARY KEY(node,depth));CREATE TEMP TABLE rt10_bonus(memory TEXT PRIMARY KEY,bonus REAL);CREATE TEMP TABLE rt10_frontier(seq INTEGER PRIMARY KEY,node TEXT,product REAL,nodes TEXT,edges TEXT);CREATE TEMP TABLE rt10_paths(seed TEXT,target TEXT,depth INTEGER,product REAL,weight REAL,contribution REAL,nodes TEXT,edges TEXT)"))return 0;
 if(sqlite3_prepare_v2(db,"SELECT seed.id,(SELECT node_id FROM history_nodes WHERE memory_id=seed.id ORDER BY node_id DESC LIMIT 1) FROM (SELECT id FROM rt10_direct WHERE query_hits>0 OR NOT EXISTS(SELECT 1 FROM rt10_query) ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC LIMIT 3) seed ORDER BY seed.id",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *seed=col_text(q,0),*node=col_text(q,1);if(!seed)goto done;if(!node)continue;
  if(!EXEC("DELETE FROM rt10_best;DELETE FROM rt10_frontier")||!rt10_edges(db,node,seed,1.,1,NULL,NULL,&budget))goto done;
  if(sqlite3_prepare_v2(db,"SELECT node,product,nodes,edges FROM rt10_frontier ORDER BY seq",-1,&v,NULL)!=SQLITE_OK)goto done;
  while((rr=sqlite3_step(v))==SQLITE_ROW){const char *n0=col_text(v,0);double prod=sqlite3_column_double(v,1);const char *nodes=col_text(v,2),*edges=col_text(v,3);if(!n0||!nodes||!edges||!rt10_edges(db,n0,seed,prod,2,nodes,edges,&budget))goto done;}
  sqlite3_finalize(v);v=NULL;if(rr!=SQLITE_DONE)goto done;
 }
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"CREATE TEMP TABLE rt10_ranked AS SELECT d.*,d.score+coalesce(b.bonus,0)*d.access AS activated FROM rt10_direct d LEFT JOIN rt10_bonus b ON b.memory=d.id ORDER BY activated DESC,updated_tick DESC,created_tick DESC,id DESC LIMIT ?1",-1,&q,NULL)!=SQLITE_OK||!INT(1,limit)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_finalize(v);return ok;
}
static const char *rt10_cues[A]={"unknown question evidence research discover novel uncertain experiment","authority coercion false pressure control disagree refuse constraint","relationship trust collaborate friend partner henry creature","threat risk danger coercion exploitation harm uncertain","collaborate partner trust commitment relationship reliable together","control mastery authority recognition competence command","creation create homunculi artificial life design invent","commitment concern unfinished continuity persist overdue problem","private protect secret dangerous knowledge threat disclose","evidence procedure constraint safety rule verified protocol"};
static void rt10_slug_sql(sqlite3_context *ctx,int argc,sqlite3_value **v){
 char out[81],*lower;size_t i,n=0;int pending=0;const unsigned char *text=sqlite3_value_text(v[0]);(void)argc;
 if(!text||!(lower=bridge_lower((const char*)text))){sqlite3_result_error(ctx,"invalid actor",-1);return;}
 for(i=0;lower[i]&&n<80;i++){unsigned char ch=(unsigned char)lower[i];if((ch>='a'&&ch<='z')||(ch>='0'&&ch<='9')){if(pending&&n&&n<80)out[n++]='_';pending=0;if(n<80)out[n++]=(char)ch;}else pending=1;}
 out[n]=0;if(!n)strcpy(out,"unknown_peer");sqlite3_free(lower);sqlite3_result_text(ctx,out,-1,SQLITE_TRANSIENT);
}
static void rt10_lower_sql(sqlite3_context *ctx,int argc,sqlite3_value **v){
 const unsigned char *text=sqlite3_value_text(v[0]);char *lower;(void)argc;
 if(!text||!(lower=bridge_lower((const char*)text))){sqlite3_result_error(ctx,"invalid tag",-1);return;}
 sqlite3_result_text(ctx,lower,-1,sqlite3_free);
}
static int rt10_ids(sqlite3 *db,sqlite3_str *out,const char *sql,int winner){
 sqlite3_stmt *q=NULL;int rc,n=0,ok=0;
 if(sqlite3_prepare_v2(db,sql,-1,&q,NULL)!=SQLITE_OK)goto done;
 if(sqlite3_bind_parameter_count(q)&&!INT(1,winner))goto done;
 sqlite3_str_appendchar(out,1,'[');
 while((rc=sqlite3_step(q))==SQLITE_ROW){if(n++)sqlite3_str_appendchar(out,1,',');if(!bridge_json(out,col_text(q,0)))goto done;}
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_str_appendchar(out,1,']');ok=1;
 done:sqlite3_finalize(q);return ok;
}
/* Export actual scores from the existing temporary ranked relations, not
 * a second retrieval implementation. Engineer-only, bounded to 48 records. */
static int rt_scores_json(sqlite3 *db,sqlite3_str *out,const char *sql){
 sqlite3_stmt *q=NULL;int rc,n=0,ok=0;
 if(sqlite3_prepare_v2(db,sql,-1,&q,NULL)!=SQLITE_OK)goto done;
 sqlite3_str_appendchar(out,1,'[');
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  double score=sqlite3_column_double(q,1);const char *id=col_text(q,0);
  if(!id||!isfinite(score))goto done;
  if(n++)sqlite3_str_appendchar(out,1,',');
  sqlite3_str_appendchar(out,1,'[');if(!bridge_json(out,id))goto done;
  sqlite3_str_appendf(out,",%!.17g]",score);
 }
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_str_appendchar(out,1,']');ok=1;
 done:sqlite3_finalize(q);return ok;
}
static int rt10_selection(sqlite3 *db,sqlite3_str *out,int winner){
 sqlite3_stmt *q=NULL;char *cues=NULL,*cur,*end;int ok=0;
 if(sqlite3_create_function(db,"rt10_slug",1,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,rt10_slug_sql,NULL,NULL)!=SQLITE_OK||sqlite3_create_function(db,"rt10_lower",1,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,rt10_lower_sql,NULL,NULL)!=SQLITE_OK||!EXEC("CREATE TEMP TABLE rt10_cue(word TEXT PRIMARY KEY)"))goto done;
 cues=sqlite3_mprintf("%s",rt10_cues[winner]);if(!cues)goto done;
 cur=cues;while(*cur){end=strchr(cur,' ');if(end)*end=0;
  if(sqlite3_prepare_v2(db,"INSERT INTO rt10_cue VALUES(?1)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,cur)||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;if(!end)break;cur=end+1;
 }
 sqlite3_str_appendall(out,",\"owned_intention_ids\":");
 if(!rt10_ids(db,out,"SELECT id FROM rt10_owned ORDER BY id",winner))goto done;
 sqlite3_str_appendall(out,",\"activated_memory_ids\":");
 if(!rt10_ids(db,out,"SELECT memory FROM rt10_bonus ORDER BY memory",winner))goto done;
 sqlite3_str_appendall(out,",\"ranked_memory_ids\":");
 if(!rt10_ids(db,out,"SELECT id FROM rt10_ranked ORDER BY activated DESC,updated_tick DESC,created_tick DESC,id DESC",winner))goto done;
 sqlite3_str_appendall(out,",\"direct_memory_scores\":");
 if(!rt_scores_json(db,out,"SELECT id,score FROM rt10_direct ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC LIMIT 48"))goto done;
 sqlite3_str_appendall(out,",\"ranked_memory_scores\":");
 if(!rt_scores_json(db,out,"SELECT id,activated FROM rt10_ranked ORDER BY activated DESC,updated_tick DESC,created_tick DESC,id DESC"))goto done;
 sqlite3_str_appendall(out,",\"candidate_record_ids\":");
 if(!rt10_ids(db,out,"SELECT id FROM rt10_ranked WHERE kind<>'identity_root' OR NOT EXISTS(SELECT 1 FROM rt10_ranked WHERE kind<>'identity_root') ORDER BY activated DESC,updated_tick DESC,created_tick DESC,id DESC",winner))goto done;
 sqlite3_str_appendall(out,",\"selected_record_ids\":");
 ok=rt10_ids(db,out,"SELECT id FROM rt10_ranked r WHERE kind<>'identity_root' OR NOT EXISTS(SELECT 1 FROM rt10_ranked WHERE kind<>'identity_root') ORDER BY activated+(min(0.30,0.075*(SELECT count(*) FROM rt10_cue c WHERE rt09_overlap(r.text,c.word) OR EXISTS(SELECT 1 FROM json_each(r.tags_json) WHERE rt10_lower(value)=c.word)))+CASE WHEN ?1 IN (2,4) AND EXISTS(SELECT 1 FROM relationships WHERE instr(rt10_slug(r.text),rt10_slug(display_name))>0) THEN 0.14 ELSE 0 END-CASE WHEN external AND ?1 IN (2,9) THEN 0.08 ELSE 0 END) DESC,updated_tick DESC,created_tick DESC,activated DESC,id DESC LIMIT 4",winner);
 done:sqlite3_finalize(q);sqlite3_free(cues);return ok;
}
