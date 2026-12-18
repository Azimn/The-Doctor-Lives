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
/* Apostrophes inside ASCII words are not quotation boundaries. Delimiters,
 * including ambiguous apostrophes at word edges, still preserve attribution. */
static int mn_has_quote(const char *text,size_t n){
 size_t i,width;const unsigned char *p=(const unsigned char*)text;
 for(i=0;i<n;i++){
  width=0;
  if(p[i]=='"')return 1;
  if(p[i]=='\'')width=1;
  else if(n-i>=3&&p[i]==0xe2&&p[i+1]==0x80){
   if(p[i+2]==0x98||p[i+2]==0x9c||p[i+2]==0x9d)return 1;
   if(p[i+2]==0x99)width=3;
  }
  if(!width)continue;
  if(i==0||i+width>=n||!mn_ascii_letter(p[i-1])||!mn_ascii_letter(p[i+width]))return 1;
  i+=width-1;
 }
 return 0;
}
/* Same extractive _root policy: split after sentence punctuation and Unicode
 * whitespace only before I/My followed by whitespace. Limit to eight details. */
static size_t mn_parts(const char *text,const char **parts,size_t *lengths){
 size_t i=0,start=0,end,n=strlen(text),k=0,old,after;uint32_t cp;
 if(!n||n>65536)return 0;
 /* Quoted accounts stay whole rather than extracting a speaker-less claim. */
 if(mn_has_quote(text,n)){parts[0]=text;lengths[0]=n;return 1;}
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
static int mn_p4_candidate(sqlite3 *db,const char *text,const char *cue,const char *mid,const char *finger,const char *event,char **receipt){
 static const char *ids[]={"detail-0","detail-1","detail-2","detail-3","detail-4","detail-5","detail-6","detail-7"};
 static const double quality[]={.6,.6,.5};
 const char *parts[8],*scene[4];size_t lengths[8],sizes[4],needed,n,i,j;MnInput in[8];MnOutput out[8];uint32_t selected[8],count=0;double confidence;int vivid,flags,ok=0;char *body=NULL,*details=NULL;sqlite3_stmt *q=NULL;sqlite3_str *json=NULL;void *fp=NULL;const char *v;
 *receipt=NULL;n=mn_parts(text,parts,lengths);if(!n)return 0;
 for(i=0;i<n;i++){in[i]=(MnInput){ids[i],0,0,0,{.6,1.,.6,1.,.5,1.,1.}};if(!mn_overlap(cue,parts[i],lengths[i],&in[i].common,&in[i].cues))goto done;}
 if(mn_rank(in,(uint32_t)n,quality,1,3,.1,out,selected,&count,&confidence,&vivid,&flags))goto done;
 scene[0]="I have a recollection of an experience";sizes[0]=strlen(scene[0]);
 for(i=0;i<count;i++){j=selected[i];scene[i+1]=parts[j];sizes[i+1]=lengths[j];mn_trim(&scene[i+1],&sizes[i+1]);}
 if(mn_scene(scene,sizes,count+1,flags,NULL,0,&needed)!=-2||needed>65536)goto done;
 body=sqlite3_malloc64(needed+1);if(!body||mn_scene(scene,sizes,count+1,flags,body,needed,&needed))goto done;body[needed]=0;
 fp=minimus_fp_new();if(!fp)goto done;
 if(minimus_fp_subject_v2(fp,(const unsigned char*)body,needed,0)!=1){ok=2;goto done;}
 json=sqlite3_str_new(db);if(!json)goto done;sqlite3_str_appendchar(json,1,'[');
 for(i=0;i<n;i++){if(i)sqlite3_str_appendchar(json,1,',');sqlite3_str_appendf(json,"{\"id\":\"%s\",\"rank\":%u,\"score\":%!.17g,\"overlap\":%!.17g,\"omission_cause\":%u}",ids[i],out[i].rank,out[i].score,out[i].overlap,out[i].cause);}
 sqlite3_str_appendchar(json,1,']');details=sqlite3_str_finish(json);json=NULL;if(!details)goto done;
 if(sqlite3_prepare_v2(db,"SELECT json_object('mechanism','MN-N02:P4:extractive-root-v1','memory_id',?1,'protected_fingerprint',?2,'source_event_id',?3,'candidate_text',?4,'content_confidence',?5,'vividness_band',?6,'detail_metrics',json(?7),'included_count',?8,'source_monitoring','not_finalized','world_fact_created',json('false'))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mid)||!TEXT(2,finger)||!TEXT(3,event)||!TEXT(4,body)||sqlite3_bind_double(q,5,confidence)!=SQLITE_OK||!INT(6,vivid)||!TEXT(7,details)||!INT(8,count)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(*receipt=sqlite3_mprintf("%s",v)))goto done;
 ok=1;
 done:sqlite3_finalize(q);minimus_fp_free(fp);sqlite3_free(body);sqlite3_free(details);if(json)sqlite3_free(sqlite3_str_finish(json));return ok;
}
/* Only an earlier actual policy-selected, authenticated lived record is eligible.
 * Testimony, dreams and inherited accounts continue through existing framing.
 * No mutation of canonical evidence, new store, extra tick or fact admission. */
static int mn_project(sqlite3 *db,char **selection,const char *cue,sqlite3_int64 tick,int enabled){
 sqlite3_stmt *q=NULL;char fingerprint[65],*receipt=NULL,*next=NULL;const char *id,*text,*event,*v;int rc,slot=-1,ok=0;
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
  rc=mn_p4_candidate(db,text,cue,id,fingerprint,event,&receipt);
  if(rc==2)continue;
  if(rc!=1)goto done;
  slot=sqlite3_column_int(q,3);break;
 }
 if(slot<0){if(rc==SQLITE_DONE)ok=1;goto done;}
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT json_set(?1,'$.state_pressure.mnemosyne_p4',json_set(?2,'$.selected_slot',?3))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,*selection)||!TEXT(2,receipt)||!INT(3,slot)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(next=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_free(*selection);*selection=next;next=NULL;ok=1;
 done:sqlite3_finalize(q);sqlite3_free(receipt);sqlite3_free(next);return ok;
}
static int mn_enabled(void){const char *v=getenv("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4");return v&&!strcmp(v,"1");}
#endif
