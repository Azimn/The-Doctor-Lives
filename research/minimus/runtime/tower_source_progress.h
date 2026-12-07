#ifndef MINIMUS_TOWER_SOURCE_PROGRESS_H
#define MINIMUS_TOWER_SOURCE_PROGRESS_H
/* Transport progress belongs to the same sealed cartridge as its receipts.
 * This watermark is NOT a waking tick, memory, goal or independent authority.
 * Only a pinned-source authenticated batch whose exact receipts already exist
 * in the canonical event table may advance it. Filtered source events may
 * produce gaps in the physical sequence; they do not become lived memories.
 * A cold restart may replay an uncheckpointed suffix without reacquisition.
 */
#define TSP_MAX_SEQUENCE 9007199254740991LL
#define TSP_MAX_BATCH 256
typedef struct {
 sqlite3_int64 cursor;
 char anchor[90];
 char source_revision[65];
} TowerSourceProgress;

static int tsp_hex(const char *s,size_t n){
 return s&&strlen(s)==n&&strspn(s,"0123456789abcdef")==n;
}

static int tsp_decimal(const char *s,sqlite3_int64 *out){
 sqlite3_int64 n=0;
 const unsigned char *p=(const unsigned char*)s;
 if(!p||!*p||(*p=='0'&&p[1]))return 0;
 for(;*p;p++){
  int d=*p-'0';
  if(d<0||d>9||n>(TSP_MAX_SEQUENCE-d)/10)return 0;
  n=n*10+d;
 }
 *out=n;
 return 1;
}

/* Distinguish ordered physical-event IDs from revision observations.
 * A revision observation deliberately does not move the event watermark. */
static int tsp_tag(const char *tag,sqlite3_int64 *sequence){
 const char *p,*dash;
 char digits[17];
 size_t n;
 if(!tag)return 0;
 if(!strncmp(tag,"observation:",12)){
  p=tag+12;
  if(tsp_hex(p,48)){*sequence=0;return 1;}
 }else if(!strncmp(tag,"action:",7))p=tag+7;
 else return 0;
 if(*p++!='L'||!(dash=strchr(p,'-'))||!tsp_hex(dash+1,32))return 0;
 n=(size_t)(dash-p);
 if(!n||n>=sizeof digits)return 0;
 memcpy(digits,p,n);
 digits[n]=0;
 return tsp_decimal(digits,sequence)&&*sequence>0;
}

static int tsp_world(sqlite3 *db,const Boundary *b,const char *epoch){
 sqlite3_stmt *q=NULL;
 int ok=0;
 if(!b->world||!*b->world||!sensory_id(epoch)||strlen(epoch)>63)return 0;
 if(sqlite3_prepare_v2(db,
   "SELECT json_extract(?1,'$.epoch')=?2 AND "
   "json_extract(?1,'$.source')='2e2ffb0658dea77da4b6cece1b783ad236bf30ff'",
   -1,&q,NULL)!=SQLITE_OK||!TEXT(1,b->world)||!TEXT(2,epoch)||
   sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0)!=1)goto done;
 ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}

static char *tsp_key(const char *epoch){
 return sqlite3_mprintf("small-tower:native-source-progress:v1:%s",epoch);
}

static char *tsp_prefix(const char *epoch){
 return sqlite3_mprintf("virtual-world:small-tower:%s:",epoch);
}

static int tsp_load(sqlite3 *db,const char *epoch,TowerSourceProgress *p){
 sqlite3_stmt *q=NULL;
 char *key=tsp_key(epoch);
 const char *anchor,*revision;
 sqlite3_int64 sequence;
 int rc,ok=0;
 memset(p,0,sizeof *p);
 if(!key||sqlite3_prepare_v2(db,
   "SELECT json_extract(value,'$.format'),json_extract(value,'$.cursor'),"
   "json_extract(value,'$.anchor'),json_extract(value,'$.source_revision') "
   "FROM main.meta WHERE key=?1",-1,&q,NULL)!=SQLITE_OK||
   !TEXT(1,key))goto done;
 rc=sqlite3_step(q);
 if(rc==SQLITE_DONE){ok=1;goto done;}
 if(rc!=SQLITE_ROW||
    sqlite3_column_type(q,0)!=SQLITE_INTEGER||sqlite3_column_int(q,0)!=1||
    sqlite3_column_type(q,1)!=SQLITE_INTEGER||
    sqlite3_column_type(q,2)!=SQLITE_TEXT||
    sqlite3_column_type(q,3)!=SQLITE_TEXT)goto done;
 p->cursor=sqlite3_column_int64(q,1);
 anchor=col_text(q,2);
 revision=col_text(q,3);
 if(p->cursor<=0||p->cursor>TSP_MAX_SEQUENCE||
    !anchor||strlen(anchor)>=sizeof p->anchor||
    sqlite3_column_bytes(q,2)!=(int)strlen(anchor)||
    !tsp_hex(revision,64)||sqlite3_column_bytes(q,3)!=64||
    (*anchor&&(!tsp_tag(anchor,&sequence)||!sequence||sequence>p->cursor)))goto done;
 memcpy(p->anchor,anchor,strlen(anchor)+1);
 memcpy(p->source_revision,revision,65);
 ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_free(key);return ok;
}

/* Disallow re-admission behind a sealed source checkpoint and conflicting
 * hashes or kinds for the same physical sequence. The revision-observation
 * domain remains independent. This also protects direct authenticated
 * ingress callers that do not use the new host transport.
 */
static int tsp_ingress_allowed(sqlite3 *db,const char *epoch,const char *kind,const char *event){
 TowerSourceProgress progress;
 sqlite3_stmt *q=NULL;
 char *tag=sqlite3_mprintf("%s:%s",kind,event);
 char *action=NULL,*observation=NULL;
 sqlite3_int64 sequence;
 int ok=0;
 if(!tag||!tsp_tag(tag,&sequence)||!tsp_load(db,epoch,&progress))goto done;
 if(!sequence){ok=1;goto done;}
 if(sequence<=progress.cursor)goto done;
 action=sqlite3_mprintf("virtual-world:small-tower:%s:action:L%lld-",epoch,(long long)sequence);
 observation=sqlite3_mprintf("virtual-world:small-tower:%s:observation:L%lld-",epoch,(long long)sequence);
 if(!action||!observation||sqlite3_prepare_v2(db,
   "SELECT EXISTS(SELECT 1 FROM main.events WHERE substr(source,1,length(?1))=?1 "
   "OR substr(source,1,length(?2))=?2)",-1,&q,NULL)!=SQLITE_OK||
   !TEXT(1,action)||!TEXT(2,observation)||sqlite3_step(q)!=SQLITE_ROW||
   sqlite3_column_int(q,0)!=0)goto done;
 ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_free(tag);sqlite3_free(action);sqlite3_free(observation);
 return ok;
}

/* The event ledger is authoritative even after a memory becomes inactive.
 * Exactly one event and exactly one originating lived memory must exist.
 * A receipt is not replayed merely because retrieval stopped presenting it. */
static int tsp_receipt(sqlite3 *db,const char *epoch,const char *tag,int *seen){
 sqlite3_stmt *q=NULL;
 char *source=sqlite3_mprintf("virtual-world:small-tower:%s:%s",epoch,tag);
 sqlite3_int64 sequence;
 int events,memories,linked,ok=0;
 *seen=0;
 if(!source||!tsp_tag(tag,&sequence)||
    sqlite3_prepare_v2(db,
      "SELECT (SELECT count(*) FROM main.events WHERE source=?1),"
      "(SELECT count(*) FROM main.memories WHERE source=?1),"
      "(SELECT count(*) FROM main.events e JOIN main.memories m "
      "ON m.source_event_id=e.id WHERE e.source=?1 AND m.source=e.source "
      "AND m.external=0 AND m.evidence_class='lived_runtime_memory')",
      -1,&q,NULL)!=SQLITE_OK||!TEXT(1,source)||sqlite3_step(q)!=SQLITE_ROW)goto done;
 events=sqlite3_column_int(q,0);
 memories=sqlite3_column_int(q,1);
 linked=sqlite3_column_int(q,2);
 if(!events&&!memories&&!linked)*seen=0;
 else if(events==1&&memories==1&&linked==1)*seen=1;
 else goto done;
 ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_free(source);return ok;
}

/* Count actual admitted physical events in the signed interval. This is an
 * independent completeness check on the manifest, including legacy receipts
 * admitted before the progress protocol existed. No active-memory filter,
 * receipt-array limit or host-side receipt database is involved. */
static int tsp_interval_count(sqlite3 *db,const char *epoch,
                              sqlite3_int64 from,sqlite3_int64 to,int *count){
 sqlite3_stmt *q=NULL;
 char *prefix=tsp_prefix(epoch);
 const char *tag;
 sqlite3_int64 sequence;
 int rc,ok=0;
 *count=0;
 if(!prefix||sqlite3_prepare_v2(db,
    "SELECT substr(source,length(?1)+1) FROM main.events "
    "WHERE substr(source,1,length(?1))=?1 "
    "AND (substr(source,length(?1)+1,13)='observation:L' "
    "OR substr(source,length(?1)+1,8)='action:L')",
    -1,&q,NULL)!=SQLITE_OK||!TEXT(1,prefix))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  tag=col_text(q,0);
  if(!tag||sqlite3_column_bytes(q,0)!=(int)strlen(tag)||
     !tsp_tag(tag,&sequence)||!sequence)goto done;
  if(sequence>from&&sequence<=to){
   if(*count>=TSP_MAX_BATCH)goto done;
   ++*count;
  }
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_free(prefix);return ok;
}

static int co_tower_progress(sqlite3 *db,const Boundary *b,const char *epoch,
                             const char *query){
 TowerSourceProgress progress;
 sqlite3_stmt *q=NULL;
 char *result=NULL;
 const char *value;
 int seen=0,ok=0;
 if(!tsp_world(db,b,epoch)||!tsp_load(db,epoch,&progress))goto done;
 if(*progress.anchor&&(!tsp_receipt(db,epoch,progress.anchor,&seen)||!seen))goto done;
 seen=0;
 if(strcmp(query,"-")&&!tsp_receipt(db,epoch,query,&seen))goto done;
 if(sqlite3_prepare_v2(db,
  "WITH pending AS (SELECT p.id pid,p.selected_action choice,"
  "json_extract(p.state_pressure_json,'$.tower_revision') revision,"
  "coalesce(json_extract(p.state_pressure_json,'$.tower_dispatch_steps'),1000) dispatch_steps,"
  "c.id commitment_id FROM commitments c JOIN policy_decisions p "
  "ON c.source='telos:native:tower:'||p.id AND c.id='telos_tower_'||p.id "
  "WHERE c.status IN ('open','overdue') AND p.trigger='native_situated_source_choice' "
  "AND length(json_extract(p.state_pressure_json,'$.tower_revision'))=64) "
  "SELECT json_object('scope','sealed_tower_source_progress','cursor',?1,"
  "'anchor',?2,'source_revision',?3,'seen',json(CASE WHEN ?4 THEN 'true' ELSE 'false' END),"
  "'pending',json((SELECT json_object('policy',pid,'choice',choice,'revision',revision,"
  "'commitment_id',commitment_id,'dispatch_steps',dispatch_steps) FROM pending))),"
  "(SELECT count(*) FROM pending),"
  "(SELECT count(*) FROM commitments WHERE status IN ('open','overdue') "
  "AND substr(source,1,length('telos:native:tower:'))='telos:native:tower:')",
  -1,&q,NULL)!=SQLITE_OK||!INT(1,progress.cursor)||!TEXT(2,progress.anchor)||
  !TEXT(3,progress.source_revision)||!INT(4,seen)||sqlite3_step(q)!=SQLITE_ROW||
  sqlite3_column_int(q,1)>1||sqlite3_column_int(q,1)!=sqlite3_column_int(q,2)||
  !(value=col_text(q,0))||!(result=sqlite3_mprintf("%s",value))||
  sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!EXEC("COMMIT"))goto done;
 puts(result);ok=1;
 done:sqlite3_finalize(q);sqlite3_free(result);return ok;
}

/* Strict ordered receipt list. Native validation is separate from the
 * provider's event filtering and its HMAC. The last physical event becomes
 * the next anchor, even if the raw source cursor is further ahead. */
static int tsp_manifest(sqlite3 *db,const char *epoch,const Bytes *manifest,
                        sqlite3_int64 from,sqlite3_int64 to,
                        const char *old_anchor,char anchor[90],int *admitted){
 sqlite3_stmt *q=NULL;
 const char *tag;
 sqlite3_int64 last=from,sequence;
 int rc,seen,actual,ok=0;
 *admitted=0;
 if(!manifest->n||manifest->n>32768||memchr(manifest->bytes,0,manifest->n))goto done;
 memcpy(anchor,old_anchor,strlen(old_anchor)+1);
 if(sqlite3_prepare_v2(db,"SELECT json_valid(?1)",-1,&q,NULL)!=SQLITE_OK||
    sqlite3_bind_text(q,1,(const char*)manifest->bytes,(int)manifest->n,SQLITE_TRANSIENT)!=SQLITE_OK||
    sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT json_type(?1)",-1,&q,NULL)!=SQLITE_OK||
    sqlite3_bind_text(q,1,(const char*)manifest->bytes,(int)manifest->n,SQLITE_TRANSIENT)!=SQLITE_OK||
    sqlite3_step(q)!=SQLITE_ROW||!eq(q,0,"array"))goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"SELECT value,type FROM json_each(?1) ORDER BY CAST(key AS INTEGER)",
     -1,&q,NULL)!=SQLITE_OK||
    sqlite3_bind_text(q,1,(const char*)manifest->bytes,(int)manifest->n,SQLITE_TRANSIENT)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  if(*admitted>=TSP_MAX_BATCH||!eq(q,1,"text")||
     !(tag=col_text(q,0))||strlen(tag)>=90||
     sqlite3_column_bytes(q,0)!=(int)strlen(tag)||
     !tsp_tag(tag,&sequence)||sequence<=last||sequence>to||
     !tsp_receipt(db,epoch,tag,&seen)||!seen)goto done;
  memcpy(anchor,tag,strlen(tag)+1);
  last=sequence;
  ++*admitted;
 }
 if(rc!=SQLITE_DONE||!tsp_interval_count(db,epoch,from,to,&actual)||actual!=*admitted)goto done;
 ok=1;
 done:sqlite3_finalize(q);return ok;
}

static int co_tower_source_advance(sqlite3 *db,const Current *c,const Boundary *b,
 const char *epoch,const char *from_text,const char *to_text,const char *source_revision,
 const Bytes *manifest,const char *token_path){
 TowerSourceProgress prior;
 sqlite3_stmt *q=NULL;
 sqlite3_str *builder=NULL;
 Bytes token={0};
 Boundary after={0};
 char *key=NULL,*registry=NULL,*message=NULL;
 char digest[65],expected[65],anchor[90];
 const char *stored;
 sqlite3_int64 from,to;
 int admitted=0,seen=0,ok=0;
 if(!tsp_world(db,b,epoch)||!tsp_load(db,epoch,&prior)||
    !tsp_decimal(from_text,&from)||!tsp_decimal(to_text,&to)||
    from!=prior.cursor||to<=from||!tsp_hex(source_revision,64)||
    !read_file(token_path,&token,64)||token.n!=64||
    !minimus_state_digest(db,digest))goto done;
 if(*prior.anchor&&(!tsp_receipt(db,epoch,prior.anchor,&seen)||!seen))goto done;
 if(sqlite3_prepare_v2(db,"SELECT source_type,key_hex FROM minimus_native_sources "
     "WHERE source_id='small-tower'",-1,&q,NULL)!=SQLITE_OK||
    sqlite3_step(q)!=SQLITE_ROW||!eq(q,0,"world")||
    !(stored=col_text(q,1))||!tsp_hex(stored,64)||
    sqlite3_column_bytes(q,1)!=64||!(registry=sqlite3_mprintf("%s",stored))||
    sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(!manifest->n||manifest->n>32768||memchr(manifest->bytes,0,manifest->n))goto done;
 builder=sqlite3_str_new(db);
 if(!builder)goto done;
 sqlite3_str_appendf(builder,
  "MINIMUS:AS004:tower-source-progress:v1\npretorius\n%s\n%s\n%s\n%s\n%s\n%s\n%s\n%s\n%s\n",
  epoch,from_text,to_text,prior.anchor,source_revision,b->wake,b->rev,c->hash,digest);
 sqlite3_str_append(builder,(const char*)manifest->bytes,(int)manifest->n);
 if(sqlite3_str_errcode(builder)!=SQLITE_OK)goto done;
 message=sqlite3_str_finish(builder);builder=NULL;
 if(!message||!sensory_hmac(registry,message,strlen(message),expected)||
    !sensory_equal(token.bytes,expected,64)||
    !tsp_manifest(db,epoch,manifest,from,to,prior.anchor,anchor,&admitted))goto done;
 key=tsp_key(epoch);
 if(!key||sqlite3_prepare_v2(db,
  "INSERT INTO main.meta(key,value) VALUES(?1,json_object('format',1,'cursor',?2,"
  "'anchor',?3,'source_revision',?4)) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
  -1,&q,NULL)!=SQLITE_OK||!TEXT(1,key)||!INT(2,to)||!TEXT(3,anchor)||
  !TEXT(4,source_revision)||sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 rt_fault("tower-progress-written");
 /* A transport checkpoint must not change any cognitive clock or history. */
 if(!co_quiet_boundary(db,&after)||strcmp(after.wake,b->wake)||strcmp(after.rev,b->rev)||
    strcmp(after.head,b->head)||strcmp(after.world,b->world)||after.count!=b->count||
    !custody_write(db,0,NULL))goto done;
 rt_fault("tower-progress-before-commit");
 if(!EXEC("COMMIT"))goto done;
 rt_fault("tower-progress-after-commit");
 printf("{\"scope\":\"sealed_tower_source_progress\",\"cursor\":%lld,"
  "\"anchor\":\"%s\",\"admitted\":%d,\"motor_authority\":false}\n",
  (long long)to,anchor,admitted);
 ok=1;
 done:sqlite3_finalize(q);
 if(builder)sqlite3_free(sqlite3_str_finish(builder));
 if(registry){memset(registry,0,strlen(registry));sqlite3_free(registry);}
 sqlite3_free(key);sqlite3_free(message);release_bytes(&token);release_boundary(&after);
 return ok;
}

/* Physical pulse accounting, independent of the physical event cursor.
 * The trusted pinned-source host attests the original persisted request
 * ledger prefix. No waking tick, action selection, or memory is produced.
 * The sealed prefix binds subsequent attestations to the same history. */
typedef struct {sqlite3_int64 count,total;char chain[65],revision[65];} TowerCadence;
static char *tc_key(const char *epoch){
 return sqlite3_mprintf("small-tower:native-pulse-cadence:v1:%s",epoch);
}
static int tc_load(sqlite3 *db,const char *epoch,TowerCadence *v){
 sqlite3_stmt *q=NULL;char *key=tc_key(epoch);
 const char *chain,*rev;int rc,ok=0;
 memset(v,0,sizeof *v);memset(v->chain,'0',64);
 if(!key||sqlite3_prepare_v2(db,
  "SELECT json_extract(value,'$.count'),json_extract(value,'$.elapsed'),"
  "json_extract(value,'$.chain'),json_extract(value,'$.revision') FROM main.meta WHERE key=?1",
  -1,&q,NULL)!=SQLITE_OK||!TEXT(1,key))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_DONE){ok=1;goto done;}
 if(rc!=SQLITE_ROW||sqlite3_column_type(q,0)!=SQLITE_INTEGER||
    sqlite3_column_type(q,1)!=SQLITE_INTEGER)goto done;
 v->count=sqlite3_column_int64(q,0);v->total=sqlite3_column_int64(q,1);
 chain=col_text(q,2);rev=col_text(q,3);
 if(v->count<1||v->total<v->count||v->total>TSP_MAX_SEQUENCE||
    !tsp_hex(chain,64)||!tsp_hex(rev,64)||
    sqlite3_column_bytes(q,2)!=64||sqlite3_column_bytes(q,3)!=64)goto done;
 memcpy(v->chain,chain,65);memcpy(v->revision,rev,65);
 ok=sqlite3_step(q)==SQLITE_DONE;
 done:sqlite3_finalize(q);sqlite3_free(key);return ok;
}
static int tc_status(sqlite3 *db,const Boundary *b,const char *epoch){
 TowerCadence v;
 if(!tsp_world(db,b,epoch)||!tc_load(db,epoch,&v)||!EXEC("COMMIT"))return 0;
 printf("{\"count\":%lld,\"elapsed\":%lld,\"chain\":\"%s\",\"revision\":\"%s\",\"motor_authority\":false}\n",
  (long long)v.count,(long long)v.total,v.chain,v.revision);
 return 1;
}
static int tc_advance(sqlite3 *db,const Current *c,const Boundary *b,
 const char *epoch,const char *count_text,const char *total_text,const char *chain,
 const char *revision,const char *token_path){
 TowerCadence old;sqlite3_int64 count,total,dc,dt;
 sqlite3_stmt *q=NULL;Bytes token={0};Boundary after={0};
 char *registry=NULL,*message=NULL,*key=NULL;const char *v;
 char digest[65],expected[65];int ok=0;
 if(!tsp_world(db,b,epoch)||!tc_load(db,epoch,&old)||
    !tsp_decimal(count_text,&count)||!tsp_decimal(total_text,&total)||
    count<=old.count||total<=old.total||!tsp_hex(chain,64)||
    !strcmp(chain,old.chain)||!tsp_hex(revision,64)||
    !read_file(token_path,&token,64)||token.n!=64||
    !minimus_state_digest(db,digest))goto done;
 dc=count-old.count;dt=total-old.total;
 if(dt<dc||(dt-1)/1000>=dc)goto done;
 if(sqlite3_prepare_v2(db,"SELECT source_type,key_hex FROM minimus_native_sources "
  "WHERE source_id='small-tower'",-1,&q,NULL)!=SQLITE_OK||
  sqlite3_step(q)!=SQLITE_ROW||!eq(q,0,"world")||
  !(v=col_text(q,1))||!tsp_hex(v,64)||!(registry=sqlite3_mprintf("%s",v))||
  sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 message=sqlite3_mprintf("MINIMUS:AS004:tower-pulse-cadence:v1\npretorius\n%s\n%lld\n%lld\n%s\n%s\n%s\n%s\n%s\n%s\n%s\n%s\n%s",
  epoch,(long long)old.count,(long long)old.total,old.chain,count_text,total_text,
  chain,revision,b->wake,b->rev,c->hash,digest);
 if(!message||!sensory_hmac(registry,message,strlen(message),expected)||
  !sensory_equal(token.bytes,expected,64))goto done;
 key=tc_key(epoch);
 if(!key||sqlite3_prepare_v2(db,"INSERT INTO main.meta(key,value) VALUES(?1,"
  "json_object('count',?2,'elapsed',?3,'chain',?4,'revision',?5)) "
  "ON CONFLICT(key) DO UPDATE SET value=excluded.value",-1,&q,NULL)!=SQLITE_OK||
  !TEXT(1,key)||!INT(2,count)||!INT(3,total)||!TEXT(4,chain)||!TEXT(5,revision)||
  sqlite3_step(q)!=SQLITE_DONE||sqlite3_changes(db)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 rt_fault("tower-cadence-written");
 if(!co_quiet_boundary(db,&after)||strcmp(after.wake,b->wake)||
  strcmp(after.rev,b->rev)||strcmp(after.head,b->head)||strcmp(after.world,b->world)||
  after.count!=b->count||!custody_write(db,0,NULL))goto done;
 rt_fault("tower-cadence-before-commit");
 if(!EXEC("COMMIT"))goto done;
 rt_fault("tower-cadence-after-commit");
 printf("{\"count\":%lld,\"elapsed\":%lld,\"chain\":\"%s\",\"revision\":\"%s\",\"motor_authority\":false}\n",
  (long long)count,(long long)total,chain,revision);ok=1;
 done:sqlite3_finalize(q);
 if(registry){memset(registry,0,strlen(registry));sqlite3_free(registry);}
 sqlite3_free(message);sqlite3_free(key);release_bytes(&token);release_boundary(&after);
 return ok;
}

#endif
