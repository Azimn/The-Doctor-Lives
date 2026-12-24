/* Experimental native P4 bridge. Source selection and authority remain in
 * RT-N10 and the authenticated history. P4 is not P5 source monitoring. */
#ifndef MINIMUS_MNEMOSYNE_RECONSTRUCTION_H
#define MINIMUS_MNEMOSYNE_RECONSTRUCTION_H
/* ABI of the unchanged MN-N02 donor kernel. */
typedef struct { const char *id; uint32_t trace,common,cues; double v[7]; } MnInput;
typedef struct { double score,overlap; uint32_t rank,cause,temporal,association; } MnOutput;
int mn_rank(const MnInput *,uint32_t,const double *,uint32_t,uint32_t,double,MnOutput *,uint32_t *,uint32_t *,double *,int *,int *);
int mn_scene(const char *const *,const size_t *,size_t,int,char *,size_t,size_t *);
static int mn_ascii_letter(unsigned char c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z');}
static int mn_word(unsigned char c){return mn_ascii_letter(c)||(c>='0'&&c<='9')||c=='\'';}
static unsigned char mn_lower(unsigned char c){return c>='A'&&c<='Z'?(unsigned char)(c+32):c;}
static int mn_same(const char *a,size_t an,const char *b,size_t bn){size_t i;if(an!=bn)return 0;for(i=0;i<an;i++)if(mn_lower((unsigned char)a[i])!=mn_lower((unsigned char)b[i]))return 0;return 1;}
/* _tokens plus the original root's [a-z]{4,} detail cue terms. */
static int mn_contains(const char *s,size_t n,const char *word,size_t wn){
 size_t i=0,j;while(i<n){if(!mn_word((unsigned char)s[i])){i++;continue;}j=i;while(i<n&&mn_word((unsigned char)s[i]))i++;if(mn_same(s+j,i-j,word,wn))return 1;}
 if(wn<4)return 0;
 i=0;while(i<n){if(!mn_ascii_letter((unsigned char)s[i])){i++;continue;}j=i;while(i<n&&mn_ascii_letter((unsigned char)s[i]))i++;if(mn_same(s+j,i-j,word,wn))return 1;}return 0;
}
static int mn_overlap(const char *cue,const char *detail,size_t len,uint32_t *common,uint32_t *count){
 size_t i=0,j,k,z,n=strlen(cue);int found;*common=*count=0;
 if(n>4096)return 0;
 while(i<n){if(!mn_word((unsigned char)cue[i])){i++;continue;}j=i;while(i<n&&mn_word((unsigned char)cue[i]))i++;
  found=0;k=0;while(k<j){if(!mn_word((unsigned char)cue[k])){k++;continue;}z=k;while(k<j&&mn_word((unsigned char)cue[k]))k++;if(mn_same(cue+z,k-z,cue+j,i-j)){found=1;break;}}
  if(found)continue;
  (*count)++;if(mn_contains(detail,len,cue+j,i-j))(*common)++;
 }return 1;
}
/* Same extractive _root policy: split after sentence punctuation and Unicode
 * whitespace only before I/My followed by whitespace. Limit to eight details. */
static size_t mn_parts(const char *text,const char **parts,size_t *lengths){
 size_t i=0,start=0,end,n=strlen(text),k=0,old,after;uint32_t cp;
 if(!n||n>65536)return 0;
 /* Quoted accounts stay whole rather than extracting a speaker-less claim. */
 if(strchr(text,'"')||strchr(text,'\'')||strstr(text,"\xe2\x80\x9c")||strstr(text,"\xe2\x80\x9d")||strstr(text,"\xe2\x80\x98")||strstr(text,"\xe2\x80\x99")){parts[0]=text;lengths[0]=n;return 1;}
 while(i<n){if(!sd_utf8((const unsigned char*)text,n,&i,&cp))return 0;
  if(cp!='.'&&cp!='!'&&cp!='?')continue;
  end=i;after=i;
  while(after<n){old=after;if(!sd_utf8((const unsigned char*)text,n,&after,&cp))return 0;if(!rt11_space(cp)){after=old;break;}}
  if(after==end||after==n)continue;
  old=after;if(text[old]=='I')old++;else if(n-old>=2&&text[old]=='M'&&text[old+1]=='y')old+=2;else continue;
  if(old>=n||!sd_utf8((const unsigned char*)text,n,&old,&cp)||!rt11_space(cp))continue;
  parts[k]=text+start;lengths[k++]=end-start;if(k==8)return k;start=after;i=after;
 }
 parts[k]=text+start;lengths[k++]=n-start;return k;
}
static void mn_trim(const char **part,size_t *length){
 size_t i=0,old,start=0,end=0;uint32_t cp;int seen=0;
 while(i<*length){old=i;if(!sd_utf8((const unsigned char*)*part,*length,&i,&cp))return;if(!rt11_space(cp)){if(!seen)start=old;end=i;seen=1;}}
 *part+=start;*length=end-start;while(*length&&(*part)[*length-1]=='.')(*length)--;
}
#include "mnemosyne_source.h"
/* Contrast the associated cue with all owned visits of the same action,
 * not just the one rival chosen for interference. Identical context cannot
 * establish which episode is being recalled. No new source is admitted. */
static int mn_context_distinct(sqlite3 *db,const char *mid,const char *cue,const char *own){
 sqlite3_stmt *q=NULL;uint32_t best,denom,common,count;int rc,ok=0,exact=!strcmp(cue,own);
 if(!mn_overlap(cue,own,strlen(own),&best,&denom)||!best)return 0;
 if(sqlite3_prepare_v2(db,
 "WITH root AS(SELECT *,substr(source,1,instr(source,':action:')-1) family FROM main.memories WHERE id=?1),"
 "eligible AS(SELECT m.* FROM main.memories m JOIN rt10_allowed a ON a.id=m.id JOIN rt10_memory_owned o ON o.id=m.id JOIN main.events e ON e.id=m.source_event_id WHERE m.external=0 AND m.evidence_class='lived_runtime_memory' AND e.external=0 AND e.kind=m.kind AND e.source=m.source AND e.evidence_class=m.evidence_class AND json_extract(e.payload_json,'$.text')=m.text),"
 "visits AS(SELECT m.id,(SELECT p.id FROM main.memories p WHERE substr(p.source,1,length(r.family)+13)=r.family||':observation:' AND p.created_tick<m.created_tick ORDER BY p.created_tick DESC,p.id LIMIT 1) prior FROM eligible m,root r WHERE substr(m.source,1,length(r.family)+8)=r.family||':action:' AND m.kind=r.kind AND m.text=r.text AND m.id<>r.id)"
 " SELECT p.text FROM visits v LEFT JOIN eligible p ON p.id=v.prior",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mid))goto done;
 /* A complete distinct observation is stronger than a lexical subset.
  * Partial cues use the same denominator; ties remain ambiguous. A peer
  * with missing or excluded immediate context also makes uniqueness
  * unprovable. Do not substitute an earlier observation or drop the peer. */
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *p=col_text(q,0);if(!p||!mn_overlap(cue,p,strlen(p),&common,&count)||count!=denom||(!strcmp(cue,p))||(!exact&&common>=best))goto done;
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}
static int mn_p4_candidate(sqlite3 *db,const char *text,const char *cue,const char *mid,const char *finger,const char *event,const MnTrace *trace,int contested,const MnEpisode *ep,char **receipt){
 static const char *ids[]={"detail-0","detail-1","detail-2","detail-3","detail-4","detail-5","detail-6","detail-7"};
 const double *quality=trace->quality;
 const char *parts[8],*scene[4];size_t lengths[8],sizes[4],needed,n,i,j;MnInput in[8];MnOutput out[8];uint32_t selected[8],count=0;double confidence;int vivid,flags,ok=0;char *body=NULL,*details=NULL;sqlite3_stmt *q=NULL;sqlite3_str *json=NULL;void *fp=NULL;const char *v;
 *receipt=NULL;n=mn_parts(text,parts,lengths);if(!n)return 0;
 for(i=0;i<n;i++){in[i]=(MnInput){ids[i],0,0,0,{.6,1.,.6,1.,.5,1.,1.}};in[i].v[1]=trace->detail[i][0];in[i].v[5]=trace->detail[i][2];in[i].v[6]=trace->detail[i][1];if(!mn_overlap(cue,parts[i],lengths[i],&in[i].common,&in[i].cues))goto done;}
 if(mn_rank(in,(uint32_t)n,quality,1,3,contested?.55:.1,out,selected,&count,&confidence,&vivid,&flags))goto done;
 scene[0]="I have a recollection of an experience";sizes[0]=strlen(scene[0]);
 for(i=0;i<count;i++){j=selected[i];scene[i+1]=parts[j];sizes[i+1]=lengths[j];mn_trim(&scene[i+1],&sizes[i+1]);}
 if(mn_scene(scene,sizes,count+1,flags,NULL,0,&needed)!=-2||needed>65536)goto done;
 body=sqlite3_malloc64(needed+1);if(!body||mn_scene(scene,sizes,count+1,flags,body,needed,&needed))goto done;body[needed]=0;
 fp=minimus_fp_new();if(!fp)goto done;
 if(minimus_fp_subject_v2(fp,(const unsigned char*)body,needed,0)!=1){ok=2;goto done;}
 json=sqlite3_str_new(db);if(!json)goto done;sqlite3_str_appendchar(json,1,'[');
 for(i=0;i<n;i++){if(i)sqlite3_str_appendchar(json,1,',');sqlite3_str_appendf(json,"{\"id\":\"%s\",\"rank\":%u,\"score\":%!.17g,\"overlap\":%!.17g,\"omission_cause\":%u}",ids[i],out[i].rank,out[i].score,out[i].overlap,out[i].cause);}
 if(ep&&ep->beat[0]&&n==1){
  MnInput ti={"detail-1",0,0,0,{.6,trace->detail[1][0],.6,1.,.5,trace->detail[1][2],trace->detail[1][1]}};
  MnOutput to;uint32_t pick,ns;double tc;int tv,tf;char form[32];
  if(trace->episode_broad)snprintf(form,sizeof form,"%s",mn_beat_daypart(ep->beat));
  else snprintf(form,sizeof form,"%s %s",ep->date,ep->beat);
  if(!mn_overlap(cue,form,strlen(form),&ti.common,&ti.cues))goto done;
  /* A distinct associated recital can recover an uncertain temporal
   * slot. Count only cue words unique to the owned preceding context. */
  if(ep->rival&&!trace->episode_broad&&sqlite3_prepare_v2(db,"SELECT x.text,y.text FROM memories x,memories y WHERE x.id=?1 AND y.id=?2",-1,&q,NULL)==SQLITE_OK&&TEXT(1,ep->before)&&TEXT(2,ep->rival_before)&&sqlite3_step(q)==SQLITE_ROW){
   const char *a=col_text(q,0),*b=col_text(q,1);size_t k=0,j;unsigned ac=0,bc=0,at=0;
   if(a&&b){
    while(a[k]){if(!mn_word((unsigned char)a[k])){k++;continue;}j=k;while(mn_word((unsigned char)a[k]))k++;if(k-j>=4&&!mn_contains(b,strlen(b),a+j,k-j)&&!mn_contains(a,j,a+j,k-j)){at++;if(mn_contains(cue,strlen(cue),a+j,k-j))ac++;}}
    k=0;while(b[k]){if(!mn_word((unsigned char)b[k])){k++;continue;}j=k;while(mn_word((unsigned char)b[k]))k++;if(k-j>=4&&!mn_contains(a,strlen(a),b+j,k-j)&&mn_contains(cue,strlen(cue),b+j,k-j))bc++;}
    if(ac>=2&&!bc&&(!mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4_CONTEXT_CONTRAST")||mn_context_distinct(db,mid,cue,a))){ti.common=ac;ti.cues=at;}
   }
  }
  sqlite3_finalize(q);q=NULL;
  if(mn_rank(&ti,1,quality,1,1,ep->rival?.55:.1,&to,&pick,&ns,&tc,&tv,&tf))goto done;
  sqlite3_str_appendf(json,",{\"id\":\"detail-1\",\"rank\":1,\"score\":%!.17g,\"overlap\":%!.17g,\"omission_cause\":%u}",to.score,to.overlap,to.cause);
 }
 sqlite3_str_appendchar(json,1,']');details=sqlite3_str_finish(json);json=NULL;if(!details)goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_object('mechanism','MN-N02:P4:extractive-root-v1','memory_id',?1,'protected_fingerprint',?2,'source_event_id',?3,'candidate_text',?4,'content_confidence',?5,'vividness_band',?6,'detail_metrics',json(?7),'included_count',?8,'source_monitoring','not_finalized','world_fact_created',json('false'))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mid)||!TEXT(2,finger)||!TEXT(3,event)||!TEXT(4,body)||sqlite3_bind_double(q,5,confidence)!=SQLITE_OK||!INT(6,vivid)||!TEXT(7,details)||!INT(8,count)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(*receipt=sqlite3_mprintf("%s",v)))goto done;
 if(ep&&ep->beat[0]&&n==1){
  char form[32],origin[65],*material=sqlite3_mprintf("%s:%s:%s",finger,ep->date,ep->beat),*bound;
  if(!material)goto done;
  hex_digest((const unsigned char*)material,strlen(material),origin);sqlite3_free(material);
  if(trace->episode_slot&&strcmp(trace->episode_origin,origin))goto done;
  if(trace->episode_broad)snprintf(form,sizeof form,"%s",mn_beat_daypart(ep->beat));
  else snprintf(form,sizeof form,"%s %s",ep->date,ep->beat);
  bound=sqlite3_mprintf("%.*s,\"episode_time\":{\"slot\":1,\"basis\":\"acquisition_recording_bmt\",\"representation\":\"%s\",\"form\":\"%s\",\"origin_sha256\":\"%s\",\"allow_generalization\":%d,\"competitor\":null,\"preceding\":null,\"competitor_preceding\":null}}",(int)strlen(*receipt)-1,*receipt,form,trace->episode_broad?"generalized":"exact",origin,!mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6D_LESION"));
  /* ID fields are JSON escaped by SQLite; neither raw text nor a time
   * from the competing memory is inserted into the subject's account. */
  sqlite3_finalize(q);q=NULL;
  if(!bound||sqlite3_prepare_v2(db,"SELECT json_set(?1,'$.episode_time.competitor',?2,'$.episode_time.preceding',?3,'$.episode_time.competitor_preceding',?4)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,bound)||sqlite3_bind_text(q,2,ep->rival,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(q,3,ep->before,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(q,4,ep->rival_before,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))){sqlite3_free(bound);goto done;}
  sqlite3_free(bound);bound=sqlite3_mprintf("%s",v);if(!bound)goto done;sqlite3_free(*receipt);*receipt=bound;
 }
 ok=1;
 done:sqlite3_finalize(q);minimus_fp_free(fp);sqlite3_free(body);sqlite3_free(details);if(json)sqlite3_free(sqlite3_str_finish(json));return ok;
}
/* Reference root cue terms use ASCII alphabetic runs of length >=4.
 * No provenance class is supplied to source scoring. */
static double mn_root_match(const char *cue,const char *text){
 size_t i=0,j,k,z,n=strlen(cue);unsigned count=0,common=0;int found;
 while(i<n){if(!mn_ascii_letter((unsigned char)cue[i])){i++;continue;}j=i;while(i<n&&mn_ascii_letter((unsigned char)cue[i]))i++;if(i-j<4)continue;
  found=0;k=0;while(k<j){if(!mn_ascii_letter((unsigned char)cue[k])){k++;continue;}z=k;while(k<j&&mn_ascii_letter((unsigned char)cue[k]))k++;if(mn_same(cue+z,k-z,cue+j,i-j)){found=1;break;}}
  if(!found){count++;if(mn_contains(text,strlen(text),cue+j,i-j))common++;}
 }return count?(double)common/count:0.;
}
static int mn_finalize(sqlite3 *db,char **receipt,const char *text,const char *cue,const MnTrace *trace,const double context[3]){
 sqlite3_stmt *q=NULL;char *lower=NULL,*final=NULL,*p5=NULL,*combined=NULL,*p6=NULL,*audit=NULL;const char *scene,*finger,*v;char candidate[65],successor[65],sealed[65];MnTrace detail_next;double c[16]={0},scores[6],next[3],drive;size_t i;int source,certainty,ok=0;void *fp=NULL;
 lower=sqlite3_mprintf("%s",text);if(!lower)goto done;for(i=0;lower[i];i++)lower[i]=(char)mn_lower((unsigned char)lower[i]);
 c[0]=c[6]=trace->quality[1];c[5]=trace->quality[2];c[11]=mn_root_match(cue,lower);
 c[13]=strstr(lower,"i read")||strstr(lower,"account")||strstr(lower,"text")||strstr(lower,"page")?.8:0.;
 c[12]=strstr(lower,"told me")||strstr(lower,"said to me")||strstr(lower,"message from")?.8:0.;
 c[15]=strstr(lower,"dream")?.8:0.;c[9]=strstr(lower,"reconstruct")?.7:0.;
 if(!mn_source_score(c,scores,&source,&certainty))goto done;
 hex_digest((const unsigned char*)*receipt,strlen(*receipt),candidate);
 if(sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.candidate_text'),json_extract(?1,'$.protected_fingerprint')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,*receipt)||sqlite3_step(q)!=SQLITE_ROW||!(scene=col_text(q,0))||!(finger=col_text(q,1)))goto done;
 final=sqlite3_mprintf("I can call to mind the following: %s",scene);if(!final||!(fp=minimus_fp_new())||minimus_fp_subject_v2(fp,(const unsigned char*)final,strlen(final),0)!=1)goto done;
 /* Same donor neutral finalization and fixed selected-recall awareness
  * inputs: .8 salience, .5 change, .4 novelty, .8 relevance, .5 persistence.
  * Priority .53 clears conscious threshold .35, not focal .55. */
 p5=sqlite3_mprintf("{\"mechanism\":\"P5:source_monitoring:v1\",\"candidate_sha256\":\"%s\",\"subjective_source\":\"%s\",\"source_certainty\":\"%s\",\"content_certainty\":\"moderate\",\"awareness\":\"conscious\",\"priority\":0.53,\"scores\":[%!.17g,%!.17g,%!.17g,%!.17g,%!.17g,%!.17g],\"cue_match\":%!.17g,\"world_fact_created\":false}",candidate,mn_sources[source],mn_certainty[certainty],scores[0],scores[1],scores[2],scores[3],scores[4],scores[5],c[11]);
 if(!p5)goto done;
 if(mn_p6_enabled()){
  if(trace->version==LLONG_MAX||!mn_strengthen(trace->quality,c[11],next,&drive)||!mn_trace_hash(finger,trace->hash,candidate,trace->version+1,next,successor))goto done;

  if(!mn_detail_step(db,*receipt,trace,context,&detail_next,&audit)||!mn_detail_seal(successor,audit,sealed))goto done;
  p6=sqlite3_mprintf("{\"mechanism\":\"MN-N03:P6A:v1\",\"version\":%lld,\"parent\":\"%s\",\"successor\":\"%s\",\"candidate_sha256\":\"%s\",\"quality\":[%!.17g,%!.17g,%!.17g],\"goal_relevance\":%!.17g,\"drive\":%!.17g,\"detail_state\":%s,\"world_fact_created\":false}",(long long)(trace->version+1),trace->hash,sealed,candidate,next[0],next[1],next[2],c[11],drive,audit);
  if(!p6)goto done;
 }
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT json_set(?1,'$.p5',json_set(?2,'$.finalized_text',?3),'$.p6',json(?4))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,*receipt)||!TEXT(2,p5)||!TEXT(3,final)||sqlite3_bind_text(q,4,p6,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(combined=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_free(*receipt);*receipt=combined;combined=NULL;ok=1;
 done:sqlite3_finalize(q);sqlite3_free(lower);sqlite3_free(final);sqlite3_free(p5);sqlite3_free(p6);sqlite3_free(audit);sqlite3_free(combined);minimus_fp_free(fp);return ok;
}
/* Admit the actual finalized recall in the existing protected thought
 * envelope, without an extra clock step or a second factual memory. */
static int mn_history_recollection(sqlite3 *db,const char *selection,const char *thought,char **content){
 sqlite3_stmt *q=NULL;char *next=NULL;const char *p5,*final,*v;char digest[65];int ok=0;
 if(!mn_p5_enabled())return 1;
 if(sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.state_pressure.mnemosyne_p5'),json_extract(?1,'$.state_pressure.mnemosyne_p5.finalized_text')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,selection)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 p5=col_text(q,0);if(!p5){ok=1;goto done;}
 if(!(final=col_text(q,1))||!strstr(thought,final))goto done;
 hex_digest((const unsigned char*)p5,strlen(p5),digest);sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT json_insert(?1,'$[#]',json_object('attribution',json_extract(?2,'$.state_pressure.mnemosyne_p5.subjective_source'),'external',json('false'),'mode','recollection','organ','Mnemosyne','source_refs',json(CASE WHEN json_type(?2,'$.state_pressure.mnemosyne_p6')='object' THEN json_array(json_extract(?2,'$.state_pressure.mnemosyne_p4.memory_id'),json_extract(?2,'$.state_pressure.mnemosyne_p4.source_event_id'),json_extract(?2,'$.state_pressure.mnemosyne_p5.candidate_sha256'),?3,json_extract(?2,'$.state_pressure.mnemosyne_p6.successor')) ELSE json_array(json_extract(?2,'$.state_pressure.mnemosyne_p4.memory_id'),json_extract(?2,'$.state_pressure.mnemosyne_p4.source_event_id'),json_extract(?2,'$.state_pressure.mnemosyne_p5.candidate_sha256'),?3) END),'text',json_extract(?2,'$.state_pressure.mnemosyne_p5.finalized_text')))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,*content)||!TEXT(2,selection)||!TEXT(3,digest)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(next=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_free(*content);*content=next;next=NULL;ok=1;
 done:sqlite3_finalize(q);sqlite3_free(next);return ok;
}
/* Only an earlier actual policy-selected, authenticated lived record is eligible.
 * Testimony, dreams and inherited accounts continue through existing framing.
 * No mutation of canonical evidence, new store, extra tick or fact admission. */
/* Original donor reconstruction confidence arbitrates between actual
 * policy-selected earlier records. No candidate outside the selected
 * set is considered. Tie order retains the original policy ranking. */
static int mn_candidate_confidence(sqlite3 *db,const char *receipt,double *confidence){
 sqlite3_stmt *q=NULL;int ok=0;
 if(sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.content_confidence')",-1,&q,NULL)==SQLITE_OK&&TEXT(1,receipt)&&sqlite3_step(q)==SQLITE_ROW&&sqlite3_column_type(q,0)!=SQLITE_NULL){
  *confidence=sqlite3_column_double(q,0);ok=isfinite(*confidence)&&*confidence>=0.&&*confidence<=1.;
 }
 sqlite3_finalize(q);return ok;
}
static int mn_recall_arbitration(void){
 return mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_RECALL_ARBITRATION")&&!mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_RECALL_ARBITRATION_LESION");
}
static int mn_project_mode(sqlite3 *db,char **selection,const char *cue,sqlite3_int64 tick,int enabled,int arbitration){
 sqlite3_stmt *q=NULL;char fingerprint[65],*receipt=NULL,*next=NULL;const char *id,*text,*event,*v;int rc,slot=-1,ok=0;MnTrace trace;double context[3];char *broad=NULL,*best=NULL;MnEpisode ep={0};double best_conf=-1.,candidate_conf;
 if(!enabled)return 1;
 if(sqlite3_get_autocommit(db))return 0;
 if(sqlite3_prepare_v2(db,"SELECT m.id,m.text,e.id,CAST(j.key AS INTEGER) FROM json_each(?1,'$.selected_record_ids') j JOIN main.memories m ON m.id=j.value JOIN rt10_memory_owned o ON o.id=m.id JOIN rt10_allowed a ON a.id=m.id JOIN main.events e ON e.id=m.source_event_id LEFT JOIN main.memory_classifications c ON c.memory_id=m.id WHERE j.key IN (0,1,2,3) AND m.created_tick<?2 AND (c.autobiographical_class IS NULL OR c.autobiographical_class='lived_runtime_memory') AND (c.material_category IS NULL OR c.material_category NOT IN ('design_material','reference_only')) AND m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND e.external=0 AND e.evidence_class=m.evidence_class AND e.source=m.source AND e.kind=m.kind AND json_extract(e.payload_json,'$.text')=m.text ORDER BY CAST(j.key AS INTEGER)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,*selection)||!INT(2,tick))goto done;
 /* Recall may use any of the four records already selected by the policy.
  * A later selected record is rendered as an additional recall, not promoted
  * above a current perception or newly admitted from the candidate pool. */
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  if(!(id=col_text(q,0))||!(text=col_text(q,1))||!(event=col_text(q,2)))goto done;
  if(strlen(cue)>4096){ok=1;goto done;}
  if(strlen(text)>65536)continue;
  if(!co_memory_fingerprint(db,id,fingerprint))goto done;
  if(!mn_trace_load(db,id,fingerprint,&trace))goto done;
  mn_detail_context(context);
  if(mn_p6_enabled()&&!mn_competition(db,id,text,context))goto done;
  mn_episode_free(&ep);
  if((mn_p6_enabled()||trace.episode_slot)&&(!trace.version||trace.episode_slot)){
   const char *parts[8];size_t lengths[8];
   if(mn_parts(text,parts,lengths)==1&&!mn_episode(db,id,&ep,context))goto done;
  }
  if(trace.episode_slot&&!ep.beat[0])goto done;
  sqlite3_free(broad);broad=mn_broaden(text);
  if(trace.broad){if(!broad)goto done;text=broad;}
  rc=mn_p4_candidate(db,text,cue,id,fingerprint,event,&trace,broad&&!trace.broad&&context[1]>.0,&ep,&receipt);
  if(rc==2)continue;
  if(rc!=1)goto done;
  if(broad&&mn_p6_enabled()&&!trace.broad&&!mn_switch("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6D_LESION")){
   char *bound=sqlite3_mprintf("%.*s,\"clock_slot\":true}",(int)strlen(receipt)-1,receipt);
   if(!bound)goto done;
   sqlite3_free(receipt);receipt=bound;
  }
  if(arbitration){
   char *bound=sqlite3_mprintf("%.*s,\"recall_arbitration\":\"donor-content-confidence-v1\"}",(int)strlen(receipt)-1,receipt);
   if(!bound)goto done;
   sqlite3_free(receipt);receipt=bound;
  }
  if(mn_p5_enabled()&&!mn_finalize(db,&receipt,text,cue,&trace,context))goto done;
  if(!arbitration){slot=sqlite3_column_int(q,3);break;}
  if(!mn_candidate_confidence(db,receipt,&candidate_conf))goto done;
  if(candidate_conf>best_conf){
   sqlite3_free(best);best=receipt;receipt=NULL;best_conf=candidate_conf;slot=sqlite3_column_int(q,3);
  }
  sqlite3_free(receipt);receipt=NULL;
 }
 if(slot<0){if(rc==SQLITE_DONE)ok=1;goto done;}
 if(arbitration){if(rc!=SQLITE_DONE||!best)goto done;receipt=best;best=NULL;}
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT CASE WHEN json_type(?2,'$.p5')='object' THEN json_set(?1,'$.state_pressure.mnemosyne_p4',json_set(json_remove(?2,'$.p5','$.p6'),'$.selected_slot',?3),'$.state_pressure.mnemosyne_p5',json_extract(?2,'$.p5'),'$.state_pressure.mnemosyne_p6',json_extract(?2,'$.p6')) ELSE json_set(?1,'$.state_pressure.mnemosyne_p4',json_set(?2,'$.selected_slot',?3)) END",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,*selection)||!TEXT(2,receipt)||!INT(3,slot)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(next=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_free(*selection);*selection=next;next=NULL;ok=1;
 done:mn_episode_free(&ep);sqlite3_free(broad);sqlite3_finalize(q);sqlite3_free(receipt);sqlite3_free(best);sqlite3_free(next);return ok;
}
static int mn_project(sqlite3 *db,char **selection,const char *cue,sqlite3_int64 tick,int enabled){return mn_project_mode(db,selection,cue,tick,enabled,mn_recall_arbitration());}
static int mn_enabled(void){const char *v=getenv("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4");return v&&!strcmp(v,"1");}
#endif
