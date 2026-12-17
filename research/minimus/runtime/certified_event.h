/* Certified event-driven appraisal and thought. No host-selected cognition.
 * Concern state and contextual thought share the sensory acquisition commit. */
#ifndef MINIMUS_CERTIFIED_EVENT_H
#define MINIMUS_CERTIFIED_EVENT_H
/* Count distinct original lexical terms, and those shared with another
 * projected text. No approximate similarity or separate concern index. */
static void co_token_counts(const char *a,size_t n,const char *b,size_t bn,int *total,int *shared){
 size_t i=0,start;
 *total=*shared=0;
 while(i<n){
  while(i<n&&a[i]==' ')i++;
  start=i;while(i<n&&a[i]!=' ')i++;
  if(i-start<3||bridge_stop(a+start,i-start)||rt10_has_token(a,start,a+start,i-start))continue;
  (*total)++;if(rt10_has_token(b,bn,a+start,i-start))(*shared)++;
 }
}
static int co_concern_match(const unsigned char *a,size_t n,const char *b,int *match){
 char *p=NULL,*q=NULL;size_t pn,qn;int x,y,shared,unused,ok=0;
 if(!rt10_project(a,n,&p,&pn)||!rt10_project((const unsigned char*)b,strlen(b),&q,&qn))goto done;
 co_token_counts(p,pn,q,qn,&x,&shared);co_token_counts(q,qn,p,pn,&y,&unused);
 *match=x&&y&&((double)shared/(double)(x<y?x:y)>=.6);ok=1;
 done:sqlite3_free(p);sqlite3_free(q);return ok;
}
static int co_concern_line(sqlite3 *db,const char *id,sqlite3_int64 tick,const char *cause){
 sqlite3_stmt *q=NULL;SDHash d;char rowhash[65],importance[64],uncertainty[64],buf[64],key[sizeof PREFIX+44];
 char *description=NULL,*line=NULL,*json=NULL;const char *v;size_t n;void *fp=NULL;int ok=0;
 if(sqlite3_prepare_v2(db,"SELECT * FROM main.concerns WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 sd_init(&d);if(!co_row(&d,q))goto done;sd_final(&d,rowhash);
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT description,importance,uncertainty FROM main.concerns WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(description=sqlite3_mprintf("%s",v)))goto done;
 snprintf(buf,sizeof buf,"%.15f",sqlite3_column_double(q,1));if(!sd_double(strtod(buf,NULL),importance))goto done;
 snprintf(buf,sizeof buf,"%.15f",sqlite3_column_double(q,2));if(!sd_double(strtod(buf,NULL),uncertainty))goto done;
 sqlite3_finalize(q);q=NULL;
 n=strlen(description);while(n&&description[n-1]=='.')n--;
 line=sqlite3_mprintf("I remain concerned about %.*s.",(int)n,description);
 if(!line||!(fp=minimus_fp_new())||minimus_fp_subject_v2(fp,(const unsigned char*)line,strlen(line),0)!=1)goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_array(json_object('attribution','self_observed','external',json('false'),'mode','state_report','organ','Noesis','source_refs',json('[]'),'state',json_object('cause',?2,'family','concerns','key',id,'row_sha256',?3,'tick',?4,'values',json_object('actor',actor,'description',description,'id',id,'importance',json(?5),'source',source,'status',status,'uncertainty',json(?6),'updated_tick',updated_tick)),'text',?7)) FROM main.concerns WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id)||!TEXT(2,cause)||!TEXT(3,rowhash)||!INT(4,tick)||!TEXT(5,importance)||!TEXT(6,uncertainty)||!TEXT(7,line)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(json=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;co_state_key(key);
 ok=co_append_entry(db,key,"state_line",json,NULL,tick);
 done:sqlite3_finalize(q);sqlite3_free(description);sqlite3_free(line);sqlite3_free(json);minimus_fp_free(fp);return ok;
}
/* Actor identifiers are authenticated ASCII names, a strict subset of the
 * original ingress actor grammar. Original slug rules on this subset. */
static void co_peer_slug(const char *actor,char out[81]){
 size_t i,k=0;int sep=0;unsigned char c;
 for(i=0;actor[i]&&k<80;i++){
  c=(unsigned char)actor[i];if(c>='A'&&c<='Z')c+=32;
  if((c>='a'&&c<='z')||(c>='0'&&c<='9')){
   if(sep&&k&&k<80)out[k++]='_';
   if(k<80)out[k++]=(char)c;
   sep=0;
  }else sep=1;
 }
 out[k]=0;
}
#include "social_appraisal.h"
static int co_social_neural_appraisal(sqlite3 *db,const char *actor,double arousal,double *out){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_SOCIAL_APPRAISAL");
 sqlite3_stmt *q=NULL;char peer[81];int rc,ok=0;
 *out=arousal;
 if(!mode||strcmp(mode,"1"))return 1;
 if(!co_prior_state(db,"relationships","peer_id"))goto done;
 co_peer_slug(actor,peer);
 if(sqlite3_prepare_v2(db,"SELECT trust,irritation FROM main.relationships WHERE peer_id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,peer))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_DONE)ok=1;
 else if(rc==SQLITE_ROW&&social_arousal(arousal,sqlite3_column_double(q,0),sqlite3_column_double(q,1),out)&&sqlite3_step(q)==SQLITE_DONE)ok=1;
 done:sqlite3_finalize(q);return ok;
}
static double co_unit(double v){return fmax(0.,fmin(1.,v));}
static int co_relationship_line(sqlite3 *db,const char *peer,sqlite3_int64 tick,const char *event){
 sqlite3_stmt *q=NULL;SDHash d;char rowhash[65],values[5][64],buf[64],key[sizeof PREFIX+44];
 char *name=NULL,*line=NULL,*json=NULL,*cause=NULL;const char *v;void *fp=NULL;int i,ok=0;
 if(sqlite3_prepare_v2(db,"SELECT * FROM main.relationships WHERE peer_id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,peer)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 sd_init(&d);if(!co_row(&d,q))goto done;sd_final(&d,rowhash);
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT display_name,affection,intellectual_respect,irritation,reliability,trust FROM main.relationships WHERE peer_id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,peer)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(name=sqlite3_mprintf("%s",v)))goto done;
 for(i=0;i<5;i++){
  snprintf(buf,sizeof buf,"%.15f",sqlite3_column_double(q,i+1));
  if(!sd_double(strtod(buf,NULL),values[i]))goto done;
 }
 line=sqlite3_mprintf("I feel %s %s.",strtod(values[4],NULL)>=.5?"some trust toward":"wary of",name);
 cause=sqlite3_mprintf("verified_interaction:%s",event);
 sqlite3_finalize(q);q=NULL;
 if(!line||!cause||!(fp=minimus_fp_new())||minimus_fp_subject_v2(fp,(const unsigned char*)line,strlen(line),0)!=1)goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_array(json_object('attribution','self_observed','external',json('false'),'mode','state_report','organ','Affectus','source_refs',json('[]'),'state',json_object('cause',?2,'family','relationships','key',peer_id,'row_sha256',?3,'tick',?4,'values',json_object('affection',json(?5),'display_name',display_name,'intellectual_respect',json(?6),'irritation',json(?7),'peer_id',peer_id,'reliability',json(?8),'trust',json(?9),'updated_tick',updated_tick)),'text',?10)) FROM main.relationships WHERE peer_id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,peer)||!TEXT(2,cause)||!TEXT(3,rowhash)||!INT(4,tick)||!TEXT(5,values[0])||!TEXT(6,values[1])||!TEXT(7,values[2])||!TEXT(8,values[3])||!TEXT(9,values[4])||!TEXT(10,line)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(json=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;co_state_key(key);
 ok=co_append_entry(db,key,"state_line",json,NULL,tick);
 done:sqlite3_finalize(q);sqlite3_free(name);sqlite3_free(line);sqlite3_free(json);sqlite3_free(cause);minimus_fp_free(fp);return ok;
}
static int co_social_update(sqlite3 *db,sqlite3_int64 tick,const unsigned char *text,size_t n,const double *a,const char *evt,const char *actor){
 sqlite3_stmt *q=NULL;sqlite3_str *builder=NULL;char peer[81],event_id[37],*summary=NULL,*evidence=NULL;
 const char *v;size_t cut=0,shortcut=0,count=0;uint32_t cp;int rc,k=0,ok=0;
 double td=.035*a[0]-.045*fmax(a[8],0.),rd=.025*a[0],reliability,affection,irritation,trust;
 if(!co_prior_state(db,"relationships","peer_id"))goto done;
 co_peer_slug(actor,peer);
 while(cut<n&&count<300){if(!sd_utf8(text,n,&cut,&cp))goto done;count++;if(count<=240)shortcut=cut;}
 summary=sqlite3_mprintf("Latest lived interaction: %.*s",(int)shortcut,text);if(!summary)goto done;
 if(sqlite3_prepare_v2(db,"SELECT reliability,affection,irritation,trust,evidence_json FROM main.relationships WHERE peer_id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,peer))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){
  reliability=co_unit(sqlite3_column_double(q,0)+rd);
  affection=co_unit(sqlite3_column_double(q,1)+fmax(a[0],0.)*.025);
  irritation=co_unit(sqlite3_column_double(q,2)+fmax(-a[0],0.)*.025);
  trust=co_unit(sqlite3_column_double(q,3)+td);
  v=col_text(q,4);if(!v||!(evidence=sqlite3_mprintf("%s",v)))goto done;
  sqlite3_finalize(q);q=NULL;
  /* Preserve original json.dumps formatting, retaining the latest 32. */
  if(sqlite3_prepare_v2(db,"SELECT value,type FROM json_each(?1) WHERE CAST(key AS INTEGER)>=MAX(0,json_array_length(?1)-31) ORDER BY CAST(key AS INTEGER)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,evidence))goto done;
  builder=sqlite3_str_new(db);if(!builder)goto done;sqlite3_str_appendchar(builder,1,'[');
  while((rc=sqlite3_step(q))==SQLITE_ROW){
   if(!eq(q,1,"text")||!(v=col_text(q,0)))goto done;
   if(k++)sqlite3_str_appendall(builder,", ");
   if(!hearing_json_text(builder,(const unsigned char*)v,strlen(v)))goto done;
  }
  if(rc!=SQLITE_DONE)goto done;
  if(k)sqlite3_str_appendall(builder,", ");
  if(!hearing_json_text(builder,(const unsigned char*)evt,strlen(evt)))goto done;
  sqlite3_str_appendchar(builder,1,']');
  if(sqlite3_str_errcode(builder)!=SQLITE_OK)goto done;
  sqlite3_free(evidence);evidence=sqlite3_str_finish(builder);builder=NULL;
  sqlite3_finalize(q);q=NULL;
  if(!evidence||sqlite3_prepare_v2(db,"UPDATE main.relationships SET updated_tick=?2,summary=?3,evidence_json=?4,reliability=?5,affection=?6,irritation=?7,trust=?8 WHERE peer_id=?1",-1,&q,NULL)!=SQLITE_OK)goto done;
 }else if(rc==SQLITE_DONE){
  reliability=co_unit(.5+rd);affection=co_unit(fmax(a[0],0.)*.1);
  irritation=co_unit(fmax(-a[0],0.)*.1);trust=co_unit(.5+td);
  evidence=sqlite3_mprintf("[\"%s\"]",evt);if(!evidence)goto done;
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_prepare_v2(db,"INSERT INTO main.relationships(peer_id,updated_tick,summary,evidence_json,reliability,affection,irritation,trust,display_name,commitments_json,unresolved_json,intellectual_respect) VALUES(?1,?2,?3,?4,?5,?6,?7,?8,?9,'[]','[]',.5)",-1,&q,NULL)!=SQLITE_OK||!TEXT(9,actor))goto done;
 }else goto done;
 if(!TEXT(1,peer)||!INT(2,tick)||!TEXT(3,summary)||!TEXT(4,evidence)||sqlite3_bind_double(q,5,reliability)!=SQLITE_OK||sqlite3_bind_double(q,6,affection)!=SQLITE_OK||sqlite3_bind_double(q,7,irritation)!=SQLITE_OK||sqlite3_bind_double(q,8,trust)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;hearing_id("rel_",event_id);
 if(sqlite3_prepare_v2(db,"INSERT INTO main.relationship_events(id,tick,peer_id,summary,valence,reliability_delta,trust_delta,source_event_id) VALUES(?1,?2,?3,?4,?5,?6,?7,?8)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,event_id)||!INT(2,tick)||!TEXT(3,peer)||!hearing_text(q,4,text,cut)||sqlite3_bind_double(q,5,a[0])!=SQLITE_OK||sqlite3_bind_double(q,6,rd)!=SQLITE_OK||sqlite3_bind_double(q,7,td)!=SQLITE_OK||!TEXT(8,evt)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 ok=co_relationship_line(db,peer,tick,evt);
 done:sqlite3_finalize(q);if(builder)sqlite3_free(sqlite3_str_finish(builder));sqlite3_free(summary);sqlite3_free(evidence);return ok;
}
static int co_event_concern(sqlite3 *db,sqlite3_int64 tick,const unsigned char *text,size_t n,const double *a,const char *evt,const char *source,const char *actor,const HearingTime *stamp,int *changed){
 sqlite3_stmt *q=NULL;char *id=NULL,*description=NULL;const char *v,*transition=NULL,*cause="concern_update";char digest[65],cid[41],ceid[47];size_t cut=0,count=0;uint32_t cp;int rc,match,ok=0,open=0;
 double pressure=fmax(a[8],0.)+fmax(-a[10],0.)+fmax(a[3]-a[4],0.);
 *changed=0;
 if(pressure<.65)return 1;
 if(!co_prior_state(db,"concerns","id"))goto done;
 while(cut<n&&count<400){if(!sd_utf8(text,n,&cut,&cp))goto done;count++;}
 if(!(description=sqlite3_mprintf("%.*s",(int)cut,text)))goto done;
 if(sqlite3_prepare_v2(db,"SELECT id,description,status FROM main.concerns ORDER BY updated_tick DESC,rowid",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  if(!(v=col_text(q,1))||!co_concern_match(text,n,v,&match))goto done;
  if(match){if(!(v=col_text(q,0))||!(id=sqlite3_mprintf("%s",v)))goto done;open=eq(q,2,"open");break;}
 }
 if(rc!=SQLITE_ROW&&rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 hex_digest((const unsigned char*)evt,strlen(evt),digest);
 if(id){
  if(sqlite3_prepare_v2(db,open?"UPDATE main.concerns SET updated_tick=?1,importance=MIN(1.0,importance+0.05) WHERE id=?2":"UPDATE main.concerns SET status='open',updated_tick=?1,resolved_tick=NULL,resolution=NULL,importance=MIN(1.0,importance+0.05) WHERE id=?2",-1,&q,NULL)!=SQLITE_OK||!INT(1,tick)||!TEXT(2,id)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
  if(!open)transition="reopened";
 }else{
  snprintf(cid,sizeof cid,"concern_%.32s",digest);if(!(id=sqlite3_mprintf("%s",cid)))goto done;
  if(sqlite3_prepare_v2(db,"INSERT INTO main.concerns(id,created_tick,updated_tick,description,status,importance,uncertainty,actor,source) VALUES(?1,?2,?2,?3,'open',?4,?5,?7,?6)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id)||!INT(2,tick)||!TEXT(3,description)||sqlite3_bind_double(q,4,fmin(1.,.45+.2*pressure))!=SQLITE_OK||sqlite3_bind_double(q,5,fmin(1.,.35+.25*fabs(a[0])))!=SQLITE_OK||!TEXT(6,source)||sqlite3_bind_text(q,7,actor,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_DONE)goto done;
  transition="opened";cause="concern_opened";
 }
 sqlite3_finalize(q);q=NULL;
 if(transition){
  snprintf(ceid,sizeof ceid,"concern_event_%.32s",digest);
  if(sqlite3_prepare_v2(db,"INSERT INTO main.concern_events(id,concern_id,tick,created_at,transition,outcome,actor,source) VALUES(?1,?2,?3,?4,?5,?6,?8,?7)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,ceid)||!TEXT(2,id)||!INT(3,tick)||!TEXT(4,stamp->utc)||!TEXT(5,transition)||!TEXT(6,description)||!TEXT(7,source)||sqlite3_bind_text(q,8,actor,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
 }
 if(!co_concern_line(db,id,tick,cause))goto done;
 *changed=1;ok=1;
 done:sqlite3_finalize(q);sqlite3_free(id);sqlite3_free(description);return ok;
}
/* Inspect one actor's unresolved direct question through sealed ingress
 * provenance. A candidate is not authority to answer, emit, or mark it read. */
static int co_expression_opportunity(sqlite3 *db,const char *actor){
 sqlite3_stmt *q=NULL;char *report=NULL;const char *v;int rc,n=0,ok=0;
 if(!*actor||strlen(actor)>256)goto done;
 if(sqlite3_prepare_v2(db,
 "WITH pending AS (SELECT value,key FROM main.meta WHERE key LIKE 'expression:event-intent:%' "
 "AND json_extract(value,'$.actor')=?1 COLLATE BINARY AND json_extract(value,'$.status')='unresolved'),"
 " verified AS (SELECT p.value AS v,m.text AS text FROM pending p "
 "JOIN main.events e ON e.id=json_extract(p.value,'$.event_id') "
 "JOIN main.memories m ON m.id=json_extract(p.value,'$.memory_id') AND m.source_event_id=e.id "
 "JOIN main.meta h ON h.key='expression:heard-moves:'||m.id "
 "JOIN main.thoughts t ON t.id=json_extract(p.value,'$.thought_id') "
 "JOIN main.policy_decisions np ON np.id=json_extract(p.value,'$.policy_id') "
 "WHERE p.key='expression:event-intent:'||e.id AND e.kind='social' AND m.kind=e.kind "
 "AND e.external=0 AND m.external=0 AND m.active=1 AND e.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class "
 "AND e.tick=m.created_tick AND e.tick=json_extract(p.value,'$.tick') AND e.source=m.source AND e.source=json_extract(p.value,'$.source') "
 "AND json_extract(e.payload_json,'$.text')=m.text AND json_extract(e.payload_json,'$.actor')=?1 COLLATE BINARY "
 "AND json_extract(h.value,'$.actor')=?1 COLLATE BINARY AND json_extract(h.value,'$.event_id')=e.id "
 "AND json_extract(h.value,'$.memory_id')=m.id AND json_extract(h.value,'$.tick')=e.tick AND json_extract(h.value,'$.source')=m.source "
 "AND json_extract(h.value,'$.authority')='lexical_only' AND json_extract(h.value,'$.status')='segmented' "
 "AND json_extract(h.value,'$.content_sha256')=json_extract(p.value,'$.content_sha256') "
 "AND json_extract(p.value,'$.question_spans')=(SELECT json_group_array(json(j.value)) FROM json_each(h.value,'$.spans') j WHERE (json_extract(j.value,'$.flags')&1)!=0) "
 "AND json_array_length(p.value,'$.question_spans')>0 "
 "AND t.tick=e.tick AND t.trigger='event' AND t.generated_by='neural_policy:'||np.id AND np.tick=e.tick "
 "AND json_extract(p.value,'$.intent')=CASE WHEN np.selected_action IN ('approach','cooperate') THEN 'consider_reply' ELSE 'defer' END) "
 "SELECT (SELECT count(*) FROM pending),"
 "(SELECT count(*) FROM verified),"
 "json_object('actor',?1,'scope','question_inspection_only','delivery_authority',json('false'),"
 "'opportunity',json((SELECT json_object('event_id',json_extract(v,'$.event_id'),'memory_id',json_extract(v,'$.memory_id'),"
 "'policy_id',json_extract(v,'$.policy_id'),'tick',json_extract(v,'$.tick'),'intent',json_extract(v,'$.intent'),"
 "'source',json_extract(v,'$.source'),'content_sha256',json_extract(v,'$.content_sha256'),"
 "'questions',json((SELECT json_group_array(CAST(substr(CAST(text AS BLOB),json_extract(j.value,'$.offset')+1,json_extract(j.value,'$.length')) AS TEXT)) "
 "FROM json_each(v,'$.question_spans') j))) FROM verified)))",
 -1,&q,NULL)!=SQLITE_OK||!TEXT(1,actor)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 n=sqlite3_column_int(q,0);
 if(n<0||n>1||n!=sqlite3_column_int(q,1)||!(v=col_text(q,2))||!(report=sqlite3_mprintf("%s",v)))goto done;
 rc=sqlite3_step(q);
 if(rc!=SQLITE_DONE||!EXEC("COMMIT"))goto done;
 puts(report);ok=1;
 done:sqlite3_finalize(q);sqlite3_free(report);return ok;
}
/* Deliberately narrow model-free realization. Only reflect the visitor's
 * own prior question or the text actually sent to that visitor, not third-party history or testimony
 * as fact. This is an inspection proposal and cannot emit or mutate. */
static int co_lab_recall_reply(sqlite3 *db,const Boundary *b,const char *actor){
 sqlite3_stmt *q=NULL;char *out=NULL,*sql=NULL;const char *v,*key,*words,*digest;int ok=0;min_receipt observed;
 if(!b->world||*b->world||!sensory_actor(actor))return 0;
 sql=sqlite3_mprintf("%s%s",
 "WITH verified AS ("
 "SELECT e.id,e.tick,m.id AS memory_id,h.value AS h,p.value AS p,"
 "CAST(substr(CAST(m.text AS BLOB),json_extract(p.value,'$.question_spans[0].offset')+1,"
 " json_extract(p.value,'$.question_spans[0].length')) AS TEXT) AS question"
 " FROM main.meta p JOIN main.events e ON p.key='expression:event-intent:'||e.id"
 " JOIN main.memories m ON m.source_event_id=e.id AND m.id=json_extract(p.value,'$.memory_id')"
 " JOIN main.meta h ON h.key='expression:heard-moves:'||m.id"
 " JOIN main.thoughts t ON t.id=json_extract(p.value,'$.thought_id')"
 " JOIN main.policy_decisions d ON d.id=json_extract(p.value,'$.policy_id')"
 " WHERE json_extract(p.value,'$.actor')=?1 COLLATE BINARY AND json_extract(e.payload_json,'$.actor')=?1 COLLATE BINARY"
 " AND json_extract(h.value,'$.actor')=?1 COLLATE BINARY AND json_extract(p.value,'$.event_id')=e.id"
 " AND json_extract(h.value,'$.event_id')=e.id AND json_extract(h.value,'$.memory_id')=m.id"
 " AND json_extract(p.value,'$.source')=e.source AND json_extract(h.value,'$.source')=e.source AND m.source=e.source"
 " AND json_extract(e.payload_json,'$.text')=m.text AND e.kind='social' AND m.kind=e.kind AND m.active=1"
 " AND e.external=0 AND m.external=0 AND e.evidence_class='lived_runtime_memory' AND m.evidence_class=e.evidence_class"
 " AND e.tick=m.created_tick AND e.tick=json_extract(p.value,'$.tick') AND e.tick=json_extract(h.value,'$.tick')"
 " AND e.tick=t.tick AND e.tick=d.tick AND t.trigger='event' AND t.generated_by='neural_policy:'||d.id"
 " AND json_extract(p.value,'$.intent')=CASE WHEN d.selected_action IN ('approach','cooperate') THEN 'consider_reply' ELSE 'defer' END"
 " AND json_extract(h.value,'$.authority')='lexical_only' AND json_extract(h.value,'$.status')='segmented'"
 " AND json_extract(p.value,'$.content_sha256')=json_extract(h.value,'$.content_sha256')"
 " AND json_array_length(p.value,'$.question_spans')=1"
 " AND json_extract(p.value,'$.question_spans')=(SELECT json_group_array(json(j.value)) FROM json_each(h.value,'$.spans') j"
 " WHERE (json_extract(j.value,'$.flags')&1)!=0)),"
 " delivered AS (SELECT cur.id AS pending_id,e.id AS source_id,m.id AS memory_id,"
 " substr(m.text,length(?2)+1,length(m.text)-length(?2)-length(?3)) AS words,"
 " json_extract(prev.p,'$.delivery_key') AS key,json_extract(prev.p,'$.delivery_sha256') AS digest,e.tick"
 " FROM verified cur JOIN verified prev ON prev.tick<cur.tick"
 " JOIN main.memories m ON m.id=json_extract(prev.p,'$.delivery_memory_id')"
 " JOIN main.events e ON e.id=m.source_event_id AND e.id=json_extract(prev.p,'$.delivery_event_id')"
 " WHERE cur.question COLLATE NOCASE IN ('What did you just say to me?','Would you repeat what you just said to me?')"
 " AND json_extract(cur.p,'$.status')='unresolved' AND json_extract(cur.p,'$.intent')='consider_reply'"
 " AND json_extract(prev.p,'$.status')='linked_delivery' AND e.tick<cur.tick AND e.tick>=prev.tick"
 " AND json_extract(prev.p,'$.resolved_tick')=e.tick"
 " AND m.source=e.source AND m.active=1 AND m.created_tick=e.tick AND e.external=0 AND m.external=0"
 " AND e.kind='confirmed_written_utterance' AND m.kind=e.kind"
 " AND e.evidence_class='lived_runtime_memory' AND m.evidence_class=e.evidence_class"
 " AND json_extract(e.payload_json,'$.text')=m.text AND e.source='local-emission:lab-reply:'||prev.id"
 " AND json_extract(prev.p,'$.delivery_key')='lab-reply:'||prev.id"
 " AND substr(m.text,1,length(?2))=?2 AND substr(m.text,-length(?3))=?3),"
 ,
 " candidate AS (SELECT cur.id AS pending_id,prev.id AS source_id,prev.memory_id,"
 " 'You asked, “'||prev.question||'”' AS reply,NULL AS key,NULL AS words,NULL AS digest"
 " FROM verified cur JOIN verified prev ON json_extract(prev.p,'$.superseded_by')=cur.id"
 " WHERE json_extract(cur.p,'$.status')='unresolved' AND json_extract(cur.p,'$.intent')='consider_reply'"
 " AND cur.question COLLATE NOCASE IN ('What did I ask you before?','What was my previous question?') AND json_extract(prev.p,'$.status')='superseded'"
 " AND prev.tick<cur.tick AND length(prev.question) BETWEEN 1 AND 240 AND instr(prev.question,char(10))=0"
 " UNION ALL SELECT pending_id,source_id,memory_id,CASE WHEN substr(words,1,8)='I said, ' THEN words ELSE 'I said, '||words END,key,words,digest FROM delivered"
 " WHERE tick=(SELECT max(tick) FROM delivered) AND length(words) BETWEEN 1 AND 240 AND instr(words,char(10))=0),"
 " selected AS (SELECT * FROM candidate WHERE (SELECT count(*) FROM candidate)=1)"
 " SELECT json_object('scope','lab_recall_reply_proposal','actor',?1,'delivery_authority',json('false'),"
 "'proposal',json((SELECT json_object('question_event_id',pending_id,'source_event_id',source_id,'source_memory_id',memory_id,"
 " 'delivery_key','lab-reply:'||pending_id,'text',reply) FROM selected))),"
 " (SELECT key FROM selected),(SELECT words FROM selected),(SELECT digest FROM selected)");
 if(!sql||sqlite3_prepare_v2(db,sql,-1,&q,NULL)!=SQLITE_OK||!TEXT(1,actor)||!TEXT(2,hearing_prefix)||!TEXT(3,hearing_end)||
 sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0)))goto done;
 key=col_text(q,1);
 if(key){
  words=col_text(q,2);digest=col_text(q,3);
  if(!words||!digest||min_speech_inspect_snapshot(db,(min_span){key,(int)strlen(key)},&observed)!=3||
     strcmp(digest,observed.digest)||strlen(words)!=(size_t)observed.text_n||memcmp(words,observed.text,(size_t)observed.text_n))goto done;
 }
 if(!(out=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;if(!EXEC("COMMIT"))goto done;
 puts(out);ok=1;
 done:sqlite3_finalize(q);sqlite3_free(sql);sqlite3_free(out);return ok;
}
/* Lab-only: a certified sink key can explicitly bind a delivery to the
 * exact pending event. Ordinary prose and generic self-hearing are not
 * evidence that a question was answered. Uses the existing transaction. */
static int co_link_lab_reply(sqlite3 *db,const char *key,const char *heard_event,
                             const char *heard_memory,const char *digest,sqlite3_int64 tick){
 const char prefix[]="lab-reply:";
 const char *event;
 sqlite3_stmt *q=NULL;int ok=0;
 if(strncmp(key,prefix,sizeof prefix-1))return 1;
 event=key+sizeof prefix-1;
 if(strlen(event)!=36||strncmp(event,"evt_",4)||strspn(event+4,"0123456789abcdef")!=32)return 1;
 if(sqlite3_prepare_v2(db,
 "UPDATE main.meta AS pending SET value=json_set(value,'$.status','linked_delivery',"
 "'$.resolved_tick',?5,'$.delivery_key',?2,'$.delivery_event_id',?3,'$.delivery_memory_id',?4,'$.delivery_sha256',?6)"
 " WHERE pending.key='expression:event-intent:'||?1"
 " AND json_extract(pending.value,'$.event_id')=?1 AND json_extract(pending.value,'$.status')='unresolved'"
 " AND json_extract(pending.value,'$.intent')='consider_reply'"
 " AND json_extract(pending.value,'$.tick')<?5 AND EXISTS("
 " SELECT 1 FROM main.events e JOIN main.memories m ON m.source_event_id=e.id"
 " JOIN main.meta h ON h.key='expression:heard-moves:'||m.id"
 " WHERE e.id=?1 AND m.id=json_extract(pending.value,'$.memory_id')"
 " AND e.tick=json_extract(pending.value,'$.tick') AND e.source=json_extract(pending.value,'$.source')"
 " AND e.kind='social' AND m.kind=e.kind AND m.active=1 AND e.external=0 AND m.external=0"
 " AND e.evidence_class='lived_runtime_memory' AND m.evidence_class=e.evidence_class"
 " AND m.source=e.source AND m.text=json_extract(e.payload_json,'$.text')"
 " AND json_extract(e.payload_json,'$.actor')=json_extract(pending.value,'$.actor') COLLATE BINARY"
 " AND json_extract(h.value,'$.actor')=json_extract(pending.value,'$.actor') COLLATE BINARY"
 " AND json_extract(h.value,'$.event_id')=e.id AND json_extract(h.value,'$.memory_id')=m.id"
 " AND json_extract(h.value,'$.authority')='lexical_only'"
 " AND json_extract(h.value,'$.content_sha256')=json_extract(pending.value,'$.content_sha256'))",
 -1,&q,NULL)!=SQLITE_OK||!TEXT(1,event)||!TEXT(2,key)||!TEXT(3,heard_event)||!TEXT(4,heard_memory)||
 !INT(5,tick)||!TEXT(6,digest)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 ok=1;
 done:sqlite3_finalize(q);return ok;
}
static int co_event_cognition(sqlite3 *db,Current *c,sqlite3_int64 tick,const unsigned char *text,size_t n,const double *a,const char *evt,const char *source,const char *actor,const HearingTime *stamp,char **projection,int *changed,int *thought){
 Boundary mid={0};sqlite3_stmt *q=NULL;char hash[65],rounded[64],*query=NULL;sqlite3_int64 rev;int ok=0,direct_question=0;
 double pressure=fabs(a[0])+fabs(a[1])+fmax(a[8],0.)+fmax(a[5],0.)+fmax(a[3]-a[4],0.),fatigue;
 *thought=0;
 if(actor&&!co_social_update(db,tick,text,n,a,evt,actor))goto done;
 rt_fault("sensory-relationship");
 if(!co_event_concern(db,tick,text,n,a,evt,source,actor,stamp,changed))goto done;
 if(actor)(*changed)++;
 rt_fault("sensory-concern");
 if(!co_quiet_boundary(db,&mid)||!valid_int(mid.rev,&rev))goto done;
 if(sqlite3_prepare_v2(db,"SELECT felt,EXISTS(SELECT 1 FROM main.concerns WHERE status='open') FROM main.needs WHERE key='fatigue'",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 snprintf(rounded,sizeof rounded,"%.15f",sqlite3_column_double(q,0));fatigue=strtod(rounded,NULL);
 *thought=a[8]>=.8||pressure>=(fabs(fatigue-.5)>.15?1.35:1.)||sqlite3_column_int(q,1);
 sqlite3_finalize(q);q=NULL;
 /* A directly heard question is an attention opportunity, not a fact or
  * an instruction to speak. Use only the lexical projection created in
  * this same authenticated acquisition, and retain the full context. */
 if(actor){
  hex_digest(text,n,hash);
  if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM main.meta m JOIN json_each(m.value,'$.spans') j WHERE m.key LIKE 'expression:heard-moves:%' AND json_extract(m.value,'$.event_id')=?1 AND json_extract(m.value,'$.actor')=?2 AND json_extract(m.value,'$.tick')=?3 AND json_extract(m.value,'$.content_sha256')=?4 AND json_extract(m.value,'$.status')='segmented' AND (json_extract(j.value,'$.flags') & 1)!=0)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,evt)||!TEXT(2,actor)||!INT(3,tick)||!TEXT(4,hash)||sqlite3_step(q)!=SQLITE_ROW)goto done;
  direct_question=sqlite3_column_int(q,0);
  *thought=*thought||direct_question;
  sqlite3_finalize(q);q=NULL;
 }
 if(*thought){
  if(!(query=sqlite3_mprintf("%.*s",(int)n,text)))goto done;
  hex_digest((const unsigned char*)evt,strlen(evt),hash);
  if(!co_context_think(db,c,tick,rev,query,"event",hash,stamp,projection))goto done;
  /* Preserve an unresolved communicative opportunity only when the
   * owning Noesis policy actually selected a social approach. No text
   * realization, factual assertion or delivery is authorized here. */
  if(direct_question){
   if(sqlite3_prepare_v2(db,
    "INSERT INTO main.meta(key,value) SELECT 'expression:event-intent:'||?1,"
    "json_object('event_id',?1,'actor',?2,'tick',?3,'thought_id',t.id,'policy_id',p.id,"
    "'intent',CASE WHEN p.selected_action IN ('approach','cooperate') THEN 'consider_reply' ELSE 'defer' END,"
    "'status','unresolved','memory_id',m.id,'source',m.source,"
    "'content_sha256',json_extract(h.value,'$.content_sha256'),"
    "'question_spans',json((SELECT json_group_array(json(span.value)) FROM json_each(h.value,'$.spans') span WHERE (json_extract(span.value,'$.flags') & 1)!=0)))"
    " FROM main.thoughts t JOIN main.policy_decisions p ON t.generated_by='neural_policy:'||p.id"
    " JOIN main.events e ON e.id=?1 JOIN main.memories m ON m.source_event_id=e.id"
    " JOIN main.meta h ON h.key='expression:heard-moves:'||m.id"
    " WHERE t.id='thought_'||substr(?4,1,32) AND t.tick=?3 AND p.tick=?3 AND t.trigger='event'"
    " AND m.active=1 AND m.external=0 AND e.external=0 AND m.kind='social' AND e.kind=m.kind"
    " AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class"
    " AND e.tick=?3 AND m.created_tick=e.tick AND m.source=e.source"
    " AND json_extract(e.payload_json,'$.text')=m.text AND json_extract(e.payload_json,'$.actor')=?2"
    " AND json_extract(h.value,'$.memory_id')=m.id AND json_extract(h.value,'$.event_id')=e.id"
    " AND json_extract(h.value,'$.source')=m.source AND json_extract(h.value,'$.actor')=?2"
    " AND json_extract(h.value,'$.tick')=?3 AND json_extract(h.value,'$.status')='segmented'"
    " AND json_extract(h.value,'$.authority')='lexical_only'"
    " AND EXISTS(SELECT 1 FROM json_each(h.value,'$.spans') j WHERE (json_extract(j.value,'$.flags') & 1)!=0)",
    -1,&q,NULL)!=SQLITE_OK||!TEXT(1,evt)||!TEXT(2,actor)||!INT(3,tick)||!TEXT(4,hash)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
   sqlite3_finalize(q);q=NULL;
   /* A newer question from the same actor replaces the active opportunity.
    * Preserve the old question and decision for recall; never close another
    * actor's opportunity or claim that an answer was delivered. */
   if(sqlite3_prepare_v2(db,"UPDATE main.meta SET value=json_set(value,'$.status','superseded','$.superseded_by',?1,'$.resolved_tick',?3) WHERE key LIKE 'expression:event-intent:%' AND json_extract(value,'$.actor')=?2 AND json_extract(value,'$.status')='unresolved' AND json_extract(value,'$.tick')<?3",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,evt)||!TEXT(2,actor)||!INT(3,tick)||sqlite3_step(q)!=SQLITE_DONE)goto done;
   sqlite3_finalize(q);q=NULL;
  }
  rt_fault("sensory-event-thought");
 }else if(!co_neutral_policy(db,&mid,text,n,projection))goto done;
 ok=1;
 done:sqlite3_finalize(q);release_boundary(&mid);sqlite3_free(query);return ok;
}
#endif
