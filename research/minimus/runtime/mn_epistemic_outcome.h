/* Source-grounded expectation/outcome uncertainty. This is a native analogue
 * of the original Sensus conflict admission, not a claim that a failed action
 * is a same-scene multichannel sensory contradiction. No world fact, motor
 * command, target memory, or synthetic uncertainty stimulus is created. */
#ifndef MINIMUS_MN_EPISTEMIC_OUTCOME_H
#define MINIMUS_MN_EPISTEMIC_OUTCOME_H
#include "certified_tower_experience.h"
static int co_concern_line(sqlite3 *,const char *,sqlite3_int64,const char *);
static int mn_ep_admission_enabled(void){return mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_CONCERN_ADMISSION");}
#define MN_EP_OUTCOME_ACTOR "NATIVE_OUTCOME"
typedef struct {
 char *pid,*operation,*memory,*source,*origin,*origin_text,*description;
 sqlite3_int64 tick;
 int success;
} MnEpOutcome;
static void mn_ep_outcome_free(MnEpOutcome *x){
 sqlite3_free(x->pid);sqlite3_free(x->operation);sqlite3_free(x->memory);sqlite3_free(x->source);
 sqlite3_free(x->origin);sqlite3_free(x->origin_text);sqlite3_free(x->description);memset(x,0,sizeof *x);
}
static int mn_ep_source_receipt(sqlite3 *db,const char *source){
 sqlite3_stmt *q=NULL;char request[71];int rc=-1;
 if(sensory_request(source,request)&&sqlite3_prepare_v2(db,"SELECT 1 FROM main.minimus_native_requests WHERE id=?1",-1,&q,NULL)==SQLITE_OK&&TEXT(1,request)){
  int step=sqlite3_step(q);if(step==SQLITE_DONE)rc=0;else if(step==SQLITE_ROW)rc=1;
 }
 sqlite3_finalize(q);return rc;
}
/* Reuse the existing verified terminal stream. Also require both allowed
 * memories, a specific owned origin (including movement), matching event
 * bytes, and committed acquisition receipts. Missing scope is no evidence. */
static int mn_ep_terminal(sqlite3 *db,const char *epoch,sqlite3_int64 wake,const char *required,MnEpOutcome *out){
 sqlite3_stmt *q=NULL,*v=NULL;TxEpisode e;char *prefix=sqlite3_mprintf("virtual-world:small-tower:%s:",epoch);int rc,ok=0;
 if(!prefix||!co_tx_query(db,&q,prefix,wake))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *pid=col_text(q,10),*src,*origin_src;int sr,orr,step;
  if(!co_tx_episode(q,"",&e))goto done;
  if(!e.valid||!pid||(required&&strcmp(required,pid))||sqlite3_column_int64(q,9)>=wake)continue;
  if(sqlite3_prepare_v2(db,
   "SELECT m.source,origin.id,origin.source,origin.text,c.description FROM main.policy_decisions p "
   "JOIN main.commitments c ON c.source='telos:native:tower:'||p.id "
   "JOIN main.memories m ON m.id=?2 JOIN temp.rt10_allowed a ON a.id=m.id "
   "JOIN main.memories origin ON origin.id=json_extract(p.state_pressure_json,'$.observation_memory_id') "
   "JOIN temp.rt10_allowed oa ON oa.id=origin.id JOIN temp.rt10_memory_owned oo ON oo.id=origin.id "
   "JOIN main.events oe ON oe.id=origin.source_event_id "
   "WHERE p.id=?1 AND p.trigger='native_situated_source_choice' AND p.selected_action=?3 "
   "AND origin.active=1 AND origin.external=0 AND origin.evidence_class='lived_runtime_memory' AND origin.kind='virtual_world_observation' "
   "AND oe.external=0 AND oe.evidence_class=origin.evidence_class AND oe.kind=origin.kind AND oe.source=origin.source "
   "AND oe.tick=origin.created_tick AND json_extract(oe.payload_json,'$.text')=origin.text "
   "AND origin.created_tick=p.tick AND p.tick<m.created_tick AND substr(origin.source,1,length(?4)+12)=?4||'observation:' "
   "AND json_extract(p.state_pressure_json,'$.offer_appraisals.'||p.selected_action||'.text')='I could '||c.description||'.'",
   -1,&v,NULL)!=SQLITE_OK||sqlite3_bind_text(v,1,pid,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(v,2,e.memory,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(v,3,e.action,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(v,4,prefix,-1,SQLITE_TRANSIENT)!=SQLITE_OK)goto done;
  step=sqlite3_step(v);if(step==SQLITE_DONE){sqlite3_finalize(v);v=NULL;continue;}if(step!=SQLITE_ROW)goto done;
  src=col_text(v,0);origin_src=col_text(v,2);
  if(!src||!origin_src||(sr=mn_ep_source_receipt(db,src))<0||(orr=mn_ep_source_receipt(db,origin_src))<0)goto done;
  if(sr&&orr){
   mn_ep_outcome_free(out);
   out->pid=sqlite3_mprintf("%s",pid);out->operation=sqlite3_mprintf("%s",e.action);out->memory=sqlite3_mprintf("%s",e.memory);
   out->source=sqlite3_mprintf("%s",src);out->origin=sqlite3_mprintf("%s",col_text(v,1));
   out->origin_text=sqlite3_mprintf("%s",col_text(v,3));out->description=sqlite3_mprintf("whether I can %s",col_text(v,4));
   out->tick=sqlite3_column_int64(q,9);out->success=e.success;
   if(!out->pid||!out->operation||!out->memory||!out->source||!out->origin||!out->origin_text||!out->description)goto done;
  }
  sqlite3_finalize(v);v=NULL;
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(v);sqlite3_finalize(q);sqlite3_free(prefix);if(!ok)mn_ep_outcome_free(out);return ok;
}
static void mn_ep_outcome_id(const char *pid,char id[54]){
 char hash[65];hex_digest((const unsigned char*)pid,strlen(pid),hash);snprintf(id,54,"epistemic_gap_%.32s",hash);
}
/* One new or resolved concern per situated opportunity. Reuse the sealed
 * concerns table/state_line and original conflict donor .95/.95 inputs.
 * No concern is opened for success, a generic observation or an absent source. */
static int mn_ep_admit_outcome(sqlite3 *db,const char *epoch,sqlite3_int64 wake,const HearingTime *stamp,int *changed){
 MnEpOutcome e={0},old={0};sqlite3_stmt *q=NULL;char id[54],event[72],*resolved=NULL;const char *pid;int rc,ok=0;
 *changed=0;
 if(!mn_ep_admission_enabled())return 1;
 if(!co_prior_state(db,"concerns","id")||!mn_ep_terminal(db,epoch,wake,NULL,&e))goto done;
 if(!e.pid){ok=1;goto done;}
 mn_ep_outcome_id(e.pid,id);
 if(!e.success){
  if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.concerns WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id))goto done;
  rc=sqlite3_step(q);if(rc==SQLITE_ROW){ok=1;goto done;}if(rc!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_prepare_v2(db,"INSERT INTO main.concerns(id,created_tick,updated_tick,description,status,importance,uncertainty,actor,source) VALUES(?1,?2,?2,?3,'open',.95,.95,?4,?5)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id)||!INT(2,wake)||!TEXT(3,e.description)||!TEXT(4,MN_EP_OUTCOME_ACTOR)||!TEXT(5,e.source)||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
  snprintf(event,sizeof event,"%s_open",id);
  if(sqlite3_prepare_v2(db,"INSERT INTO main.concern_events(id,concern_id,tick,created_at,transition,outcome,actor,source) VALUES(?1,?2,?3,?4,'opened',json_object('schema','minimus.verified-outcome-gap.v1','policy_id',?5,'operation',?6,'origin_memory_id',?7,'failure_memory_id',?8,'failure_tick',?9,'resolution',NULL),?10,?11)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,event)||!TEXT(2,id)||!INT(3,wake)||!TEXT(4,stamp->utc)||!TEXT(5,e.pid)||!TEXT(6,e.operation)||!TEXT(7,e.origin)||!TEXT(8,e.memory)||!INT(9,e.tick)||!TEXT(10,MN_EP_OUTCOME_ACTOR)||!TEXT(11,e.source)||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
  if(!co_concern_line(db,id,wake,"verified_outcome_gap_opened"))goto done;
  *changed=1;ok=1;goto done;
 }
 /* Successful completion only resolves uncertainty about feasibility of
  * the same specific operation in the same original room. It does not
  * establish the causal explanation for the earlier failure. */
 if(sqlite3_prepare_v2(db,"SELECT c.id,json_extract(ce.outcome,'$.policy_id') FROM main.concerns c JOIN main.concern_events ce ON ce.concern_id=c.id AND ce.transition='opened' WHERE c.status='open' AND c.actor=?1 AND json_valid(ce.outcome) AND json_extract(ce.outcome,'$.schema')='minimus.verified-outcome-gap.v1' AND json_extract(ce.outcome,'$.operation')=?2 ORDER BY c.created_tick,c.id",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,MN_EP_OUTCOME_ACTOR)||!TEXT(2,e.operation))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  pid=col_text(q,1);if(!pid||!mn_ep_terminal(db,epoch,wake,pid,&old))goto done;
  if(old.pid&&!old.success&&old.tick<e.tick&&tx_same_room(old.origin_text,e.origin_text)){
   resolved=sqlite3_mprintf("%s",col_text(q,0));if(!resolved)goto done;break;
  }
  mn_ep_outcome_free(&old);
 }
 if(rc!=SQLITE_ROW&&rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!resolved){ok=1;goto done;}
 if(sqlite3_prepare_v2(db,"UPDATE main.concerns SET status='resolved',resolved_tick=?1,updated_tick=?1,resolution='I later completed the intended activity.' WHERE id=?2 AND status='open'",-1,&q,NULL)!=SQLITE_OK||!INT(1,wake)||!TEXT(2,resolved)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 snprintf(event,sizeof event,"%s_resolved",resolved);
 if(sqlite3_prepare_v2(db,"INSERT INTO main.concern_events(id,concern_id,tick,created_at,transition,outcome,actor,source) VALUES(?1,?2,?3,?4,'resolved',json_object('schema','minimus.verified-outcome-gap-resolution.v1','policy_id',?5,'memory_id',?6),?7,?8)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,event)||!TEXT(2,resolved)||!INT(3,wake)||!TEXT(4,stamp->utc)||!TEXT(5,e.pid)||!TEXT(6,e.memory)||!TEXT(7,MN_EP_OUTCOME_ACTOR)||!TEXT(8,e.source)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_concern_line(db,resolved,wake,"verified_outcome_gap_resolved"))goto done;
 *changed=1;ok=1;
 done:sqlite3_finalize(q);sqlite3_free(resolved);mn_ep_outcome_free(&e);mn_ep_outcome_free(&old);return ok;
}
/* Revalidate the sealed concern against the original two source receipts
 * before its pressure can reach the unmodified donor. */
static int mn_ep_outcome_gap(sqlite3 *db,const char *world,char **id,char **entry,char **source,char **question,double *u,double *importance){
 sqlite3_stmt *q=NULL;MnEpOutcome e={0};char *epoch=NULL,*asked=NULL;char expected[54];const char *v;sqlite3_int64 wake;void *fp=minimus_fp_new();int ok=0,rc;
 if(!fp||sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.epoch'),CAST((SELECT value FROM main.meta WHERE key='tick') AS INTEGER)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,world)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(epoch=sqlite3_mprintf("%s",v)))goto done;
 wake=sqlite3_column_int64(q,1);sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT s.k,s.entry,json_extract(s.val,'$.source'),json_extract(s.val,'$.description'),json_extract(ce.outcome,'$.policy_id'),json_extract(ce.outcome,'$.operation'),json_extract(ce.outcome,'$.origin_memory_id'),json_extract(ce.outcome,'$.failure_memory_id'),json_extract(ce.outcome,'$.failure_tick') FROM temp.co_policy_state s JOIN main.concern_events ce ON ce.concern_id=s.k AND ce.transition='opened' WHERE s.family='concerns' AND json_extract(s.val,'$.actor')='NATIVE_OUTCOME' AND json_extract(s.val,'$.status')='open' AND json_extract(s.val,'$.importance')=.95 AND json_extract(s.val,'$.uncertainty')=.95 AND ce.actor='NATIVE_OUTCOME' AND ce.source=json_extract(s.val,'$.source') AND json_valid(ce.outcome) AND json_extract(ce.outcome,'$.schema')='minimus.verified-outcome-gap.v1' ORDER BY s.k",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  v=col_text(q,4);if(!v||!mn_ep_terminal(db,epoch,wake,v,&e))goto done;
  if(e.pid&&!e.success){
   mn_ep_outcome_id(e.pid,expected);
   if(eq(q,0,expected)&&eq(q,2,e.source)&&eq(q,3,e.description)&&eq(q,5,e.operation)&&eq(q,6,e.origin)&&eq(q,7,e.memory)&&sqlite3_column_int64(q,8)==e.tick&&(!*id||.95*.95>(*u)*(*importance)||(.95*.95==(*u)*(*importance)&&strcmp(expected,*id)<0))){
    asked=sqlite3_mprintf("I ask myself: What do I remember about my attempt to %s?",e.description+14);
    if(!asked||minimus_fp_subject_v2(fp,(const unsigned char*)asked,strlen(asked),0)!=1)goto done;
    sqlite3_free(*id);sqlite3_free(*entry);sqlite3_free(*source);sqlite3_free(*question);
    *id=sqlite3_mprintf("%s",expected);*entry=sqlite3_mprintf("%s",col_text(q,1));*source=sqlite3_mprintf("%s",e.source);*question=asked;asked=NULL;*u=.95;*importance=.95;
    if(!*id||!*entry||!*source)goto done;
   }
  }
  mn_ep_outcome_free(&e);
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_free(epoch);sqlite3_free(asked);mn_ep_outcome_free(&e);minimus_fp_free(fp);return ok;
}
#endif
