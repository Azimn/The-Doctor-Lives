/* RT-N09: read-only, no-query original policy scoring. Post-spreading
 * ranking is intentionally not represented as implemented. */
static const char bridge_config[] = "{\"action_values\":\"retained as durable accounting but not double-counted into the bridge while recurrent reinforcement is already causal\",\"clipping\":\"each mechanism/action contribution is clipped to family_cap, aggregate/action pressure to total_cap, then a 1e-9 positive floor is applied and scores are normalized to sum to one\",\"enabled_families\":[\"needs\",\"relationships\",\"commitments\",\"history\",\"concerns\"],\"excluded_pending_evidence\":[\"self_model\",\"spreading_activation\"],\"family_cap\":0.05,\"lesion\":\"bridge_enabled=false zeroes all state pressure and returns the normalized recurrent-only path without mutating recurrent weights\",\"relevance_gate\":\"relationships require current decision actor overlap; commitments require current decision overlap; autobiographical history requires retrieved record overlap with current decision; concerns require current decision overlap when a decision context is supplied\",\"rule\":\"The recurrent distribution is the baseline. Existing state may apply bounded deterministic pressure before selection; all family contributions are audited.\",\"total_cap\":0.12,\"version\":\"state-policy-bridge-v0.4\"}";
static const char *bridge_families[]={"needs","relationships","commitments","history","concerns"};
static int bridge_word(unsigned char c){return (c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='\'';}
static char *bridge_lower(const char *s0){
 size_t n=strlen(s0),i,j=0;char *r=sqlite3_malloc64(n+1);if(!r)return NULL;
 for(i=0;i<n;i++){unsigned char c=(unsigned char)s0[i];
  if(c==0xe2&&i+2<n&&(unsigned char)s0[i+1]==0x84&&(unsigned char)s0[i+2]==0xaa){r[j++]='k';i+=2;}
  else if(c==0xc4&&i+1<n&&(unsigned char)s0[i+1]==0xb0){r[j++]='i';r[j++]=' ';i++;}
  else r[j++]=(char)(c>='A'&&c<='Z'?c+32:c);
 }r[j]=0;return r;
}
static int bridge_stop(const char *s0,size_t n){
 static const char *stop[]={"the","and","that","this","with","from","into","have","has","for","are","was","were","not","but","you","your","our","their","they","its","can","may","will","would","should","about","than","then"};
 size_t i;for(i=0;i<sizeof stop/sizeof *stop;i++)if(strlen(stop[i])==n&&!memcmp(s0,stop[i],n))return 1;return 0;
}
static int bridge_overlap(const char *a,const char *b){
 const char *x=a,*y,*u,*v;size_t n,m;
 while(*x){while(*x&&!bridge_word((unsigned char)*x))x++;u=x;while(bridge_word((unsigned char)*x))x++;n=(size_t)(x-u);
  if(n<3||bridge_stop(u,n))continue;
  y=b;while(*y){while(*y&&!bridge_word((unsigned char)*y))y++;v=y;while(bridge_word((unsigned char)*y))y++;m=(size_t)(y-v);if(n==m&&!memcmp(u,v,n))return 1;}
 }return 0;
}
static void bridge_sql_overlap(sqlite3_context *ctx,int argc,sqlite3_value **v){
 char *a0,*b0;const unsigned char *a=sqlite3_value_text(v[0]),*b=sqlite3_value_text(v[1]);(void)argc;
 if(!a||!b){sqlite3_result_error(ctx,"missing text",-1);return;}
 a0=bridge_lower((const char*)a);b0=bridge_lower((const char*)b);
 if(!a0||!b0)sqlite3_result_error_nomem(ctx);else sqlite3_result_int(ctx,bridge_overlap(a0,b0));
 sqlite3_free(a0);sqlite3_free(b0);
}
/* Keep canonical ticks integral until after subtraction. Converting absolute
 * ticks to binary64 loses small ages above 2^53. Unsigned subtraction is
 * defined even across the signed endpoints; callers clamp negative ages. */
static double rt_age(sqlite3_int64 now,sqlite3_int64 earlier){
 return now>earlier?(double)((uint64_t)now-(uint64_t)earlier):0.;
}
static double rt_dream_access(sqlite3_int64 now,sqlite3_int64 created,double base,sqlite3_int64 rehearsal,int has_last,sqlite3_int64 last){
 sqlite3_int64 anchor=created;double half,peak,access;
 if(now<created)now=created;
 if(has_last&&rehearsal>0){anchor=last<created?created:last;if(anchor>now)anchor=now;}
 half=fmin(64.,8.+16.*fmax(0.,fmin(1.,base))+8.*log2(1.+(double)rehearsal));
 peak=.75+.25*pow(2.,-rt_age(anchor,created)/half);
 access=peak*pow(2.,-rt_age(now,anchor)/half);
 return access<.125?0.:access;
}
static void bridge_sql_salience(sqlite3_context *ctx,int argc,sqlite3_value **v){
 sqlite3_int64 now=sqlite3_value_int64(v[0]),created=sqlite3_value_int64(v[1]),updated=sqlite3_value_int64(v[2]),rehearsal=sqlite3_value_int64(v[4]);
 double base=sqlite3_value_double(v[3]),confidence=sqlite3_value_double(v[6]),access=1.,score,recency;
 const unsigned char *kind=sqlite3_value_text(v[9]),*evidence=sqlite3_value_text(v[10]);(void)argc;
 if(!kind||!evidence||rehearsal<0||!isfinite(base)||!isfinite(confidence)){sqlite3_result_error(ctx,"invalid memory",-1);return;}
 if(!strcmp((const char*)kind,"dream_recollection")&&!strcmp((const char*)evidence,"dreamed_not_lived"))
  access=rt_dream_access(now,created,base,rehearsal,sqlite3_value_type(v[5])!=SQLITE_NULL,sqlite3_value_int64(v[5]));
 recency=1./(1.+rt_age(now,updated)/12.);
 score=(base+.34*recency+fmin(.25,.06*log1p((double)rehearsal))+(sqlite3_value_int(v[7])?.18:0.)+(sqlite3_value_int(v[8])?.55:0.)+.08*confidence)*access;
 if(access==0.)sqlite3_result_null(ctx);else sqlite3_result_double(ctx,score);
}
static int bridge_json(sqlite3_str *out,const char *s0){return s0&&hearing_json_text(out,(const unsigned char*)s0,strlen(s0));}
static void bridge_vector(sqlite3_str *out,const double *v){
 int i;sqlite3_str_appendchar(out,1,'{');for(i=0;i<A;i++)sqlite3_str_appendf(out,"%s\"%s\":%!.17g",i?",":"",names[i],v[i]);sqlite3_str_appendchar(out,1,'}');
}
static void bridge_matrix(sqlite3_str *out,double v[5][A]){
 int i;sqlite3_str_appendchar(out,1,'{');for(i=0;i<5;i++){sqlite3_str_appendf(out,"%s\"%s\":",i?",":"",bridge_families[i]);bridge_vector(out,v[i]);}sqlite3_str_appendchar(out,1,'}');
}
#include "deliberation_retrieval.h"
static int bridge_compute(sqlite3 *db,const Boundary *b,char **result){
 sqlite3_stmt *q=NULL;sqlite3_str *out=NULL,*need_ids=NULL,*concern_ids=NULL,*rank_ids=NULL;char *ni=NULL,*ci=NULL,*ri=NULL,*terms=NULL,*json=NULL;void *fp=NULL;
 double raw[5][A]={{0}},clip[5][A]={{0}},base[A],combined[A]={0},pre[A],adjusted[A],need[6]={0},sum=0.;
 const char *keys[]={"fatigue","curiosity","autonomy","affiliation","competence","continuity"};
 char config_sha[65],empty_sha[65];sqlite3_int64 tick,rev;int i,j,rc,n=0,winner=0,ok=0;
 if(!valid_int(b->wake,&tick)||!valid_int(b->rev,&rev)||!(fp=minimus_fp_new())||!hearing_prior_history(db,fp))goto done;
 /* Only generic commitments (not an unverified native Telos ownership path).
  * In original owned laboratory, generic commitments contribute no open terms. */
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM concerns WHERE status='open') OR EXISTS(SELECT 1 FROM commitments WHERE status='overdue'), EXISTS(SELECT 1 FROM commitments WHERE status IN ('open','overdue') AND source LIKE 'telos:native:%'), EXISTS(SELECT 1 FROM meta WHERE key IN ('ipseity:laboratory-ownership-required:v1','small-tower:world-binding-v1'))",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!sqlite3_column_int(q,0)||!sqlite3_column_int(q,2))goto done;
 sqlite3_finalize(q);q=NULL;
 /* The bridge is also called repeatedly on one scheduler connection.
  * TEMP relations survive COMMIT; discard only our scratch relations before
  * recomputing from the new snapshot. The current audit consumes them before
  * that tick commits. Never reuse earlier scores or touch main-schema data. */
 if(!EXEC("DROP TABLE IF EXISTS temp.rt10_cue;DROP TABLE IF EXISTS temp.rt10_ranked;DROP TABLE IF EXISTS temp.rt10_paths;DROP TABLE IF EXISTS temp.rt10_frontier;DROP TABLE IF EXISTS temp.rt10_bonus;DROP TABLE IF EXISTS temp.rt10_best;DROP TABLE IF EXISTS temp.rt10_direct;DROP TABLE IF EXISTS temp.rt10_owned"))goto done;
 if(!rt10_owned(db,fp)||sqlite3_create_function(db,"rt10_access",7,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,rt10_access,NULL,NULL)!=SQLITE_OK)goto done;
 if(sqlite3_create_function(db,"rt09_overlap",2,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,bridge_sql_overlap,NULL,NULL)!=SQLITE_OK||sqlite3_create_function(db,"rt09_salience",11,SQLITE_UTF8|SQLITE_DETERMINISTIC,NULL,bridge_sql_salience,NULL,NULL)!=SQLITE_OK)goto done;
 need_ids=sqlite3_str_new(db);concern_ids=sqlite3_str_new(db);rank_ids=sqlite3_str_new(db);out=sqlite3_str_new(db);
 sqlite3_str_appendchar(need_ids,1,'[');sqlite3_str_appendchar(concern_ids,1,'[');sqlite3_str_appendchar(rank_ids,1,'[');
 if(sqlite3_prepare_v2(db,"SELECT key,felt FROM needs ORDER BY key",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){const char *key=col_text(q,0);double f=sqlite3_column_double(q,1);if(!key||!isfinite(f)||f<0||f>1)goto done;if(n++)sqlite3_str_appendchar(need_ids,1,',');if(!bridge_json(need_ids,key))goto done;for(i=0;i<6;i++)if(!strcmp(key,keys[i]))need[i]=fmax(0.,f-.5)/.45;}
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 raw[0][3]=.035*need[0];raw[0][0]=-.030*need[0]+.035*need[1];raw[0][6]=-.025*need[0]+.030*need[1]+.018*need[4];raw[0][1]=.045*need[2];raw[0][9]=-.045*need[2];raw[0][2]=.030*need[3];raw[0][4]=.030*need[3];raw[0][7]=.020*need[4]+.025*need[5];raw[0][8]=.018*need[5];
 if(sqlite3_prepare_v2(db,"SELECT id,description,importance FROM concerns WHERE status='open' ORDER BY importance DESC,updated_tick DESC",-1,&q,NULL)!=SQLITE_OK)goto done;
 n=0;while((rc=sqlite3_step(q))==SQLITE_ROW){const char *id=col_text(q,0),*desc=col_text(q,1);double x0=sqlite3_column_double(q,2);char *lower;if(!id||!desc||!isfinite(x0))goto done;x0=fmax(0.,fmin(1.,x0));if(n++)sqlite3_str_appendchar(concern_ids,1,',');if(!bridge_json(concern_ids,id))goto done;lower=bridge_lower(desc);if(!lower)goto done;raw[4][7]+=.025*x0;if(bridge_overlap(lower,"authority coercion control forced order orders")){raw[4][1]+=.025*x0;raw[4][9]-=.020*x0;}if(bridge_overlap(lower,"threat danger harm unsafe"))raw[4][3]+=.020*x0;sqlite3_free(lower);}
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT coalesce(group_concat(line,' '),'') FROM (SELECT description line FROM concerns WHERE status='open' UNION ALL SELECT line FROM rt10_owned)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!col_text(q,0)||(terms=sqlite3_mprintf("%s",col_text(q,0)))==NULL)goto done;
 sqlite3_finalize(q);q=NULL;
 /* Direct pre-spreading retrieval: exact original tie ordering and canonical
  * conflict suppression. No query bonus or history pressure without text. */
 if(sqlite3_prepare_v2(db,"CREATE TEMP TABLE rt10_direct AS WITH latest AS (SELECT *,row_number() OVER(PARTITION BY conflict_key ORDER BY created_at DESC,id DESC) rn FROM conflict_resolutions), suppressed AS (SELECT DISTINCT j.value id FROM latest l JOIN memories w ON w.id=l.winner_memory_id AND w.active=1,json_each(l.candidate_memory_ids_json) j WHERE l.rn=1 AND j.value<>l.winner_memory_id), ranked AS (SELECT m.id,m.updated_tick,m.created_tick,m.kind,m.text,m.tags_json,m.external,rt10_access(?1,m.created_tick,m.base_salience,m.rehearsal_count,m.last_rehearsed_tick,m.kind,m.evidence_class) access,rt09_salience(?1,m.created_tick,m.updated_tick,m.base_salience,m.rehearsal_count,m.last_rehearsed_tick,m.confidence,rt09_overlap(m.text,?2),EXISTS(SELECT 1 FROM json_each(m.tags_json) WHERE value='pinned'),m.kind,m.evidence_class) score FROM memories m WHERE m.active=1 AND NOT EXISTS(SELECT 1 FROM suppressed s WHERE s.id=m.id)) SELECT * FROM ranked WHERE score IS NOT NULL",-1,&q,NULL)!=SQLITE_OK||!INT(1,tick)||!TEXT(2,terms)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!rt10_spread(db)||sqlite3_prepare_v2(db,"SELECT id FROM rt10_direct ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC LIMIT 48",-1,&q,NULL)!=SQLITE_OK)goto done;
 n=0;while((rc=sqlite3_step(q))==SQLITE_ROW){if(n++)sqlite3_str_appendchar(rank_ids,1,',');if(!bridge_json(rank_ids,col_text(q,0)))goto done;}
 if(rc!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 sqlite3_str_appendchar(need_ids,1,']');sqlite3_str_appendchar(concern_ids,1,']');sqlite3_str_appendchar(rank_ids,1,']');ni=sqlite3_str_finish(need_ids);need_ids=NULL;ci=sqlite3_str_finish(concern_ids);concern_ids=NULL;ri=sqlite3_str_finish(rank_ids);rank_ids=NULL;if(!ni||!ci||!ri)goto done;
 scores();for(i=0;i<A;i++){base[i]=p[i];for(j=0;j<5;j++){clip[j][i]=fmax(-.05,fmin(.05,raw[j][i]));combined[i]+=clip[j][i];}combined[i]=fmax(-.12,fmin(.12,combined[i]));pre[i]=fmax(1e-9,base[i]+combined[i]);sum+=pre[i];}
 for(i=0;i<A;i++){adjusted[i]=pre[i]/sum;if(adjusted[i]>adjusted[winner])winner=i;}
 hex_digest((const unsigned char*)bridge_config,strlen(bridge_config),config_sha);hex_digest((const unsigned char*)"",0,empty_sha);
 sqlite3_str_appendall(out,"{\"scope\":\"no_query_deliberation_selection_preview\",\"base_action_scores\":");bridge_vector(out,base);sqlite3_str_appendall(out,",\"action_scores\":");bridge_vector(out,adjusted);
 sqlite3_str_appendf(out,",\"selected_action\":\"%s\",\"state_pressure\":{\"version\":\"state-policy-bridge-v0.4\",\"config\":%s,\"config_sha256\":\"%s\",\"source_state_version\":%lld,\"family_cap\":0.05,\"total_cap\":0.12,\"enabled\":true,\"decision_text_sha256\":\"%s\",\"source_ids\":{\"needs\":%s,\"relationships\":[],\"commitments\":[],\"history\":[],\"concerns\":%s},\"history_retrieval_ids\":%s,\"unclipped_families\":",names[winner],bridge_config,config_sha,(long long)rev,empty_sha,ni,ci,ri);
 bridge_matrix(out,raw);sqlite3_str_appendall(out,",\"families\":");bridge_matrix(out,clip);sqlite3_str_appendall(out,",\"combined\":");bridge_vector(out,combined);
 sqlite3_str_appendall(out,",\"clipping\":{\"family\":[-0.05,0.05],\"aggregate\":[-0.12,0.12]},\"normalization\":{\"method\":\"positive_floor_then_sum_to_one\",\"positive_floor\":1e-9,\"pre_normalization\":");bridge_vector(out,pre);sqlite3_str_appendf(out,",\"denominator\":%!.17g}}",sum);
 if(!rt10_selection(db,out,winner))goto done;
 sqlite3_str_appendchar(out,1,'}');
 json=sqlite3_str_finish(out);out=NULL;if(!json)goto done;*result=json;json=NULL;ok=1;
 done:sqlite3_finalize(q);if(fp)minimus_fp_free(fp);sqlite3_free(terms);sqlite3_free(ni);sqlite3_free(ci);sqlite3_free(ri);sqlite3_free(json);
 if(out)sqlite3_free(sqlite3_str_finish(out));
 if(need_ids)sqlite3_free(sqlite3_str_finish(need_ids));
 if(concern_ids)sqlite3_free(sqlite3_str_finish(concern_ids));
 if(rank_ids)sqlite3_free(sqlite3_str_finish(rank_ids));
 return ok;
}

static int bridge_read(sqlite3 *db,const Boundary *b){char *json=NULL;int ok=bridge_compute(db,b,&json)&&EXEC("COMMIT");if(ok)puts(json);sqlite3_free(json);return ok;}
