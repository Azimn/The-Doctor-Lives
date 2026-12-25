/* Experimental Tower host adaptation of the original preview donor.
 * Previous, authenticated Tower concerns replace preview-only concerns.
 * A missing admissible gap is a normal no-recall outcome. No concern is made
 * here; no source, action offer, detail driver, or memory is manufactured. */
#ifndef MINIMUS_MN_EPISTEMIC_NATIVE_H
#define MINIMUS_MN_EPISTEMIC_NATIVE_H
#include "mn_epistemic_policy.h"
#include "mn_epistemic_outcome.h"
static int mn_ep_enabled(void){return mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_EPISTEMIC");}
static const char *const mn_ep_actions[]={"continue","ask","defer","recall"};
/* Use the same current certified projection and source scope as Noesis.
 * Require a prior committed native receipt for the opening event. */
static int mn_ep_gap(sqlite3 *db,const char *world,char **id,char **entry,char **source,char **question,double *uncertainty,double *importance){
 sqlite3_stmt *q=NULL,*r=NULL;void *fp=minimus_fp_new();int ok=0,rc;
 if(!fp||sqlite3_prepare_v2(db,
  "SELECT s.k,s.entry,m.source,json_extract(s.val,'$.description'),json_extract(s.val,'$.uncertainty'),json_extract(s.val,'$.importance') "
  "FROM temp.co_policy_state s JOIN main.memories m ON m.source=json_extract(s.val,'$.source') "
  "JOIN temp.rt10_allowed a ON a.id=m.id JOIN temp.rt10_memory_owned o ON o.id=m.id "
  "JOIN main.events e ON e.id=m.source_event_id "
  "WHERE s.family='concerns' AND json_extract(s.val,'$.status')='open' "
  "AND json_type(s.val,'$.uncertainty') IN ('integer','real') AND json_type(s.val,'$.importance') IN ('integer','real') "
  "AND json_extract(s.val,'$.uncertainty') BETWEEN 0 AND 1 AND json_extract(s.val,'$.importance') BETWEEN 0 AND 1 "
  "AND substr(m.source,1,length('virtual-world:small-tower:'||json_extract(?1,'$.epoch')||':'))='virtual-world:small-tower:'||json_extract(?1,'$.epoch')||':' "
  "AND m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND m.kind IN ('virtual_world_observation','social') "
  "AND e.external=0 AND e.evidence_class=m.evidence_class AND e.kind=m.kind AND e.source=m.source AND json_extract(e.payload_json,'$.text')=m.text "
  "AND substr(m.text,1,length(json_extract(s.val,'$.description')))=json_extract(s.val,'$.description') "
  "AND EXISTS(SELECT 1 FROM main.concern_events ce WHERE ce.concern_id=s.k AND ce.transition='opened' AND ce.source=m.source AND ce.tick=m.created_tick AND ce.outcome=json_extract(s.val,'$.description')) "
  "ORDER BY json_extract(s.val,'$.uncertainty')*json_extract(s.val,'$.importance') DESC,s.k,m.id",
  -1,&q,NULL)!=SQLITE_OK||!TEXT(1,world))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *desc=col_text(q,3),*src=col_text(q,2);char request[71],*asked;size_t n;
  if(!desc||!src||!sensory_request(src,request))goto done;
  if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.minimus_native_requests WHERE id=?1",-1,&r,NULL)!=SQLITE_OK||sqlite3_bind_text(r,1,request,-1,SQLITE_TRANSIENT)!=SQLITE_OK)goto done;
  {int rr=sqlite3_step(r);sqlite3_finalize(r);r=NULL;if(rr==SQLITE_DONE)continue;if(rr!=SQLITE_ROW)goto done;}
  n=strlen(desc);while(n&&(desc[n-1]=='.'||desc[n-1]=='?'))n--;
  if(!n||!sensory_normalized((const unsigned char*)desc,n))continue;
  asked=sqlite3_mprintf("I ask myself: What do I remember of %.*s?",(int)n,desc);
  if(!asked)goto done;
  if(minimus_fp_subject_v2(fp,(const unsigned char*)asked,strlen(asked),0)!=1){sqlite3_free(asked);continue;}
  *id=sqlite3_mprintf("%s",col_text(q,0));*entry=sqlite3_mprintf("%s",col_text(q,1));*source=sqlite3_mprintf("%s",src);*question=asked;
  if(!*id||!*entry||!*source)goto done;
  *uncertainty=sqlite3_column_double(q,4);*importance=sqlite3_column_double(q,5);ok=1;goto done;
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_finalize(r);minimus_fp_free(fp);if(ok&&mn_ep_admission_enabled())ok=mn_ep_outcome_gap(db,world,id,entry,source,question,uncertainty,importance);return ok;
}
static int mn_ep_prepare(sqlite3 *db,const Boundary *b,sqlite3_int64 wake,const char *query,char **expanded,char **audit){
 sqlite3_stmt *q=NULL;char *policy=NULL,*id=NULL,*entry=NULL,*source=NULL,*question=NULL;MnEpDecision d;
 double u=0.,importance=0.,curiosity=.5,fatigue=.5,explore,persist;int cooldown,ok=0;const char *v;
 if(!b->world||!*b->world||!co_policy_core_mode(db,b,(const unsigned char*)"",0,&policy,1,0))goto done;
 if(!mn_ep_gap(db,b->world,&id,&entry,&source,&question,&u,&importance))goto done;
 /* Missing need rows use the neutral default. Reject malformed present
  * values before SQLite can turn text, booleans or arrays into scores. */
 if(sqlite3_prepare_v2(db,"SELECT coalesce((SELECT json_extract(val,'$.felt') FROM co_policy_state WHERE family='needs' AND k='curiosity'),0.5),coalesce((SELECT json_extract(val,'$.felt') FROM co_policy_state WHERE family='needs' AND k='fatigue'),0.5),json_extract(?1,'$.action_scores.explore'),json_extract(?1,'$.action_scores.persist'),EXISTS(SELECT 1 FROM main.policy_decisions WHERE trigger='situated-context' AND tick<=?2 AND tick>?2-2 AND json_extract(state_pressure_json,'$.mnemosyne_epistemic.action')='recall')"
 " WHERE json_type(?1,'$.action_scores.explore') IN ('integer','real')"
 " AND json_type(?1,'$.action_scores.persist') IN ('integer','real')"
 " AND NOT EXISTS(SELECT 1 FROM co_policy_state WHERE family='needs' AND k IN ('curiosity','fatigue')"
 " AND coalesce(json_type(val,'$.felt'),'missing') NOT IN ('integer','real'))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,policy)||!INT(2,wake)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_type(q,2)==SQLITE_NULL||sqlite3_column_type(q,3)==SQLITE_NULL)goto done;
 curiosity=sqlite3_column_double(q,0);fatigue=sqlite3_column_double(q,1);explore=sqlite3_column_double(q,2);persist=sqlite3_column_double(q,3);cooldown=sqlite3_column_int(q,4);
 sqlite3_finalize(q);q=NULL;
 if(!mn_ep_decide(id!=NULL,u,importance,curiosity,fatigue,explore,persist,.12,cooldown,&d))goto done;
 if(d.action==MN_EP_RECALL){*expanded=sqlite3_mprintf("%s %s",query,question);if(!*expanded)goto done;}
 if(sqlite3_prepare_v2(db,"SELECT json_object('version','native-epistemic-donor-v1','action',?1,'candidate_gap_id',?2,'source_state_entry',?3,'source',?4,'pressure',?5,'curiosity',?6,'fatigue',?7,'cooldown',?8,'raw_scores',json_object('continue',?9,'ask',?10,'defer',?11,'recall',?12),'motor_authority',json('false'))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mn_ep_actions[d.action])||sqlite3_bind_text(q,2,id,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(q,3,entry,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(q,4,source,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_double(q,5,d.pressure)!=SQLITE_OK||sqlite3_bind_double(q,6,d.curiosity)!=SQLITE_OK||sqlite3_bind_double(q,7,d.fatigue)!=SQLITE_OK||!INT(8,cooldown)||sqlite3_bind_double(q,9,d.raw[0])!=SQLITE_OK||sqlite3_bind_double(q,10,d.raw[1])!=SQLITE_OK||sqlite3_bind_double(q,11,d.raw[2])!=SQLITE_OK||sqlite3_bind_double(q,12,d.raw[3])!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(*audit=sqlite3_mprintf("%s",v)))goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(policy);sqlite3_free(id);sqlite3_free(entry);sqlite3_free(source);sqlite3_free(question);return ok;
}
#endif
