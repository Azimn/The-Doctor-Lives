/* Match an owned question to a current Corpus condition. Unknown or
 * unsupported questions retain the uncertainty response. A current but
 * conflict-suppressed observation is not eligible public evidence. */
static const char co_reply_uncertainty_text[]="I heard your question, but I cannot give you a reliable answer.";
enum co_condition { CO_UNKNOWN, CO_TIRED, CO_HUNGRY, CO_NOT_TIRED, CO_TIRED_HUNGRY, CO_NOT_TIRED_HUNGRY, CO_HUNGRY_TIRED, CO_HUNGRY_NOT_TIRED, CO_RECENT_HEARTH, CO_RECENT_MEAL };
static const char *const co_answers[]={co_reply_uncertainty_text,"Yes, I am tired.","Yes, I am hungry.","No, I am not tired.",
 "I am tired, and I am hungry.","I am not tired, but I am hungry.",
 "I am hungry, and I am tired.","I am hungry, but I am not tired.",
 "Yes. I made the hearth ready for dusk.","Yes. I have taken a meal recently."};
/* Reuse exact native lexical span custody for either a salutation followed
 * by one question or a pair of distinct, independently answerable conditions.
 * No partial answers: a mixed/ambiguous pair keeps the existing uncertainty.
 * The output order follows the visitor's original question order. */
static int co_reply_question_kind(const unsigned char *text,size_t length){
 while(length&&text[length-1]==' ')length--;
 #define ASK(s) (length==sizeof(s)-1&&!memcmp(text,s,sizeof(s)-1))
 if(ASK("Are you tired?")||ASK("Are you worn out?"))return 1;
 if(ASK("Are you hungry?")||ASK("Do you need food?"))return 2;
 #undef ASK
 return 0;
}
static int co_reply_prefaced_question(sqlite3 *db,const char *policy,int *kind){
 sqlite3_stmt *q=NULL;const unsigned char *raw;const char *actor,*stored;char hash[65];
 MdMove moves[MD_MAX_MOVES];size_t n,o,len,skip=0,first,second;int rc,ok=0,j,transport,first_kind,second_kind,count;
 *kind=0;
 if(sqlite3_prepare_v2(db,
  "SELECT heard.text,json_extract(i.value,'$.actor'),json_extract(i.value,'$.content_sha256'),"
  "json_extract(h.value,'$.spans[0].offset'),json_extract(h.value,'$.spans[0].length'),json_extract(h.value,'$.spans[0].flags'),"
  "json_extract(h.value,'$.spans[1].offset'),json_extract(h.value,'$.spans[1].length'),json_extract(h.value,'$.spans[1].flags'),"
  "json_extract(i.value,'$.question_spans[0].offset'),json_extract(i.value,'$.question_spans[0].length'),json_extract(i.value,'$.question_spans[0].flags'),"
  "json_extract(i.value,'$.question_spans[1].offset'),json_extract(i.value,'$.question_spans[1].length'),json_extract(i.value,'$.question_spans[1].flags'),json_array_length(i.value,'$.question_spans') "
  "FROM main.meta p JOIN main.meta i ON i.key='expression:event-intent:'||json_extract(p.value,'$.reply_candidate.event_id') "
  "JOIN main.memories heard ON heard.id=json_extract(p.value,'$.reply_candidate.memory_id') "
  "JOIN temp.rt10_memory_owned ho ON ho.id=heard.id JOIN temp.rt10_allowed ha ON ha.id=heard.id "
  "JOIN main.events e ON e.id=heard.source_event_id JOIN main.meta h ON h.key='expression:heard-moves:'||heard.id "
  "WHERE p.key='expression:tower-intent:'||?1 AND heard.active=1 AND heard.external=0 AND e.external=0 AND heard.kind='social' AND e.kind=heard.kind "
  "AND heard.evidence_class='lived_runtime_memory' AND e.evidence_class=heard.evidence_class AND e.source=heard.source AND e.tick=heard.created_tick "
  "AND json_extract(e.payload_json,'$.text')=heard.text AND json_extract(e.payload_json,'$.actor')=json_extract(i.value,'$.actor') "
  "AND json_extract(i.value,'$.event_id')=e.id AND json_extract(i.value,'$.memory_id')=heard.id AND json_extract(i.value,'$.source')=heard.source AND json_extract(i.value,'$.tick')=heard.created_tick "
  "AND json_extract(h.value,'$.event_id')=e.id AND json_extract(h.value,'$.memory_id')=heard.id AND json_extract(h.value,'$.actor')=json_extract(i.value,'$.actor') "
  "AND json_extract(h.value,'$.source')=heard.source AND json_extract(h.value,'$.tick')=heard.created_tick AND json_extract(h.value,'$.status')='segmented' "
  "AND json_extract(h.value,'$.authority')='lexical_only' AND json_extract(h.value,'$.content_sha256')=json_extract(i.value,'$.content_sha256') "
  "AND json_extract(p.value,'$.reply_candidate.content_sha256')=json_extract(i.value,'$.content_sha256') "
  "AND json_array_length(h.value,'$.spans')=2 AND json_array_length(i.value,'$.question_spans') IN (1,2) "
  "AND NOT EXISTS(SELECT 1 FROM json_each(heard.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))",
 -1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_DONE){ok=1;goto done;}if(rc!=SQLITE_ROW)goto done;
 raw=sqlite3_column_text(q,0);n=(size_t)sqlite3_column_bytes(q,0);actor=(const char*)sqlite3_column_text(q,1);stored=(const char*)sqlite3_column_text(q,2);
 if(!raw||!actor||!stored||!n||n>MD_MAX_BYTES)goto no_match;
 hex_digest(raw,n,hash);if(strcmp(hash,stored))goto no_match;
 transport=md_tower_speech_bounds(actor,raw,n,&o,&len);
 if(!transport||md_segment((const char*)raw+o,len,moves)!=2||moves[1].flags!=MD_QUESTION||(moves[0].flags!=0&&moves[0].flags!=MD_QUESTION))goto no_match;
 for(j=0;j<2;j++){
  if(sqlite3_column_type(q,3+3*j)!=SQLITE_INTEGER||sqlite3_column_type(q,4+3*j)!=SQLITE_INTEGER||sqlite3_column_type(q,5+3*j)!=SQLITE_INTEGER||
     sqlite3_column_int64(q,3+3*j)!=(sqlite3_int64)(moves[j].offset+o)||sqlite3_column_int64(q,4+3*j)!=(sqlite3_int64)moves[j].length||sqlite3_column_int64(q,5+3*j)!=(sqlite3_int64)moves[j].flags)goto no_match;
 }
 count=sqlite3_column_int(q,15);
 if(count!=(moves[0].flags==MD_QUESTION?2:1))goto no_match;
 for(j=0;j<count;j++){
  int m=2-count+j,k=9+3*j;
  if(sqlite3_column_type(q,k)!=SQLITE_INTEGER||sqlite3_column_type(q,k+1)!=SQLITE_INTEGER||sqlite3_column_type(q,k+2)!=SQLITE_INTEGER||
     sqlite3_column_int64(q,k)!=(sqlite3_int64)(moves[m].offset+o)||sqlite3_column_int64(q,k+1)!=(sqlite3_int64)moves[m].length||sqlite3_column_int64(q,k+2)!=MD_QUESTION)goto no_match;
 }
 if(transport==1)skip=13+strlen(actor); /* legacy projection includes envelope */
 first=moves[0].length;if(skip>=first)goto no_match;
 while(first>skip&&raw[o+first-1]==' ')first--;
 second=moves[1].offset+o;
 second_kind=co_reply_question_kind(raw+second,moves[1].length);
 if(!second_kind)goto no_match;
 if(count==2){
  first_kind=co_reply_question_kind(raw+o+skip,first-skip);
  if(first_kind&&first_kind!=second_kind)*kind=first_kind==1?3:4;
 }else{
  #define PRE(s) (first-skip==sizeof(s)-1&&!memcmp(raw+o+skip,s,sizeof(s)-1))
  if(PRE("Good day.")||PRE("Good morning.")||PRE("Good evening.")||PRE("Doctor.")||PRE("Excuse me.")||PRE("Good day, Doctor."))*kind=second_kind;
  #undef PRE
 }
 no_match:ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}
static int co_reply_condition(sqlite3 *db,const char *policy,int *grounded){
 sqlite3_stmt *q=NULL;int ok=0,prefaced=0;
 if(!co_reply_prefaced_question(db,policy,&prefaced))goto done;
 if(sqlite3_prepare_v2(db,
  "WITH eligible AS (SELECT "
  "(heard.text IN ('I hear '||json_extract(i.value,'$.actor')||' say: Are you tired?', 'I hear '||json_extract(i.value,'$.actor')||' say: Are you worn out?', 'I heard '||json_extract(i.value,'$.actor')||' say, “Are you tired?”', 'I heard '||json_extract(i.value,'$.actor')||' say, “Are you worn out?”') OR ?2=1) fatigue_q,"
  "(heard.text IN ('I hear '||json_extract(i.value,'$.actor')||' say: Are you hungry?', 'I hear '||json_extract(i.value,'$.actor')||' say: Do you need food?', 'I heard '||json_extract(i.value,'$.actor')||' say, “Are you hungry?”', 'I heard '||json_extract(i.value,'$.actor')||' say, “Do you need food?”') OR ?2=2) hunger_q,"
  "(trim(m.text)='I feel worn out' OR instr('. '||trim(m.text)||' ','. I feel worn out. ')>0 OR instr('. '||trim(m.text)||' ','. I am getting tired. ')>0 OR instr('. '||trim(m.text)||' ','. I feel worn out and find it hard to concentrate. ')>0) fatigue_yes,"
  "(instr('. '||trim(m.text)||' ','. I am not tired. ')>0) fatigue_no,"
  "(instr('. '||trim(m.text)||' ','. I am painfully hungry. ')>0 OR instr('. '||trim(m.text)||' ','. I could do with something to eat. ')>0) hunger_yes,"
  "(instr('. '||trim(m.text)||' ','. I am not hungry. ')>0) hunger_no "
  "FROM main.meta p JOIN main.meta i ON i.key='expression:event-intent:'||json_extract(p.value,'$.reply_candidate.event_id') "
  "JOIN main.memories heard ON heard.id=json_extract(p.value,'$.reply_candidate.memory_id') JOIN temp.rt10_memory_owned ho ON ho.id=heard.id "
  "JOIN main.memories m ON m.id=json_extract(p.value,'$.observation_memory_id') JOIN temp.rt10_memory_owned o ON o.id=m.id JOIN temp.rt10_allowed a ON a.id=m.id JOIN main.events e ON e.id=m.source_event_id "
  "WHERE p.key='expression:tower-intent:'||?1 AND ((json_array_length(i.value,'$.question_spans')=1 AND json_extract(i.value,'$.question_spans[0].flags')=1) OR (?2 IN (3,4) AND json_array_length(i.value,'$.question_spans')=2)) "
  "AND m.active=1 AND m.external=0 AND e.external=0 AND m.kind='virtual_world_observation' AND e.kind=m.kind "
  "AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class AND e.source=m.source AND e.tick=m.created_tick "
  "AND m.created_tick=json_extract(p.value,'$.prepared_tick') AND json_extract(e.payload_json,'$.text')=m.text "
  "AND NOT EXISTS(SELECT 1 FROM json_each(m.tags_json) WHERE lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))) "
  "SELECT coalesce((SELECT CASE "
  "WHEN ?2 IN (3,4) AND hunger_yes AND NOT hunger_no AND fatigue_yes AND NOT fatigue_no THEN CASE WHEN ?2=3 THEN 4 ELSE 6 END "
  "WHEN ?2 IN (3,4) AND hunger_yes AND NOT hunger_no AND fatigue_no AND NOT fatigue_yes THEN CASE WHEN ?2=3 THEN 5 ELSE 7 END "
  "WHEN fatigue_q AND fatigue_yes AND NOT fatigue_no THEN 1 "
  "WHEN fatigue_q AND fatigue_no AND NOT fatigue_yes THEN 3 "
  "WHEN hunger_q AND hunger_yes AND NOT hunger_no THEN 2 END FROM eligible),0)",
 -1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||sqlite3_bind_int(q,2,prefaced)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 *grounded=sqlite3_column_int(q,0);ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}
/* Direct, single, exactly segmented recent-activity questions can use
 * the same public, source-bound terminal projection as voluntary reports.
 * A missing/old/private result is UNKNOWN, never evidence of a negative.
 * The 32-tick window is a conservative experimental bound. */
#ifdef MINIMUS_CERTIFIED_TOWER_EXPERIENCE_H
static int co_reply_lived(sqlite3 *db,const char *policy,const char *epoch,sqlite3_int64 wake,int *grounded,TxEpisode *activity){
 sqlite3_stmt *q=NULL;int rc,ok=0,kind=0,transport;const unsigned char *raw;
 const char *actor,*stored,*report=NULL,*op=NULL;char digest[65];
 size_t n,o,len,skip=0;MdMove moves[MD_MAX_MOVES];char *prefix=sqlite3_mprintf("virtual-world:small-tower:%s:observation:",epoch);
 memset(activity,0,sizeof *activity);
 if(!prefix||sqlite3_prepare_v2(db,
  "SELECT heard.text,json_extract(i.value,'$.actor'),json_extract(i.value,'$.content_sha256'),"
  "json_extract(h.value,'$.spans[0].offset'),json_extract(h.value,'$.spans[0].length'),json_extract(h.value,'$.spans[0].flags'),"
  "json_extract(i.value,'$.question_spans[0].offset'),json_extract(i.value,'$.question_spans[0].length'),json_extract(i.value,'$.question_spans[0].flags') "
  "FROM main.meta p JOIN main.meta i ON i.key='expression:event-intent:'||json_extract(p.value,'$.reply_candidate.event_id') "
  "JOIN main.memories heard ON heard.id=json_extract(p.value,'$.reply_candidate.memory_id') "
  "JOIN temp.rt10_memory_owned ho ON ho.id=heard.id JOIN temp.rt10_allowed ha ON ha.id=heard.id "
  "JOIN main.events e ON e.id=heard.source_event_id JOIN main.meta h ON h.key='expression:heard-moves:'||heard.id "
  "WHERE p.key='expression:tower-intent:'||?1 AND heard.active=1 AND heard.external=0 AND e.external=0 AND heard.kind='social' AND e.kind=heard.kind "
  "AND heard.evidence_class='lived_runtime_memory' AND e.evidence_class=heard.evidence_class AND e.source=heard.source AND e.tick=heard.created_tick "
  "AND json_extract(e.payload_json,'$.text')=heard.text AND json_extract(e.payload_json,'$.actor')=json_extract(i.value,'$.actor') "
  "AND json_extract(i.value,'$.event_id')=e.id AND json_extract(i.value,'$.memory_id')=heard.id AND json_extract(i.value,'$.source')=heard.source AND json_extract(i.value,'$.tick')=heard.created_tick "
  "AND json_extract(h.value,'$.event_id')=e.id AND json_extract(h.value,'$.memory_id')=heard.id AND json_extract(h.value,'$.actor')=json_extract(i.value,'$.actor') "
  "AND json_extract(h.value,'$.source')=heard.source AND json_extract(h.value,'$.tick')=heard.created_tick AND json_extract(h.value,'$.status')='segmented' "
  "AND json_extract(h.value,'$.authority')='lexical_only' AND json_extract(h.value,'$.content_sha256')=json_extract(i.value,'$.content_sha256') "
  "AND json_extract(p.value,'$.reply_candidate.content_sha256')=json_extract(i.value,'$.content_sha256') "
  "AND json_array_length(h.value,'$.spans')=1 AND json_array_length(i.value,'$.question_spans')=1 "
  "AND substr(heard.source,1,length(?2))=?2 AND heard.created_tick<?3 "
  "AND CASE WHEN json_valid(heard.tags_json) THEN json_type(heard.tags_json)='array' ELSE 0 END "
  "AND NOT EXISTS(SELECT 1 FROM json_each(CASE WHEN json_valid(heard.tags_json) THEN heard.tags_json ELSE '[]' END) WHERE type<>'text' OR lower(value) IN ('protected','private_only','do_not_disclose','confidential','content_withheld'))",
  -1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!TEXT(2,prefix)||!INT(3,wake))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_DONE){ok=1;goto done;}if(rc!=SQLITE_ROW)goto done;
 raw=sqlite3_column_text(q,0);n=(size_t)sqlite3_column_bytes(q,0);actor=col_text(q,1);stored=col_text(q,2);
 if(!raw||!actor||!stored||!n||n>MD_MAX_BYTES)goto no_match;
 hex_digest(raw,n,digest);if(strcmp(digest,stored))goto no_match;
 transport=md_tower_speech_bounds(actor,raw,n,&o,&len);
 if(!transport||md_segment((const char*)raw+o,len,moves)!=1||moves[0].flags!=MD_QUESTION)goto no_match;
 for(int k=3;k<=6;k+=3)if(sqlite3_column_type(q,k)!=SQLITE_INTEGER||sqlite3_column_type(q,k+1)!=SQLITE_INTEGER||sqlite3_column_type(q,k+2)!=SQLITE_INTEGER||
  sqlite3_column_int64(q,k)!=(sqlite3_int64)(moves[0].offset+o)||sqlite3_column_int64(q,k+1)!=(sqlite3_int64)moves[0].length||sqlite3_column_int64(q,k+2)!=MD_QUESTION)goto no_match;
 if(transport==1)skip=13+strlen(actor);
 if(skip>=moves[0].length)goto no_match;
 #define LIVED_ASK(s) (moves[0].length-skip==sizeof(s)-1&&!memcmp(raw+o+moves[0].offset+skip,s,sizeof(s)-1))
 if(LIVED_ASK("Have you prepared the hearth recently?")||LIVED_ASK("Did you prepare the hearth recently?")){kind=CO_RECENT_HEARTH;op="prepare";}
 else if(LIVED_ASK("Have you eaten recently?")||LIVED_ASK("Did you have a meal recently?")){kind=CO_RECENT_MEAL;op="eat";}
 #undef LIVED_ASK
 no_match:if(sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(kind){
  if(!co_expression_activity_for(db,epoch,wake,wake>32?wake-32:0,op,&report,activity))goto done;
  if(report)*grounded=kind;
 }
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(prefix);return ok;
}
#endif
static int co_reply_realize_at(sqlite3 *db,const char *policy,const char *key,const char *epoch,sqlite3_int64 wake){
 sqlite3_stmt *q=NULL;char hash[65];int ok=0,grounded=0;const char *text,*activity_memory=NULL,*activity_operation=NULL;
#ifdef MINIMUS_CERTIFIED_TOWER_EXPERIENCE_H
 TxEpisode activity={0};
#else
 (void)epoch;(void)wake;
#endif
 if(!co_reply_condition(db,policy,&grounded))goto done;
 #ifdef MINIMUS_CERTIFIED_TOWER_EXPERIENCE_H
 if(!grounded&&epoch&&!co_reply_lived(db,policy,epoch,wake,&grounded,&activity))goto done;
 if(grounded>=CO_RECENT_HEARTH){activity_memory=activity.memory;activity_operation=activity.action;}
 #endif
 if(grounded<CO_UNKNOWN||grounded>CO_RECENT_MEAL)goto done;
 text=co_answers[grounded];
 hex_digest((const unsigned char*)text,strlen(text),hash);
 if(sqlite3_prepare_v2(db,"UPDATE main.emissions SET content=?2,content_sha256=?3 WHERE delivery_key=?1 AND state='prepared'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||!TEXT(2,text)||!TEXT(3,hash)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"UPDATE main.meta SET value=json_set(value,'$.intent',?3,'$.reply_condition',?4,'$.content_sha256',?2,'$.activity_memory_id',?5,'$.operation',?6) WHERE key='expression:tower-intent:'||?1 AND json_extract(value,'$.status')='prepared' AND json_type(value,'$.reply_candidate')='object'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!TEXT(2,hash)||!TEXT(3,grounded?"grounded_condition_reply":"uncertainty_reply")||!INT(4,grounded)||sqlite3_bind_text(q,5,activity_memory,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(q,6,activity_operation,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 ok=1;
 done:sqlite3_finalize(q);return ok;
}
/* Standalone condition fixtures intentionally have no authenticated Tower
 * terminal store. Exercise the unchanged condition path in those fixtures. */
#ifndef MINIMUS_CERTIFIED_TOWER_EXPERIENCE_H
static int co_reply_realize(sqlite3 *db,const char *policy,const char *key){
 return co_reply_realize_at(db,policy,key,NULL,0);
}
#endif
/* The caller owns the existing authenticated ACK transaction. An old
 * candidate on a non-reply emission is audit context only, never consumed. */
static int co_reply_intention(sqlite3 *db,const char *policy,const char *key,const min_receipt *receipt,int state,const char *memory,const char *event){
 sqlite3_stmt *q=NULL;char hash[65];int rc,ok=0;char *incoming=NULL;const char *v,*text;
 if(sqlite3_prepare_v2(db,"SELECT json_extract(value,'$.intent'),json_extract(value,'$.reply_condition'),json_extract(value,'$.activity_memory_id'),json_extract(value,'$.operation') FROM main.meta WHERE key='expression:tower-intent:'||?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 if(eq(q,0,"grounded_condition_reply")){
  if(sqlite3_column_type(q,1)==SQLITE_NULL)text=co_answers[CO_TIRED];
  else if(sqlite3_column_type(q,1)==SQLITE_INTEGER&&(sqlite3_column_int64(q,1)>=CO_TIRED&&sqlite3_column_int64(q,1)<=CO_RECENT_MEAL)){
   int condition=sqlite3_column_int(q,1);
   if(condition>=CO_RECENT_HEARTH&&(!col_text(q,2)||!eq(q,3,condition==CO_RECENT_HEARTH?"prepare":"eat")))goto done;
   text=co_answers[condition];
  }
  else goto done;
 }
 else if(eq(q,0,"uncertainty_reply"))text=co_reply_uncertainty_text;
 else{ok=sqlite3_step(q)==SQLITE_DONE;goto done;}
 if(sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 hex_digest((const unsigned char*)text,strlen(text),hash);
 if(strcmp(hash,receipt->digest)||receipt->tick>=LLONG_MAX-1||(state!=1&&state!=3)||((memory==NULL)!=(event==NULL)))goto done;
 if(sqlite3_prepare_v2(db,"SELECT i.key FROM main.meta p JOIN main.meta i ON i.key='expression:event-intent:'||json_extract(p.value,'$.reply_candidate.event_id') WHERE p.key='expression:tower-intent:'||?1 AND json_extract(i.value,'$.event_id')=json_extract(p.value,'$.reply_candidate.event_id') AND json_extract(i.value,'$.actor')=json_extract(p.value,'$.reply_candidate.actor') AND json_extract(i.value,'$.memory_id')=json_extract(p.value,'$.reply_candidate.memory_id') AND json_extract(i.value,'$.content_sha256')=json_extract(p.value,'$.reply_candidate.content_sha256') AND json_extract(i.value,'$.intent')='consider_reply' AND ((?2=1 AND json_extract(i.value,'$.status')='unresolved') OR (?2=3 AND json_extract(i.value,'$.status')='responded' AND json_extract(i.value,'$.reply_delivery_key')=?3 AND json_extract(i.value,'$.resolved_tick')=?4 AND json_extract(i.value,'$.reply_memory_id')=json_extract(p.value,'$.self_heard_memory_id') AND json_extract(i.value,'$.reply_event_id')=json_extract(p.value,'$.self_heard_event_id')))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,state)||!TEXT(3,key)||!INT(4,receipt->tick+1))goto done;
 rc=sqlite3_step(q);
 if(rc!=SQLITE_ROW||!(v=col_text(q,0))||!(incoming=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(state==1&&memory&&event){
  if(sqlite3_prepare_v2(db,"UPDATE main.meta SET value=json_set(value,'$.status','responded','$.reply_delivery_key',?2,'$.resolved_tick',?3,'$.reply_memory_id',?4,'$.reply_event_id',?5) WHERE key=?1 AND json_extract(value,'$.status')='unresolved'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,incoming)||!TEXT(2,key)||!INT(3,receipt->tick+1)||!TEXT(4,memory)||!TEXT(5,event)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 }
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(incoming);return ok;
}
