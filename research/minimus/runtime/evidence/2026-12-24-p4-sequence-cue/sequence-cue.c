#define MINIMUS_CLI_ENTRY minimus_production_main
#include "lifecycle.c"
#include <assert.h>
/* Research-only: same later read-only snapshot, role-separated past cues.
   No IDs, timestamps or fabricated query in score input; repeated action text may coincide. */
int main(int argc,char **argv){
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL,*v=NULL;char before[65],after[65];
 assert(argc==2&&sqlite3_open_v2(argv[1],&db,SQLITE_OPEN_READONLY,NULL)==SQLITE_OK&&sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK&&EXEC("BEGIN")&&minimus_state_digest(db,before));
 const char *sql="WITH grounded AS (SELECT m.*,substr(m.source,1,instr(m.source,CASE WHEN m.source LIKE '%:action:%' THEN ':action:' ELSE ':observation:' END)-1) family FROM memories m JOIN events e ON e.id=m.source_event_id WHERE m.kind='virtual_world_observation' AND m.active=1 AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND e.kind=m.kind AND e.external=m.external AND e.evidence_class=m.evidence_class AND e.source=m.source AND e.tick=m.created_tick AND json_extract(e.payload_json,'$.text')=m.text AND m.source LIKE 'virtual-world:small-tower:%'),"
 "actions AS (SELECT a.*, (SELECT p.id FROM grounded p WHERE p.family=a.family AND p.created_tick<a.created_tick AND p.source LIKE '%:observation:%' ORDER BY p.created_tick DESC,p.id DESC LIMIT 1) obs FROM grounded a WHERE a.source LIKE '%:action:%'),"
 "episodes AS (SELECT a.*,p.text observation,(SELECT z.id FROM actions z WHERE z.family=a.family AND z.created_tick<p.created_tick ORDER BY z.created_tick DESC,z.id DESC LIMIT 1) predecessor FROM actions a JOIN grounded p ON p.id=a.obs),"
 "sequence AS (SELECT a.*,z.text preceding_action FROM episodes a LEFT JOIN grounded z ON z.id=a.predecessor)"
 " SELECT r.id,r.created_tick,r.text,r.obs,r.observation,r.predecessor,r.preceding_action,(SELECT count(*) FROM sequence p WHERE p.family=r.family AND p.text=r.text),(SELECT count(*) FROM sequence p WHERE p.family=r.family AND p.text=r.text AND p.observation=r.observation),(SELECT count(*) FROM sequence p WHERE p.family=r.family AND p.text=r.text AND p.observation=r.observation AND p.preceding_action=r.preceding_action) FROM sequence r WHERE r.predecessor IS NOT NULL AND EXISTS(SELECT 1 FROM policy_decisions WHERE json_type(state_pressure_json,'$.mnemosyne_p4.episode_time')='object' AND json_extract(state_pressure_json,'$.mnemosyne_p4.memory_id')=r.id) ORDER BY r.created_tick";
 assert(sqlite3_prepare_v2(db,sql,-1,&q,NULL)==SQLITE_OK);
 int count=0,rc;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  char *root=sqlite3_mprintf("%s",col_text(q,0)),*body=sqlite3_mprintf("%s",col_text(q,2)),*oid=sqlite3_mprintf("%s",col_text(q,3)),*obs=sqlite3_mprintf("%s",col_text(q,4)),*aid=sqlite3_mprintf("%s",col_text(q,5)),*action=sqlite3_mprintf("%s",col_text(q,6)),*pair=sqlite3_mprintf("%s %s",action,obs);
  assert(root&&body&&oid&&obs&&aid&&action&&pair);
  const char *names[]={"observation","preceding_action","sequence"};const char *queries[]={obs,action,pair};
  for(int arm=0;arm<3;arm++){
   sqlite3 *db=NULL;assert(sqlite3_open_v2(argv[1],&db,SQLITE_OPEN_READONLY,NULL)==SQLITE_OK&&sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK&&EXEC("BEGIN"));
   void *fp=minimus_fp_new();assert(fp&&rt10_certified_retrieve(db,fp,279,(const unsigned char*)queries[arm],strlen(queries[arm]),48));minimus_fp_free(fp);
   assert(sqlite3_prepare_v2(db,"SELECT json_object('root',?1,'root_tick',?2,'body',?3,'observation_id',?4,'preceding_action_id',?5,'arm',?6,'query',?7,'same_action_peers',?8,'observation_peers',?9,'sequence_peers',?10,'terms',json((SELECT json_group_array(word) FROM (SELECT word FROM rt10_query ORDER BY word))),'pool',json((SELECT json_group_array(json_object('id',id,'rank',rank,'score',score,'activated',activated,'hits',query_hits,'context',episode_context_bonus,'text',text)) FROM (SELECT d.*,row_number() OVER(ORDER BY d.score+coalesce(b.bonus,0)*d.access DESC,d.updated_tick DESC,d.created_tick DESC,d.id DESC) rank,d.score+coalesce(b.bonus,0)*d.access activated FROM rt10_direct d LEFT JOIN rt10_bonus b ON b.memory=d.id) WHERE rank<=48 OR id=?1 OR text=?3)))",-1,&v,NULL)==SQLITE_OK);
   assert(sqlite3_bind_text(v,1,root,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_int64(v,2,sqlite3_column_int64(q,1))==SQLITE_OK&&sqlite3_bind_text(v,3,body,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(v,4,oid,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(v,5,aid,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(v,6,names[arm],-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(v,7,queries[arm],-1,SQLITE_TRANSIENT)==SQLITE_OK);
   for(int i=8;i<=10;i++)assert(sqlite3_bind_int(v,i,sqlite3_column_int(q,i-1))==SQLITE_OK);
   assert(sqlite3_step(v)==SQLITE_ROW);puts(col_text(v,0));fflush(stdout);sqlite3_finalize(v);v=NULL;
   assert(minimus_state_digest(db,after)&&!strcmp(before,after)&&EXEC("ROLLBACK")&&sqlite3_close(db)==SQLITE_OK);
  }
  sqlite3_free(root);sqlite3_free(body);sqlite3_free(oid);sqlite3_free(obs);sqlite3_free(aid);sqlite3_free(action);sqlite3_free(pair);count++;
 }
 assert(rc==SQLITE_DONE&&count==6);sqlite3_finalize(q);assert(minimus_state_digest(db,after)&&!strcmp(before,after)&&EXEC("ROLLBACK"));sqlite3_close(db);
 fprintf(stderr,"6 historical roots, 18 native read-only calls; digest unchanged\n");return 0;
}
