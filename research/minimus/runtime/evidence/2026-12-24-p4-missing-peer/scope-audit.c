/* Explicit source-acquisition fixture. Scope lesions modify temporary
 * tables only; no persisted acquisition or production selection changes. */
#define MINIMUS_MN_TEST_ENTRY existing_test_main
#include "test_mnemosyne_reconstruction.c"
static void receipt(sqlite3 *db,const char *label,int flag,const char *cue){
 MnTrace trace;MnEpisode ep={0};double d[3];char fp[65],*r=NULL;
 assert(setenv("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4_CONTEXT_CONTRAST",flag?"1":"0",1)==0);
 assert(co_memory_fingerprint(db,"a1",fp)&&mn_trace_load(db,"a1",fp,&trace));
 mn_detail_context(d);
 assert(mn_episode(db,"a1",&ep,d)&&ep.before&&ep.rival_before);
 assert(!strcmp(ep.before,"o1")&&!strcmp(ep.rival_before,"o3"));
 assert(mn_p4_candidate(db,"I reached the adjoining room.",cue,"a1",fp,"a1",&trace,0,&ep,&r)==1);
 printf("{\"case\":\"%s\",\"flag\":%d,\"receipt\":%s}\n",label,flag,r);
 sqlite3_free(r);mn_episode_free(&ep);
}
static void pair(sqlite3 *db,const char *label,const char *cue){
 receipt(db,label,0,cue);receipt(db,label,1,cue);
}
static int main_digest(sqlite3 *db,char out[65]){
 sqlite3_int64 n=0;unsigned char *bytes=sqlite3_serialize(db,"main",&n,0);
 if(!bytes||n<=0){sqlite3_free(bytes);return 0;}
 hex_digest(bytes,(size_t)n,out);sqlite3_free(bytes);return 1;
}
int main(void){
 sqlite3 *db=NULL;char before[65],after[65];
 assert(sqlite3_open(":memory:",&db)==SQLITE_OK&&sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK);
 fixture(db,"I watch the garden.");
 sql(db,"ALTER TABLE events ADD COLUMN tick INTEGER;ALTER TABLE events ADD COLUMN created_at TEXT;CREATE TABLE memory_timecodes(memory_id TEXT PRIMARY KEY,recorded_tick INTEGER,recorded_utc TEXT,recorded_bmt_date TEXT,recorded_beat TEXT,recording_status TEXT,event_time_basis TEXT);BEGIN IMMEDIATE");
 episode_acquire(db,"o1","virtual-world:small-tower:trial:observation:one","I see a brass telescope and blue folio.",2,"2026-12-18T11:00:00Z","@500");
 episode_acquire(db,"a1","virtual-world:small-tower:trial:action:one","I reached the adjoining room.",3,"2026-12-18T11:00:00Z","@500");
 episode_acquire(db,"o2","virtual-world:small-tower:trial:observation:two","I see a brass telescope and blue folio.",4,"2026-12-18T12:00:00Z","@541");
 episode_acquire(db,"a2","virtual-world:small-tower:trial:action:two","I reached the adjoining room.",5,"2026-12-18T12:00:00Z","@541");
 episode_acquire(db,"o3","virtual-world:small-tower:trial:observation:three","I see a kettle and stove.",6,"2026-12-18T13:00:00Z","@583");
 episode_acquire(db,"a3","virtual-world:small-tower:trial:action:three","I reached the adjoining room.",7,"2026-12-18T13:00:00Z","@583");
 sql(db,"COMMIT;BEGIN IMMEDIATE");scope(db);
 assert(main_digest(db,before));
 pair(db,"complete-ambiguous","I see a brass telescope and blue folio.");
 pair(db,"complete-partial","brass telescope");
 sql(db,"SAVEPOINT missing;DELETE FROM rt10_allowed WHERE id='o2'");
 pair(db,"excluded-preceding","I see a brass telescope and blue folio.");
 pair(db,"excluded-partial","brass telescope");
 sql(db,"ROLLBACK TO missing;RELEASE missing;SAVEPOINT missing;DELETE FROM rt10_memory_owned WHERE id='o2'");
 pair(db,"unowned-preceding","I see a brass telescope and blue folio.");
 sql(db,"ROLLBACK TO missing;RELEASE missing;SAVEPOINT missing;DELETE FROM rt10_allowed WHERE id IN ('o2','a2')");
 pair(db,"excluded-action","I see a brass telescope and blue folio.");
 pair(db,"excluded-action-partial","brass telescope");
 pair(db,"excluded-action-time","500");
 sql(db,"ROLLBACK TO missing;RELEASE missing");
 assert(main_digest(db,after)&&!strcmp(before,after));
 sql(db,"ROLLBACK");assert(sqlite3_close(db)==SQLITE_OK);
 puts("{\"source_unchanged\":true}");return 0;
}
