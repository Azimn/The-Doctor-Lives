/* Compact native Phantasmagorium candidate. Original Undertow rhythm,
 * source-seeded MT19937, experiential cues, transformations, recall ranking.
 * Not a complete v0.5 algorithm port. Never substitutes for an existing
 * donor envelope. All fictional results remain nonfactual. */
#ifndef MINIMUS_TOWER_PHANTA_LIFE_H
#define MINIMUS_TOWER_PHANTA_LIFE_H
#include "../phantasmagorium/ph_rng.h"
int ph_rng_random(PhRng *,double *);
int ph_night_stats(uint64_t,int,double *,double *);
int ph_recall_index(const int64_t *,const double *,const int *,size_t,unsigned,double,double);
int ph_recall_text(const char *,char *,size_t);
static int co_phanta(sqlite3 *db,sqlite3_int64 tick,const char *epoch,const char *source,const char *op,const char *mid,int *revisions,int *entries){
 static const double rhythm[4][3]={{.684,.259,.057},{.721,.231,.048},{.617,.304,.079},{.673,.269,.058}};
 static const char *const transformations[]={
 "The doorway led back into the same room, although I had walked through it.",
 "The light outside changed to evening in the space of a single breath.",
 "The room seemed to grow larger whenever I looked away.",
 "I heard my own footsteps arrive before I took them."};
 static const char *const ruptures[]={
 "Every clock showed a different day, and I remembered living through each one.",
 "I found another version of myself calmly completing the same conversation.",
 "My reflection stepped away from the window and took my place at the table.",
 "I opened the notebook and found the same room drawn on every page."};
 sqlite3_stmt *q=NULL;PhRng rng;void *fp=NULL;
 char digest[65],hash[65],rid[37],recall[2820];char *prefix=NULL,*key=NULL,*cue[5]={0},*ids[5]={0},*report=NULL,*entry=NULL,*binding=NULL,*recall_source=NULL,*raw=NULL,*journal[90]={0},*journal_key[90]={0};
 int64_t days[90];double strength[90],journal_impact[90];int mask[90];uint64_t seed=0;double draw,value,impact=0.;sqlite3_int64 night=0;int i,n=0,prior=0,mode=0,rc,ok=0,chosen=-1,nn=0,rupture_index=0,sleep=!strcmp(op,"sleep"),read=!strcmp(op,"read");
 const char *v;HearingTime stamp;
 *revisions=0;*entries=0;
 if(!sleep&&!read&&strcmp(op,"rest"))return 1;
 if(!db||sqlite3_get_autocommit(db))return 0;
 hex_digest((const unsigned char*)source,strlen(source),digest);
 for(i=0;i<15;i++)seed=seed*16+(uint64_t)(digest[i]<='9'?digest[i]-'0':digest[i]-'a'+10);
 prefix=sqlite3_mprintf("virtual-world:small-tower:%s:",epoch);
 key=sqlite3_mprintf("phantasmagorium:minimus-event:%s",digest);
 if(!prefix||!key||!(fp=minimus_fp_new()))goto done;
 /* Never erase or silently replace the historical donor journal. */
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM meta WHERE key=?1 OR key='phantasmagorium:canonical-v05' OR key LIKE 'phantasmagorium:tower-event:%')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0))goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT coalesce(max(json_extract(value,'$.night')),0) FROM meta WHERE substr(key,1,length('phantasmagorium:minimus-event:'))='phantasmagorium:minimus-event:' AND json_extract(value,'$.operation')='sleep'",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 night=sqlite3_column_int64(q,0);if(night<0||night>=LLONG_MAX-1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(night){
  if(sqlite3_prepare_v2(db,"SELECT json_extract(value,'$.rhythm') FROM meta WHERE substr(key,1,length('phantasmagorium:minimus-event:'))='phantasmagorium:minimus-event:' AND json_extract(value,'$.operation')='sleep' AND json_extract(value,'$.night')=?1",-1,&q,NULL)!=SQLITE_OK||!INT(1,night)||sqlite3_step(q)!=SQLITE_ROW)goto done;
  prior=sqlite3_column_int(q,0)+1;if(prior<1||prior>3||sqlite3_step(q)!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;
 }
 /* Same-epoch lived memory only; no fiction, testimony, or unowned cues. */
 if(sqlite3_prepare_v2(db,"SELECT m.id,substr(m.text,1,150) FROM memories m JOIN meta h ON h.key='ipseity:tower-history:acquisition:'||m.id WHERE m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND substr(m.source,1,length(?1))=?1 AND m.created_tick<?2 AND json_extract(h.value,'$.memory_binding.id')=m.id ORDER BY m.created_tick DESC,m.id DESC LIMIT 5",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,prefix)||!INT(2,tick))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  if(n>=5||!(v=col_text(q,0))||!(ids[n]=sqlite3_mprintf("%s",v))||!(v=col_text(q,1))||!(cue[n]=sqlite3_mprintf("%s",v)))goto done;
  n++;
 }
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!n){
  if(sqlite3_prepare_v2(db,"SELECT substr(text,1,150) FROM memories WHERE id=?1 AND source=?2 AND evidence_class='lived_runtime_memory' AND external=0 AND active=1 AND created_tick<=?3",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mid)||!TEXT(2,source)||!INT(3,tick)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(cue[0]=sqlite3_mprintf("%s",v))||!(ids[0]=sqlite3_mprintf("%s",mid)))goto done;
  sqlite3_finalize(q);q=NULL;n=1;
 }
 if(ph_rng_seed(&rng,seed^0x77A5u)||ph_rng_random(&rng,&draw))goto done;
 if(sleep){night++;mode=draw<rhythm[prior][0]?0:draw<rhythm[prior][0]+rhythm[prior][1]?1:2;}
 else mode=1;
 if(ph_rng_seed(&rng,seed^0x72A81u)||ph_rng_random(&rng,&draw))goto done;
 i=(int)(draw*n);if(i<0||i>=n||ph_rng_random(&rng,&draw))goto done;
 chosen=(int)(draw*n);if(n>1&&chosen==i){
  /* Resample uniformly among the other impressions rather than biasing
   * the adjacent memory in recency order. Preserve the existing RNG draw. */
  double residual=draw*n-(double)chosen;
  int other=(int)(residual*(n-1));
  if(other<0||other>=n-1)goto done;
  chosen=other>=i?other+1:other;
 }
 if(ph_rng_random(&rng,&draw))goto done;
 /* Original transformation vocabulary, compact native recombination of
  * two actual remembered impressions, not a verbatim donor night port. */
 /* A rupture is a separate imaginative transformation, not a fixed
  * partner of the first transformation. Keep ordinary nights unchanged. */
 if(sleep&&mode==2){
  double rupture_draw;
  if(ph_rng_random(&rng,&rupture_draw))goto done;
  rupture_index=(int)(rupture_draw*4);
  if(rupture_index<0||rupture_index>=4)goto done;
 }
 if(sleep)report=sqlite3_mprintf("I was revisiting a familiar scene. I remembered \"%s\" and then \"%s\". %s%s%s",cue[i],cue[chosen],
  mode==0?"I carried on with my occupation and the room fell quiet.":transformations[(int)(draw*4)],
  mode==2?" ":"",mode==2?ruptures[rupture_index]:"");
 else report=sqlite3_mprintf("I imagine those impressions, \"%s\" and \"%s\", together in a scene that I did not witness. %s",cue[i],cue[chosen],transformations[(int)(draw*4)]);
 if(!report||ph_rng_seed(&rng,seed^0xFEEDu)||ph_rng_random(&rng,&draw))goto done;
 value=draw; /* legacy waking fancy only */
 if(sleep&&ph_night_stats(seed,mode==2,&value,&impact))goto done;
 if(sqlite3_prepare_v2(db,"INSERT INTO meta(key,value) VALUES(?1,json_object('version','minimus-compact-native-v1','source_memory_id',?2,'source_sha256',?3,'operation',?4,'night',?5,'rhythm',?6,'report',?7,'recall_strength',?8,'impact',CASE WHEN ?4='sleep' THEN ?11 ELSE NULL END,'recall_model',CASE WHEN ?4='sleep' THEN 'undertow-v2-beta-v05' ELSE 'compact-waking' END,'cue_ids',json_array(?9,?10),'epistemic_status',CASE WHEN ?4='sleep' THEN 'dreamed_not_lived' ELSE 'hypothetical_only' END,'factual_memory_eligible',json('false'),'world_authority',json('false'),'motor_authority',json('false')))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||!TEXT(2,mid)||!TEXT(3,digest)||!TEXT(4,op)||!INT(5,night)||!INT(6,mode)||!TEXT(7,report)||sqlite3_bind_double(q,8,value)!=SQLITE_OK||!TEXT(9,ids[i])||!TEXT(10,ids[chosen])||sqlite3_bind_double(q,11,impact)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sleep){
  if(sqlite3_prepare_v2(db,"SELECT json_extract(value,'$.night'),json_extract(value,'$.recall_strength'),json_extract(value,'$.report'),key,json_extract(value,'$.impact'),json_type(value,'$.report') FROM meta WHERE substr(key,1,length('phantasmagorium:minimus-event:'))='phantasmagorium:minimus-event:' AND json_extract(value,'$.operation')='sleep' ORDER BY json_extract(value,'$.night') DESC LIMIT 90",-1,&q,NULL)!=SQLITE_OK)goto done;
  while((rc=sqlite3_step(q))==SQLITE_ROW){
   /* JSON scalars and containers can be coerced to C strings by SQLite.
    * A nonempty, genuine report string is required before recall. */
   if(sqlite3_column_type(q,5)!=SQLITE_TEXT||!(v=col_text(q,5))||strcmp(v,"text")||
      sqlite3_column_type(q,2)!=SQLITE_TEXT||!(v=col_text(q,2))||!*v||
      sqlite3_column_bytes(q,2)!=(int)strlen(v))goto done;
   if(nn>=90||!(v=col_text(q,2))||!(journal[nn]=sqlite3_mprintf("%s",v))||!(v=col_text(q,3))||!(journal_key[nn]=sqlite3_mprintf("%s",v)))goto done;
   /* Validate raw journal values before coercion, subtraction or decay. */
   if(sqlite3_column_type(q,0)!=SQLITE_INTEGER||(sqlite3_column_type(q,1)!=SQLITE_FLOAT&&sqlite3_column_type(q,1)!=SQLITE_INTEGER))goto done;
   days[nn]=sqlite3_column_int64(q,0);value=sqlite3_column_double(q,1);
   if(days[nn]<1||days[nn]>night||!isfinite(value)||value<0.||value>1.)goto done;
   if(sqlite3_column_type(q,4)!=SQLITE_FLOAT&&sqlite3_column_type(q,4)!=SQLITE_INTEGER)goto done;
   journal_impact[nn]=sqlite3_column_double(q,4);
   if(!isfinite(journal_impact[nn])||journal_impact[nn]<0.||journal_impact[nn]>1.)goto done;
   strength[nn]=value*pow(.93,(double)(night-days[nn]));mask[nn]=1;nn++;
  }
  if(rc!=SQLITE_DONE||!nn||ph_rng_seed(&rng,seed)||ph_rng_random(&rng,&draw))goto done;
  sqlite3_finalize(q);q=NULL;
  chosen=ph_recall_index(days,strength,mask,(size_t)nn,7,.25,draw);if(chosen< -1||chosen>=nn)goto done;
  if(ph_recall_text(chosen<0?NULL:journal[chosen],recall,sizeof recall)!=(chosen>=0))goto done;
  if(chosen>=0){
   if(minimus_fp_subject_v2(fp,(const unsigned char*)recall,strlen(recall),0)!=1||!hearing_time(db,&stamp))goto done;
   hearing_id("mem_",rid);recall_source=sqlite3_mprintf("phantasmagorium:dream-recollection:%s",digest);
   if(!recall_source||sqlite3_prepare_v2(db,"INSERT INTO memories(id,created_tick,updated_tick,kind,text,source,evidence_class,external,confidence,authored,base_salience,tags_json,source_event_id) VALUES(?1,?2,?2,'dream_recollection',?3,?4,'dreamed_not_lived',1,1.0,0,?5,'[\"dream\", \"fictional\", \"nonfactual\"]',NULL)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,rid)||!INT(2,tick)||!TEXT(3,recall)||!TEXT(4,recall_source)||sqlite3_bind_double(q,5,.35+.30*journal_impact[chosen])!=SQLITE_OK||sqlite3_step(q)!=SQLITE_DONE)goto done;
   sqlite3_finalize(q);q=NULL;
   if(sqlite3_prepare_v2(db,"INSERT INTO memory_timecodes(memory_id,recorded_tick,recorded_utc,recorded_bmt_date,recorded_beat,recording_status,event_time_basis) VALUES(?1,?2,?3,?4,?5,'runtime_recorded','unknown')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,rid)||!INT(2,tick)||!TEXT(3,stamp.recorded)||!TEXT(4,stamp.date)||!TEXT(5,stamp.beat)||sqlite3_step(q)!=SQLITE_DONE)goto done;
   sqlite3_finalize(q);q=NULL;
   if(!co_memory_fingerprint(db,rid,hash)||!(binding=sqlite3_mprintf("{\"fingerprint\":\"%s\",\"id\":\"%s\"}",hash,rid)))goto done;
   if(sqlite3_prepare_v2(db,"INSERT INTO meta(key,value) VALUES('ipseity:memory-plane:v1:'||?1,'{\"diary_fragment\": false, \"plane\": \"owned\"}')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,rid)||sqlite3_step(q)!=SQLITE_DONE)goto done;
   sqlite3_finalize(q);q=NULL;
  }
 }else {chosen=-1;snprintf(recall,sizeof recall,"%s",report);if(minimus_fp_subject_v2(fp,(const unsigned char*)recall,strlen(recall),0)!=1)goto done;}
 /* No recall is a valid night. No artificial memory or feeling is invented. */
 if(!sleep||chosen>=0){
  if(sqlite3_prepare_v2(db,"SELECT json_array(json_object('attribution',?1,'external',json('true'),'mode',?2,'organ','Phantasmagorium','source_refs',CASE WHEN ?3 IS NULL THEN json_array(?4) ELSE json_array(?4,?3) END,'text',?5))",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,sleep?"dreamed":"imagined")||!TEXT(2,sleep?"recollection":"internal_thought")||sqlite3_bind_text(q,3,sleep?rid:NULL,-1,SQLITE_TRANSIENT)!=SQLITE_OK||!TEXT(4,sleep?journal_key[chosen]:key)||!TEXT(5,recall)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(entry=sqlite3_mprintf("%s",v)))goto done;
  sqlite3_finalize(q);q=NULL;
  raw=sqlite3_mprintf(PREFIX "imagination:%s",digest);
  if(!raw||!co_append_entry(db,raw,"imagination",entry,binding,tick))goto done;
  *entries=1;
 }
 /* Link the recollection to the actual selected journal, not necessarily
  * the current night's cues. These are provenance, never factual evidence. */
 if(sqlite3_prepare_v2(db,"UPDATE meta SET value=json_set(value,'$.recollection_memory_id',?2,'$.recalled_night',?3,'$.recalled_event_key',?4,'$.recalled_source_memory_id',(SELECT json_extract(j.value,'$.source_memory_id') FROM meta j WHERE j.key=?4),'$.recalled_impact',(SELECT json_extract(j.value,'$.impact') FROM meta j WHERE j.key=?4),'$.recalled_base_salience',(SELECT base_salience FROM memories WHERE id=?2),'$.recalled_cue_ids',json((SELECT json_extract(j.value,'$.cue_ids') FROM meta j WHERE j.key=?4))) WHERE key=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||sqlite3_bind_text(q,2,sleep&&chosen>=0?rid:NULL,-1,SQLITE_TRANSIENT)!=SQLITE_OK||(sleep&&chosen>=0?!INT(3,days[chosen]):sqlite3_bind_null(q,3)!=SQLITE_OK)||sqlite3_bind_text(q,4,sleep&&chosen>=0?journal_key[chosen]:NULL,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT minimus_clock(0)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 *revisions=1+*entries;ok=1;
 done:sqlite3_finalize(q);minimus_fp_free(fp);sqlite3_free(prefix);sqlite3_free(key);sqlite3_free(report);sqlite3_free(entry);sqlite3_free(binding);sqlite3_free(recall_source);sqlite3_free(raw);
 for(i=0;i<5;i++){sqlite3_free(cue[i]);sqlite3_free(ids[i]);}for(i=0;i<90;i++){sqlite3_free(journal[i]);sqlite3_free(journal_key[i]);}return ok;
}
#endif
