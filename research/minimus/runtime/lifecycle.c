/* RT-N01: native transactional recurrent lifecycle, latent replay only.
 * The reference's world, subject and experiential authority are not replaced. */
#define main min001_replay_main
#include "../min001/minimus.c"
#undef main
#define SQLITE_CORE 1
#include "../m2/canonical_core.c"
#include "../m2/state_digest.h"
#include "certified_ownership.h"
#include "dialogue_moves.h"
/* Share the existing canonical SHA-256 with Expression. */
void minimus_runtime_sha256(const unsigned char *data,size_t n,char out[65]){
 hex_digest(data,n,out);
}

#define MAX_PACK 3001620u
#define MAX_OPS (16u*1024u*1024u)
#define MAX_STEPS 4096u
#define EXEC(sql) (sqlite3_exec(db,(sql),NULL,NULL,NULL)==SQLITE_OK)
#define TEXT(i,v) (sqlite3_bind_text(q,(i),(v),-1,SQLITE_TRANSIENT)==SQLITE_OK)
#define INT(i,v) (sqlite3_bind_int64(q,(i),(sqlite3_int64)(v))==SQLITE_OK)
/* Every BLOB caller owns its buffer until the statement is finalized.
 * Avoid a second full checkpoint allocation in the SQLite binding layer. */
#define BLOB(i,v,n) (sqlite3_bind_blob(q,(i),(v),(int)(n),SQLITE_STATIC)==SQLITE_OK)
static const char *names[A]={"explore","challenge","approach","avoid","cooperate","dominate","create","persist","conceal","comply"};
static const char *schema="CREATE TABLE minimus_native_checkpoint(id INTEGER PRIMARY KEY CHECK(id=1),checkpoint BLOB NOT NULL,sha TEXT NOT NULL,neural_tick INTEGER NOT NULL,initial_tick INTEGER NOT NULL,generation INTEGER NOT NULL,waking_tick TEXT NOT NULL,revision TEXT NOT NULL,history_head TEXT NOT NULL,world_binding TEXT NOT NULL);CREATE TABLE minimus_native_requests(id TEXT PRIMARY KEY,input_sha TEXT NOT NULL,prior_tick INTEGER NOT NULL,final_tick INTEGER NOT NULL,checkpoint_sha TEXT NOT NULL,generation INTEGER UNIQUE NOT NULL)";
typedef struct {unsigned char *bytes;size_t n;} Bytes;
typedef struct {char *wake,*rev,*head,*world;sqlite3_int64 count;} Boundary;
typedef struct {Bytes image;char hash[65];sqlite3_int64 tick,initial,generation;} Current;
static void release_bytes(Bytes *b){free(b->bytes);b->bytes=NULL;b->n=0;}
static void release_boundary(Boundary *b){sqlite3_free(b->wake);sqlite3_free(b->rev);sqlite3_free(b->head);sqlite3_free(b->world);memset(b,0,sizeof *b);}
static int copy_bytes(Bytes *b,const void *p0,size_t n,size_t max){if(!p0||!n||n>max)return 0;b->bytes=malloc(n);if(!b->bytes)return 0;memcpy(b->bytes,p0,n);b->n=n;return 1;}
static int read_file(const char *path,Bytes *b,size_t max){FILE *fp=fopen(path,"rb");long n;int ok=0;if(!fp)return 0;if(fseek(fp,0,SEEK_END)|| (n=ftell(fp))<=0 || (unsigned long)n>max || fseek(fp,0,SEEK_SET))goto done;b->bytes=malloc((size_t)n);if(!b->bytes)goto done;b->n=(size_t)n;if(readn(fp,b->bytes,b->n)&&fgetc(fp)==EOF&&!ferror(fp))ok=1;done:if(fclose(fp))ok=0;if(!ok)release_bytes(b);return ok;}
static FILE *stream(const Bytes *b){FILE *fp=tmpfile();if(!fp)return NULL;if(!writen(fp,b->bytes,b->n)||fflush(fp)||fseek(fp,0,SEEK_SET)){fclose(fp);return NULL;}return fp;}
static int load_image(const Bytes *b){FILE *fp=stream(b);unsigned char m[8];uint32_t ml,rl,actual,expected;int ok=0;if(!fp)return 0;
 durable=1;
 if(readn(fp,m,8)&&!memcmp(m,pmagic,8)&&readn(fp,&ml,4)&&readn(fp,&rl,4)&&ml==META_BYTES&&rl<=3000000u&&b->n==20u+ml+rl&&readn(fp,metadata,ml)&&meta_valid()&&raw_read(fp)&&rl==raw_bytes()&&s.tick<=INT64_MAX&&readn(fp,&expected,4)&&fgetc(fp)==EOF&&!ferror(fp)&&crc_file(fp,16u+ml+rl,&actual)&&actual==expected)ok=1;
 if(fclose(fp))ok=0;
 return ok;
}
static int save_image(Bytes *b){FILE *fp=tmpfile();uint32_t ml=META_BYTES,rl=raw_bytes(),crc;int ok=0;if(!fp)return 0;
 if(!valid()||s.tick>INT64_MAX||!writen(fp,pmagic,8)||!writen(fp,&ml,4)||!writen(fp,&rl,4)||!writen(fp,metadata,ml)||!raw_write(fp)||fflush(fp)||!crc_file(fp,16u+ml+rl,&crc)||fseek(fp,0,SEEK_END)||!writen(fp,&crc,4)||fflush(fp)||fseek(fp,0,SEEK_SET))goto done;
 b->n=20u+ml+rl;b->bytes=malloc(b->n);if(!b->bytes)goto done;ok=readn(fp,b->bytes,b->n)&&fgetc(fp)==EOF&&!ferror(fp);
 done:if(fclose(fp))ok=0;if(!ok)release_bytes(b);return ok;
}
static int run_ops(const Bytes *b){FILE *fp=stream(b);unsigned char m[8];uint32_t n,i;float reward,strength;int32_t learn,action;int ok=0;if(!fp)return 0;
 if(!readn(fp,m,8)||memcmp(m,"MINT0001",8)||!readn(fp,&n,4)||!n||n>MAX_STEPS||s.tick>(uint64_t)INT64_MAX-n)goto done;
 for(i=0;i<n;i++){
  if(!read_text(fp)||!readn(fp,&reward,4)||!readn(fp,&learn,4)||!readn(fp,&action,4)||!readn(fp,&strength,4)||!finite_array(x,D)||!isfinite(reward)||fabsf(reward)>1||!isfinite(strength)||(learn!=0&&learn!=1)||action< -1||action>=A)goto done;
  step(reward,learn);reinforce(action,strength);if(!valid())goto done;
 }
 ok=fgetc(fp)==EOF&&!ferror(fp);
 done:if(fclose(fp))ok=0;return ok;
}
/* This executable still implements the legacy reviewer-kit history format.
 * Explicitly refuse certified owned/evidence declarations even if the
 * history happens to contain only structurally valid legacy records.
 * Do not migrate or reinterpret the newer owning boundary. */
static int legacy_ownership_format(sqlite3 *db){
 sqlite3_stmt *q=NULL;int ok=0;
 if(sqlite3_prepare_v2(db,"SELECT NOT EXISTS(SELECT 1 FROM main.meta WHERE key IN ('ipseity:preawakening-admissions:v1','ipseity:owned-state-initialized:v1') OR substr(key,1,length('ipseity:memory-plane:v1:'))='ipseity:memory-plane:v1:')",-1,&q,NULL)==SQLITE_OK&&sqlite3_step(q)==SQLITE_ROW&&sqlite3_column_int(q,0)==1)ok=1;
 sqlite3_finalize(q);return ok;
}
static int boundary(sqlite3 *db,Boundary *b){sqlite3_int64 a,c;
 if(!legacy_ownership_format(db)||!audit(db,&b->count)||get(db,"tick",&b->wake)||get(db,"state_version",&b->rev)||get(db,HEAD,&b->head)||get(db,"small-tower:world-binding-v1",&b->world)||!b->wake||!b->rev||!valid_int(b->wake,&a)||!valid_int(b->rev,&c))return 0;
 if(!b->head)b->head=sqlite3_mprintf("{\"sequence\":0,\"sha256\":null}");
 if(!b->world)b->world=sqlite3_mprintf("");
 return b->head&&b->world;
}
static int eq(sqlite3_stmt *q,int i,const char *v){const char *r=col_text(q,i);return r&&v&&!strcmp(r,v);}
static int current(sqlite3 *db,const Boundary *b,Current *c,int retain_image){sqlite3_stmt *q=NULL;int ok=0;char digest[65];const char *hash;Bytes borrowed={0};
 if(sqlite3_prepare_v2(db,"SELECT checkpoint,sha,neural_tick,initial_tick,generation,waking_tick,revision,history_head,world_binding FROM minimus_native_checkpoint WHERE id=1",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 if(sqlite3_column_type(q,0)!=SQLITE_BLOB||!(hash=col_text(q,1))||strlen(hash)!=64||sqlite3_column_type(q,2)!=SQLITE_INTEGER||sqlite3_column_type(q,3)!=SQLITE_INTEGER||sqlite3_column_type(q,4)!=SQLITE_INTEGER||!eq(q,5,b->wake)||!eq(q,6,b->rev)||!eq(q,7,b->head)||!eq(q,8,b->world))goto done;
 /* SQLite owns the BLOB until finalize. Decode directly while the row is
  * live; only export needs an independently retained byte-for-byte image. */
 borrowed.bytes=(unsigned char*)sqlite3_column_blob(q,0);
 borrowed.n=(size_t)sqlite3_column_bytes(q,0);
 if(!borrowed.bytes||!borrowed.n||borrowed.n>MAX_PACK)goto done;
 memcpy(c->hash,hash,65);c->tick=sqlite3_column_int64(q,2);c->initial=sqlite3_column_int64(q,3);c->generation=sqlite3_column_int64(q,4);
 hex_digest(borrowed.bytes,borrowed.n,digest);
 if(strcmp(c->hash,digest)||!load_image(&borrowed)||c->tick<0||c->initial<0||c->initial>c->tick||c->generation<0||(uint64_t)c->tick!=s.tick)goto done;
 if(retain_image&&!copy_bytes(&c->image,borrowed.bytes,borrowed.n,MAX_PACK))goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT count(*),coalesce(max(generation),0) FROM minimus_native_requests",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=c->generation||sqlite3_column_int64(q,1)!=c->generation)goto done;
 sqlite3_finalize(q);q=NULL;
 if(c->generation){if(sqlite3_prepare_v2(db,"SELECT final_tick,checkpoint_sha FROM minimus_native_requests WHERE generation=?1",-1,&q,NULL)!=SQLITE_OK||!INT(1,c->generation)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int64(q,0)!=c->tick||!eq(q,1,c->hash))goto done;}else if(c->tick!=c->initial)goto done;
 ok=1;
 done:sqlite3_finalize(q);return ok;
}
static int request_id(const char *id){size_t n=strlen(id),i;if(!n||n>120)return 0;for(i=0;i<n;i++){unsigned char c=(unsigned char)id[i];if(!((c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='.'||c==':'))return 0;}return 1;}
static void rt_fault(const char *where){
#ifdef RT_FAULT_TEST
 const char *v=getenv("MINIMUS_RT_FAULT");if(v&&!strcmp(v,where))_Exit(91);
#else
 (void)where;
#endif
}
#include "custody.h"
static void print_receipt(const char *id,sqlite3_int64 start,sqlite3_int64 end,const char *hash,int replay){printf("{\"scope\":\"latent_replay_only\",\"request\":\"%s\",\"prior_neural_tick\":%lld,\"neural_tick\":%lld,\"checkpoint_sha256\":\"%s\",\"replayed\":%s,\"motor_authority\":false}\n",id,(long long)start,(long long)end,hash,replay?"true":"false");}
static int attach(sqlite3 *db,const Boundary *b,const Bytes *image,const char *expected,int quiet){sqlite3_stmt *q=NULL;char hash[65];int ok=0;
 hex_digest(image->bytes,image->n,hash);if(strcmp(hash,expected)||!load_image(image)||!EXEC(schema))goto done;
 if(sqlite3_prepare_v2(db,"INSERT INTO minimus_native_checkpoint VALUES(1,?1,?2,?3,?3,0,?4,?5,?6,?7)",-1,&q,NULL)!=SQLITE_OK||!BLOB(1,image->bytes,image->n)||!TEXT(2,hash)||!INT(3,s.tick)||!TEXT(4,b->wake)||!TEXT(5,b->rev)||!TEXT(6,b->head)||!TEXT(7,b->world)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;if(!custody_write(db,1,NULL))goto done;rt_fault("attach-before-commit");if(!EXEC("COMMIT"))goto done;rt_fault("attach-after-commit");if(!quiet)printf("{\"scope\":\"native_recurrent_and_quiet_waking\",\"initialized\":true,\"neurons\":4096,\"neural_tick\":%llu,\"checkpoint_sha256\":\"%s\"}\n",(unsigned long long)s.tick,hash);ok=1;
 done:sqlite3_finalize(q);return ok;
}
static int advance(sqlite3 *db,Current *c,const char *id,sqlite3_int64 expected,const Bytes *ops){sqlite3_stmt *q=NULL;Bytes out={0};char input_hash[65],hash[65];sqlite3_int64 end;int rc,ok=0;hex_digest(ops->bytes,ops->n,input_hash);
 if(sqlite3_prepare_v2(db,"SELECT input_sha,prior_tick,final_tick,checkpoint_sha FROM minimus_native_requests WHERE id=?1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_ROW){const char *saved=col_text(q,3);if(!eq(q,0,input_hash)||sqlite3_column_int64(q,1)!=expected||!saved||strlen(saved)!=64)goto done;memcpy(hash,saved,65);end=sqlite3_column_int64(q,2);sqlite3_finalize(q);q=NULL;if(!EXEC("COMMIT"))goto done;print_receipt(id,expected,end,hash,1);ok=1;goto done;}
 if(rc!=SQLITE_DONE||expected!=c->tick||c->generation==LLONG_MAX)goto done;
 sqlite3_finalize(q);q=NULL;if(!run_ops(ops)||!save_image(&out))goto done;hex_digest(out.bytes,out.n,hash);end=(sqlite3_int64)s.tick;
 if(sqlite3_prepare_v2(db,"UPDATE minimus_native_checkpoint SET checkpoint=?1,sha=?2,neural_tick=?3,generation=?4 WHERE id=1 AND neural_tick=?5 AND generation=?6",-1,&q,NULL)!=SQLITE_OK||!BLOB(1,out.bytes,out.n)||!TEXT(2,hash)||!INT(3,end)||!INT(4,c->generation+1)||!INT(5,expected)||!INT(6,c->generation)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;rt_fault("checkpoint-written");
 if(sqlite3_prepare_v2(db,"INSERT INTO minimus_native_requests VALUES(?1,?2,?3,?4,?5,?6)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id)||!TEXT(2,input_hash)||!INT(3,expected)||!INT(4,end)||!TEXT(5,hash)||!INT(6,c->generation+1)||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;if(!custody_write(db,0,NULL))goto done;rt_fault("receipt-written");if(!EXEC("COMMIT"))goto done;rt_fault("committed");print_receipt(id,expected,end,hash,0);ok=1;
 done:sqlite3_finalize(q);release_bytes(&out);return ok;
}
/* Native initialization copies one frozen original snapshot into a new cartridge.
 * POSIX publication is isolated here; attach remains the portable SQLite path. */
static int native_init_mode(const char *dest,const char *source,const char *pack,const char *expected,int (*read_boundary)(sqlite3*,Boundary*),const char *source_custody){
#ifndef _WIN32
 sqlite3 *db=NULL,*origin=NULL;sqlite3_backup *backup=NULL;sqlite3_stmt *q=NULL;Boundary a={0},b={0};Bytes image={0};char hash[65],source_hash[65],*stage=NULL,*dir=NULL,*slash;struct stat st;int fd=-1,dfd=-1,created=0,ok=0,rc;size_t n=strlen(dest);
 if(n>SIZE_MAX-32||lstat(dest,&st)==0||errno!=ENOENT||!read_file(pack,&image,MAX_PACK))goto done;
 hex_digest(image.bytes,image.n,hash);if(strcmp(hash,expected)||!load_image(&image))goto done;
 if(sqlite3_open_v2(source,&origin,SQLITE_OPEN_READONLY,NULL)!=SQLITE_OK)goto done;
 sqlite3_busy_timeout(origin,10000);if(sqlite3_exec(origin,"BEGIN",NULL,NULL,NULL)!=SQLITE_OK||!read_boundary(origin,&a)||(source_custody&&(!custody_digest(origin,source_hash)||strcmp(source_hash,source_custody))))goto done;
 stage=malloc(n+32);dir=malloc(n+2);if(!stage||!dir)goto done;
 snprintf(stage,n+32,"%s.minimus-init.XXXXXX",dest);memcpy(dir,dest,n+1);slash=strrchr(dir,'/');if(!slash)strcpy(dir,".");else if(slash==dir)slash[1]=0;else *slash=0;
 dfd=open(dir,O_RDONLY);if(dfd<0)goto done;fd=mkstemp(stage);if(fd<0)goto done;created=1;
 if(close(fd)){fd=-1;goto done;}fd=-1;
 if(sqlite3_open_v2(stage,&db,SQLITE_OPEN_READWRITE,NULL)!=SQLITE_OK)goto done;
 sqlite3_busy_timeout(db,10000);backup=sqlite3_backup_init(db,"main",origin,"main");if(!backup)goto done;
 rc=sqlite3_backup_step(backup,-1);if(sqlite3_backup_finish(backup)!=SQLITE_OK){backup=NULL;goto done;}backup=NULL;if(rc!=SQLITE_DONE)goto done;
 if(sqlite3_close(origin)!=SQLITE_OK)goto done;
 origin=NULL;
 if(sqlite3_prepare_v2(db,"PRAGMA journal_mode=DELETE",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW||!eq(q,0,"delete"))goto done;
 sqlite3_finalize(q);q=NULL;
 if(!EXEC("PRAGMA synchronous=FULL")||!EXEC("BEGIN IMMEDIATE")||!read_boundary(db,&b)||(source_custody&&(!custody_digest(db,source_hash)||strcmp(source_hash,source_custody)))||a.count!=b.count||strcmp(a.wake,b.wake)||strcmp(a.rev,b.rev)||strcmp(a.head,b.head)||strcmp(a.world,b.world)||!attach(db,&b,&image,expected,1))goto done;
 if(sqlite3_close(db)!=SQLITE_OK)goto done;
 db=NULL;
 fd=open(stage,O_RDONLY);if(fd<0||fsync(fd))goto done;if(close(fd)){fd=-1;goto done;}fd=-1;rt_fault("init-staged");
 if(link(stage,dest))goto done;
 rt_fault("init-linked");
 if(unlink(stage))goto done;
 created=0;if(fsync(dfd))goto done;
 printf("{\"scope\":\"native_recurrent_and_quiet_waking\",\"initialized\":true,\"neurons\":4096,\"neural_tick\":%llu,\"checkpoint_sha256\":\"%s\"}\n",(unsigned long long)s.tick,hash);ok=1;
 done:sqlite3_finalize(q);if(backup)sqlite3_backup_finish(backup);if(db){if(!sqlite3_get_autocommit(db))sqlite3_exec(db,"ROLLBACK",NULL,NULL,NULL);sqlite3_close(db);}if(origin)sqlite3_close(origin);if(fd>=0)close(fd);if(created)unlink(stage);if(dfd>=0)close(dfd);free(stage);free(dir);release_boundary(&a);release_boundary(&b);release_bytes(&image);return ok;
#else
 (void)dest;(void)source;(void)pack;(void)expected;(void)read_boundary;(void)source_custody;fprintf(stderr,"exclusive native initialization unavailable on this platform; use a disposable copied DB and attach\n");return 0;
#endif
}
static int native_init(const char *dest,const char *source,const char *pack,const char *expected){return native_init_mode(dest,source,pack,expected,boundary,NULL);}
#include "../m2/first_person.h"
static int subject_preflight(void *fp,const unsigned char *text,size_t n,int *flags,int *unchanged){
 *flags=minimus_fp_flags(fp,text,n);*unchanged=minimus_fp_unchanged(fp,text,n);
 return *flags>=0&&*unchanged>=0;
}
#include "waking.h"
#include "expression_lifecycle.h"
#include "hearing_lifecycle.h"
#include "sensory_lifecycle.h"
#include "policy_bridge.h"
#include "thought_lifecycle.h"
#include "certified_waking.h"
#include "tower_phanta_life.h"
#include "certified_policy.h"
#include "certified_sleep.h"
#include "certified_reflection.h"
#include "certified_event.h"
#include "tower_source_progress.h"
#include "certified_situated.h"
#include "tower_host_status.h"
#include "certified_weather.h"
/* Bounded native quiet waking loop. Each tick is its own durable transaction.
 * A retry of the identical prefix/start/count recovers earlier receipts.
 * Never advance past the first tick requiring unported deliberation. */
static int wake_run(sqlite3 *db,Boundary *b,Current *c,const char *prefix,sqlite3_int64 start,sqlite3_int64 count){
 sqlite3_int64 i;char id[121];
 if(!request_id(prefix)||strlen(prefix)>96||count<1||count>64||start>LLONG_MAX-count-1)return 0;
 for(i=0;i<count;i++){
  int n=snprintf(id,sizeof id,"wake-run:%s:%lld",prefix,(long long)i);
  if(n<0||(size_t)n>=sizeof id||!heartbeat_ex(db,c,b,id,start+i,0))return 0;
  if(i+1<count){
   release_boundary(b);release_bytes(&c->image);memset(b,0,sizeof *b);memset(c,0,sizeof *c);
   if(!EXEC("BEGIN IMMEDIATE")||!boundary(db,b)||!current(db,b,c,0)||!custody_verify(db))return 0;
  }
 }
 printf("{\"scope\":\"bounded_quiet_waking_run\",\"completed\":%lld,\"requested_start_tick\":%lld,\"requested_end_tick\":%lld,\"motor_authority\":false}\n",(long long)count,(long long)start,(long long)(start+count));
 return 1;
}
/* RT-N12: native waking scheduler chooses the quiet or thought branch.
 * Existing receipts determine retry routing, never the current trigger. */
static int live_run_core(sqlite3 *db,Boundary *b,Current *c,const char *prefix,sqlite3_int64 start,sqlite3_int64 count,int certified){
 sqlite3_int64 i,thoughts=0;char id[97],thought_key[121];sqlite3_stmt *q=NULL;int ok=0;
 if(!request_id(prefix)||strlen(prefix)>(certified?66u:76u)||count<1||count>64||start>LLONG_MAX-count-1)return 0;
 for(i=0;i<count;i++){
  int n=snprintf(id,sizeof id,"%s:%s:%lld",certified?"certified-live-run":"live-run",prefix,(long long)i),quiet,prior_quiet,prior_thought;
  if(n<0||(size_t)n>=sizeof id)goto done;
  n=snprintf(thought_key,sizeof thought_key,"%s:%s",certified?"certified-think-tick":"think-tick",id);if(n<0||(size_t)n>=sizeof thought_key)goto done;
  if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM minimus_native_requests WHERE id=?1),EXISTS(SELECT 1 FROM minimus_native_requests WHERE id=?2)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id)||!TEXT(2,thought_key)||sqlite3_step(q)!=SQLITE_ROW)goto done;
  prior_quiet=sqlite3_column_int(q,0);prior_thought=sqlite3_column_int(q,1);sqlite3_finalize(q);q=NULL;
  if(prior_quiet&&prior_thought)goto done;
  quiet=prior_quiet?1:prior_thought?0:waking_gate(db,b,start+i+1,certified);
  if(quiet==1){if(!heartbeat_core(db,c,b,id,start+i,0,certified,certified?co_quiet_boundary:boundary,certified?co_relax_needs:relax_needs))goto done;}
  else if(quiet==0||quiet==2){if(!rt11_tick_core(db,c,b,id,start+i,0,certified,certified?co_quiet_boundary:boundary,certified?co_relax_needs:relax_needs,certified?co_waking_policy:bridge_compute,certified?co_append_entry:NULL))goto done;thoughts++;}
  else goto done;
  if(i+1<count){
   release_boundary(b);release_bytes(&c->image);memset(b,0,sizeof *b);memset(c,0,sizeof *c);
   if(!EXEC("BEGIN IMMEDIATE")||!(certified?co_quiet_boundary(db,b):boundary(db,b))||!current(db,b,c,0)||!custody_verify(db))goto done;
  }
 }
 printf("{\"scope\":\"%s\",\"completed\":%lld,\"deliberative_ticks\":%lld,\"quiet_ticks\":%lld,\"requested_end_tick\":%lld,\"motor_authority\":false}\n",certified?"certified_waking_lifecycle_run":"native_waking_lifecycle_run",(long long)count,(long long)thoughts,(long long)(count-thoughts),(long long)(start+count));ok=1;
 done:sqlite3_finalize(q);return ok;
}
/* Read-only certified envelope and form audit on the original store.
 * No typed ownership is inferred, no native checkpoint is installed, and
 * this diagnostic cannot enter any waking or mutating execution path. */
static int certified_history_report(const char *path){
 sqlite3 *db=NULL;void *fp=NULL;sqlite3_int64 entries=0,lines=0;int ok=0;
 if(sqlite3_open_v2(path,&db,SQLITE_OPEN_READONLY,NULL)!=SQLITE_OK||!EXEC("BEGIN")||!(fp=minimus_fp_new())||!co_history_check(db,fp,&entries,&lines)||!EXEC("COMMIT"))goto done;
 printf("{\"scope\":\"certified_history_structure_and_form_only\",\"history_entries\":%lld,\"subject_lines\":%lld,\"ownership_validated\":false,\"admission_authority\":false}\n",(long long)entries,(long long)lines);ok=1;
 done:minimus_fp_free(fp);if(db){if(!sqlite3_get_autocommit(db))sqlite3_exec(db,"ROLLBACK",NULL,NULL,NULL);sqlite3_close(db);}return ok;
}
static int rt10_data_version(sqlite3 *db,sqlite3_int64 *version){
 sqlite3_stmt *q=NULL;int ok=0;
 if(sqlite3_prepare_v2(db,"PRAGMA main.data_version",-1,&q,NULL)==SQLITE_OK&&sqlite3_step(q)==SQLITE_ROW){*version=sqlite3_column_int64(q,0);ok=1;}
 sqlite3_finalize(q);return ok;
}
/* Read-only certified retrieval on an original/frozen store. No checkpoint
 * attachment, policy execution, admission or mutation is authorized. */
/* Stream the engineer report to an anonymous disk spool; publish only after
 * the entire read snapshot has succeeded and the existing freshness guard
 * has passed. Result size no longer implies a same-size heap allocation. */
static int rt10_report_rows(sqlite3 *db,FILE *file,const char *sql,int scored){
 sqlite3_stmt *q=NULL;sqlite3_str *row=NULL;char *encoded=NULL;int rc,first=1,ok=0;
 if(sqlite3_prepare_v2(db,sql,-1,&q,NULL)!=SQLITE_OK||fputc('[',file)==EOF)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *id=col_text(q,0);double score=scored?sqlite3_column_double(q,1):0.;
  if(!id||!isfinite(score)||(!first&&fputc(',',file)==EOF))goto done;
  first=0;row=sqlite3_str_new(db);
  if(scored)sqlite3_str_appendchar(row,1,'[');
  if(!bridge_json(row,id))goto done;
  if(scored)sqlite3_str_appendf(row,",%!.17g]",score);
  encoded=sqlite3_str_finish(row);row=NULL;
  if(!encoded||fputs(encoded,file)==EOF)goto done;
  sqlite3_free(encoded);encoded=NULL;
 }
 if(rc!=SQLITE_DONE||fputc(']',file)==EOF)goto done;
 ok=1;
 done:sqlite3_finalize(q);if(row)sqlite3_free(sqlite3_str_finish(row));sqlite3_free(encoded);return ok;
}
static int certified_retrieval_report(const char *path,const unsigned char *query,size_t length,sqlite3_int64 limit,int contextual){
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL;FILE *out=NULL;void *fp=NULL;char *wake=NULL,*direct_sql=NULL;sqlite3_int64 tick,prior,after;int ok=0,sealed,required,tower=0;unsigned char buffer[8192];size_t n;
 if(sqlite3_open_v2(path,&db,SQLITE_OPEN_READONLY,NULL)!=SQLITE_OK||sqlite3_compileoption_used("TEMP_STORE=3")||!EXEC("PRAGMA temp_store=FILE;PRAGMA main.cache_size=-2048;PRAGMA temp.cache_size=-1024")||!rt10_data_version(db,&prior)||!EXEC("BEGIN"))goto done;
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM main.sqlite_master WHERE name='minimus_native_checkpoint' OR name='minimus_native_custody')",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 sealed=sqlite3_column_int(q,0);sqlite3_finalize(q);q=NULL;
 if((sealed&&!custody_verify(db))||get(db,"tick",&wake)||!valid_int(wake,&tick)||!(fp=minimus_fp_new())||!rt10_certified_retrieve(db,fp,tick,query,length,limit))goto done;
 if(sqlite3_prepare_v2(db,"SELECT required FROM rt10_scope",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 required=sqlite3_column_int(q,0);sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM main.meta WHERE key='small-tower:world-binding-v1')",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 tower=sqlite3_column_int(q,0);sqlite3_finalize(q);q=NULL;
 if(!(out=tmpfile())||fprintf(out,"{\"scope\":\"%s\",\"ownership_required\":%s,\"owned_memory_ids\":",contextual?"certified_contextual_retrieval_preview":"certified_no_query_retrieval_preview",required?"true":"false")<0)goto done;
 if(!rt10_report_rows(db,out,"SELECT id FROM rt10_memory_owned ORDER BY id",0)||fputs(",\"direct_memory_scores\":",out)==EOF)goto done;
 direct_sql=sqlite3_mprintf("SELECT id,score FROM rt10_direct ORDER BY score DESC,updated_tick DESC,created_tick DESC,id DESC LIMIT %lld",(long long)limit);
 if(!direct_sql||!rt10_report_rows(db,out,direct_sql,1)||fputs(",\"ranked_memory_scores\":",out)==EOF)goto done;
 if(!rt10_report_rows(db,out,"SELECT id,activated FROM rt10_ranked ORDER BY activated DESC,updated_tick DESC,created_tick DESC,id DESC",1)||fputs(",\"activated_memory_ids\":",out)==EOF)goto done;
 if(!rt10_report_rows(db,out,"SELECT memory FROM rt10_bonus ORDER BY memory",0))goto done;
 if(tower&&required&&contextual&&(fputs(",\"owned_intention_ids\":",out)==EOF||!rt10_report_rows(db,out,"SELECT id FROM rt10_owned ORDER BY id",0)))goto done;
 if(fputs(",\"admission_authority\":false,\"motor_authority\":false}\n",out)==EOF||fflush(out)||fseek(out,0,SEEK_SET)||!EXEC("COMMIT")||!rt10_data_version(db,&after)||prior!=after)goto done;
 while((n=fread(buffer,1,sizeof buffer,out))!=0)if(fwrite(buffer,1,n,stdout)!=n)goto done;
 if(ferror(out)||fflush(stdout))goto done;
 ok=1;
 done:sqlite3_finalize(q);if(out)fclose(out);sqlite3_free(wake);sqlite3_free(direct_sql);minimus_fp_free(fp);
 if(db){if(!sqlite3_get_autocommit(db))sqlite3_exec(db,"ROLLBACK",NULL,NULL,NULL);sqlite3_close(db);}return ok;
}
/* Query bytes use a file rather than argv so NUL and empty queries survive. */
static int certified_query_file(const char *path,const char *file,const char *limit_text){
 FILE *f=NULL;unsigned char *query=NULL;size_t n;char *end;long long limit;int ok=0;
 errno=0;limit=strtoll(limit_text,&end,10);
 if(errno||end==limit_text||*end)return 0;
 if(limit<0)limit=0;
 f=fopen(file,"rb");query=malloc(1048577u);
 if(!f||!query)goto done;
 n=fread(query,1,1048577u,f);
 if(ferror(f)||n>1048576u||!feof(f))goto done;
 ok=certified_retrieval_report(path,query,n,(sqlite3_int64)limit,1);
 done:if(f)fclose(f);free(query);return ok;
}
#ifndef MINIMUS_CLI_ENTRY
#define MINIMUS_CLI_ENTRY main
#endif
int MINIMUS_CLI_ENTRY(int argc,char **argv){sqlite3 *db=NULL;Boundary b={0};Current c={0};Bytes input={0},appraisal={0};sqlite3_int64 expected=0,count=0;uint32_t endian=1;int mutating=0,ok=0,i,certified=0;const char *cmd;
 if(argc<3||sizeof(float)!=4||sizeof(double)!=8||FLT_RADIX!=2||*(unsigned char*)&endian!=1)goto usage;
 cmd=argv[1];
 if(!strcmp(cmd,"dialogue-moves")&&argc==3){
  MdMove moves[MD_MAX_MOVES];int n;
  if(!read_file(argv[2],&input,MD_MAX_BYTES)||(n=md_segment((const char*)input.bytes,input.n,moves))<0)goto done;
  printf("{\"scope\":\"lexical_dialogue_segmentation\",\"moves\":[");
  for(i=0;i<n;i++)printf("%s{\"offset\":%zu,\"length\":%zu,\"flags\":%u}",i?",":"",moves[i].offset,moves[i].length,moves[i].flags);
  printf("],\"admission_authority\":false,\"response_generated\":false}\n");
  ok=fflush(stdout)==0;goto done;
 }
 if(!strcmp(cmd,"certified-memory-fingerprint")&&argc==4){ok=certified_memory_fingerprint_report(argv[2],argv[3]);goto done;}
 if(!strcmp(cmd,"policy-bridge")&&argc==4&&!strcmp(argv[3],"--certified-retrieval")){ok=certified_retrieval_report(argv[2],NULL,0,48,0);goto done;}
 if(!strcmp(cmd,"policy-bridge")&&argc==6&&!strcmp(argv[3],"--certified-retrieval")){ok=certified_query_file(argv[2],argv[4],argv[5]);goto done;}
 if(!strcmp(cmd,"certified-history-audit")&&argc==3){ok=certified_history_report(argv[2]);goto done;}
 if(!strcmp(cmd,"speech-source-digest")&&argc==3){ok=expression_source_report(argv[2]);goto done;}
 if(!strcmp(cmd,"certified-quiet-source-digest")&&argc==3){ok=co_quiet_source_digest(argv[2]);goto done;}
 if(!strcmp(cmd,"init-certified-quiet")&&argc==7){ok=native_init_mode(argv[2],argv[3],argv[4],argv[5],co_quiet_boundary,argv[6]);goto done;}
 if(!strcmp(cmd,"init")&&argc==6){ok=native_init(argv[2],argv[3],argv[4],argv[5]);goto done;}
 if(!strcmp(cmd,"attach")&&argc==5){mutating=1;if(!read_file(argv[3],&input,MAX_PACK))goto done;}
 else if(!strcmp(cmd,"advance")&&argc==6){mutating=1;if(!request_id(argv[3])||!valid_int(argv[4],&expected)||!read_file(argv[5],&input,MAX_OPS))goto done;}
 else if(!strcmp(cmd,"certified-heartbeat")&&argc==5){certified=1;mutating=1;if(!request_id(argv[3])||!valid_int(argv[4],&expected))goto done;}
 else if((!strcmp(cmd,"certified-quiet-inspect")||!strcmp(cmd,"certified-quiet-export"))&&argc==3){certified=1;}
 else if(!strcmp(cmd,"heartbeat")&&argc==5){mutating=1;if(!request_id(argv[3])||!valid_int(argv[4],&expected))goto done;}
 else if(!strcmp(cmd,"certified-tower-status")&&argc==4){certified=1;}
 else if(!strcmp(cmd,"certified-tower-progress")&&argc==5){certified=1;}
 else if(!strcmp(cmd,"certified-tower-cadence")&&argc==4){certified=1;}
 else if(!strcmp(cmd,"certified-tower-cadence-advance")&&argc==9){certified=1;mutating=1;}
 else if(!strcmp(cmd,"certified-tower-source-advance")&&argc==9){certified=1;mutating=1;if(!read_file(argv[7],&input,32768))goto done;}
 else if(!strcmp(cmd,"certified-weather-preview")&&argc==4){certified=1;}
 else if(!strcmp(cmd,"certified-weather-start")&&argc==5){certified=1;mutating=1;if(!valid_int(argv[4],&expected))goto done;}
 else if((!strcmp(cmd,"certified-situated")||!strcmp(cmd,"certified-tower-situated"))&&argc==8){certified=1;mutating=1;if(!read_file(argv[6],&input,32768))goto done;}
 else if((!strcmp(cmd,"certified-situated-inspect")||!strcmp(cmd,"certified-tower-situated-inspect"))&&argc==6){certified=1;}
 else if(!strcmp(cmd,"certified-reflect")&&argc==5){certified=1;mutating=1;if(!valid_int(argv[4],&expected))goto done;}
 else if(!strcmp(cmd,"certified-sleep")&&argc==6){certified=1;mutating=1;if(!valid_int(argv[4],&expected)||!valid_int(argv[5],&count))goto done;}
 else if(!strcmp(cmd,"certified-live-run")&&argc==6){certified=1;mutating=1;if(!valid_int(argv[4],&expected)||!valid_int(argv[5],&count))goto done;}
 else if((!strcmp(cmd,"wake-run")||!strcmp(cmd,"live-run"))&&argc==6){mutating=1;if(!valid_int(argv[4],&expected)||!valid_int(argv[5],&count))goto done;}
 else if(!strcmp(cmd,"speech-import")&&argc==5){mutating=1;}
 else if(!strcmp(cmd,"certified-speech-import")&&argc==5){certified=1;mutating=1;}
 else if(!strcmp(cmd,"seal")&&argc==4){mutating=1;}
 else if(!strcmp(cmd,"custody-preflight")&&argc==3){}
 else if(!strcmp(cmd,"speech-status")&&argc==4){}
 else if(!strcmp(cmd,"certified-speech-status")&&argc==4){certified=1;}
 else if(!strcmp(cmd,"certified-tower-expression-preview")&&argc==5){certified=1;}
 else if(!strcmp(cmd,"certified-tower-expression-ack")&&argc==6){certified=1;mutating=1;}
 else if(!strcmp(cmd,"hear-ack")&&argc==4){mutating=1;}
 else if(!strcmp(cmd,"certified-hear-ack")&&argc==4){certified=1;mutating=1;}
 else if(!strcmp(cmd,"certified-social")&&argc==11){certified=1;mutating=1;if(!read_file(argv[7],&input,16384)||!read_file(argv[8],&appraisal,1024))goto done;}
 else if(!strcmp(cmd,"certified-appraise")&&argc==10){certified=1;mutating=1;if(!read_file(argv[7],&input,16384)||!read_file(argv[8],&appraisal,1024))goto done;}
 else if(!strcmp(cmd,"certified-tower-social")&&argc==12){certified=1;mutating=1;if(!read_file(argv[8],&input,2000)||!read_file(argv[11],&appraisal,1024))goto done;}
#ifdef MINIMUS_EXPERIMENT_AUTHORED_VISITOR
 else if(!strcmp(cmd,"certified-tower-authored-visitor")&&argc==11){certified=1;mutating=1;if(!read_file(argv[7],&input,2000)||!read_file(argv[10],&appraisal,1024))goto done;}
#endif
 else if(!strcmp(cmd,"certified-tower-outcome")&&argc==12){certified=1;mutating=1;if(!read_file(argv[8],&input,2000))goto done;}
 else if(!strcmp(cmd,"certified-tower-sense")&&argc==10){certified=1;mutating=1;if(!read_file(argv[8],&input,2000))goto done;}
 else if(!strcmp(cmd,"certified-sense")&&argc==9){certified=1;mutating=1;if(!read_file(argv[7],&input,16384))goto done;}
 else if(!strcmp(cmd,"certified-sense-inspect")&&argc==6){certified=1;}
 else if(!strcmp(cmd,"certified-fingerprint")&&argc==3){certified=1;}
 else if(!strcmp(cmd,"sense")&&argc==9){mutating=1;if(!read_file(argv[7],&input,16384))goto done;}
 else if(!strcmp(cmd,"sense-inspect")&&argc==6){}
 else if(!strcmp(cmd,"policy-bridge")&&argc==3){}
 else if(!strcmp(cmd,"certified-think-tick")&&argc==5){certified=1;mutating=1;if(!valid_int(argv[4],&expected))goto done;}
 else if(!strcmp(cmd,"think-tick")&&argc==5){mutating=1;if(!valid_int(argv[4],&expected))goto done;}
 else if(!strcmp(cmd,"validate-subject")&&argc==4){if(!read_file(argv[3],&input,1048576u))goto done;}
 else if((strcmp(cmd,"inspect")&&strcmp(cmd,"export")&&strcmp(cmd,"fingerprint"))||argc!=3)goto usage;
 /* A crashed writer can leave a hot rollback journal. Even an inspection
  * must allow SQLite's internal recovery on an owned writable cartridge.
  * No file is created, and inspection uses a read transaction only. Frozen
  * import sources still use the separate strictly read-only connection. */
 if(sqlite3_open_v2(argv[2],&db,SQLITE_OPEN_READWRITE,NULL)!=SQLITE_OK){
  sqlite3_close(db);db=NULL;
  if(mutating||sqlite3_open_v2(argv[2],&db,SQLITE_OPEN_READONLY,NULL)!=SQLITE_OK)goto done;
 }
 sqlite3_busy_timeout(db,10000);
 /* P99-style disk-backed scratch rather than a second in-memory archive.
  * Set before BEGIN; SQLite cache_size is a suggested page-cache budget,
  * not a hard limit on process memory. Never discard candidates to fit. */
 if(!strcmp(cmd,"certified-hear-ack")||!strcmp(cmd,"certified-tower-expression-ack")||!strcmp(cmd,"policy-bridge")||!strcmp(cmd,"think-tick")||!strcmp(cmd,"live-run")||!strcmp(cmd,"certified-tower-social")||!strcmp(cmd,"certified-tower-authored-visitor")||!strcmp(cmd,"certified-tower-outcome")||!strcmp(cmd,"certified-tower-sense")||!strcmp(cmd,"certified-sense")||!strcmp(cmd,"certified-appraise")||!strcmp(cmd,"certified-social")||!strcmp(cmd,"certified-think-tick")||!strcmp(cmd,"certified-live-run")||!strcmp(cmd,"certified-sleep")||!strcmp(cmd,"certified-reflect")||!strcmp(cmd,"certified-weather-start")||!strcmp(cmd,"certified-weather-preview")||!strcmp(cmd,"certified-tower-situated")||!strcmp(cmd,"certified-situated")){
  if(sqlite3_compileoption_used("TEMP_STORE=3")||!EXEC("PRAGMA temp_store=FILE;PRAGMA main.cache_size=-2048;PRAGMA temp.cache_size=-1024"))goto done;
 }
 if(!EXEC("PRAGMA foreign_keys=ON")||(mutating&&!EXEC("PRAGMA synchronous=FULL"))||!EXEC(mutating?"BEGIN IMMEDIATE":"BEGIN")||!(certified?co_quiet_boundary(db,&b):boundary(db,&b)))goto done;
 if(!strcmp(cmd,"attach")){ok=attach(db,&b,&input,argv[4],0);goto done;}
 if(!current(db,&b,&c,!strcmp(cmd,"export")||!strcmp(cmd,"certified-quiet-export")))goto done;
 if(!strcmp(cmd,"custody-preflight")){ok=custody_legacy_report(db);goto done;}
 if(!strcmp(cmd,"seal")){ok=custody_seal(db,argv[3]);goto done;}
 if(!custody_verify(db)){fprintf(stderr,"native cartridge custody mismatch or explicit legacy seal required\n");goto done;}
 if(!strcmp(cmd,"validate-subject")){
  void *fp=minimus_fp_new();int flags,unchanged;char digest[65];
  if(!fp)goto done;
  if(!subject_preflight(fp,input.bytes,input.n,&flags,&unchanged)){minimus_fp_free(fp);goto done;}
  minimus_fp_free(fp);
  if(flags<0||unchanged<0||!minimus_state_digest(db,digest))goto done;
  if(!EXEC("COMMIT"))goto done;
  printf("{\"scope\":\"lexical_preflight_only\",\"unchanged_subject\":%s,\"direct_output\":%s,\"state_sha256\":\"%s\",\"admission_authority\":false}\n",unchanged?"true":"false",(flags&64)?"true":"false",digest);ok=1;goto done;
 }
 if(!strcmp(cmd,"policy-bridge")){ok=bridge_read(db,&b);goto done;}
 if(!strcmp(cmd,"certified-tower-status")){ok=co_tower_status(db,&b,argv[3]);goto done;}
 if(!strcmp(cmd,"certified-tower-progress")){ok=co_tower_progress(db,&b,argv[3],argv[4]);goto done;}
 if(!strcmp(cmd,"certified-tower-cadence")){ok=tc_status(db,&b,argv[3]);goto done;}
 if(!strcmp(cmd,"certified-tower-cadence-advance")){ok=tc_advance(db,&c,&b,argv[3],argv[4],argv[5],argv[6],argv[7],argv[8]);goto done;}
 if(!strcmp(cmd,"certified-tower-source-advance")){ok=co_tower_source_advance(db,&c,&b,argv[3],argv[4],argv[5],argv[6],&input,argv[8]);goto done;}
 if(!strcmp(cmd,"certified-weather-preview")){ok=co_weather_preview(db,&b,argv[3]);goto done;}
 if(!strcmp(cmd,"certified-weather-start")){ok=co_weather_start(db,&c,&b,argv[3],expected);goto done;}
 if(!strcmp(cmd,"certified-situated")||!strcmp(cmd,"certified-tower-situated")){ok=co_situated(db,&c,&b,argv[3],argv[4],argv[5],&input,argv[7],!strcmp(cmd,"certified-tower-situated"));goto done;}
 if(!strcmp(cmd,"certified-situated-inspect")||!strcmp(cmd,"certified-tower-situated-inspect")){ok=co_situated_inspect(db,argv[3],argv[4],argv[5],!strcmp(cmd,"certified-tower-situated-inspect"));goto done;}
 if(!strcmp(cmd,"certified-reflect")){ok=co_reflect(db,&c,&b,argv[3],expected);goto done;}
 if(!strcmp(cmd,"certified-sleep")){ok=co_sleep(db,&c,&b,argv[3],expected,count);goto done;}
 if(!strcmp(cmd,"certified-think-tick")){ok=rt11_tick_core(db,&c,&b,argv[3],expected,1,1,co_quiet_boundary,co_relax_needs,co_waking_policy,co_append_entry);goto done;}
 if(!strcmp(cmd,"think-tick")){ok=rt11_tick(db,&c,&b,argv[3],expected,1);goto done;}
 if(!strcmp(cmd,"fingerprint")||!strcmp(cmd,"certified-fingerprint")){ok=fingerprint(db,&c);goto done;}
 if(!strcmp(cmd,"speech-import")){ok=expression_import(db,argv[3],argv[4]);goto done;}
 if(!strcmp(cmd,"certified-speech-import")){if(b.world&&!*b.world)ok=expression_import(db,argv[3],argv[4]);goto done;}
 if(!strcmp(cmd,"certified-tower-expression-preview")){ok=co_expression_preview(db,&b,argv[3],argv[4]);goto done;}
 if(!strcmp(cmd,"certified-tower-expression-ack")){ok=co_expression_ack(db,&c,&b,argv[3],argv[4],argv[5]);goto done;}
 if(!strcmp(cmd,"speech-status")||!strcmp(cmd,"certified-speech-status")){ok=expression_status(db,&b,&c,argv[3]);goto done;}
 if(!strcmp(cmd,"hear-ack")){ok=hear_ack(db,&c,&b,argv[3]);goto done;}
 if(!strcmp(cmd,"certified-hear-ack")){
  const HearingCertifiedOps ops={co_quiet_boundary,co_sensory_history,co_ingress_needs,co_event_cognition};
  ok=hear_ack_core(db,&c,&b,argv[3],&ops);goto done;
 }
 if(!strcmp(cmd,"certified-tower-social")){if(!strcmp(argv[7],"authored-visitor"))goto done;ok=sensory_ingress_core(db,&c,&b,argv[3],argv[4],argv[5],argv[6],&input,&appraisal,argv[10],argv[9],1,argv[7],NULL,NULL,co_quiet_boundary,co_sensory_history,co_ingress_needs,co_event_cognition,co_weather_apply);goto done;}
#ifdef MINIMUS_EXPERIMENT_AUTHORED_VISITOR
 if(!strcmp(cmd,"certified-tower-authored-visitor")){ok=sensory_ingress_core(db,&c,&b,argv[3],argv[4],argv[5],argv[6],&input,&appraisal,argv[9],argv[8],1,"authored-visitor",NULL,NULL,co_quiet_boundary,co_sensory_history,co_ingress_needs,co_event_cognition,co_weather_apply);goto done;}
#endif
 if(!strcmp(cmd,"certified-tower-outcome")){ok=sensory_ingress_core(db,&c,&b,argv[3],argv[4],argv[5],argv[6],&input,NULL,NULL,argv[9],1,argv[7],argv[10],argv[11],co_quiet_boundary,co_sensory_history,co_ingress_needs,co_event_cognition,co_weather_apply);goto done;}
 if(!strcmp(cmd,"certified-tower-sense")){ok=sensory_ingress_core(db,&c,&b,argv[3],argv[4],argv[5],argv[6],&input,NULL,NULL,argv[9],1,argv[7],NULL,NULL,co_quiet_boundary,co_sensory_history,co_ingress_needs,co_event_cognition,co_weather_apply);goto done;}
 if(!strcmp(cmd,"certified-sense")||!strcmp(cmd,"certified-appraise")||!strcmp(cmd,"certified-social")){int social=!strcmp(cmd,"certified-social"),app=social||!strcmp(cmd,"certified-appraise");ok=sensory_ingress_core(db,&c,&b,argv[3],argv[4],argv[5],argv[6],&input,app?&appraisal:NULL,social?argv[9]:NULL,argv[social?10:app?9:8],1,NULL,NULL,NULL,co_quiet_boundary,co_sensory_history,co_ingress_needs,co_event_cognition,co_weather_apply);goto done;}
 if(!strcmp(cmd,"sense")){ok=sensory_ingress(db,&c,&b,argv[3],argv[4],argv[5],argv[6],&input,argv[8]);goto done;}
 if(!strcmp(cmd,"sense-inspect")||!strcmp(cmd,"certified-sense-inspect")){ok=sensory_inspect(db,argv[3],argv[4],argv[5]);goto done;}
 if(!strcmp(cmd,"advance")){ok=advance(db,&c,argv[3],expected,&input);goto done;}
 if(!strcmp(cmd,"certified-heartbeat")){ok=heartbeat_core(db,&c,&b,argv[3],expected,1,1,co_quiet_boundary,co_relax_needs);goto done;}
 if(!strcmp(cmd,"heartbeat")){ok=heartbeat(db,&c,&b,argv[3],expected);goto done;}
 if(!strcmp(cmd,"wake-run")){ok=wake_run(db,&b,&c,argv[3],expected,count);goto done;}
 if(!strcmp(cmd,"live-run")||!strcmp(cmd,"certified-live-run")){ok=live_run_core(db,&b,&c,argv[3],expected,count,certified);goto done;}
 if(!EXEC("COMMIT"))goto done;
 if(!strcmp(cmd,"export")||!strcmp(cmd,"certified-quiet-export")){ok=writen(stdout,c.image.bytes,c.image.n)&&fflush(stdout)==0;goto done;}
 scores();printf("{\"scope\":\"native_recurrent_and_quiet_waking\",\"neurons\":4096,\"neural_tick\":%lld,\"waking_tick\":%s,\"state_revision\":%s,\"structural_history_entries\":%lld,\"requests\":%lld,\"checkpoint_sha256\":\"%s\",\"abstract_tendencies\":{",(long long)c.tick,b.wake,b.rev,(long long)b.count,(long long)c.generation,c.hash);
 for(i=0;i<A;i++)printf("%s\"%s\":%.17g",i?",":"",names[i],p[i]);
 printf("},\"motor_authority\":false,\"linguistic_validation\":false}\n");ok=1;goto done;
 usage:fprintf(stderr,"usage: minimus-lifecycle dialogue-moves UTF8_FILE | certified-tower-sense DB EPOCH KIND EVENT TICK OP UTF8_FILE TOKEN_FILE | init NEW_DB FROZEN_DB MINP SHA256 | attach DB MINP SHA256 | advance DB REQUEST PRIOR_NEURAL_TICK MINT | heartbeat DB REQUEST PRIOR_WAKING_TICK | wake-run DB PREFIX PRIOR_WAKING_TICK COUNT | inspect DB | export DB | fingerprint DB | speech-source-digest FROZEN_JOURNAL | speech-import DB FROZEN_JOURNAL SHA256 | speech-status DB KEY | validate-subject DB UTF8_FILE | custody-preflight LEGACY_DB | seal LEGACY_DB EXPECTED_CUSTODY_SHA256 | hear-ack DB DELIVERY_KEY | sense DB SOURCE TYPE EVENT TICK UTF8_FILE TOKEN_FILE | sense-inspect DB SOURCE TYPE EVENT | policy-bridge DB [--certified-retrieval] | think-tick DB REQUEST PRIOR_WAKING_TICK | live-run DB PREFIX PRIOR_WAKING_TICK COUNT | certified-history-audit FROZEN_DB | certified-memory-fingerprint FROZEN_DB MEMORY_ID\n");
 done:if(db){if(!sqlite3_get_autocommit(db))sqlite3_exec(db,"ROLLBACK",NULL,NULL,NULL);sqlite3_close(db);}release_boundary(&b);release_bytes(&c.image);release_bytes(&input);release_bytes(&appraisal);if(!ok)fprintf(stderr,"native lifecycle rejected or commit uncertain; inspect/retry exact request\n");return ok?0:2;
}
