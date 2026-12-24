#define MINIMUS_CLI_ENTRY minimus_production_main
#include "lifecycle.c"
#include <assert.h>
/* Use the actual native terminal eligibility function, independently of
 * ranking and concern scoring. Final-snapshot eligibility, not timeTravel. */
int main(int argc,char **argv){
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL;char before[65],after[65];int rc,n=0;
 assert(argc==3 && sqlite3_open_v2(argv[1],&db,SQLITE_OPEN_READONLY,NULL)==SQLITE_OK && sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK&&EXEC("BEGIN")&&minimus_state_digest(db,before));
 void *fp=minimus_fp_new();assert(fp&&rt10_scope(db,fp,1));minimus_fp_free(fp);
 assert(sqlite3_prepare_v2(db,"SELECT p.id,p.selected_action,c.status,c.updated_tick,c.description FROM policy_decisions p JOIN commitments c ON c.source='telos:native:tower:'||p.id WHERE c.status IN ('kept','broken') ORDER BY c.updated_tick,p.id",-1,&q,NULL)==SQLITE_OK);
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  MnEpOutcome e={0};
  const char *pid=col_text(q,0),*op=col_text(q,1),*status=col_text(q,2);
  sqlite3_int64 tick=sqlite3_column_int64(q,3);
  assert(mn_ep_terminal(db,argv[2],tick+1,pid,&e));
  /* latest actual eligible terminal on next potential wake; not all
     successful commitments necessarily admit the full source pair. */
  char *row=sqlite3_mprintf("{\"policy\":\"%w\",\"operation\":\"%w\",\"status\":\"%w\",\"tick\":%lld,\"eligible\":%d,\"source\":\"%w\",\"origin\":\"%w\",\"memory\":\"%w\"}",pid,op,status,tick,e.pid!=NULL,e.source?e.source:"",e.origin?e.origin:"",e.memory?e.memory:"");
  assert(row);puts(row);sqlite3_free(row);
  if(e.pid)assert(!strcmp(e.pid,pid)&&!strcmp(e.operation,op)&&e.tick==tick&&e.success==!strcmp(status,"kept"));
  mn_ep_outcome_free(&e);n++;
 }
 assert(rc==SQLITE_DONE);sqlite3_finalize(q);
 assert(minimus_state_digest(db,after)&&!strcmp(before,after)&&EXEC("ROLLBACK")&&sqlite3_close(db)==SQLITE_OK);
 fprintf(stderr,"%d checked, original digest unchanged\n",n);
 return 0;
}
