#define MINIMUS_CLI_ENTRY minimus_production_main
#include "lifecycle.c"
#include <assert.h>
int main(int argc,char **argv){
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL;char before[65],after[65];int match=0;
 MnEpOutcome old={0};assert(argc==2&&sqlite3_open_v2(argv[1],&db,SQLITE_OPEN_READONLY,NULL)==SQLITE_OK&&sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK&&EXEC("BEGIN")&&minimus_state_digest(db,before));
 void *fp=minimus_fp_new();assert(fp&&rt10_scope(db,fp,1));minimus_fp_free(fp);
 assert(co_prior_state(db,"concerns","id"));
 /* Baseline is the exact original closure-loop predicate up to the
    later independent same-room/success checks. */
 assert(sqlite3_prepare_v2(db,"SELECT c.id,json_extract(ce.outcome,'$.policy_id') FROM main.concerns c JOIN main.concern_events ce ON ce.concern_id=c.id AND ce.transition='opened' WHERE c.status='open' AND c.actor='NATIVE_OUTCOME' AND json_valid(ce.outcome) AND json_extract(ce.outcome,'$.schema')='minimus.verified-outcome-gap.v1' AND json_extract(ce.outcome,'$.operation')='sleep' ORDER BY c.created_tick,c.id",-1,&q,NULL)==SQLITE_OK);
 int rc,baseline=0,candidate=0;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  assert(mn_ep_terminal(db,"minimus-autonomous-life",3,col_text(q,1),&old));
  if(old.pid&&!old.success)baseline=1;
  assert(mn_ep_open_receipt_matches(db,col_text(q,0),&old,&match));
  if(match)candidate=1;
  mn_ep_outcome_free(&old);
 }
 assert(rc==SQLITE_DONE);sqlite3_finalize(q);
 assert(minimus_state_digest(db,after)&&!strcmp(before,after)&&EXEC("ROLLBACK")&&sqlite3_close(db)==SQLITE_OK);
 printf("{\"baseline\":%d,\"candidate\":%d}\n",baseline,candidate);return 0;
}
