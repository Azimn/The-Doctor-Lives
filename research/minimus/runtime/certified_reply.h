/* Match an owned question to a current Corpus condition. Unknown or
 * unsupported questions retain the uncertainty response. */
static const char co_reply_uncertainty_text[]="I heard your question, but I cannot give you a reliable answer.";
enum co_condition { CO_UNKNOWN, CO_TIRED, CO_HUNGRY, CO_NOT_TIRED };
static const char *const co_answers[]={co_reply_uncertainty_text,"Yes, I am tired.","Yes, I am hungry.","No, I am not tired."};
static int co_reply_condition(sqlite3 *db,const char *policy,int *grounded){
 sqlite3_stmt *q=NULL;int ok=0;
 if(sqlite3_prepare_v2(db,
  "SELECT coalesce((SELECT CASE "
  "WHEN heard.text IN ('I hear '||json_extract(i.value,'$.actor')||' say: Are you tired?', 'I hear '||json_extract(i.value,'$.actor')||' say: Are you worn out?', 'I heard '||json_extract(i.value,'$.actor')||' say, “Are you tired?”', 'I heard '||json_extract(i.value,'$.actor')||' say, “Are you worn out?”') "
  "AND (trim(m.text)='I feel worn out' OR instr('. '||trim(m.text)||' ','. I feel worn out. ')>0 OR instr('. '||trim(m.text)||' ','. I feel worn out and find it hard to concentrate. ')>0 OR instr('. '||trim(m.text)||' ','. I am getting tired. ')>0) AND instr('. '||trim(m.text)||' ','. I am not tired. ')=0 THEN 1 "
  "WHEN heard.text IN ('I hear '||json_extract(i.value,'$.actor')||' say: Are you tired?', 'I hear '||json_extract(i.value,'$.actor')||' say: Are you worn out?', 'I heard '||json_extract(i.value,'$.actor')||' say, “Are you tired?”', 'I heard '||json_extract(i.value,'$.actor')||' say, “Are you worn out?”') "
  "AND NOT (trim(m.text)='I feel worn out' OR instr('. '||trim(m.text)||' ','. I feel worn out. ')>0 OR instr('. '||trim(m.text)||' ','. I feel worn out and find it hard to concentrate. ')>0 OR instr('. '||trim(m.text)||' ','. I am getting tired. ')>0) AND instr('. '||trim(m.text)||' ','. I am not tired. ')>0 THEN 3 "
  "WHEN heard.text IN ('I hear '||json_extract(i.value,'$.actor')||' say: Are you hungry?', 'I hear '||json_extract(i.value,'$.actor')||' say: Do you need food?', 'I heard '||json_extract(i.value,'$.actor')||' say, “Are you hungry?”', 'I heard '||json_extract(i.value,'$.actor')||' say, “Do you need food?”') "
  "AND (instr('. '||trim(m.text)||' ','. I am painfully hungry. ')>0 OR instr('. '||trim(m.text)||' ','. I could do with something to eat. ')>0) AND instr('. '||trim(m.text)||' ','. I am not hungry. ')=0 THEN 2 END FROM main.meta p JOIN main.meta i ON i.key='expression:event-intent:'||json_extract(p.value,'$.reply_candidate.event_id') "
  "JOIN main.memories heard ON heard.id=json_extract(p.value,'$.reply_candidate.memory_id') JOIN temp.rt10_memory_owned ho ON ho.id=heard.id "
  "JOIN main.memories m ON m.id=json_extract(p.value,'$.observation_memory_id') JOIN temp.rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id "
  "WHERE p.key='expression:tower-intent:'||?1 AND json_array_length(i.value,'$.question_spans')=1 AND json_extract(i.value,'$.question_spans[0].flags')=1 "
  "AND m.active=1 AND m.external=0 AND e.external=0 AND m.kind='virtual_world_observation' AND e.kind=m.kind "
  "AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class AND e.source=m.source AND e.tick=m.created_tick "
  "AND m.created_tick=json_extract(p.value,'$.prepared_tick') AND json_extract(e.payload_json,'$.text')=m.text "
  "AND NOT EXISTS(SELECT 1 FROM json_each(m.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))),0)",
 -1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 *grounded=sqlite3_column_int(q,0);ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}
static const char co_reply_clarification_text[]="On which point, precisely?";
// Match only a current authenticated direct agreement question about an existing
// named relationship without an identified proposition. Do not guess the point.
// If the name occurred in recent owned conversational context, stay conservative.
// Selection is still owned by the already admitted consider_reply candidate.
static int co_reply_clarification(sqlite3 *db,const char *policy,int *matched){
 sqlite3_stmt *q=NULL;int ok=0;
 const char *enabled=getenv("MINIMUS_EXPERIMENT_TOWER_AGREEMENT_CLARIFICATION");
 *matched=0;if(!enabled||strcmp(enabled,"1"))return 1;
 if(sqlite3_prepare_v2(db,
  "SELECT count(*)=1 FROM main.meta p JOIN main.meta i ON i.key='expression:event-intent:'||json_extract(p.value,'$.reply_candidate.event_id') "
  "JOIN main.memories m ON m.id=json_extract(p.value,'$.reply_candidate.memory_id') JOIN temp.rt10_memory_owned o ON o.id=m.id "
  "JOIN main.events e ON e.id=m.source_event_id JOIN main.policy_decisions d ON d.id=?1 "
  "JOIN main.relationships r ON r.display_name IS NOT NULL AND length(r.display_name) BETWEEN 1 AND 80 "
  "WHERE p.key='expression:tower-intent:'||?1 AND json_extract(p.value,'$.status')='prepared' "
  "AND json_extract(i.value,'$.intent')='consider_reply' AND json_extract(i.value,'$.status')='unresolved' "
  "AND json_extract(i.value,'$.event_id')=e.id AND json_extract(e.payload_json,'$.actor')=json_extract(i.value,'$.actor') "
  "AND json_extract(d.state_pressure_json,'$.social_context.memory_id')=m.id "
  "AND m.active=1 AND m.external=0 AND e.external=0 AND m.kind='social' AND e.kind=m.kind "
  "AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class AND m.source=e.source AND m.created_tick=e.tick "
  "AND json_extract(e.payload_json,'$.text')=m.text AND m.source LIKE 'virtual-world:small-tower:%:authored-visitor:%' "
  "AND m.created_tick>json_extract(p.value,'$.prior_public_tick') AND m.created_tick>=json_extract(p.value,'$.prepared_tick')-4 "
  "AND json_array_length(i.value,'$.question_spans')=1 AND json_extract(i.value,'$.question_spans[0].flags')=1 "
  "AND lower(m.text) IN (lower('I heard '||json_extract(i.value,'$.actor')||' say, “Do you agree with '||r.display_name||'?”'),lower('I heard '||json_extract(i.value,'$.actor')||' say, “Would you agree with '||r.display_name||'?”')) "
  "AND NOT EXISTS(SELECT 1 FROM main.memories previous JOIN temp.rt10_memory_owned own ON own.id=previous.id "
  "WHERE previous.external=0 AND previous.active=1 AND previous.created_tick>=m.created_tick-8 AND previous.created_tick<m.created_tick "
  "AND (previous.kind='social' OR previous.source LIKE 'local-emission:tower-conversation:%') "
  "AND instr(lower(previous.text),lower(r.display_name))>0)",
 -1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 *matched=sqlite3_column_int(q,0);ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}
static int co_reply_realize(sqlite3 *db,const char *policy,const char *key){
 sqlite3_stmt *q=NULL;char hash[65];int ok=0,grounded=0,clarify=0;const char *text;
 if(!co_reply_condition(db,policy,&grounded))goto done;
 if(grounded<CO_UNKNOWN||grounded>CO_NOT_TIRED)goto done;
 if(!grounded&&!co_reply_clarification(db,policy,&clarify))goto done;
 text=clarify?co_reply_clarification_text:co_answers[grounded];
 hex_digest((const unsigned char*)text,strlen(text),hash);
 if(sqlite3_prepare_v2(db,"UPDATE main.emissions SET content=?2,content_sha256=?3 WHERE delivery_key=?1 AND state='prepared'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||!TEXT(2,text)||!TEXT(3,hash)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"UPDATE main.meta SET value=json_set(value,'$.intent',?3,'$.reply_condition',?4,'$.reply_outcome_version',1,'$.content_sha256',?2,'$.activity_memory_id',NULL,'$.operation',NULL) WHERE key='expression:tower-intent:'||?1 AND json_extract(value,'$.status')='prepared' AND json_type(value,'$.reply_candidate')='object'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!TEXT(2,hash)||!TEXT(3,clarify?"agreement_clarification_reply":grounded?"grounded_condition_reply":"uncertainty_reply")||!INT(4,grounded)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 ok=1;
 done:sqlite3_finalize(q);return ok;
}
/* The caller owns the existing authenticated ACK transaction. An old
 * candidate on a non-reply emission is audit context only, never consumed.
 * A response can finish the speech turn without establishing an answer.
 * Pre-version receipts stay replayable and do not acquire a new outcome. */
static int co_reply_intention(sqlite3 *db,const char *policy,const char *key,const min_receipt *receipt,int state,const char *memory,const char *event){
 sqlite3_stmt *q=NULL;char hash[65];int rc,ok=0;char *incoming=NULL;const char *v,*text,*outcome=NULL;
 if(sqlite3_prepare_v2(db,"SELECT json_extract(value,'$.intent'),json_extract(value,'$.reply_condition'),json_type(value,'$.reply_outcome_version'),json_extract(value,'$.reply_outcome_version') FROM main.meta WHERE key='expression:tower-intent:'||?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 if(eq(q,0,"grounded_condition_reply")){
  if(sqlite3_column_type(q,1)==SQLITE_NULL)text=co_answers[CO_TIRED];
  else if(sqlite3_column_type(q,1)==SQLITE_INTEGER&&(sqlite3_column_int64(q,1)==CO_TIRED||sqlite3_column_int64(q,1)==CO_HUNGRY||sqlite3_column_int64(q,1)==CO_NOT_TIRED))text=co_answers[sqlite3_column_int(q,1)];
  else goto done;
 }
 else if(eq(q,0,"uncertainty_reply"))text=co_reply_uncertainty_text;
 else if(eq(q,0,"agreement_clarification_reply")){if(sqlite3_column_type(q,1)!=SQLITE_INTEGER||sqlite3_column_int(q,1)!=0||sqlite3_column_type(q,2)==SQLITE_NULL)goto done;text=co_reply_clarification_text;}
 else{ok=sqlite3_step(q)==SQLITE_DONE;goto done;}
 if(sqlite3_column_type(q,2)!=SQLITE_NULL){
  if(!eq(q,2,"integer")||sqlite3_column_int64(q,3)!=1)goto done;
  outcome=(text==co_reply_uncertainty_text||text==co_reply_clarification_text)?"not_established":"established";
 }
 if(sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 hex_digest((const unsigned char*)text,strlen(text),hash);
 if(strcmp(hash,receipt->digest)||receipt->tick>=LLONG_MAX-1||(state!=1&&state!=3)||((memory==NULL)!=(event==NULL)))goto done;
 if(sqlite3_prepare_v2(db,"SELECT i.key FROM main.meta p JOIN main.meta i ON i.key='expression:event-intent:'||json_extract(p.value,'$.reply_candidate.event_id') WHERE p.key='expression:tower-intent:'||?1 AND json_extract(i.value,'$.event_id')=json_extract(p.value,'$.reply_candidate.event_id') AND json_extract(i.value,'$.actor')=json_extract(p.value,'$.reply_candidate.actor') AND json_extract(i.value,'$.memory_id')=json_extract(p.value,'$.reply_candidate.memory_id') AND json_extract(i.value,'$.content_sha256')=json_extract(p.value,'$.reply_candidate.content_sha256') AND json_extract(i.value,'$.intent')='consider_reply' AND ((?2=1 AND json_extract(i.value,'$.status')='unresolved') OR (?2=3 AND json_extract(i.value,'$.status')='responded' AND json_extract(i.value,'$.reply_delivery_key')=?3 AND json_extract(i.value,'$.resolved_tick')=?4 AND json_extract(i.value,'$.reply_memory_id')=json_extract(p.value,'$.self_heard_memory_id') AND json_extract(i.value,'$.reply_event_id')=json_extract(p.value,'$.self_heard_event_id') AND ((?5 IS NULL AND json_type(i.value,'$.answer_outcome') IS NULL) OR (typeof(?5)='text' AND json_extract(i.value,'$.answer_outcome')=?5))))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,state)||!TEXT(3,key)|| !INT(4,receipt->tick+1)||!TEXT(5,outcome))goto done;
 rc=sqlite3_step(q);
 if(rc!=SQLITE_ROW||!(v=col_text(q,0))||!(incoming=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(state==1&&memory&&event){
  if(sqlite3_prepare_v2(db,"UPDATE main.meta SET value=json_patch(json_set(value,'$.status','responded','$.reply_delivery_key',?2,'$.resolved_tick',?3,'$.reply_memory_id',?4,'$.reply_event_id',?5),json_object('answer_outcome',?6)) WHERE key=?1 AND json_extract(value,'$.status')='unresolved'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,incoming)||!TEXT(2,key)||!INT(3,receipt->tick+1)||!TEXT(4,memory)||!TEXT(5,event)||!TEXT(6,outcome)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 }
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(incoming);return ok;
}


/* A second acknowledgment can refer to an exact earlier superseded
 * question only when its own delivered ACK and same speaker are verified.
 * The old intent remains superseded and the new one unresolved. */
static const char co_deferred_repeat_text[]="I have not forgotten your question. Not just now.";
static int co_exact_deferred_repeat(sqlite3 *db,const char *policy,int require_link,char prior_event[37],int *matched){
 sqlite3_stmt *q=NULL;int rc,ok=0;char hash[65],bodyhash[65];
 *matched=0;prior_event[0]=0;
 hex_digest((const unsigned char*)"Not just now, if you please.",strlen("Not just now, if you please."),hash);
 const char *head=
 "SELECT older.id,om.text,json_extract(oi.value,'$.content_sha256') FROM main.meta p"
 " JOIN main.meta current ON current.key='expression:event-intent:'||json_extract(p.value,'$.deferred_question.event_id')"
 " JOIN main.memories cm ON cm.id=json_extract(current.value,'$.memory_id')"
 " JOIN main.events ce ON ce.id=cm.source_event_id"
 " JOIN (SELECT key,CASE WHEN key LIKE 'expression:event-intent:%' AND json_valid(value) THEN value ELSE '{}' END AS value FROM main.meta) oi ON oi.key LIKE 'expression:event-intent:%' AND json_extract(oi.value,'$.superseded_by')=ce.id"
 " JOIN main.memories om ON om.id=json_extract(oi.value,'$.memory_id') JOIN main.events older ON older.id=om.source_event_id"
 " JOIN main.emissions a ON a.delivery_key=json_extract(oi.value,'$.defer_delivery_key')"
 " JOIN main.meta pi ON pi.key='expression:tower-intent:'||substr(a.delivery_key,length('tower-conversation:')+1)"
 " JOIN main.minimus_native_requests nr ON nr.id='tower-expression:'||substr(a.delivery_key,length('tower-conversation:')+1)"
 " JOIN main.memories spoken ON spoken.id=json_extract(oi.value,'$.defer_memory_id') JOIN main.events se ON se.id=spoken.source_event_id"
 " WHERE p.key='expression:tower-intent:'||?1 AND json_extract(p.value,'$.deferred_question.event_id')=ce.id"
 " AND json_extract(current.value,'$.actor')=json_extract(oi.value,'$.actor') AND json_extract(current.value,'$.content_sha256')=json_extract(oi.value,'$.content_sha256')"
 " AND json_extract(oi.value,'$.status')='superseded' AND json_extract(oi.value,'$.intent')='defer' AND json_extract(oi.value,'$.event_id')=older.id"
 " AND json_extract(oi.value,'$.resolved_tick')=cm.created_tick AND cm.text=om.text"
 " AND cm.kind='social' AND om.kind=cm.kind AND ce.kind=cm.kind AND older.kind=om.kind"
 " AND cm.active=1 AND om.active=1 AND cm.external=0 AND om.external=0 AND ce.external=0 AND older.external=0"
 " AND cm.evidence_class='lived_runtime_memory' AND om.evidence_class=cm.evidence_class AND ce.evidence_class=cm.evidence_class AND older.evidence_class=om.evidence_class"
 " AND cm.created_tick=ce.tick AND om.created_tick=older.tick AND cm.source=ce.source AND om.source=older.source"
 " AND json_extract(ce.payload_json,'$.text')=cm.text AND json_extract(older.payload_json,'$.text')=om.text"
 " AND json_extract(ce.payload_json,'$.actor')=json_extract(current.value,'$.actor') AND json_extract(older.payload_json,'$.actor')=json_extract(oi.value,'$.actor')"
 " AND json_extract(oi.value,'$.source')=om.source AND json_extract(current.value,'$.source')=cm.source"
 " AND instr(om.source,':authored-visitor:')>0 AND instr(cm.source,':authored-visitor:')>0"
 " AND substr(om.source,1,instr(om.source,':authored-visitor:')-1)=substr(cm.source,1,instr(cm.source,':authored-visitor:')-1)"
 ;
 const char *tail=
 " AND a.state='acknowledged' AND a.sink_id='local-written-transcript' AND a.delivery_key LIKE 'tower-conversation:%' AND a.content_sha256=?2 AND a.content='Not just now, if you please.'"
 " AND a.before_tick+1=json_extract(oi.value,'$.defer_tick') AND a.before_tick+1=json_extract(p.value,'$.prior_public_tick')"
 " AND om.created_tick<a.before_tick AND cm.created_tick>a.before_tick+1 AND cm.created_tick<=a.before_tick+9"
 " AND nr.prior_tick=a.before_neural_tick AND nr.final_tick=a.before_neural_tick+1"
 " AND json_extract(pi.value,'$.intent')='deferred_question_ack' AND json_extract(pi.value,'$.status')='resolved' AND json_extract(pi.value,'$.delivery_key')=a.delivery_key"
 " AND json_extract(pi.value,'$.content_sha256')=a.content_sha256 AND json_extract(pi.value,'$.deferred_question.event_id')=older.id"
 " AND json_extract(pi.value,'$.self_heard_memory_id')=spoken.id AND json_extract(pi.value,'$.self_heard_event_id')=se.id AND json_extract(oi.value,'$.defer_event_id')=se.id"
 " AND spoken.active=1 AND spoken.external=0 AND se.external=0 AND spoken.kind='confirmed_written_utterance' AND se.kind=spoken.kind"
 " AND spoken.evidence_class='lived_runtime_memory' AND se.evidence_class=spoken.evidence_class AND se.tick=a.before_tick+1 AND spoken.created_tick=se.tick AND se.source=spoken.source"
 " AND spoken.source='local-emission:'||a.delivery_key AND json_extract(se.payload_json,'$.text')=spoken.text"
 " AND spoken.text='I see my words appear in the conversation: “'||a.content||'”'"
 " AND NOT EXISTS(SELECT 1 FROM main.memories bm WHERE bm.active=1 AND bm.kind='social' AND bm.created_tick>a.before_tick+1 AND bm.created_tick<cm.created_tick AND substr(bm.source,1,instr(bm.source,':authored-visitor:')-1)=substr(cm.source,1,instr(cm.source,':authored-visitor:')-1))"
 " AND NOT EXISTS(SELECT 1 FROM json_each(om.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))"
 " AND NOT EXISTS(SELECT 1 FROM json_each(cm.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))"
 " AND (?3=0 OR json_extract(p.value,'$.prior_defer_event_id')=older.id)";
 /* Preparation has the certified ownership scratch table. Preview/ACK
  * instead revalidate its sealed prior_defer_event_id and durable receipts
  * inside the cartridge custody transaction; they do not own that table. */
 const char *owned_guard=require_link?"":" AND EXISTS(SELECT 1 FROM temp.rt10_memory_owned WHERE id=cm.id) AND EXISTS(SELECT 1 FROM temp.rt10_memory_owned WHERE id=om.id) AND EXISTS(SELECT 1 FROM temp.rt10_memory_owned WHERE id=spoken.id)";
 char *query=sqlite3_mprintf("%s%s%s",head,tail,owned_guard);
 if(!query||sqlite3_prepare_v2(db,query,-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!TEXT(2,hash)||!INT(3,require_link))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){
  const char *id=col_text(q,0),*body=col_text(q,1),*digest=col_text(q,2);
  if(id&&body&&digest&&strlen(id)==36){
   hex_digest((const unsigned char*)body,strlen(body),bodyhash);
   if(!strcmp(bodyhash,digest)){memcpy(prior_event,id,37);*matched=1;}
  }
  rc=sqlite3_step(q);if(rc==SQLITE_ROW){*matched=0;while(rc==SQLITE_ROW)rc=sqlite3_step(q);}
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_free(query);return ok;
}

#ifdef MINIMUS_EXPERIMENT_AUTHORED_VISITOR
static const char co_deferred_text[]="Not just now, if you please.";
/* Exact recently selected authored question, previously deferred by Noesis.
 * No reconsideration, fabricated answer, or closure of the opportunity. */
static int co_deferred_prepare(sqlite3 *db,const char *policy,const char *key,const char *epoch,sqlite3_int64 wake,sqlite3_int64 last_public,int *found){
 sqlite3_stmt *q=NULL;char hash[65],prior[37];int ok=0,repeat=0;
 const char *text=co_deferred_text,*repeat_flag=getenv("MINIMUS_EXPERIMENT_TOWER_DEFER_REPEAT");
 const char *enabled=getenv("MINIMUS_EXPERIMENT_TOWER_DEFER_ACK");
 *found=0;if(!enabled||strcmp(enabled,"1"))return 1;
 if(sqlite3_prepare_v2(db,
 "WITH eligible AS (SELECT e.id event_id,m.id memory_id,json_extract(i.value,'$.actor') actor,json_extract(i.value,'$.content_sha256') digest "
 " FROM main.policy_decisions p JOIN main.memories m ON m.id=json_extract(p.state_pressure_json,'$.social_context.memory_id') "
 " JOIN temp.rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id "
 " JOIN main.meta i ON i.key='expression:event-intent:'||e.id JOIN main.meta h ON h.key='expression:heard-moves:'||m.id "
 " JOIN main.thoughts t ON t.id=json_extract(i.value,'$.thought_id') JOIN main.policy_decisions d ON d.id=json_extract(i.value,'$.policy_id') "
 " WHERE p.id=?1 AND p.tick=?2 AND p.trigger='native_situated_source_choice' AND p.selected_action='converse' "
 " AND m.active=1 AND m.external=0 AND e.external=0 AND m.kind='social' AND e.kind=m.kind "
 " AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class AND e.source=m.source AND e.tick=m.created_tick "
 " AND m.created_tick<?2 AND m.created_tick>=?2-4 AND m.created_tick>?3 "
 " AND substr(m.source,1,length('virtual-world:small-tower:'||?4||':authored-visitor:'))='virtual-world:small-tower:'||?4||':authored-visitor:' "
 " AND json_extract(e.payload_json,'$.text')=m.text AND json_extract(e.payload_json,'$.actor')=json_extract(i.value,'$.actor') "
 " AND json_extract(i.value,'$.event_id')=e.id AND json_extract(i.value,'$.memory_id')=m.id AND json_extract(i.value,'$.source')=m.source AND json_extract(i.value,'$.tick')=e.tick "
 " AND json_extract(i.value,'$.status')='unresolved' AND json_extract(i.value,'$.intent')='defer' AND json_type(i.value,'$.defer_delivery_key') IS NULL "
 " AND t.trigger='event' AND t.tick=e.tick AND t.generated_by='neural_policy:'||d.id AND d.tick=e.tick AND d.selected_action NOT IN ('approach','cooperate') "
 " AND json_extract(h.value,'$.event_id')=e.id AND json_extract(h.value,'$.memory_id')=m.id AND json_extract(h.value,'$.actor')=json_extract(i.value,'$.actor') "
 " AND json_extract(h.value,'$.source')=m.source AND json_extract(h.value,'$.tick')=e.tick AND json_extract(h.value,'$.status')='segmented' "
 " AND json_extract(h.value,'$.authority')='lexical_only' AND json_extract(h.value,'$.content_sha256')=json_extract(i.value,'$.content_sha256') "
 " AND json_array_length(i.value,'$.question_spans')=1 AND json_extract(i.value,'$.question_spans[0].flags')=1 "
 " AND NOT EXISTS(SELECT 1 FROM json_each(m.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))) "
 " UPDATE main.meta SET value=json_set(value,'$.deferred_question',json((SELECT json_object('event_id',event_id,'memory_id',memory_id,'actor',actor,'content_sha256',digest) FROM eligible))) "
 " WHERE key='expression:tower-intent:'||?1 AND json_extract(value,'$.status')='prepared' AND (SELECT count(*) FROM eligible)=1",
 -1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,wake)||!INT(3,last_public)||!TEXT(4,epoch)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 *found=sqlite3_changes(db)==1;sqlite3_finalize(q);q=NULL;
 if(!*found){ok=1;goto done;}
 if(repeat_flag&&!strcmp(repeat_flag,"1")){
  if(!co_exact_deferred_repeat(db,policy,0,prior,&repeat))goto done;
  if(repeat){
   if(sqlite3_prepare_v2(db,"UPDATE main.meta SET value=json_set(value,'$.prior_defer_event_id',?2) WHERE key='expression:tower-intent:'||?1 AND json_extract(value,'$.status')='prepared'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!TEXT(2,prior)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
   sqlite3_finalize(q);q=NULL;text=co_deferred_repeat_text;
  }
 }
 hex_digest((const unsigned char*)text,strlen(text),hash);
 if(sqlite3_prepare_v2(db,"UPDATE main.emissions SET content=?2,content_sha256=?3 WHERE delivery_key=?1 AND state='prepared'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||!TEXT(2,text)||!TEXT(3,hash)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"UPDATE main.meta SET value=json_set(value,'$.intent','deferred_question_ack','$.content_sha256',?2,'$.activity_memory_id',NULL,'$.operation',NULL) WHERE key='expression:tower-intent:'||?1 AND json_extract(value,'$.status')='prepared'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!TEXT(2,hash)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 ok=1;
 done:sqlite3_finalize(q);return ok;
}
#endif

/* Replay validation is independent of the experimental selection flag. */
static int co_deferred_ack(sqlite3 *db,const char *policy,const char *key,const min_receipt *receipt,int state,const char *memory,const char *event){
 sqlite3_stmt *q=NULL;int ok=0,rc;char hash[65],prior[37];char *incoming=NULL;const char *v;int repeat=0,matched=0;
 if(sqlite3_prepare_v2(db,"SELECT json_extract(value,'$.intent'),json_type(value,'$.prior_defer_event_id') FROM main.meta WHERE key='expression:tower-intent:'||?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 if(!eq(q,0,"deferred_question_ack")){ok=sqlite3_step(q)==SQLITE_DONE;goto done;}
 repeat=sqlite3_column_type(q,1)!=SQLITE_NULL;
 if(repeat&&!eq(q,1,"text"))goto done;
 sqlite3_finalize(q);q=NULL;
 if(repeat){if(!co_exact_deferred_repeat(db,policy,1,prior,&matched)||!matched)goto done;hex_digest((const unsigned char*)co_deferred_repeat_text,strlen(co_deferred_repeat_text),hash);}
 else hex_digest((const unsigned char*)"Not just now, if you please.",strlen("Not just now, if you please."),hash);
 if(strcmp(hash,receipt->digest)||receipt->tick>=LLONG_MAX-1||(state!=1&&state!=3)||((memory==NULL)!=(event==NULL)))goto done;
 if(sqlite3_prepare_v2(db,"SELECT i.key FROM main.meta p JOIN main.meta i ON i.key='expression:event-intent:'||json_extract(p.value,'$.deferred_question.event_id') WHERE p.key='expression:tower-intent:'||?1 AND json_extract(i.value,'$.intent')='defer' AND json_extract(i.value,'$.event_id')=json_extract(p.value,'$.deferred_question.event_id') AND json_extract(i.value,'$.actor')=json_extract(p.value,'$.deferred_question.actor') AND json_extract(i.value,'$.memory_id')=json_extract(p.value,'$.deferred_question.memory_id') AND json_extract(i.value,'$.content_sha256')=json_extract(p.value,'$.deferred_question.content_sha256') AND ((?2=1 AND json_extract(i.value,'$.status')='unresolved' AND json_type(i.value,'$.defer_delivery_key') IS NULL) OR (?2=3 AND json_extract(i.value,'$.defer_delivery_key')=?3 AND json_extract(i.value,'$.defer_tick')=?4 AND json_extract(i.value,'$.defer_memory_id')=json_extract(p.value,'$.self_heard_memory_id') AND json_extract(i.value,'$.defer_event_id')=json_extract(p.value,'$.self_heard_event_id')))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,state)||!TEXT(3,key)||!INT(4,receipt->tick+1))goto done;
 rc=sqlite3_step(q);if(rc!=SQLITE_ROW||!(v=col_text(q,0))||!(incoming=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(state==1&&memory&&event){
  if(sqlite3_prepare_v2(db,"UPDATE main.meta SET value=json_set(value,'$.defer_delivery_key',?2,'$.defer_tick',?3,'$.defer_memory_id',?4,'$.defer_event_id',?5) WHERE key=?1 AND json_extract(value,'$.status')='unresolved' AND json_type(value,'$.defer_delivery_key') IS NULL",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,incoming)||!TEXT(2,key)||!INT(3,receipt->tick+1)||!TEXT(4,memory)||!TEXT(5,event)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 }
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(incoming);return ok;
}
