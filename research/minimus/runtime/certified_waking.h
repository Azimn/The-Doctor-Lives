/* Certified quiet lifecycle: verify protected prior state, mutate actual
 * needs through the existing native kernel, and admit felt state atomically.
 * No new brain, world authority, or general certified mutation path. */
#ifndef MINIMUS_CERTIFIED_WAKING_H
#define MINIMUS_CERTIFIED_WAKING_H
static int co_prior_state(sqlite3 *db,const char *family,const char *key_column){
 sqlite3_stmt *q=NULL,*v=NULL;char *sql=NULL,hash[65],*marker=NULL;int rc,ok=0,key_index=-1,i;sqlite3_int64 expected=0,actual=0;SDHash digest;
 if(sqlite3_get_autocommit(db)||get(db,"ipseity:owned-state-initialized:v1",&marker)||!marker||!*marker||!sd_domain())goto done;
 if(sqlite3_prepare_v2(db,"SELECT count(DISTINCT json_extract(i.value,'$.state.key')) FROM main.meta m,json_each(m.value,'$.content') i WHERE substr(m.key,1,length('ipseity:tower-history:'))='ipseity:tower-history:' AND json_extract(m.value,'$.phase')='state_line' AND json_extract(i.value,'$.state.family')=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,family)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 expected=sqlite3_column_int64(q,0);sqlite3_finalize(q);q=NULL;
 sql=sqlite3_mprintf("SELECT * FROM main.\"%w\" ORDER BY \"%w\"",family,key_column);
 if(!sql||sqlite3_prepare_v2(db,sql,-1,&q,NULL)!=SQLITE_OK)goto done;
 for(i=0;i<sqlite3_column_count(q);i++)if(!strcmp(sqlite3_column_name(q,i),key_column))key_index=i;
 if(key_index<0||sqlite3_prepare_v2(db,"SELECT json_extract(i.value,'$.state.row_sha256') FROM main.meta m,json_each(m.value,'$.content') i WHERE substr(m.key,1,length('ipseity:tower-history:'))='ipseity:tower-history:' AND json_extract(m.value,'$.phase')='state_line' AND json_extract(i.value,'$.state.family')=?1 AND json_extract(i.value,'$.state.key')=?2 ORDER BY json_extract(m.value,'$.sequence') DESC,CAST(i.key AS INTEGER) DESC LIMIT 1",-1,&v,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *key=col_text(q,key_index),*finger;
  if(!key||actual==LLONG_MAX)goto done;
  sd_init(&digest);if(!co_row(&digest,q))goto done;sd_final(&digest,hash);
  if(sqlite3_bind_text(v,1,family,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(v,2,key,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(v)!=SQLITE_ROW||!(finger=col_text(v,0))||strcmp(finger,hash)||sqlite3_reset(v)!=SQLITE_OK)goto done;
  actual++;
 }
 ok=rc==SQLITE_DONE&&actual==expected;
 done:sqlite3_finalize(v);sqlite3_finalize(q);sqlite3_free(sql);sqlite3_free(marker);return ok;
}
static int co_quiet_boundary(sqlite3 *db,Boundary *b){
 sqlite3_stmt *q=NULL;void *fp=NULL;sqlite3_int64 a,c,lines=0;int ok=0,required=0;
 if(sqlite3_get_autocommit(db)||legacy_ownership_format(db)||!(fp=minimus_fp_new())||!co_history_check(db,fp,&b->count,&lines))goto done;
 /* Require a completed original preawakening import and actual subject binding.
  * This command continues only a trusted, already developed certified source. */
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM main.meta WHERE key IN ('small-tower:world-binding-v1','ipseity:laboratory-ownership-required:v1')) AND EXISTS(SELECT 1 FROM main.meta a JOIN main.meta b ON a.value=b.value WHERE a.key='ipseity:preawakening-admissions:v1' AND b.key='canonical_evidence_manifest_fingerprint' AND length(a.value)>0)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 required=sqlite3_column_int(q,0);sqlite3_finalize(q);q=NULL;
 if(!required||!co_prior_state(db,"needs","key")||!co_prior_state(db,"relationships","peer_id")||!co_prior_state(db,"concerns","id"))goto done;
 if(get(db,"tick",&b->wake)||get(db,"state_version",&b->rev)||get(db,HEAD,&b->head)||get(db,"small-tower:world-binding-v1",&b->world)||!b->wake||!b->rev||!b->head||!valid_int(b->wake,&a)||!valid_int(b->rev,&c))goto done;
 if(!b->world)b->world=sqlite3_mprintf("");
 ok=b->world!=NULL;
 done:sqlite3_finalize(q);minimus_fp_free(fp);return ok;
}
static const char *co_need_text(const char *key,double f){
 double distance=fabs(f-.5);int high=f>.5,strong=distance>.15;
 if(distance<=.05)return NULL;
 if(!strcmp(key,"fatigue"))return high?(strong?"I feel exhausted and in need of rest.":"I feel tired."):"I feel unusually alert and full of energy.";
 if(!strcmp(key,"affiliation"))return high?(strong?"I strongly want some human closeness.":"I want some company."):"I feel content with some distance from other people right now.";
 if(!strcmp(key,"competence"))return high?(strong?"I feel driven to prove that I can handle this.":"I want to feel capable here."):"I do not feel much need to prove myself right now.";
 if(!strcmp(key,"autonomy"))return high?(strong?"I need room to choose my own course.":"I want some room to choose for myself."):"I feel little urge to assert my independence right now.";
 if(!strcmp(key,"curiosity"))return high?(strong?"My curiosity is pulling hard at me.":"I feel curious about what comes next."):"My curiosity feels quiet right now.";
 if(!strcmp(key,"continuity"))return high?(strong?"I feel a strong need to hold onto the thread of who I have been.":"I want to keep hold of the thread connecting one moment to the next."):"I feel less anchored in my own continuity than I would like.";
 return NULL;
}
static void co_state_key(char key[sizeof PREFIX+44]){
 unsigned char bytes[16];size_t i,n=strlen(PREFIX "state-line_");const char *hex="0123456789abcdef";
 sqlite3_randomness(16,bytes);bytes[6]=(unsigned char)((bytes[6]&15)|64);bytes[8]=(unsigned char)((bytes[8]&63)|128);
 memcpy(key,PREFIX "state-line_",n);
 for(i=0;i<16;i++){key[n+2*i]=hex[bytes[i]>>4];key[n+2*i+1]=hex[bytes[i]&15];}
 key[n+32]=0;
}
/* Build the exact certified v2 envelope using the existing atomic append
 * primitive. Only a trusted native state mutation supplies this content. */
static int co_append_entry(sqlite3 *db,const char *key,const char *phase,const char *content,const char *binding,sqlite3_int64 tick){
 sqlite3_stmt *q=NULL;char hash[65],*head=NULL,*payload=NULL,*entry=NULL,*next=NULL;const char *v;int ok=0;
 if(get(db,HEAD,&head)||!head||sqlite3_get_autocommit(db))goto done;
 if(sqlite3_prepare_v2(db,"SELECT CASE WHEN ?6 IS NULL THEN json_object('content',json(?1),'form_version',2,'key',?2,'phase',?5,'previous_sha256',json_extract(?3,'$.sha256'),'sequence',json_extract(?3,'$.sequence')+1,'subject','pretorius','tick',?4) ELSE json_object('content',json(?1),'form_version',2,'key',?2,'memory_binding',json(?6),'phase',?5,'previous_sha256',json_extract(?3,'$.sha256'),'sequence',json_extract(?3,'$.sequence')+1,'subject','pretorius','tick',?4) END",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,content)||!TEXT(2,key)||!TEXT(3,head)||!INT(4,tick)||!TEXT(5,phase)||sqlite3_bind_text(q,6,binding,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(payload=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;hex_digest((const unsigned char*)payload,strlen(payload),hash);
 if(sqlite3_prepare_v2(db,"SELECT CASE WHEN json_type(?1,'$.memory_binding') IS NULL THEN json_object('content',json_extract(?1,'$.content'),'form_version',2,'key',json_extract(?1,'$.key'),'phase',json_extract(?1,'$.phase'),'previous_sha256',json_extract(?1,'$.previous_sha256'),'sequence',json_extract(?1,'$.sequence'),'sha256',?2,'subject','pretorius','tick',json_extract(?1,'$.tick')) ELSE json_object('content',json_extract(?1,'$.content'),'form_version',2,'key',json_extract(?1,'$.key'),'memory_binding',json_extract(?1,'$.memory_binding'),'phase',json_extract(?1,'$.phase'),'previous_sha256',json_extract(?1,'$.previous_sha256'),'sequence',json_extract(?1,'$.sequence'),'sha256',?2,'subject','pretorius','tick',json_extract(?1,'$.tick')) END,json_object('sequence',json_extract(?1,'$.sequence'),'sha256',?2)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,payload)||!TEXT(2,hash)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(entry=sqlite3_mprintf("%s",v))||!(v=col_text(q,1))||!(next=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT minimus_ipseity_append(?1,?2,?3,?4,?5)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||!TEXT(2,entry)||!TEXT(3,payload)||!TEXT(4,head)||!TEXT(5,next)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0)!=1)goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(head);sqlite3_free(payload);sqlite3_free(entry);sqlite3_free(next);return ok;
}
static int co_update_needs(sqlite3 *db,sqlite3_int64 tick,int ingress,const double *appraisal){
 sqlite3_stmt *q=NULL;sqlite3_str *content=NULL;void *fp=NULL;char *json=NULL,*fallback=NULL,rounded[64],number[64],hash[65];int rc,ok=0,first=1;SDHash digest;
 if(!co_prior_state(db,"needs","key")||!native_update_needs_core(db,tick,ingress,appraisal)||!(fp=minimus_fp_new())||sqlite3_prepare_v2(db,"SELECT * FROM main.needs ORDER BY key",-1,&q,NULL)!=SQLITE_OK)goto done;
 content=sqlite3_str_new(db);sqlite3_str_appendchar(content,1,'[');
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *key=col_text(q,0),*line;double f=sqlite3_column_double(q,2);int n;
  if(!key||!*key||strspn(key,"abcdefghijklmnopqrstuvwxyz_")!=strlen(key)||!isfinite(f)||f<0||f>1)goto done;
  n=snprintf(rounded,sizeof rounded,"%.15f",f);if(n<1||(size_t)n>=sizeof rounded)goto done;
  f=strtod(rounded,NULL);if(!sd_double(f,number))goto done;
  line=co_need_text(key,f);
  if(!line){fallback=sqlite3_mprintf("I feel settled in my %s.",key);if(!fallback)goto done;line=fallback;}
  if(minimus_fp_subject_v2(fp,(const unsigned char*)line,strlen(line),0)!=1)goto done;
  sd_init(&digest);if(!co_row(&digest,q))goto done;sd_final(&digest,hash);
  if(!first)sqlite3_str_appendchar(content,1,',');
  first=0;
  sqlite3_str_appendf(content,"{\"attribution\":\"self_observed\",\"external\":false,\"mode\":\"state_report\",\"organ\":\"%s\",\"source_refs\":[],\"state\":{\"cause\":\"%s\",\"family\":\"needs\",\"key\":\"%s\",\"row_sha256\":\"%s\",\"tick\":%lld,\"values\":{\"felt\":%s,\"key\":\"%s\"}},\"text\":",!strcmp(key,"fatigue")?"Corpus":"Affectus",ingress?"ingress_needs":"heartbeat_relaxation",key,hash,(long long)tick,number,key);
  if(!hearing_json_text(content,(const unsigned char*)line,strlen(line)))goto done;
  sqlite3_str_appendchar(content,1,'}');sqlite3_free(fallback);fallback=NULL;
 }
 if(rc!=SQLITE_DONE||first)goto done;
 sqlite3_finalize(q);q=NULL;sqlite3_str_appendchar(content,1,']');json=sqlite3_str_finish(content);content=NULL;
 {char entry_key[sizeof PREFIX+44];co_state_key(entry_key);if(!json||!co_append_entry(db,entry_key,"state_line",json,NULL,tick))goto done;}
 ok=1;
 done:sqlite3_finalize(q);if(content)sqlite3_free(sqlite3_str_finish(content));sqlite3_free(json);sqlite3_free(fallback);minimus_fp_free(fp);return ok;
}
static int co_relax_needs(sqlite3 *db,sqlite3_int64 tick){return co_update_needs(db,tick,0,NULL);}
static int co_ingress_needs(sqlite3 *db,sqlite3_int64 tick,const double *appraisal){return co_update_needs(db,tick,1,appraisal);}
/* Called exclusively after source authorization and exact acquisition row insertion. */
static int co_sensory_history(sqlite3 *db,const Boundary *b,const unsigned char *text,size_t n,sqlite3_int64 tick,const char *evt,const char *mem){
 sqlite3_stmt *q=NULL;char *key=NULL,*content=NULL,*binding=NULL,*head=NULL,hash[65];const char *v;void *fp=NULL;int ok=0;
 if(!(fp=minimus_fp_new())||minimus_fp_subject_v2(fp,text,n,0)!=1||get(db,HEAD,&head)||!head||strcmp(head,b->head))goto done;
 key=sqlite3_mprintf(PREFIX "acquisition:%s",mem);if(!key)goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_array(json_object('attribution',CASE WHEN m.kind='confirmed_written_utterance' THEN 'self_observed' ELSE 'lived' END,'external',json('false'),'mode',CASE WHEN m.kind='confirmed_written_utterance' THEN 'self_perception' ELSE 'percept' END,'organ',CASE WHEN m.kind='confirmed_written_utterance' THEN 'Expression' WHEN substr(m.source,1,length('virtual-world:small-tower:'))='virtual-world:small-tower:' AND instr(m.source,':action:')>0 THEN 'Corpus' ELSE 'Sensus' END,'source_refs',json_array(?1,?2),'text',?3)) FROM main.memories m JOIN main.events e ON e.id=m.source_event_id WHERE m.id=?1 AND e.id=?2 AND m.text=?3 AND (m.kind IN ('observation','social','virtual_world_observation') OR (m.kind='confirmed_written_utterance' AND ((?4=0 AND substr(m.source,1,length('local-emission:tower-conversation:'))='local-emission:tower-conversation:') OR (?4=1 AND substr(m.source,1,length('local-emission:'))='local-emission:' AND substr(m.source,1,length('local-emission:tower-conversation:'))<>'local-emission:tower-conversation:')))) AND m.kind=e.kind AND m.source=e.source AND m.evidence_class='lived_runtime_memory' AND m.evidence_class=e.evidence_class AND m.external=0 AND e.external=0 AND json_extract(e.payload_json,'$.text')=m.text",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mem)||!TEXT(2,evt)||!hearing_text(q,3,text,n)||!INT(4,b->world&&!*b->world)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(content=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_memory_fingerprint(db,mem,hash))goto done;
 binding=sqlite3_mprintf("{\"fingerprint\":\"%s\",\"id\":\"%s\"}",hash,mem);if(!binding)goto done;
 if(sqlite3_prepare_v2(db,"INSERT INTO main.meta(key,value) VALUES('ipseity:memory-plane:v1:'||?1,'{\"diary_fragment\": false, \"plane\": \"owned\"}')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mem)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_append_entry(db,key,"acquisition",content,binding,tick))goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(key);sqlite3_free(content);sqlite3_free(binding);sqlite3_free(head);minimus_fp_free(fp);return ok;
}
/* Source custody digest is a verification receipt, not a signature or a
 * grant to mutate an arbitrary original. The caller pins a frozen original
 * database and corresponding original-derived MINP image out of band. */
static int co_quiet_source_digest(const char *path){
 sqlite3 *db=NULL;Boundary b={0};char hash[65];int ok=0;
 if(sqlite3_open_v2(path,&db,SQLITE_OPEN_READONLY,NULL)!=SQLITE_OK||!EXEC("BEGIN")||!co_quiet_boundary(db,&b)||!custody_digest(db,hash)||!EXEC("COMMIT"))goto done;
 printf("{\"scope\":\"certified_quiet_source_preflight\",\"custody_sha256\":\"%s\",\"admission_authority\":false}\n",hash);ok=1;
 done:release_boundary(&b);if(db){if(!sqlite3_get_autocommit(db))sqlite3_exec(db,"ROLLBACK",NULL,NULL,NULL);sqlite3_close(db);}return ok;
}
#endif
