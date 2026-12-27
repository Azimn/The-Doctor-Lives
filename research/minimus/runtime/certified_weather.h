/* AS-004: source-bound persistent Affectus weather. Same owning BrainStore,
 * same history and transaction; no independently advancing emotional agent.
 * Original donor equations, seed, social driver and felt report. The native
 * envelope stores exact floating-point strings and a bounded trajectory,
 * with append-only receipts on disk, instead of an ever-growing JSON array.
 * Existing Python envelopes are refused pending explicit migration. */
#ifndef MINIMUS_CERTIFIED_WEATHER_H
#define MINIMUS_CERTIFIED_WEATHER_H
#include "../m3/weather_sensus.h"
#include "tower_weather_drivers.h"
#include "../phantasmagorium/ph_rng.h"
#define CO_WEATHER_META "six_organ_canonical_weather_v1"
#define CO_WEATHER_SCHEMA "pretorius.canonical-affectus-weather.native.v1"
#define CO_WEATHER_DONOR "904bf11861700739ccc03d4b0d4340ff3422a7d3"
static const char *co_weather_dims[]={"valence","arousal","security","fatigue"};
static const char *co_weather_words[4][4]={
 {"I feel rather discontented.","I feel rather pleased.","I feel my mood lifting.","I feel my mood sinking."},
 {"I feel subdued.","I feel stirred up.","I feel increasingly alert.","I feel myself settling."},
 {"I feel uneasy.","I feel secure.","I feel more at ease.","I feel less secure."},
 {"I feel rested.","I feel weary.","I feel weariness growing.","I feel weariness easing."}};
static int co_weather_seed(M3Weather *w){
 PhRng rng;unsigned i;
 memset(w,0,sizeof *w);if(ph_rng_seed(&rng,1842)!=0)return 0;
 memcpy(w->rng.mt,rng.w,sizeof w->rng.mt);w->rng.index=rng.index;
 for(i=0;i<8;i++)w->sens[i]=1.;
 w->tick=-1;return 1;
}
static int co_weather_num(sqlite3_str *out,double v,int exact){
 char buf[64];if(!isfinite(v)||!sd_double(v,buf))return 0;
 if(exact)sqlite3_str_appendf(out,"\"%s\"",buf);else sqlite3_str_appendall(out,buf);
 return sqlite3_str_errcode(out)==SQLITE_OK;
}
static int co_weather_vec(sqlite3_str *out,const double *v,unsigned n,int exact){
 unsigned i;sqlite3_str_appendchar(out,1,'[');
 for(i=0;i<n;i++){
  if(i)sqlite3_str_appendchar(out,1,',');
  if(!co_weather_num(out,v[i],exact))return 0;
 }
 sqlite3_str_appendchar(out,1,']');return sqlite3_str_errcode(out)==SQLITE_OK;
}
static int co_weather_parse(sqlite3_stmt *q,int i,double *out){
 const char *v,*p,*digits="0123456789";char *end;double value;
 if(sqlite3_column_type(q,i)!=SQLITE_TEXT)return 0;
 v=col_text(q,i);
 if(!v||!*v||strlen(v)!=(size_t)sqlite3_column_bytes(q,i))return 0;
 /* The envelope stores decimal strings. strtod also accepts whitespace,
  * hex floats and other forms the checkpoint writer never produces. */
 p=v+(*v=='-');
 if(*p=='0')p++;
 else{
  if(*p<'1'||*p>'9')return 0;
  p+=strspn(p,digits);
 }
 if(*p=='.'){
  p++;
  if(*p<'0'||*p>'9')return 0;
  p+=strspn(p,digits);
 }
 const char *mantissa_end=p;
 if(*p=='e'||*p=='E'){
  p++;
  if(*p=='+'||*p=='-')p++;
  if(*p<'0'||*p>'9')return 0;
  p+=strspn(p,digits);
 }
 if(*p)return 0;
 value=strtod(v,&end);
 if(end!=p||!isfinite(value))return 0;
 /* Preserve representable subnormals but reject nonzero input lost to zero. */
 if(value==0.)for(p=v;p<mantissa_end;p++)if(*p>='1'&&*p<='9')return 0;
 *out=value;
 return 1;
}
static int co_weather_array(sqlite3 *db,const char *raw,const char *path,double *out,unsigned n){
 sqlite3_stmt *q=NULL;unsigned i=0;int rc,ok=0;
 if(sqlite3_prepare_v2(db,"SELECT value,type FROM json_each(?1,?2) WHERE json_type(?1,?2)='array' ORDER BY CAST(key AS INTEGER)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,raw)||!TEXT(2,path))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){if(i>=n||!eq(q,1,"text")||!co_weather_parse(q,0,out+i))goto done;i++;}
 ok=rc==SQLITE_DONE&&i==n;
 done:sqlite3_finalize(q);return ok;
}
static int co_weather_checkpoint_valid(const M3Weather *w){
 double levels[4],mod[4],confidence;
 char dirs[4];
 unsigned i;
 uint32_t live_bits;
 if(!w||!w->count||m3_weather_read(w,levels,dirs,mod,&confidence)!=0)return 0;
 /* The step copies state into the newest row. Both use exact encoding. */
 for(i=0;i<4;i++)if(w->state[i]!=w->traj[w->count-1][i])return 0;
 /* The next MT twist discards the low 31 bits of the first word. */
 live_bits=w->rng.mt[0]&UINT32_C(0x80000000);
 for(i=1;i<624;i++)live_bits|=w->rng.mt[i];
 return live_bits!=0;
}
static int co_weather_decode(sqlite3 *db,const char *raw,M3Weather *out,sqlite3_int64 *cursor_out){
 /* Publish the state and cursor together only after complete validation. */
 M3Weather candidate,*w=&candidate;
 sqlite3_int64 candidate_cursor=0,*cursor=&candidate_cursor;
 sqlite3_stmt *q=NULL;sqlite3_int64 tick,seq,idx;unsigned i=0,j;int rc,ok=0;char path[64];
 memset(w,0,sizeof *w);
 if(sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.schema'),json_extract(?1,'$.donor_sha'),json_extract(?1,'$.seed'),json_extract(?1,'$.last_tick'),json_extract(?1,'$.event_seq'),json_extract(?1,'$.cursor'),json_array_length(?1,'$.trajectory'),json_extract(?1,'$.rng_state[0]'),json_extract(?1,'$.rng_state[1][624]'),json_extract(?1,'$.rng_state[2]'),json_array_length(?1,'$.rng_state[1]')"
 /* Reject ambiguous top-level fields, including escaped spellings of
  * the same key. json_each exposes decoded names independent of order. */
 " WHERE NOT EXISTS (SELECT 1 FROM json_each(?1) GROUP BY key HAVING count(*)>1)"
 " AND json_array_length(?1,'$.rng_state')=3 AND json_type(?1,'$.seed')='integer'"
 " AND json_type(?1,'$.last_tick')='integer' AND json_type(?1,'$.event_seq')='integer'"
 " AND json_type(?1,'$.cursor')='integer' AND json_type(?1,'$.rng_state[0]')='integer'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,raw)||sqlite3_step(q)!=SQLITE_ROW||!eq(q,0,CO_WEATHER_SCHEMA)||!eq(q,1,CO_WEATHER_DONOR)||sqlite3_column_int64(q,2)!=1842||sqlite3_column_int64(q,7)!=3||sqlite3_column_int(q,10)!=625)goto done;
 /* Reject numbers outside SQLite's signed integer domain before conversion. */
 for(j=2;j<=5;j++)if(sqlite3_column_type(q,j)!=SQLITE_INTEGER)goto done;
 tick=sqlite3_column_int64(q,3);seq=sqlite3_column_int64(q,4);*cursor=sqlite3_column_int64(q,5);idx=sqlite3_column_int64(q,8);
 w->count=(uint32_t)sqlite3_column_int64(q,6);
 if(tick<1||seq<0||*cursor<1||idx<0||idx>624||w->count!=(uint32_t)(tick<8?tick:8))goto done;
 w->tick=tick;w->seq=(uint64_t)seq;w->rng.index=(uint32_t)idx;
 if(sqlite3_column_type(q,9)!=SQLITE_NULL){if(!co_weather_parse(q,9,&w->rng.cache))goto done;w->rng.cached=1;}
 sqlite3_finalize(q);q=NULL;
 if(!co_weather_array(db,raw,"$.state",w->state,4)||!co_weather_array(db,raw,"$.sensitivity",w->sens,8)||!co_weather_array(db,raw,"$.opponent",w->opp,8))goto done;
 for(j=0;j<w->count;j++){snprintf(path,sizeof path,"$.trajectory[%u]",j);if(!co_weather_array(db,raw,path,w->traj[j],4))goto done;}
 if(sqlite3_prepare_v2(db,"SELECT value,type FROM json_each(?1,'$.rng_state[1]') ORDER BY CAST(key AS INTEGER)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,raw))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  sqlite3_int64 word=sqlite3_column_int64(q,0);
  if(i>624||!eq(q,1,"integer")||sqlite3_column_type(q,0)!=SQLITE_INTEGER||word<0||word>UINT32_MAX)goto done;
  if(i<624){
   w->rng.mt[i]=(uint32_t)word;
  }else if(word!=idx)goto done;
  i++;
 }
 ok=rc==SQLITE_DONE&&i==625&&co_weather_checkpoint_valid(w);
 done:
 sqlite3_finalize(q);
 if(ok){*out=candidate;*cursor_out=candidate_cursor;}
 return ok;
}
/* 1 physical table, 0 absent, -1 unverifiable or derived history.
 * A view can supply plausible ticks even when the receipt is missing. */
static int co_weather_receipt_table(sqlite3 *db){
 sqlite3_stmt *q=NULL;
 if(!db || sqlite3_prepare_v2(db,"SELECT type,rootpage FROM main.sqlite_master WHERE name="
    "'minimus_affectus_events' COLLATE NOCASE AND type IN ('table','view')",
    -1,&q,NULL)!=SQLITE_OK)return -1;
 int rc=sqlite3_step(q);
 int result=rc==SQLITE_DONE ? 0 : -1;
 if(rc==SQLITE_ROW && col_text(q,0) && !strcmp(col_text(q,0),"table") &&
    sqlite3_column_type(q,1)==SQLITE_INTEGER && sqlite3_column_int64(q,1)>0 &&
    sqlite3_step(q)==SQLITE_DONE)result=1;
 return sqlite3_finalize(q)==SQLITE_OK ? result : -1;
}
/* The snapshot and its receipt are written in one host transaction.
 * Check both indexed high-water marks and the retained trajectory window.
 * Indexed minima keep the origin visible after the window fills.
 * Waking ticks may skip, but every weather step needs its own receipt. */
static int co_weather_receipt_matches(sqlite3 *db,const M3Weather *weather,sqlite3_int64 cursor){
 sqlite3_stmt *q=NULL;
 sqlite3_int64 previous=0;
 uint32_t seen=0;
 int rc,ok=0;
 if(co_weather_receipt_table(db)!=1)return 0;
 if(sqlite3_prepare_v2(db,
   "SELECT weather_tick,waking_tick,(SELECT max(waking_tick) FROM main.minimus_affectus_events)"
   ",(SELECT min(weather_tick) FROM main.minimus_affectus_events)"
   ",(SELECT min(waking_tick) FROM main.minimus_affectus_events)"
   ",(SELECT waking_tick FROM main.minimus_affectus_events WHERE weather_tick=1)"
   " FROM main.minimus_affectus_events ORDER BY weather_tick DESC LIMIT 9",
   -1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  sqlite3_int64 wake;
  if( sqlite3_column_type(q,0)!=SQLITE_INTEGER ||
     sqlite3_column_type(q,1)!=SQLITE_INTEGER ||
     sqlite3_column_int64(q,0)!=weather->tick-seen)goto done;
  wake=sqlite3_column_int64(q,1);
  if(wake<1 || (seen && wake>=previous))goto done;
  if(!seen && (wake!=cursor || sqlite3_column_type(q,2)!=SQLITE_INTEGER ||
               sqlite3_column_int64(q,2)!=cursor ||
               sqlite3_column_type(q,3)!=SQLITE_INTEGER || sqlite3_column_int64(q,3)!=1 ||
               sqlite3_column_type(q,4)!=SQLITE_INTEGER || sqlite3_column_int64(q,4)<1 ||
               sqlite3_column_type(q,5)!=SQLITE_INTEGER ||
               sqlite3_column_int64(q,5)!=sqlite3_column_int64(q,4)))goto done;
  previous=wake;
  seen++;
 }
 ok=rc==SQLITE_DONE && seen==weather->count+(weather->tick>8) && seen>0;
 done:
 sqlite3_finalize(q);
 return ok;
}
/* Optional linear audit for maintenance inside the caller's read snapshot.
 * Normal modulation only visits the window and its immediate predecessor. */
static inline int co_weather_history_valid(sqlite3 *db,const M3Weather *weather,sqlite3_int64 cursor){
 sqlite3_stmt *q=NULL;
 sqlite3_int64 tick=0,wake=0;
 int rc;
 if(!db || !weather || weather->tick<1 || cursor<1 || co_weather_receipt_table(db)!=1 ||
    sqlite3_prepare_v2(db,"SELECT weather_tick,waking_tick FROM main.minimus_affectus_events ORDER BY weather_tick",
                       -1,&q,NULL)!=SQLITE_OK)return 0;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  if(tick>=weather->tick || sqlite3_column_type(q,0)!=SQLITE_INTEGER ||
     sqlite3_column_type(q,1)!=SQLITE_INTEGER || sqlite3_column_int64(q,0)!=tick+1 ||
     sqlite3_column_int64(q,1)<=wake)break;
  tick++;
  wake=sqlite3_column_int64(q,1);
 }
 sqlite3_finalize(q);
 return rc==SQLITE_DONE && tick==weather->tick && wake==cursor;
}
/* Validate the stored type and full UTF-8 length before copying to C text.
 * Missing is distinct from malformed for initial activation. */
/* A missing checkpoint is ordinary only before the first receipt.
 * Use the caller's snapshot and never create a table while checking. */
static int co_weather_no_history(sqlite3 *db){
 sqlite3_stmt *q=NULL;
 int rc,table=co_weather_receipt_table(db);
 if(table==0)return 1;
 if(table!=1 || sqlite3_prepare_v2(db,"SELECT 1 FROM main.minimus_affectus_events LIMIT 1",
     -1,&q,NULL)!=SQLITE_OK)return 0;
 rc=sqlite3_step(q);
 return sqlite3_finalize(q)==SQLITE_OK && rc==SQLITE_DONE;
}
/* Check storage before reading a checkpoint or interpreting absence.
 * table_xinfo marks generated and hidden columns with nonzero flags. */
static int co_weather_meta_stored(sqlite3 *db){
 sqlite3_stmt *q=NULL;
 int rc,fields=0;
 if(sqlite3_prepare_v2(db,"SELECT 1 FROM main.sqlite_master WHERE type='table' "
    "AND name='meta' COLLATE NOCASE AND rootpage>0",-1,&q,NULL)!=SQLITE_OK)return 0;
 int physical=sqlite3_step(q)==SQLITE_ROW && sqlite3_step(q)==SQLITE_DONE;
 if(sqlite3_finalize(q)!=SQLITE_OK || !physical)return 0;
 q=NULL;
 if(sqlite3_prepare_v2(db,"PRAGMA main.table_xinfo(meta)",-1,&q,NULL)!=SQLITE_OK)return 0;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *name=col_text(q,1);
  if(!name || sqlite3_column_type(q,6)!=SQLITE_INTEGER || sqlite3_column_int(q,6)!=0)continue;
  if(!sqlite3_stricmp(name,"key"))fields|=1;
  if(!sqlite3_stricmp(name,"value"))fields|=2;
 }
 return sqlite3_finalize(q)==SQLITE_OK && rc==SQLITE_DONE && fields==3;
}
static int co_weather_load_meta(sqlite3 *db,char **out){
 sqlite3_stmt *q=NULL;
 int rc,failed=1;
 char *copy=NULL;
 *out=NULL;
 if(!co_weather_meta_stored(db))return 1;
 if(sqlite3_prepare_v2(db,"SELECT value,key FROM main.meta WHERE key='" CO_WEATHER_META "'",
                       -1,&q,NULL)!=SQLITE_OK)goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_ROW){
  /* A schema collation can match an alias. Reject it explicitly so a
   * malformed key cannot masquerade as either a checkpoint or absence. */
  const char *text,*key;
  if(sqlite3_column_type(q,0)!=SQLITE_TEXT || sqlite3_column_type(q,1)!=SQLITE_TEXT)goto done;
  key=col_text(q,1);
  if(!key || (size_t)sqlite3_column_bytes(q,1)!=sizeof(CO_WEATHER_META)-1 ||
     strcmp(key,CO_WEATHER_META))goto done;
  text=col_text(q,0);
  if(!text || !*text || strlen(text)!=(size_t)sqlite3_column_bytes(q,0))goto done;
  copy=sqlite3_mprintf("%s",text);
  if(!copy)goto done;
  rc=sqlite3_step(q);
 }
 failed=rc!=SQLITE_DONE;
 done:
 if(sqlite3_finalize(q)!=SQLITE_OK || failed){sqlite3_free(copy);return 1;}
 if(!copy && !co_weather_no_history(db))return 1;
 *out=copy;
 return 0;
}
/* -1 invalid, 0 inactive, 1 ready for the host acquisition checks. */
static int co_weather_prepare_advance(sqlite3 *db,sqlite3_int64 wake,int start,const char *world_op,
                                      M3Weather *state,sqlite3_int64 *position,int *initial){
 M3Weather weather;
 sqlite3_int64 cursor=-1;
 int world_start=0,ok=-1;
 char *raw=NULL;
 if(co_weather_load_meta(db,&raw))goto done;
 if(!raw&&!start&&!world_op){ok=0;goto done;}
 world_start=!raw&&world_op&&!start;
 if((raw&&start)||(!raw&&!co_weather_seed(&weather))||(raw&&(!co_weather_decode(db,raw,&weather,&cursor)||!co_weather_receipt_matches(db,&weather,cursor)))||wake<=cursor||weather.tick==LLONG_MAX||weather.seq>=LLONG_MAX-3)goto done;
 *state=weather;*position=cursor;*initial=world_start;ok=1;
 done:sqlite3_free(raw);return ok;
}
static int co_weather_read_modulation(sqlite3 *db,double mod[4],int *active,int restart){
 M3Weather weather;char *raw=NULL,dirs[4];double levels[4],confidence;sqlite3_int64 cursor;int ok=0;
 *active=0;mod[0]=mod[3]=1.;mod[1]=mod[2]=0.;
 if(co_weather_load_meta(db,&raw))goto done;
 if(!raw){ok=!restart;goto done;}
 if(!co_weather_decode(db,raw,&weather,&cursor)||!co_weather_receipt_matches(db,&weather,cursor)||
    (restart && !co_weather_history_valid(db,&weather,cursor))||
    m3_weather_read(&weather,levels,dirs,mod,&confidence)!=0)goto done;
 *active=1;ok=1;
 done:sqlite3_free(raw);return ok;
}
static int co_weather_modulation(sqlite3 *db,double mod[4],int *active){
 return co_weather_read_modulation(db,mod,active,0);
}
/* Validate within a caller transaction, including provisional repairs.
 * This result alone cannot establish that a repair survived commit. */
static inline int co_weather_validate_local(sqlite3 *db,double mod[4],int *active){
 /* A shared-cache reader may otherwise consume another connection's
  * uncommitted repairs. Never change the caller's isolation settings. */
 sqlite3_stmt *q=NULL;
 int isolated=db && !sqlite3_get_autocommit(db) &&
    sqlite3_prepare_v2(db,"PRAGMA read_uncommitted",-1,&q,NULL)==SQLITE_OK &&
    sqlite3_step(q)==SQLITE_ROW && sqlite3_column_type(q,0)==SQLITE_INTEGER &&
    sqlite3_column_int(q,0)==0 && sqlite3_step(q)==SQLITE_DONE;
 if(sqlite3_finalize(q)!=SQLITE_OK || !isolated){
  *active=0;mod[0]=mod[3]=1.;mod[1]=mod[2]=0.;
  return 0;
 }
 return co_weather_read_modulation(db,mod,active,1);
}
/* Restart requires a read snapshot on main. A released savepoint still
 * belongs to its outer writer. Never commit or roll back for the caller. */
static inline int co_weather_restart_modulation(sqlite3 *db,double mod[4],int *active){
#ifdef SQLITE_TXN_WRITE
 if(db){
  int state=sqlite3_txn_state(db,"main");
  if(state==SQLITE_TXN_NONE || state==SQLITE_TXN_READ)
   return co_weather_validate_local(db,mod,active);
 }
#else
 /* Without transaction introspection we cannot certify restart. */
 (void)db;
#endif
 *active=0;mod[0]=mod[3]=1.;mod[1]=mod[2]=0.;
 return 0;
}
/* Internal formatter. Persist only through co_weather_encode. */
static char *co_weather_format(sqlite3 *db,const M3Weather *w,sqlite3_int64 cursor){
 sqlite3_str *out;char *result;unsigned i;int ok=0;
 /* Check the decoder's counter domain before narrowing seq or indexing traj. */
 if(!w||cursor<1||w->tick<1||w->seq>(uint64_t)INT64_MAX||
    w->count!=(uint32_t)(w->tick<8?w->tick:8))return NULL;
 out=sqlite3_str_new(db);
 if(!out)return NULL;
 sqlite3_str_appendf(out,"{\"schema\":\"%s\",\"donor_sha\":\"%s\",\"seed\":1842,\"last_tick\":%lld,\"event_seq\":%lld,\"cursor\":%lld,\"state\":",CO_WEATHER_SCHEMA,CO_WEATHER_DONOR,(long long)w->tick,(long long)w->seq,(long long)cursor);
 if(!co_weather_vec(out,w->state,4,1))goto done;
 sqlite3_str_appendall(out,",\"sensitivity\":");if(!co_weather_vec(out,w->sens,8,1))goto done;
 sqlite3_str_appendall(out,",\"opponent\":");if(!co_weather_vec(out,w->opp,8,1))goto done;
 sqlite3_str_appendall(out,",\"trajectory\":[");
 for(i=0;i<w->count;i++){if(i)sqlite3_str_appendchar(out,1,',');if(!co_weather_vec(out,w->traj[i],4,1))goto done;}
 sqlite3_str_appendall(out,"],\"rng_state\":[3,[");
 for(i=0;i<624;i++)sqlite3_str_appendf(out,"%u,",w->rng.mt[i]);
 sqlite3_str_appendf(out,"%u],",w->rng.index);
 if(w->rng.cached){if(!co_weather_num(out,w->rng.cache,1))goto done;}else sqlite3_str_appendall(out,"null");
 sqlite3_str_appendall(out,"]}");ok=sqlite3_str_errcode(out)==SQLITE_OK;
 done:result=sqlite3_str_finish(out);if(!ok){sqlite3_free(result);return NULL;}return result;
}
static char *co_weather_encode(sqlite3 *db,const M3Weather *w,sqlite3_int64 cursor){
 if(!co_weather_checkpoint_valid(w))return NULL;
 return co_weather_format(db,w,cursor);
}
static int co_weather_clock(sqlite3 *db){
 sqlite3_stmt *q=NULL;int ok=sqlite3_prepare_v2(db,"SELECT minimus_clock(0)",-1,&q,NULL)==SQLITE_OK&&sqlite3_step(q)==SQLITE_ROW;
 sqlite3_finalize(q);return ok;
}
static int co_weather_feeling(sqlite3_str *out,const char *memory,const char *line,int *count,void *fp){
 if(minimus_fp_subject_v2(fp,(const unsigned char*)line,strlen(line),0)!=1)return 0;
 if((*count)++)sqlite3_str_appendchar(out,1,',');
 sqlite3_str_appendf(out,"{\"attribution\":\"unknown\",\"external\":false,\"mode\":\"feeling\",\"organ\":\"Affectus\",\"source_refs\":[");
 if(!bridge_json(out,memory))return 0;
 sqlite3_str_appendall(out,"],\"text\":");if(!bridge_json(out,line))return 0;
 sqlite3_str_appendchar(out,1,'}');return sqlite3_str_errcode(out)==SQLITE_OK;
}
/* Use the existing donor's arousal-only novelty channel for recalled imagery.
 * Impact is a provisional magnitude mapping, not factual or signed valence.
 * Both the current acquisition and the actual selected dream must match. */
static int co_weather_dream_driver(sqlite3 *db,sqlite3_int64 wake,const char *source,const char *memory,M3WeatherDriver *out,char **recall){
 sqlite3_stmt *q=NULL;char digest[65];const char *id;double impact;int ok=-1;
 hex_digest((const unsigned char*)source,strlen(source),digest);
 if(sqlite3_prepare_v2(db,
 "SELECT json_extract(j.value,'$.recollection_memory_id'),json_extract(j.value,'$.recalled_impact'),m.id,"
 "json_extract(p.value,'$.impact') FROM main.meta j "
 "LEFT JOIN main.memories m ON m.id=json_extract(j.value,'$.recollection_memory_id') AND m.active=1 AND m.external=1 "
 "AND m.kind='dream_recollection' AND m.evidence_class='dreamed_not_lived' AND m.created_tick=?3 "
 "AND m.source='phantasmagorium:dream-recollection:'||?1 "
 "LEFT JOIN main.meta h ON h.key='ipseity:memory-plane:v1:'||m.id "
 "LEFT JOIN main.meta p ON p.key=json_extract(j.value,'$.recalled_event_key') "
 "AND substr(p.key,1,length('phantasmagorium:minimus-event:'))='phantasmagorium:minimus-event:' "
 "AND json_extract(p.value,'$.operation')='sleep' "
 "AND json_extract(p.value,'$.night')=json_extract(j.value,'$.recalled_night') "
 "WHERE j.key='phantasmagorium:minimus-event:'||?1 AND json_extract(j.value,'$.source_sha256')=?1 "
 "AND json_extract(j.value,'$.source_memory_id')=?2 AND json_extract(j.value,'$.operation')='sleep' "
 "AND json_type(j.value,'$.factual_memory_eligible')='false' "
 "AND json_type(j.value,'$.world_authority')='false' AND json_type(j.value,'$.motor_authority')='false' "
 "AND (m.id IS NULL OR json_extract(h.value,'$.plane')='owned')",-1,&q,NULL)!=SQLITE_OK||
 !TEXT(1,digest)||!TEXT(2,memory)||!INT(3,wake)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 if(sqlite3_column_type(q,0)==SQLITE_NULL){
  if(sqlite3_column_type(q,1)==SQLITE_NULL&&sqlite3_step(q)==SQLITE_DONE)ok=0;
  goto done;
 }
 id=col_text(q,2);if(!id||!eq(q,0,id)||
 (sqlite3_column_type(q,1)!=SQLITE_FLOAT&&sqlite3_column_type(q,1)!=SQLITE_INTEGER)||
 (sqlite3_column_type(q,3)!=SQLITE_FLOAT&&sqlite3_column_type(q,3)!=SQLITE_INTEGER))goto done;
 impact=sqlite3_column_double(q,1);
 if(!isfinite(impact)||impact<0.||impact>1.||impact!=sqlite3_column_double(q,3))goto done;
 if(!(*recall=sqlite3_mprintf("%s",id))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 out->kind=4;out->magnitude=impact;ok=1;
 done:sqlite3_finalize(q);return ok;
}
static int co_weather_apply(sqlite3 *db,sqlite3_int64 wake,const char *memory,int start,int *advanced,const char *world_op){
 sqlite3_stmt *q=NULL;sqlite3_str *builder=NULL;M3Weather weather;M3WeatherDriver driver[3];M3WeatherReceipt receipt[3];
 char *snapshot=NULL,*source=NULL,*event=NULL,*content=NULL,*report=NULL,*key=NULL,*binding=NULL,*dream_memory=NULL;
 char fingerprint[65],dirs[4],number[64];double levels[4],mod[4],confidence,valence;sqlite3_int64 cursor=-1;
 const char *v;void *fp=NULL;int ok=0,n=0,count=0,i,world_start=0;
 *advanced=0;
 int ready=co_weather_prepare_advance(db,wake,start,world_op,&weather,&cursor,&world_start);
 if(ready<=0){ok=ready==0;goto done;}
 /* Bind to actual current owned perception. The caller is either the
  * in-flight authenticated acquisition or start after its durable receipt. */
 if(sqlite3_prepare_v2(db,"SELECT m.source,e.id,json_extract(e.payload_json,'$.actor'),json_extract(e.payload_json,'$.scalars.valence'),json_extract(h.value,'$.memory_binding.fingerprint'),m.text FROM main.memories m JOIN main.events e ON e.id=m.source_event_id JOIN main.meta h ON h.key='ipseity:tower-history:acquisition:'||m.id WHERE m.id=?1 AND m.created_tick=?2 AND e.tick=?2 AND m.active=1 AND m.external=0 AND e.external=0 AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class AND m.kind=e.kind AND m.source=e.source AND ((?3=0 AND m.kind IN ('observation','social') AND substr(m.source,1,length('laboratory-home:sensory:'))='laboratory-home:sensory:') OR (?3=1 AND m.kind IN ('virtual_world_observation','social') AND substr(m.source,1,length('virtual-world:small-tower:'))='virtual-world:small-tower:')) AND json_extract(e.payload_json,'$.text')=m.text AND json_extract(h.value,'$.memory_binding.id')=m.id",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,memory)||!INT(2,wake)||!INT(3,world_op!=NULL)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(source=sqlite3_mprintf("%s",v))||!(v=col_text(q,1))||!(event=sqlite3_mprintf("%s",v))||!(v=col_text(q,4))||!(binding=sqlite3_mprintf("%s",v)))goto done;
 valence=sqlite3_column_double(q,3);
 if(sqlite3_column_type(q,3)==SQLITE_NULL||!isfinite(valence)||fabs(valence)>1.)goto done;
 if(world_op){
  if(!(v=col_text(q,5)))goto done;
  n=tower_weather_drivers(*world_op?"action":"observation",world_op,v,sqlite3_column_type(q,2)==SQLITE_TEXT,valence,driver);
 }else n=tower_weather_social(sqlite3_column_type(q,2)==SQLITE_TEXT,sqlite3_column_type(q,2)==SQLITE_TEXT?valence:0.,driver);
 if(n<0)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_memory_fingerprint(db,memory,fingerprint)||strcmp(fingerprint,binding))goto done;
 if(world_op&&!strcmp(world_op,"sleep")&&co_dream_affect_enabled()){
  int d=co_weather_dream_driver(db,wake,source,memory,driver+n,&dream_memory);
  if(d<0)goto done;
  n+=d;
 }
 if(start){
  char request[71];
  if(!sensory_request(source,request)||sqlite3_prepare_v2(db,"SELECT 1 FROM minimus_native_requests WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request)||sqlite3_step(q)!=SQLITE_ROW)goto done;
  sqlite3_finalize(q);q=NULL;
 }
 if(start||world_start){
  if(!EXEC("CREATE TABLE minimus_affectus_events(weather_tick INTEGER PRIMARY KEY,waking_tick INTEGER NOT NULL UNIQUE,memory_id TEXT NOT NULL UNIQUE,source_event_id TEXT NOT NULL UNIQUE,source TEXT NOT NULL UNIQUE,driver_json TEXT NOT NULL,report_json TEXT NOT NULL)")||(start&&!co_weather_clock(db)))goto done;
 }
 /* Fault-test binary only: exercise the same canonical transaction writer
  * with a controlled completed-activity + social driver packet. This is
  * not a provider authorization or a production input path. */
#ifdef RT_FAULT_TEST
 if(getenv("MINIMUS_TEST_WEATHER_PAIR")&&start){
  n=tower_weather_drivers("action","read","I read.",1,.25,driver);if(n!=2)goto done;
 }
#endif
 if(m3_weather_step(&weather,weather.tick<0?1:weather.tick+1,n?driver:NULL,(size_t)n,n?receipt:NULL)!=0||m3_weather_read(&weather,levels,dirs,mod,&confidence)!=0||!(snapshot=co_weather_encode(db,&weather,wake))||!(fp=minimus_fp_new()))goto done;
 builder=sqlite3_str_new(db);if(!builder)goto done;sqlite3_str_appendchar(builder,1,'[');
 for(i=0;i<4;i++){
  if(levels[i]!=0.&&!co_weather_feeling(builder,memory,co_weather_words[i][levels[i]>0.?1:0],&count,fp))goto done;
  if(dirs[i]!='~'&&!co_weather_feeling(builder,memory,co_weather_words[i][dirs[i]=='^'?2:3],&count,fp))goto done;
 }
 if(!count&&!co_weather_feeling(builder,memory,"I cannot discern a marked change in my mood.",&count,fp))goto done;
 sqlite3_str_appendchar(builder,1,']');content=sqlite3_str_finish(builder);builder=NULL;if(!content)goto done;
 builder=sqlite3_str_new(db);if(!builder)goto done;sqlite3_str_appendall(builder,"{\"felt\":\"");
 for(i=0;i<4;i++){
  int z=snprintf(number,sizeof number,"%.2f",levels[i]);if(z<0||(size_t)z>=sizeof number)goto done;
  sqlite3_str_appendf(builder,"%s%s:%s%c",i?" ":"",co_weather_dims[i],number,dirs[i]);
 }
 sqlite3_str_appendall(builder,"\",\"confidence\":");if(!co_weather_num(builder,confidence,0))goto done;
 sqlite3_str_appendall(builder,",\"modulation\":");if(!co_weather_vec(builder,mod,4,0))goto done;
 sqlite3_str_appendchar(builder,1,'}');report=sqlite3_str_finish(builder);builder=NULL;if(!report)goto done;
 builder=sqlite3_str_new(db);if(!builder)goto done;sqlite3_str_appendchar(builder,1,'[');
 for(i=0;i<n;i++){
  const char *kind=NULL;
  switch(receipt[i].kind){case 1:kind="goal_progress";break;case 2:kind="goal_impediment";break;case 3:kind="social_feedback";break;case 4:kind="novelty";break;case 7:kind="rest_density";break;default:goto done;}
  if(i)sqlite3_str_appendchar(builder,1,',');
  sqlite3_str_appendf(builder,"{\"kind\":\"%s\",\"magnitude\":",kind);if(!co_weather_num(builder,receipt[i].magnitude,0))goto done;
  sqlite3_str_appendall(builder,",\"sensitivity\":");if(!co_weather_num(builder,receipt[i].sensitivity,0))goto done;
  sqlite3_str_appendall(builder,",\"state_after\":");if(!co_weather_vec(builder,receipt[i].after,4,0))goto done;
  if(receipt[i].kind==4){sqlite3_str_appendall(builder,",\"dream_memory_id\":");if(!bridge_json(builder,dream_memory))goto done;}
  sqlite3_str_appendchar(builder,1,'}');
 }
 sqlite3_str_appendchar(builder,1,']');
 if(sqlite3_str_errcode(builder)!=SQLITE_OK)goto done;
 if(sqlite3_prepare_v2(db,"INSERT INTO main.minimus_affectus_events VALUES(?1,?2,?3,?4,?5,?6,?7)",-1,&q,NULL)!=SQLITE_OK||!INT(1,weather.tick)||!INT(2,wake)||!TEXT(3,memory)||!TEXT(4,event)||!TEXT(5,source)||!TEXT(6,sqlite3_str_value(builder))||!TEXT(7,report)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;rt_fault("weather-receipt");
 if(sqlite3_prepare_v2(db,"INSERT INTO main.meta(key,value) VALUES('" CO_WEATHER_META "',?1) ON CONFLICT(key) DO UPDATE SET value=excluded.value",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,snapshot)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 key=sqlite3_mprintf(PREFIX "affect:%s",memory);if(!key||!co_append_entry(db,key,"affect",content,NULL,wake)||!co_weather_clock(db))goto done;
 rt_fault("weather-admitted");
 *advanced=1;ok=1;
 done:sqlite3_finalize(q);if(builder)sqlite3_free(sqlite3_str_finish(builder));sqlite3_free(snapshot);sqlite3_free(source);sqlite3_free(event);sqlite3_free(content);sqlite3_free(report);sqlite3_free(key);sqlite3_free(binding);sqlite3_free(dream_memory);minimus_fp_free(fp);return ok;
}
static int co_weather_start(sqlite3 *db,Current *c,const Boundary *b,const char *memory,sqlite3_int64 expected){
 sqlite3_stmt *q=NULL;Boundary after={0};sqlite3_int64 wake,rev,end;char request[121],hash[65];int n,advanced=0,ok=0;
 if(!request_id(memory)||strlen(memory)>80||!valid_int(b->wake,&wake)||expected!=wake||!valid_int(b->rev,&rev)||rev>LLONG_MAX-3||c->generation==LLONG_MAX||sqlite3_extension_init(db,NULL,NULL)!=SQLITE_OK)goto done;
 n=snprintf(request,sizeof request,"certified-weather-start:%s",memory);if(n<0||(size_t)n>=sizeof request)goto done;
 hex_digest((const unsigned char*)request,strlen(request),hash);
 if(!co_weather_apply(db,wake,memory,1,&advanced,NULL)||!advanced||!co_quiet_boundary(db,&after)||!valid_int(after.rev,&end)||end!=rev+3||after.count!=b->count+1||strcmp(after.wake,b->wake)||strcmp(after.world,b->world))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE minimus_native_checkpoint SET revision=?1,history_head=?2,generation=?3 WHERE id=1 AND generation=?4 AND neural_tick=?5",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,after.rev)||!TEXT(2,after.head)||!INT(3,c->generation+1)||!INT(4,c->generation)||!INT(5,c->tick)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO minimus_native_requests VALUES(?1,?2,?3,?3,?4,?5)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,request)||!TEXT(2,hash)||!INT(3,c->tick)||!TEXT(4,c->hash)||!INT(5,c->generation+1)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;if(!custody_write(db,0,NULL))goto done;
 rt_fault("weather-before-commit");if(!EXEC("COMMIT"))goto done;rt_fault("weather-after-commit");
 printf("{\"scope\":\"certified_weather_start\",\"memory_id\":\"%s\",\"weather_tick\":1,\"waking_tick\":%lld,\"motor_authority\":false}\n",memory,(long long)wake);ok=1;
 done:sqlite3_finalize(q);release_boundary(&after);return ok;
}
/* Counterfactual read-only preview restricted to an actual owned memory. */
static int co_weather_preview(sqlite3 *db,const Boundary *b,const char *memory){
 sqlite3_stmt *q=NULL;void *fp=NULL;char *query=NULL,*baseline=NULL,*coupled=NULL;const char *v;
 double mod[4];int active,ok=0;char before[65],after[65];
 if(!request_id(memory)||!co_weather_modulation(db,mod,&active)||!active||!(fp=minimus_fp_new())||!minimus_state_digest(db,before)||!co_clear_scratch(db)||!rt10_scope(db,fp,1))goto done;
 if(sqlite3_prepare_v2(db,"SELECT m.text FROM main.memories m JOIN rt10_memory_owned o ON m.id=o.id WHERE m.id=?1 AND m.active=1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,memory)||sqlite3_step(q)!=SQLITE_ROW||!(v=col_text(q,0))||!(query=sqlite3_mprintf("%s",v)))goto done;
 sqlite3_finalize(q);q=NULL;
 if(!co_policy_core_mode(db,b,(const unsigned char*)query,strlen(query),&baseline,1,0)||!co_policy_core_mode(db,b,(const unsigned char*)query,strlen(query),&coupled,1,1)||!minimus_state_digest(db,after)||strcmp(before,after)||!EXEC("COMMIT"))goto done;
 printf("{\"scope\":\"certified_weather_cognitive_preview\",\"baseline\":%s,\"coupled\":%s,\"motor_authority\":false}\n",baseline,coupled);ok=1;
 done:sqlite3_finalize(q);minimus_fp_free(fp);sqlite3_free(query);sqlite3_free(baseline);sqlite3_free(coupled);return ok;
}
#endif
