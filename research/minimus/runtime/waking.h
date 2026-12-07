/* RT-N02: faithful quiet one-tick heartbeat from the pinned original host.
 * A branch that requires original deliberation is deliberately unavailable. */
#define MAX_NEEDS 64
#define MAX_NEED_KEY 512
typedef struct {char *key;double actual,felt;} NativeNeed;
static double clamp_need(double x0){return fmax(.05,fmin(.95,x0));}
static double need_noise(sqlite3_int64 tick,const char *key){char *text=sqlite3_mprintf("pretorius:%lld:%s",(long long)tick,key);char h[65];uint64_t bits=0;size_t i;if(!text)return NAN;hex_digest((const unsigned char*)text,strlen(text),h);sqlite3_free(text);for(i=0;i<16;i++)bits=(bits<<4)|(uint64_t)(h[i]<='9'?h[i]-'0':h[i]-'a'+10);return ((double)bits/(double)UINT64_MAX*2.-1.)*.01;}
static int quiet_gate(sqlite3 *db,sqlite3_int64 next){sqlite3_stmt *q=NULL;int rc=-1;
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM concerns WHERE status='open') OR EXISTS(SELECT 1 FROM commitments WHERE status='overdue' OR (status='open' AND due_tick IS NOT NULL AND due_tick<?1))",-1,&q,NULL)==SQLITE_OK&&INT(1,next)&&sqlite3_step(q)==SQLITE_ROW)rc=sqlite3_column_int(q,0)?0:1;
 sqlite3_finalize(q);return rc;
}
/* The existing certified waking scheduler may qualify an experimental
 * endogenous opportunity on the same waking clock. 0=original thought,
 * 1=quiet, 2=spontaneous thought, -1=invalid. The original concern/due
 * gate always wins. Only the laboratory scope is enabled until authentic
 * Tower physical cadence is in native custody; no fabricated world time.
 * Curiosity shortens the interval since the last real persisted thought.
 * No sidecar, random seed, new clock, or durable duplicate of felt state. */
static int waking_gate(sqlite3 *db,const Boundary *b,sqlite3_int64 next,int certified){
 const char *mode=getenv("PRETORIUS_EXPERIMENTAL_SPONTANEOUS");
 sqlite3_stmt *q=NULL;
 sqlite3_int64 last;
 double curiosity;
 int interval,rc=quiet_gate(db,next),ok=-1;
 if(rc!=1||!certified||!b->world||*b->world||!mode||strcmp(mode,"1"))return rc;
 if(next<1||sqlite3_prepare_v2(db,
   "SELECT coalesce((SELECT max(tick) FROM main.thoughts WHERE tick<?1),0),felt "
   "FROM main.needs WHERE key='curiosity'",-1,&q,NULL)!=SQLITE_OK||
   !INT(1,next)||sqlite3_step(q)!=SQLITE_ROW||
   sqlite3_column_type(q,0)!=SQLITE_INTEGER||
   (sqlite3_column_type(q,1)!=SQLITE_FLOAT&&sqlite3_column_type(q,1)!=SQLITE_INTEGER))goto done;
 last=sqlite3_column_int64(q,0);curiosity=sqlite3_column_double(q,1);
 if(last<0||last>=next||!isfinite(curiosity)||curiosity<0.||curiosity>1.||
    sqlite3_step(q)!=SQLITE_DONE)goto done;
 interval=curiosity>=.60?4:curiosity>=.53?5:6;
 ok=next-last>=interval?2:1;
 done:sqlite3_finalize(q);return ok;
}
/* The twelve scalar positions are the original Experience/encoder order.
 * Ingress deltas are the actual certified _update_needs equations. */
#include "emotion_palette.h"
#include "recovered_affect_curve.h"
static double ingress_need_delta(const char *key,const double *a){
 if(!a)return !strcmp(key,"fatigue")?.012:0.;
 if(!strcmp(key,"fatigue"))return .012+fmax(a[1],0.)*.025;
 if(!strcmp(key,"affiliation"))return a[7]*.06-fmax(a[2],0.)*.035;
 if(!strcmp(key,"competence"))return fmax(-a[6],0.)*.05-fmax(a[6],0.)*.035;
 if(!strcmp(key,"autonomy"))return fmax(a[3]-a[4],0.)*.055-fmax(a[4],0.)*.025;
 if(!strcmp(key,"curiosity"))return fmax(a[5],0.)*.06-fmax(-a[5],0.)*.02;
 if(!strcmp(key,"continuity"))return fmax(a[8],0.)*.06+fmax(-a[10],0.)*.025;
 return 0.;
}
static int native_update_needs_core(sqlite3 *db,sqlite3_int64 tick,int ingress,const double *appraisal){sqlite3_stmt *q=NULL;NativeNeed rows[MAX_NEEDS]={{0}};size_t n=0,i;int ok=0,rc;const char *key;
 double emotions[14]={0};int palette=ingress&&appraisal&&emotion_palette_enabled();
 int recovered=palette&&recovered_affect_enabled();
 if(palette&&!emotion_profile(appraisal,emotions))return 0;
 if(sqlite3_prepare_v2(db,"SELECT key,actual,felt FROM needs ORDER BY key",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){double a=sqlite3_column_double(q,1),f0=sqlite3_column_double(q,2);
  if(n==MAX_NEEDS||!(key=col_text(q,0))||!strlen(key)||strlen(key)>MAX_NEED_KEY||!(sqlite3_column_type(q,1)==SQLITE_FLOAT||sqlite3_column_type(q,1)==SQLITE_INTEGER)||!(sqlite3_column_type(q,2)==SQLITE_FLOAT||sqlite3_column_type(q,2)==SQLITE_INTEGER)||!isfinite(a)||!isfinite(f0)||a<0||a>1||f0<0||f0>1)goto done;
  rows[n].key=sqlite3_mprintf("%s",key);if(!rows[n].key)goto done;rows[n].actual=a;rows[n].felt=f0;n++;
 }
 if(rc!=SQLITE_DONE||!n)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"UPDATE needs SET actual=?1,felt=?2,last_tick=?3 WHERE key=?4",-1,&q,NULL)!=SQLITE_OK)goto done;
 for(i=0;i<n;i++){double a=rows[i].actual,f0=rows[i].felt,target=.5,rate,noise;
  if(!strcmp(rows[i].key,"fatigue"))target=.42;else if(!strcmp(rows[i].key,"curiosity"))target=.56;
  double emotional=palette?emotion_need_delta(rows[i].key,emotions):0.;
  if(recovered)emotional=recovered_affect_delta(a,target,emotional);
  a=clamp_need(ingress?a+(ingress_need_delta(rows[i].key,appraisal)+emotional):a+.08*(target-a));rate=fabs(a-.5)>fabs(f0-.5)?.35:.12;noise=need_noise(tick,rows[i].key);if(!isfinite(noise))goto done;
  f0=clamp_need(f0+rate*(a-f0)+noise);
  if(sqlite3_bind_double(q,1,a)!=SQLITE_OK||sqlite3_bind_double(q,2,f0)!=SQLITE_OK||!INT(3,tick)||!TEXT(4,rows[i].key)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1||sqlite3_reset(q)!=SQLITE_OK||sqlite3_clear_bindings(q)!=SQLITE_OK)goto done;
 }
 ok=1;
 done:sqlite3_finalize(q);for(i=0;i<n;i++)sqlite3_free(rows[i].key);return ok;
}
static int native_update_needs(sqlite3 *db,sqlite3_int64 tick,int ingress){return native_update_needs_core(db,tick,ingress,NULL);}
static int relax_needs(sqlite3 *db,sqlite3_int64 tick){return native_update_needs(db,tick,0);}
static void heartbeat_receipt(const char *id,sqlite3_int64 wake,sqlite3_int64 neural,const char *hash,int replay,int certified){printf("{\"scope\":\"%s\",\"request\":\"%s\",\"prior_waking_tick\":%lld,\"waking_tick\":%lld,\"neural_tick\":%lld,\"checkpoint_sha256\":\"%s\",\"replayed\":%s,\"neural_step\":false,\"motor_authority\":false}\n",certified?"certified_quiet_waking_heartbeat":"quiet_waking_heartbeat",id,(long long)wake,(long long)(wake+1),(long long)neural,hash,replay?"true":"false");}
static int heartbeat_core(sqlite3 *db,Current *c,const Boundary *b,const char *id,sqlite3_int64 expected,int emit,int certified,int (*read_boundary)(sqlite3*,Boundary*),int (*update_needs)(sqlite3*,sqlite3_int64)){sqlite3_stmt *q=NULL;Boundary after={0};char hash[65],input[65],*intent=NULL;sqlite3_int64 wake,rev,now,new_rev,recorded_neural;int rc,ok=0;
 if(expected>=LLONG_MAX-1||!valid_int(b->wake,&wake)||!valid_int(b->rev,&rev)||rev>=LLONG_MAX-(certified?2:1))goto done;
 intent=sqlite3_mprintf("%s:%lld",certified?"MINIMUS:AS004:certified-heartbeat:v1":"MINIMUS:RT-N02:heartbeat:v1",(long long)expected);if(!intent)goto done;hex_digest((const unsigned char*)intent,strlen(intent),input);
 if(sqlite3_prepare_v2(db,"SELECT input_sha,prior_tick,final_tick,checkpoint_sha FROM minimus_native_requests WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_ROW){const char *saved=col_text(q,3);recorded_neural=sqlite3_column_int64(q,1);if(!eq(q,0,input)||recorded_neural!=sqlite3_column_int64(q,2)||!saved||strlen(saved)!=64)goto done;memcpy(hash,saved,65);sqlite3_finalize(q);q=NULL;if(!EXEC("COMMIT"))goto done;if(emit)heartbeat_receipt(id,expected,recorded_neural,hash,1,certified);ok=1;goto done;}
 if(rc!=SQLITE_DONE||expected!=wake||c->generation==LLONG_MAX)goto done;
 sqlite3_finalize(q);q=NULL;
 rc=waking_gate(db,b,wake+1,certified);if(rc!=1){if(rc==0||rc==2)fprintf(stderr,"heartbeat requires deliberation; no mutation performed\n");goto done;}
 if(sqlite3_extension_init(db,NULL,NULL)!=SQLITE_OK||sqlite3_prepare_v2(db,"SELECT minimus_clock(1)",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=wake+1)goto done;
 sqlite3_finalize(q);q=NULL;if(!update_needs(db,wake+1))goto done;
 if(sqlite3_prepare_v2(db,"UPDATE commitments SET status='overdue',updated_tick=?1 WHERE status='open' AND due_tick IS NOT NULL AND due_tick<?1",-1,&q,NULL)!=SQLITE_OK||!INT(1,wake+1)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=0)goto done;
 sqlite3_finalize(q);q=NULL;rt_fault("heartbeat-mutated");
 if(!read_boundary(db,&after)||!valid_int(after.wake,&now)||!valid_int(after.rev,&new_rev)||now!=wake+1||new_rev!=rev+1+certified||(certified?(!strcmp(after.head,b->head)):strcmp(after.head,b->head))||strcmp(after.world,b->world)||after.count!=b->count+certified)goto done;
 if(sqlite3_prepare_v2(db,"UPDATE minimus_native_checkpoint SET waking_tick=?1,revision=?2,generation=?3,history_head=?7 WHERE id=1 AND waking_tick=?4 AND revision=?5 AND generation=?6",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,after.wake)||!TEXT(2,after.rev)||!INT(3,c->generation+1)||!TEXT(4,b->wake)||!TEXT(5,b->rev)||!INT(6,c->generation)||!TEXT(7,after.head)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"INSERT INTO minimus_native_requests VALUES(?1,?2,?3,?3,?4,?5)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id)||!TEXT(2,input)||!INT(3,c->tick)||!TEXT(4,c->hash)||!INT(5,c->generation+1)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;if(!custody_write(db,0,NULL))goto done;rt_fault("heartbeat-recorded");if(!EXEC("COMMIT"))goto done;rt_fault("heartbeat-committed");if(emit)heartbeat_receipt(id,wake,c->tick,c->hash,0,certified);ok=1;
 done:sqlite3_finalize(q);sqlite3_free(intent);release_boundary(&after);return ok;
}

static int heartbeat_ex(sqlite3 *db,Current *c,const Boundary *b,const char *id,sqlite3_int64 expected,int emit){return heartbeat_core(db,c,b,id,expected,emit,0,boundary,relax_needs);}

/* Preserve the historical caller ABI used by the pinned RT-N07 build. */
static int heartbeat(sqlite3 *db,Current *c,const Boundary *b,const char *id,sqlite3_int64 expected){return heartbeat_ex(db,c,b,id,expected,1);}
