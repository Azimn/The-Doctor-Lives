/* RT-N11: real, source-owned no-query waking thought. All changes, including
 * rehearsal, retrieval audit, time, policy, thought, history and receipt,
 * share one native cartridge transaction. No world or motor authority. */
static int rt11_space(uint32_t cp){
 return (cp>=9&&cp<=13)||(cp>=28&&cp<=32)||cp==133||cp==160||cp==5760||(cp>=8192&&cp<=8202)||cp==8232||cp==8233||cp==8239||cp==8287||cp==12288;
}
#include "mnemosyne_reconstruction.h"
static char *rt11_render(void *fp,const char *text,const char *cls,const char *cat,int certified){
 size_t i=0,start=0,end=0,n=strlen(text),old;uint32_t cp;const char *prefix="";int seen=0,len;char *joined=NULL,*line=NULL;
 if(n>65536)return NULL;
 while(i<n){old=i;if(!sd_utf8((const unsigned char*)text,n,&i,&cp))return NULL;if(!rt11_space(cp)){if(!seen)start=old;end=i;seen=1;}}
 if(cls&&!strcmp(cls,"canonical_preawakening_memory"))prefix="I carry this as part of my established preawakening history: ";
 else if(cls&&!strcmp(cls,"reconstructed_preawakening_memory"))prefix="I have a reconstructed account of this, not a lived memory: ";
 else if(cls&&!strcmp(cls,"synthesized_preawakening_memory"))prefix="I have a later synthesis of this, not a memory I lived: ";
 else if(cls&&!strcmp(cls,"lived_runtime_memory"))prefix="";
 else if(cat&&!strcmp(cat,"design_material"))prefix="I recognize this as part of the description I was built from, not something I remember happening: ";
 else if(cat&&!strcmp(cat,"reference_only"))prefix="I know this only as reference material, not as something that happened to me: ";
 joined=sqlite3_mprintf("%s%.*s",prefix,(int)(end-start),text+start);if(!joined)return NULL;
 n=strlen(joined);if(certified){if(minimus_fp_subject_v2(fp,(const unsigned char*)joined,n,0)==1)return joined;sqlite3_free(joined);return NULL;}
 line=sqlite3_malloc64(n+256);if(!line)goto done;
 len=minimus_fp_project(fp,(const unsigned char*)joined,n,(unsigned char*)line,n+255,0);
 if(len<0){sqlite3_free(line);line=NULL;goto done;}line[len]=0;
 done:sqlite3_free(joined);return line;
}
static char *rt11_thought(sqlite3 *db,const char *selection,int certified){
 sqlite3_stmt *q=NULL;void *fp=minimus_fp_new();char *lead=NULL,*second=NULL,*recall=NULL,*text=NULL,*line,*combined;int rc,n=0;
 if(!fp||sqlite3_prepare_v2(db,"SELECT CASE WHEN j.key IN (0,1,2,3) AND m.id=json_extract(?1,'$.state_pressure.mnemosyne_p4.memory_id') THEN coalesce(json_extract(?1,'$.state_pressure.mnemosyne_p5.finalized_text'),json_extract(?1,'$.state_pressure.mnemosyne_p4.candidate_text')) ELSE coalesce((SELECT body FROM mn_visible WHERE id=m.id),m.text) END,c.autobiographical_class,c.material_category,coalesce(m.id=json_extract(?1,'$.state_pressure.mnemosyne_p4.memory_id') AND CAST(j.key AS INTEGER)=json_extract(?1,'$.state_pressure.mnemosyne_p4.selected_slot'),0) FROM json_each(?1,'$.selected_record_ids') j JOIN memories m ON m.id=j.value LEFT JOIN memory_classifications c ON c.memory_id=m.id ORDER BY CAST(j.key AS INTEGER)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,selection))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){const char *raw=col_text(q,0);if(!raw||!(line=rt11_render(fp,raw,col_text(q,1),col_text(q,2),certified)))goto done;if(n==0)lead=line;else if(n==1)second=line;else if(sqlite3_column_int(q,3)&&!recall)recall=line;else sqlite3_free(line);n++;}
 if(rc!=SQLITE_DONE||n>4)goto done;
 if(!lead)text=sqlite3_mprintf("I do not feel any particular thought holding my attention right now.");
 else if(second&&strcmp(second,lead))text=sqlite3_mprintf("I keep coming back to this thought: %s Another thought pulls at me too: %s",lead,second);
 else text=sqlite3_mprintf("I keep coming back to this thought: %s",lead);
 if(text&&recall){combined=sqlite3_mprintf("%s I also notice another thought: %s",text,recall);sqlite3_free(text);text=combined;}
 if(text&&(certified?minimus_fp_subject_v2(fp,(const unsigned char*)text,strlen(text),0):minimus_fp_unchanged(fp,(const unsigned char*)text,strlen(text)))!=1){sqlite3_free(text);text=NULL;}
 done:sqlite3_finalize(q);minimus_fp_free(fp);sqlite3_free(lead);sqlite3_free(second);sqlite3_free(recall);return text;
}
static int rt11_audit(sqlite3 *db,const char *id,sqlite3_int64 tick,const char *selection,const char *digest,const char *stamp,int certified,const char *query){
 sqlite3_stmt *q=NULL;int ok=0;
 const char *sql="WITH latest AS (SELECT *,row_number() OVER(PARTITION BY conflict_key ORDER BY created_at DESC,id DESC) rn FROM conflict_resolutions), suppressed AS (SELECT DISTINCT j.value id FROM latest l JOIN memories w ON w.id=l.winner_memory_id AND w.active=1,json_each(l.candidate_memory_ids_json) j WHERE l.rn=1 AND j.value<>l.winner_memory_id), seeds AS (SELECT id FROM rt10_direct WHERE query_hits>0 OR NOT EXISTS(SELECT 1 FROM rt10_query) ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC LIMIT 3), paths AS (SELECT * FROM rt10_paths ORDER BY seed,depth,target,edges) INSERT INTO retrieval_audits(id,tick,query,config_json,direct_memory_ids_json,activated_memory_ids_json,path_contributions_json,ranked_memory_ids_json,state_digest_before,state_digest_after,created_at) SELECT ?1,?2,?7,CASE WHEN ?6 THEN json_set(json_object('decay',0.55,'max_depth',2,'max_bonus',0.28,'activation_seed_memory_ids',json((SELECT json_group_array(id) FROM seeds)),'direct_memory_ids_semantics','pre_spreading_ranked_retrieval','ranked_memory_ids_semantics','post_spreading_ranked_retrieval','signed_inhibition','terminal_negative_pressure','canon_conflict_suppressed_memory_ids',json((SELECT json_group_array(id) FROM (SELECT id FROM suppressed ORDER BY id)))),'$.memory_planes',json((SELECT json_group_array(json_object('memory_id',id,'plane',plane)) FROM (SELECT m.id,CASE WHEN o.id IS NULL THEN 'evidence' ELSE 'owned' END plane FROM main.memories m LEFT JOIN rt10_memory_owned o ON o.id=m.id WHERE m.active=1 ORDER BY m.updated_tick DESC,m.created_tick DESC,m.rowid)))) ELSE json_object('decay',0.55,'max_depth',2,'max_bonus',0.28,'activation_seed_memory_ids',json((SELECT json_group_array(id) FROM seeds)),'direct_memory_ids_semantics','pre_spreading_ranked_retrieval','ranked_memory_ids_semantics','post_spreading_ranked_retrieval','signed_inhibition','terminal_negative_pressure','canon_conflict_suppressed_memory_ids',json((SELECT json_group_array(id) FROM (SELECT id FROM suppressed ORDER BY id)))) END,json_extract(?3,'$.state_pressure.history_retrieval_ids'),json_extract(?3,'$.activated_memory_ids'),(SELECT json_group_array(json_object('seed_memory_id',seed,'target_memory_id',target,'distance',depth,'edge_product',product,'edge_weight',weight,'polarity',CASE WHEN weight<0 THEN 'inhibitory' ELSE 'excitatory' END,'decay',0.55,'contribution',contribution,'node_path',json(nodes),'edge_path',json(edges))) FROM paths),json_extract(?3,'$.ranked_memory_ids'),?4,?4,?5";
 if(sqlite3_prepare_v2(db,sql,-1,&q,NULL)==SQLITE_OK&&TEXT(1,id)&&INT(2,tick)&&TEXT(3,selection)&&TEXT(4,digest)&&TEXT(5,stamp)&&INT(6,certified)&&TEXT(7,query)&&sqlite3_step(q)==SQLITE_DONE)ok=1;
 sqlite3_finalize(q);return ok;
}
/* Recompute from the transaction's live evidence and current lineage before
 * writing anything. A cached projection cannot authorize its own successor. */
static int rt11_validate_recall(sqlite3 *db,const char *selection,const char *text,
                                const char *cue,sqlite3_int64 tick){
 sqlite3_stmt *q=NULL;
 char *base=NULL,*rendered=NULL;
 const char *raw,*canonical;
 int ok=0;
 if(!cue||!text||sqlite3_get_autocommit(db))return 0;
 if(sqlite3_prepare_v2(db,"SELECT json_remove(?1,'$.state_pressure.mnemosyne_p4',"
    "'$.state_pressure.mnemosyne_p5','$.state_pressure.mnemosyne_p6'),json(?1)",
    -1,&q,NULL)!=SQLITE_OK||!TEXT(1,selection)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 raw=col_text(q,0);
 canonical=col_text(q,1);
 if(!raw||!canonical||!(base=sqlite3_mprintf("%s",raw)))goto done;
 if(!mn_project(db,&base,cue,tick,1)||strcmp(base,canonical))goto done;
 rendered=rt11_thought(db,base,1);
 ok=rendered&&!strcmp(rendered,text);
 done:
 sqlite3_free(rendered);
 sqlite3_free(base);
 sqlite3_finalize(q);
 return ok;
}
/* Shared durable thought participant, never opens or commits a second store. */
static int rt11_persist_thought(sqlite3 *db,Current *c,const Boundary *mid,sqlite3_int64 tick,const char *trigger,const char *pid,const char *tid,const char *selection,const char *text,const HearingTime *stamp,int certified,const char *cue,int (*append_entry)(sqlite3*,const char*,const char*,const char*,const char*,sqlite3_int64)){
 sqlite3_stmt *q=NULL;char *key=NULL,*content=NULL;const char *v;int ok=0;
 if(certified&&mn_enabled()&&mn_p5_enabled()&&!rt11_validate_recall(db,selection,text,cue,tick))return 0;
 if(sqlite3_prepare_v2(db,"INSERT INTO policy_decisions(id,tick,created_at,trigger,selected_action,base_action_scores_json,state_pressure_json,action_scores_json,candidate_record_ids_json,selected_record_ids_json,neural_tick,neural_checkpoint_sha256,policy_version) SELECT ?1,?2,?3,?7,json_extract(?4,'$.selected_action'),json_extract(?4,'$.base_action_scores'),"
 "CASE WHEN json_type(?4,'$.state_pressure.mnemosyne_p4')='object' THEN "
 "json_set(json_extract(?4,'$.state_pressure'),'$.recall_bmt_date',date(?3,'+1 hour'),"
 "'$.recall_beat',printf('@%03d',((CAST(strftime('%s',?3,'+1 hour') AS INTEGER)%86400+86400)%86400)*1000/86400)) "
 "ELSE json_extract(?4,'$.state_pressure') END,json_extract(?4,'$.action_scores'),json_extract(?4,'$.candidate_record_ids'),json_extract(?4,'$.selected_record_ids'),?5,?6,'neural-cognitive-policy-v2-state-bridge'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,pid)||!INT(2,tick)||!TEXT(3,stamp->utc)||!TEXT(4,selection)||!INT(5,c->tick)||!TEXT(6,c->hash)||!TEXT(7,trigger)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO thoughts(id,tick,text,trigger,generated_by,source_record_ids_json,action_tendencies_json) SELECT ?1,?2,?3,?6,'neural_policy:'||?4,json_extract(?5,'$.selected_record_ids'),json_extract(?5,'$.action_scores')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,tid)||!INT(2,tick)||!TEXT(3,text)||!TEXT(4,pid)||!TEXT(5,selection)||!TEXT(6,trigger)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"UPDATE memories SET rehearsal_count=rehearsal_count+1,last_rehearsed_tick=?1,updated_tick=?1 WHERE active=1 AND id IN (SELECT value FROM json_each(?2,'$.selected_record_ids')) AND NOT(kind='dream_recollection' AND evidence_class='dreamed_not_lived')",-1,&q,NULL)!=SQLITE_OK||!INT(1,tick)||!TEXT(2,selection)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 key=sqlite3_mprintf(PREFIX "thought:%s",tid);if(!key)goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_array(json_object('attribution','self_observed','external',json('false'),'mode','internal_thought','organ','Noesis','source_refs',json((SELECT json_group_array(value) FROM (SELECT ?1 value,0 ord UNION ALL SELECT ?2,1 UNION ALL SELECT value,CAST(key AS INTEGER)+2 FROM json_each(?3,'$.selected_record_ids') ORDER BY ord))),'text',?4))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,tid)||!TEXT(2,pid)||!TEXT(3,selection)||!TEXT(4,text)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(content=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(certified){if(!mn_history_recollection(db,selection,text,&content)||!append_entry||!append_entry(db,key,"private_thought",content,NULL,tick))goto done;}
 else if(sqlite3_prepare_v2(db,"SELECT minimus_pack_append(?1,'private_thought',?2,?3,?4)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||!TEXT(2,content)||!TEXT(3,mid->head)||!INT(4,tick)||sqlite3_step(q)!=SQLITE_ROW||!col_text(q,0))goto done;
 sqlite3_finalize(q);q=NULL;

 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(key);sqlite3_free(content);return ok;
}
static int rt11_tick_core(sqlite3 *db,Current *c,const Boundary *b,const char *id,sqlite3_int64 expected,int emit,int certified,int (*read_boundary)(sqlite3*,Boundary*),int (*update_needs)(sqlite3*,sqlite3_int64),int (*project_policy)(sqlite3*,const Boundary*,char**),int (*append_entry)(sqlite3*,const char*,const char*,const char*,const char*,sqlite3_int64)){
 sqlite3_stmt *q=NULL;Boundary mid={0},after={0};HearingTime stamp;
 char request[121],intent[160],hash[65],pid[40],tid[41],aid[43],digest[65],check[65];char *selection=NULL,*text=NULL;
 sqlite3_int64 wake,rev,newrev;int rc,ok=0,n,gate;
 if(!request_id(id)||strlen(id)>96||!valid_int(b->wake,&wake)||!valid_int(b->rev,&rev)||expected>=LLONG_MAX-1||rev>=LLONG_MAX-(certified?4:3))goto done;
 n=snprintf(request,sizeof request,"%s:%s",certified?"certified-think-tick":"think-tick",id);if(n<0||(size_t)n>=sizeof request)goto done;
 n=snprintf(intent,sizeof intent,"%s:%s:%lld",certified?"MINIMUS:AS004:think-tick:v1":"MINIMUS:RT-N11:think-tick:v1",id,(long long)expected);if(n<0||(size_t)n>=sizeof intent)goto done;
 hex_digest((const unsigned char*)intent,strlen(intent),hash);
 snprintf(pid,sizeof pid,"policy_%.32s",hash);snprintf(tid,sizeof tid,"thought_%.32s",hash);snprintf(aid,sizeof aid,"retrieval_%.32s",hash);
 if(sqlite3_prepare_v2(db,"SELECT input_sha,prior_tick,final_tick,checkpoint_sha FROM minimus_native_requests WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){
  if(!eq(q,0,hash)||sqlite3_column_int64(q,1)!=sqlite3_column_int64(q,2))goto done;
  sqlite3_finalize(q);q=NULL;
  if(sqlite3_prepare_v2(db,"SELECT 1 FROM thoughts t JOIN policy_decisions p ON t.generated_by='neural_policy:'||p.id JOIN retrieval_audits a ON a.id=?3 WHERE t.id=?1 AND p.id=?2 AND t.tick=?4 AND p.tick=?4 AND a.tick=?4",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,tid)||!TEXT(2,pid)||!TEXT(3,aid)||!INT(4,expected+1)||sqlite3_step(q)!=SQLITE_ROW)goto done;
  sqlite3_finalize(q);q=NULL;if(!EXEC("COMMIT"))goto done;
  if(emit){printf("{\"scope\":\"%s\",\"thought_id\":\"%s\",\"policy_id\":\"%s\",\"retrieval_id\":\"%s\",\"waking_tick\":%lld,\"replayed\":true,\"motor_authority\":false}\n",certified?"certified_waking_deliberation":"native_waking_deliberation",tid,pid,aid,(long long)(expected+1));}
  ok=1;goto done;
 }
 if(rc!=SQLITE_DONE||expected!=wake||c->generation==LLONG_MAX)goto done;
 sqlite3_finalize(q);q=NULL;
 /* This entry point is the complementary branch to quiet heartbeat. */
 gate=waking_gate(db,b,wake+1,certified);
 if((gate!=0&&gate!=2)||sqlite3_extension_init(db,NULL,NULL)!=SQLITE_OK||sqlite3_prepare_v2(db,"SELECT minimus_clock(1)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=wake+1)goto done;
 sqlite3_finalize(q);q=NULL;if(!update_needs(db,wake+1))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE commitments SET status='overdue',updated_tick=?1 WHERE status='open' AND due_tick IS NOT NULL AND due_tick<?1",-1,&q,NULL)!=SQLITE_OK||!INT(1,wake+1)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;rt_fault("think-tick-clock");
 if(!read_boundary(db,&mid)||!minimus_state_digest(db,digest)||!project_policy(db,&mid,&selection)||!minimus_state_digest(db,check)||strcmp(digest,check)||(certified&&!mn_project(db,&selection,"",wake+1,mn_enabled()))||!(text=rt11_thought(db,selection,certified))||!hearing_time(db,&stamp))goto done;
 if(!rt11_audit(db,aid,wake+1,selection,digest,stamp.utc,certified,""))goto done;
 if(!rt11_persist_thought(db,c,&mid,wake+1,gate==2?"spontaneous":"heartbeat",pid,tid,selection,text,&stamp,certified,"",append_entry))goto done;
 if(sqlite3_prepare_v2(db,"SELECT minimus_clock(0)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=rev+3+certified)goto done;
 sqlite3_finalize(q);q=NULL;rt_fault("think-tick-thought");
 if(!read_boundary(db,&after)||!valid_int(after.rev,&newrev)||newrev!=rev+3+certified||after.count!=b->count+1+certified||strcmp(after.wake,mid.wake)||strcmp(after.world,b->world))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE minimus_native_checkpoint SET waking_tick=?1,revision=?2,history_head=?3,generation=?4 WHERE id=1 AND generation=?5 AND neural_tick=?6",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,after.wake)||!TEXT(2,after.rev)||!TEXT(3,after.head)||!INT(4,c->generation+1)||!INT(5,c->generation)||!INT(6,c->tick)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO minimus_native_requests VALUES(?1,?2,?3,?3,?4,?5)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request)||!TEXT(2,hash)||!INT(3,c->tick)||!TEXT(4,c->hash)||!INT(5,c->generation+1)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;if(!custody_write(db,0,NULL))goto done;rt_fault("think-tick-before-commit");if(!EXEC("COMMIT"))goto done;rt_fault("think-tick-after-commit");
 if(emit){printf("{\"scope\":\"%s\",\"thought_id\":\"%s\",\"policy_id\":\"%s\",\"retrieval_id\":\"%s\",\"waking_tick\":%lld,\"replayed\":false,\"motor_authority\":false}\n",certified?"certified_waking_deliberation":"native_waking_deliberation",tid,pid,aid,(long long)(wake+1));}
  ok=1;
 done:sqlite3_finalize(q);release_boundary(&mid);release_boundary(&after);sqlite3_free(selection);sqlite3_free(text);return ok;
}

static int rt11_tick(sqlite3 *db,Current *c,const Boundary *b,const char *id,sqlite3_int64 expected,int emit){return rt11_tick_core(db,c,b,id,expected,emit,0,boundary,relax_needs,bridge_compute,NULL);}
