#define MINIMUS_CLI_ENTRY minimus_production_main
#include "lifecycle.c"
#include <assert.h>

/* Diagnostic only. Re-score authentic recorded queries in one unchanged,
 * later snapshot. This does not reproduce the earlier decision or grant recall.
 * Prefix is exact source-authenticated observation; other text remains opaque. */
int main(int argc,char **argv){
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL,*v=NULL;char before[65],after[65];
 assert(argc==2&&sqlite3_open_v2(argv[1],&db,SQLITE_OPEN_READONLY,NULL)==SQLITE_OK&&sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK&&EXEC("BEGIN")&&minimus_state_digest(db,before));
 const char *sql="SELECT a.tick,a.id,a.query,m.id,m.text FROM retrieval_audits a JOIN memories m ON m.created_tick=a.tick JOIN events e ON e.id=m.source_event_id WHERE m.kind='virtual_world_observation' AND m.source LIKE 'virtual-world:small-tower:%:observation:%' AND e.kind=m.kind AND m.source=e.source AND e.external=0 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND e.evidence_class=m.evidence_class AND e.tick=m.created_tick AND json_extract(e.payload_json,'$.text')=m.text AND length(a.query)>length(m.text) AND substr(a.query,1,length(m.text)+1)=m.text||' ' ORDER BY a.tick DESC,a.id LIMIT 6";
 assert(sqlite3_prepare_v2(db,sql,-1,&q,NULL)==SQLITE_OK);
 int count=0,rc;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  sqlite3_int64 tick=sqlite3_column_int64(q,0);
  char *id=sqlite3_mprintf("%s",col_text(q,1)),*full=sqlite3_mprintf("%s",col_text(q,2)),*mid=sqlite3_mprintf("%s",col_text(q,3)),*obs=sqlite3_mprintf("%s",col_text(q,4));assert(id&&full&&mid&&obs);
  const char *tail=full+strlen(obs)+1;
  const char *names0[]={"full","observation","remainder"};const char *queries[]={full,obs,tail};
  for(int arm=0;arm<3;arm++){
   sqlite3 *db=NULL; assert(sqlite3_open_v2(argv[1],&db,SQLITE_OPEN_READONLY,NULL)==SQLITE_OK&&sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK&&EXEC("BEGIN"));
   void *fp=minimus_fp_new();assert(fp&&rt10_certified_retrieve(db,fp,279,(const unsigned char*)queries[arm],strlen(queries[arm]),48));minimus_fp_free(fp);
   assert(sqlite3_prepare_v2(db,"SELECT json_object('tick',?1,'audit',?2,'observation',?3,'arm',?4,'query',?5,'terms',json((SELECT json_group_array(word) FROM (SELECT word FROM rt10_query ORDER BY word))),'pool',json((SELECT json_group_array(json_object('id',id,'rank',rank,'direct',score,'activated',activated,'hits',query_hits,'context',episode_context_bonus,'kind',kind,'text',text,'root',root,'exact_terms',json((SELECT json_group_array(word) FROM (SELECT word FROM rt10_query WHERE rt10_token_hit(p.text,word) ORDER BY word))))) FROM (SELECT d.*,row_number() OVER(ORDER BY d.score+coalesce(b.bonus,0)*d.access DESC,d.updated_tick DESC,d.created_tick DESC,d.id DESC) rank,d.score+coalesce(b.bonus,0)*d.access activated,EXISTS(SELECT 1 FROM policy_decisions WHERE json_type(state_pressure_json,'$.mnemosyne_p4.episode_time')='object' AND json_extract(state_pressure_json,'$.mnemosyne_p4.memory_id')=d.id) root FROM rt10_direct d LEFT JOIN rt10_bonus b ON b.memory=d.id) p WHERE rank<=48 OR root)))",-1,&v,NULL)==SQLITE_OK);
   assert(sqlite3_bind_int64(v,1,tick)==SQLITE_OK&&sqlite3_bind_text(v,2,id,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(v,3,mid,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(v,4,names0[arm],-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(v,5,queries[arm],-1,SQLITE_TRANSIENT)==SQLITE_OK ); int vr=sqlite3_step(v); if(vr!=SQLITE_ROW){fprintf(stderr,"query result %d: %s\n",vr,sqlite3_errmsg(db));return 1;}
   puts(col_text(v,0));fflush(stdout);sqlite3_finalize(v);v=NULL;assert(minimus_state_digest(db,after)&&!strcmp(before,after)&&EXEC("ROLLBACK"));assert(sqlite3_close(db)==SQLITE_OK);
  }
  sqlite3_free(id);sqlite3_free(full);sqlite3_free(mid);sqlite3_free(obs);count++;
 }
 assert(rc==SQLITE_DONE&&count==6);sqlite3_finalize(q);
 assert(minimus_state_digest(db,after)&&!strcmp(before,after)&&EXEC("ROLLBACK"));sqlite3_close(db);
 fprintf(stderr,"6 authenticated queries, 18 native retrievals; canonical digest unchanged\n");return 0;
}
