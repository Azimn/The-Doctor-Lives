/* P5 restricted subjective evidence, ported from source_monitoring.py.
 * Objective class and protected identifiers never enter this arithmetic. */
#ifndef MINIMUS_MNEMOSYNE_SOURCE_H
#define MINIMUS_MNEMOSYNE_SOURCE_H
static const char *const mn_sources[]={"lived","told","read","imagined","inferred","dreamed","unknown"};
static const char *const mn_certainty[]={"low","moderate","high","very_high"};
static int mn_source_score(const double c[16],double s[6],int *source,int *certainty){
 size_t i;int top=0,runner=-1;double margin;
 for(i=0;i<16;i++)if(!isfinite(c[i])||c[i]<0||c[i]>1)return 0;
 s[0]=.16*c[0]+.22*c[1]+.10*c[2]+.08*c[3]+.10*c[4]+.10*c[5]+.08*c[6]+.06*c[7]+.06*c[11]-.12*c[8]-.12*c[9]-.10*c[10]-.08*c[13]-.05*c[12]-.05*c[14]-.12*c[15];
 s[1]=.30*c[12]+.15*c[0]+.12*c[5]+.10*c[7]+.08*c[4]+.08*c[11]+.05*c[10]-.08*c[1]-.04*c[13];
 s[2]=.34*c[13]+.14*c[5]+.10*c[7]+.10*c[4]+.08*c[0]+.08*c[11]+.05*c[9]-.08*c[12]-.08*c[1];
 s[3]=.34*c[8]+.18*c[9]+.10*c[1]+.08*c[0]+.08*c[5]+.06*c[10]-.08*c[2]-.06*c[3];
 s[4]=.40*c[14]+.14*c[4]+.12*c[11]+.08*c[0]+.06*c[5]-.12*c[1];
 s[5]=.46*c[15]+.12*c[1]+.08*c[5]+.08*c[8]-.12*c[2]-.12*c[3]-.06*c[4];
 for(i=0;i<6;i++){s[i]=fmax(0.,fmin(1.,s[i]));if(s[i]>s[top]||(s[i]==s[top]&&strcmp(mn_sources[i],mn_sources[top])>0))top=(int)i;}
 for(i=0;i<6;i++)if((int)i!=top&&(runner<0||s[i]>s[runner]))runner=(int)i;
 margin=s[top]-s[runner];*source=top;*certainty=0;
 if(s[top]<.42||margin<.07||(c[10]>=.75&&margin<.18)){*source=6;return 1;}
 if(s[top]>=.78&&margin>=.24)*certainty=3;
 else if(s[top]>=.64&&margin>=.14)*certainty=2;
 else if(s[top]>=.50&&margin>=.08)*certainty=1;
 return 1;
}
static int mn_switch(const char *name){const char *v=getenv(name);return v&&!strcmp(v,"1");}
static int mn_p5_enabled(void){return mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P5")&&!mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P5_LESION");}
static int mn_p6_enabled(void){return mn_p5_enabled()&&mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6")&&!mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6_LESION");}
int mn_p6_delta(double,double,double,double,int,double*);
int mn_p6_eligibility(const double*,const double*,int,int,int,int,int,int,unsigned*,double*);
int mn_p6_detail(double,double,double,double,double,int,int,int,int,double*);
#include "mn_time.h"
#define MN_DETAIL_MAX 8
typedef struct {sqlite3_int64 version;double quality[3];char hash[65];double detail[MN_DETAIL_MAX][3];int broad,episode_slot,episode_broad;char episode_origin[65];} MnTrace;
/* Typed detail axes: accessibility, temporal confidence, association.
 * Retention and the protected source remain immutable. The caller owns
 * authorization of the three independent context signals. */
static int mn_detail_step(sqlite3 *db,const char *p4,const MnTrace *old,const double context[3],MnTrace *next,char **audit){
 sqlite3_stmt *q=NULL;sqlite3_str *j=NULL;int rc,ok=0,k,axis,cause,seen=0;double v;
 const double floors[]={.05,.20,.20},caps[]={.12,.10,.10};
 *audit=NULL;*next=*old;
 if(sqlite3_prepare_v2(db,"SELECT key,json_extract(value,'$.omission_cause'),json_extract(?1,'$.clock_slot'),json_extract(?1,'$.episode_time.slot'),json_extract(?1,'$.episode_time.allow_generalization'),json_extract(?1,'$.episode_time.origin_sha256'),json_type(?1,'$.episode_time'),json_type(?1,'$.episode_time.slot'),json_type(?1,'$.episode_time.allow_generalization'),json_type(value,'$.omission_cause') FROM json_each(?1,'$.detail_metrics') WHERE json_type(?1,'$.detail_metrics')='array' ORDER BY CAST(key AS INTEGER)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,p4))goto done;
 j=sqlite3_str_new(db);if(!j)goto done;
 for(axis=0;axis<3;axis++)if(!isfinite(context[axis])||context[axis]<0.||context[axis]>1.)goto done;
 sqlite3_str_appendf(j,"{\"context\":[%!.17g,%!.17g,%!.17g],\"details\":[",context[0],context[1],context[2]);
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  /* Check original JSON types and full widths before narrowing. SQLite
   * otherwise coerces booleans, text and oversized integers to valid codes. */
  if(sqlite3_column_int64(q,0)!=seen||seen>=MN_DETAIL_MAX||
     !col_text(q,9)||strcmp(col_text(q,9),"integer")||sqlite3_column_type(q,1)!=SQLITE_INTEGER||
     sqlite3_column_int64(q,1)<0||sqlite3_column_int64(q,1)>3)goto done;
  k=seen;cause=sqlite3_column_int(q,1);
  if(sqlite3_column_int(q,2)&&!k&&!cause&&old->detail[0][1]<=.35)next->broad=1;
  if(sqlite3_column_type(q,6)==SQLITE_NULL){
   if(old->episode_slot)goto done;
  }else{
   if(strcmp(col_text(q,6),"object")||!col_text(q,7)||strcmp(col_text(q,7),"integer")||
      sqlite3_column_type(q,3)!=SQLITE_INTEGER||sqlite3_column_int64(q,3)<1||sqlite3_column_int64(q,3)>=MN_DETAIL_MAX||
      !col_text(q,8)||strcmp(col_text(q,8),"integer")||sqlite3_column_type(q,4)!=SQLITE_INTEGER||
      (sqlite3_column_int64(q,4)!=0&&sqlite3_column_int64(q,4)!=1)||sqlite3_column_type(q,5)!=SQLITE_TEXT||
      sqlite3_column_bytes(q,5)!=64)goto done;
   int slot=sqlite3_column_int(q,3);
   const char *origin=col_text(q,5);
   if(!origin||strlen(origin)!=64||(old->episode_slot&&(slot!=old->episode_slot||strcmp(origin,old->episode_origin))))goto done;
   next->episode_slot=slot;memcpy(next->episode_origin,origin,65);
   if(k==slot&&!cause&&sqlite3_column_int(q,4)&&old->detail[k][1]<=.35)next->episode_broad=1;
  }
  if(seen++)sqlite3_str_appendchar(j,1,',');
  sqlite3_str_appendf(j,"[%d,%d",k,cause);
  for(axis=0;axis<3;axis++){
   if(mn_p6_detail(old->detail[k][axis],floors[axis],caps[axis],context[axis],.35,1,1,cause,axis,&v)<0)goto done;
   next->detail[k][axis]=v;sqlite3_str_appendf(j,",%!.17g",v);
  }
  sqlite3_str_appendchar(j,1,']');
 }
 if(rc!=SQLITE_DONE||!seen||(next->episode_slot&&next->episode_slot>=seen))goto done;
 sqlite3_str_appendchar(j,1,']');
 if(next->broad)sqlite3_str_appendall(j,",\"generalized\":true");
 if(next->episode_slot)sqlite3_str_appendf(j,",\"episode_slot\":%d,\"episode_generalized\":%s",next->episode_slot,next->episode_broad?"true":"false");
 sqlite3_str_appendchar(j,1,'}');*audit=sqlite3_str_finish(j);j=NULL;ok=*audit!=NULL;
 done:sqlite3_finalize(q);if(j)sqlite3_free(sqlite3_str_finish(j));return ok;
}
/* Neutral defaults until owned competing observations are verified. */
#ifdef MINIMUS_MN_DETAIL_TEST
/* Test executable only: explicit independent typed driver fixture.
 * Never present in the production runtime or exposed via its environment. */
static double mn_detail_fixture[3];
#endif
static void mn_detail_context(double context[3]){
 context[0]=context[1]=context[2]=0.;
#ifdef MINIMUS_MN_DETAIL_TEST
 memcpy(context,mn_detail_fixture,sizeof mn_detail_fixture);
#endif
}
static int mn_detail_seal(const char *base,const char *audit,char hash[65]){
 char *s=sqlite3_mprintf("MN-P6-detail:v1:%s:%s",base,audit);
 if(!s)return 0;
 hex_digest((const unsigned char*)s,strlen(s),hash);sqlite3_free(s);return 1;
}
static int mn_trace_hash(const char *protected_id,const char *parent,const char *candidate,sqlite3_int64 version,const double quality[3],char hash[65]){
 char *s=sqlite3_mprintf("MN-P6A:v1:%s:%s:%s:%lld:%!.17g:%!.17g:%!.17g",protected_id,parent,candidate,(long long)version,quality[0],quality[1],quality[2]);
 if(!s)return 0;
 hex_digest((const unsigned char*)s,strlen(s),hash);sqlite3_free(s);return 1;
}
static int mn_strengthen(const double old[3],double overlap,double next[3],double *drive){
 const double threshold[]={.35,.15,.40},caps[]={.02,.04,.03},ceilings[]={.95,.98,.98};
 double ctx[]={old[1],0,0,overlap},d;unsigned reasons;size_t i;
 if(mn_p6_eligibility(ctx,threshold,1,1,1,0,1,1,&reasons,drive)||reasons)return 0;
 for(i=0;i<3;i++){if(mn_p6_delta(old[i],ceilings[i],caps[i],*drive,0,&d))return 0;next[i]=old[i]+d;}
 return 1;
}
/* Version ledger is the existing immutable policy-receipt sequence. A root
 * is derived from the protected evidence, not written as an extra memory.
 * Every successor is checked against its prior version and donor operation. */
static int mn_trace_load(sqlite3 *db,const char *mid,const char *finger,MnTrace *t){
 sqlite3_stmt *q=NULL;int rc,ok=0,i,k,has_detail=0;double next[3],drive,context[3];char hash[65],sealed_hash[65];MnTrace detail_next;char *audit=NULL;
 *t=(MnTrace){0,{.6,.6,.5},{0},{{0}},0,0,0,{0}};
 for(k=0;k<MN_DETAIL_MAX;k++)for(i=0;i<3;i++)t->detail[k][i]=1.;
 if(!mn_trace_hash(finger,"root","",0,t->quality,t->hash))return 0;

 if(sqlite3_prepare_v2(db,"SELECT json_extract(p.state_pressure_json,'$.mnemosyne_p6.version'),json_extract(p.state_pressure_json,'$.mnemosyne_p6.parent'),json_extract(p.state_pressure_json,'$.mnemosyne_p6.successor'),json_extract(p.state_pressure_json,'$.mnemosyne_p6.candidate_sha256'),json_extract(p.state_pressure_json,'$.mnemosyne_p4.protected_fingerprint'),json_extract(p.state_pressure_json,'$.mnemosyne_p6.goal_relevance'),json_extract(p.state_pressure_json,'$.mnemosyne_p6.quality[0]'),json_extract(p.state_pressure_json,'$.mnemosyne_p6.quality[1]'),json_extract(p.state_pressure_json,'$.mnemosyne_p6.quality[2]'),json_remove(json_extract(p.state_pressure_json,'$.mnemosyne_p4'),'$.selected_slot'),json_extract(p.state_pressure_json,'$.mnemosyne_p5'),json_extract(h.value,'$.content[1].source_refs[3]'),json_extract(h.value,'$.content[1].source_refs[4]'),coalesce(json_extract(h.value,'$.content[1].text')=json_extract(p.state_pressure_json,'$.mnemosyne_p5.finalized_text') AND instr(w.text,json_extract(p.state_pressure_json,'$.mnemosyne_p5.finalized_text'))>0 AND json_extract(h.value,'$.content[1].mode')='recollection' AND json_extract(h.value,'$.content[1].source_refs[0]')=?1 AND json_extract(h.value,'$.content[1].source_refs[2]')=json_extract(p.state_pressure_json,'$.mnemosyne_p6.candidate_sha256'),0),json_extract(p.state_pressure_json,'$.mnemosyne_p6.detail_state'),json_extract(p.state_pressure_json,'$.mnemosyne_p6.detail_state.context[0]'),json_extract(p.state_pressure_json,'$.mnemosyne_p6.detail_state.context[1]'),json_extract(p.state_pressure_json,'$.mnemosyne_p6.detail_state.context[2]'),"
 "json_type(p.state_pressure_json,'$.mnemosyne_p6.version')='integer' AND "
 "json_type(p.state_pressure_json,'$.mnemosyne_p6.goal_relevance') IN ('integer','real') AND "
 "json_array_length(p.state_pressure_json,'$.mnemosyne_p6.quality')=3 AND "
 "json_type(p.state_pressure_json,'$.mnemosyne_p6.quality[0]') IN ('integer','real') AND "
 "json_type(p.state_pressure_json,'$.mnemosyne_p6.quality[1]') IN ('integer','real') AND "
 "json_type(p.state_pressure_json,'$.mnemosyne_p6.quality[2]') IN ('integer','real') FROM policy_decisions p JOIN thoughts w ON w.generated_by='neural_policy:'||p.id LEFT JOIN meta h ON h.key='" PREFIX "thought:'||w.id WHERE json_extract(p.state_pressure_json,'$.mnemosyne_p4.memory_id')=?1 AND json_type(p.state_pressure_json,'$.mnemosyne_p6')='object' ORDER BY 1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mid))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *parent=col_text(q,1),*successor=col_text(q,2),*candidate=col_text(q,3),*protected_id=col_text(q,4),*p4=col_text(q,9);
  const char *p5=col_text(q,10),*p5hash=col_text(q,11),*sealed=col_text(q,12);char cand[65],dh[65];if(!p4||!p5||!p5hash||!sealed||!successor||strcmp(sealed,successor)||!sqlite3_column_int(q,13))goto done;hex_digest((const unsigned char*)p4,strlen(p4),cand);hex_digest((const unsigned char*)p5,strlen(p5),dh);if(strcmp(dh,p5hash))goto done;
  /* Reject coercible receipt fields before converting them for replay. */
  if(sqlite3_column_type(q,0)!=SQLITE_INTEGER||sqlite3_column_int(q,18)!=1)goto done;
  if(t->version==LLONG_MAX||sqlite3_column_int64(q,0)!=t->version+1||!parent||strcmp(parent,t->hash)||!successor||!candidate||strcmp(candidate,cand)||!protected_id||strcmp(protected_id,finger)||!mn_strengthen(t->quality,sqlite3_column_double(q,5),next,&drive))goto done;
  for(i=0;i<3;i++)if(sqlite3_column_type(q,6+i)==SQLITE_NULL||fabs(sqlite3_column_double(q,6+i)-next[i])>1e-14)goto done;
  if(!mn_trace_hash(finger,parent,candidate,t->version+1,next,hash))goto done;
  if(sqlite3_column_type(q,14)!=SQLITE_NULL){
   const char *stored=col_text(q,14);
   for(i=0;i<3;i++){int type=sqlite3_column_type(q,15+i);if(type!=SQLITE_FLOAT&&type!=SQLITE_INTEGER)goto done;context[i]=sqlite3_column_double(q,15+i);}
   if(!stored||!mn_detail_step(db,p4,t,context,&detail_next,&audit)||strcmp(stored,audit)||!mn_detail_seal(hash,audit,sealed_hash)||strcmp(sealed_hash,successor))goto done;
   t->broad=detail_next.broad;t->episode_slot=detail_next.episode_slot;t->episode_broad=detail_next.episode_broad;memcpy(t->episode_origin,detail_next.episode_origin,65);memcpy(t->detail,detail_next.detail,sizeof t->detail);memcpy(hash,sealed_hash,sizeof hash);has_detail=1;
   sqlite3_free(audit);audit=NULL;
  }else if(has_detail||strcmp(hash,successor))goto done;
  t->version++;memcpy(t->quality,next,sizeof next);memcpy(t->hash,hash,sizeof hash);
 }
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 /* A deleted policy receipt cannot silently reset an existing lineage. */
 if(sqlite3_prepare_v2(db,"SELECT count(*) FROM meta WHERE key LIKE '" PREFIX "thought:%' AND json_extract(value,'$.content[1].source_refs[0]')=?1 AND json_type(value,'$.content[1].source_refs[4]')='text'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mid)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=t->version)goto done;
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(audit);return ok;
}
#endif

/* Rebuild the temporary retrieval projection from sealed history. */
static int mn_visible_scope(sqlite3 *db){
 sqlite3_stmt *q=NULL,*ins=NULL;int rc,ok=0;char finger[65];MnTrace t;
 if(!EXEC("DROP TABLE IF EXISTS temp.mn_visible;CREATE TEMP TABLE mn_visible(id TEXT PRIMARY KEY,body TEXT NOT NULL)"))return 0;
 if(sqlite3_prepare_v2(db,"SELECT DISTINCT m.id,m.text FROM meta h JOIN memories m ON m.id=json_extract(CASE WHEN h.key LIKE '" PREFIX "thought:%' THEN h.value END,'$.content[1].source_refs[0]') WHERE h.key LIKE '" PREFIX "thought:%' AND json_type(h.value,'$.content[1].source_refs[4]')='text' AND instr(m.text,' at ')>0",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *id=col_text(q,0);char *body;
  if(!co_memory_fingerprint(db,id,finger)||!mn_trace_load(db,id,finger,&t))goto done;
  if(!t.broad)continue;
  body=mn_broaden(col_text(q,1));if(!body)goto done;
  if(sqlite3_prepare_v2(db,"INSERT INTO mn_visible VALUES(?1,?2)",-1,&ins,NULL)!=SQLITE_OK||sqlite3_bind_text(ins,1,id,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(ins,2,body,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(ins)!=SQLITE_DONE){sqlite3_free(body);goto done;}
  sqlite3_free(body);sqlite3_finalize(ins);ins=NULL;
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_finalize(ins);return ok;
}
