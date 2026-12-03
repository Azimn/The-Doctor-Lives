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
static int co_event_concern(sqlite3 *db,sqlite3_int64 tick,const unsigned char *text,size_t n,const double *a,const char *evt,const char *source,const HearingTime *stamp,int *changed){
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
  if(sqlite3_prepare_v2(db,"INSERT INTO main.concerns(id,created_tick,updated_tick,description,status,importance,uncertainty,actor,source) VALUES(?1,?2,?2,?3,'open',?4,?5,NULL,?6)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id)||!INT(2,tick)||!TEXT(3,description)||sqlite3_bind_double(q,4,fmin(1.,.45+.2*pressure))!=SQLITE_OK||sqlite3_bind_double(q,5,fmin(1.,.35+.25*fabs(a[0])))!=SQLITE_OK||!TEXT(6,source)||sqlite3_step(q)!=SQLITE_DONE)goto done;
  transition="opened";cause="concern_opened";
 }
 sqlite3_finalize(q);q=NULL;
 if(transition){
  snprintf(ceid,sizeof ceid,"concern_event_%.32s",digest);
  if(sqlite3_prepare_v2(db,"INSERT INTO main.concern_events(id,concern_id,tick,created_at,transition,outcome,actor,source) VALUES(?1,?2,?3,?4,?5,?6,NULL,?7)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,ceid)||!TEXT(2,id)||!INT(3,tick)||!TEXT(4,stamp->utc)||!TEXT(5,transition)||!TEXT(6,description)||!TEXT(7,source)||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
 }
 if(!co_concern_line(db,id,tick,cause))goto done;
 *changed=1;ok=1;
 done:sqlite3_finalize(q);sqlite3_free(id);sqlite3_free(description);return ok;
}
static int co_event_cognition(sqlite3 *db,Current *c,sqlite3_int64 tick,const unsigned char *text,size_t n,const double *a,const char *evt,const char *source,const HearingTime *stamp,char **projection,int *changed,int *thought){
 Boundary mid={0};sqlite3_stmt *q=NULL;char hash[65],rounded[64],*query=NULL;sqlite3_int64 rev;int ok=0;
 double pressure=fabs(a[0])+fabs(a[1])+fmax(a[8],0.)+fmax(a[5],0.)+fmax(a[3]-a[4],0.),fatigue;
 *thought=0;
 if(!co_event_concern(db,tick,text,n,a,evt,source,stamp,changed))goto done;
 rt_fault("sensory-concern");
 if(!co_quiet_boundary(db,&mid)||!valid_int(mid.rev,&rev))goto done;
 if(sqlite3_prepare_v2(db,"SELECT felt,EXISTS(SELECT 1 FROM main.concerns WHERE status='open') FROM main.needs WHERE key='fatigue'",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 snprintf(rounded,sizeof rounded,"%.15f",sqlite3_column_double(q,0));fatigue=strtod(rounded,NULL);
 *thought=a[8]>=.8||pressure>=(fabs(fatigue-.5)>.15?1.35:1.)||sqlite3_column_int(q,1);
 sqlite3_finalize(q);q=NULL;
 if(*thought){
  if(!(query=sqlite3_mprintf("%.*s",(int)n,text)))goto done;
  hex_digest((const unsigned char*)evt,strlen(evt),hash);
  if(!co_context_think(db,c,tick,rev,query,"event",hash,stamp,projection))goto done;
  rt_fault("sensory-event-thought");
 }else if(!co_neutral_policy(db,&mid,text,n,projection))goto done;
 ok=1;
 done:sqlite3_finalize(q);release_boundary(&mid);sqlite3_free(query);return ok;
}
#endif
