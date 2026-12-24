#define MINIMUS_CLI_ENTRY minimus_production_main
#include "lifecycle.c"
#include <assert.h>
static char *value(sqlite3 *db,const char *id,const char *field){
 sqlite3_stmt *q=NULL;char *out=NULL,*sql=sqlite3_mprintf("SELECT %s FROM memories WHERE id=?1",field);
 assert(sql&&sqlite3_prepare_v2(db,sql,-1,&q,NULL)==SQLITE_OK&&TEXT(1,id)&&sqlite3_step(q)==SQLITE_ROW);
 out=sqlite3_mprintf("%s",col_text(q,0));sqlite3_finalize(q);sqlite3_free(sql);assert(out);return out;
}
int main(int argc,char **argv){
 sqlite3 *db=NULL;sqlite3_stmt *q=NULL,*v=NULL,*o=NULL;void *fp=NULL;char before[65],after[65],finger[65];
 assert(argc==2&&sqlite3_open_v2(argv[1],&db,SQLITE_OPEN_READONLY,NULL)==SQLITE_OK&&sqlite3_extension_init(db,NULL,NULL)==SQLITE_OK&&EXEC("BEGIN")&&minimus_state_digest(db,before));
 fp=minimus_fp_new();assert(fp&&rt10_scope(db,fp,1));minimus_fp_free(fp);
 assert(setenv("PRETORIUS_EXPERIMENTAL_MNEMOSYNE_EPISODE_SCOPE","1",1)==0);
 assert(sqlite3_prepare_v2(db,"SELECT DISTINCT json_extract(state_pressure_json,'$.mnemosyne_p4.memory_id') FROM policy_decisions WHERE json_type(state_pressure_json,'$.mnemosyne_p4.episode_time')='object' ORDER BY 1",-1,&q,NULL)==SQLITE_OK);
 int roots=0,cues=0,rc;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *id=col_text(q,0);MnEpisode ep={0};double d[3];MnTrace t;
  char *text=value(db,id,"text"),*event=value(db,id,"source_event_id");
  assert(co_memory_fingerprint(db,id,finger)&&mn_trace_load(db,id,finger,&t)&&t.episode_slot==1);
  mn_detail_context(d);assert(mn_episode(db,id,&ep,d)&&ep.before&&ep.rival_before);roots++;
  char *own=value(db,ep.before,"text");
  assert(sqlite3_prepare_v2(db,
  "WITH root AS (SELECT *,substr(source,1,instr(source,':action:')-1) family FROM main.memories WHERE id=?1),"
  "visits AS (SELECT m.id,(SELECT p.id FROM main.memories p WHERE substr(p.source,1,length(r.family)+13)=r.family||':observation:' AND p.created_tick<m.created_tick ORDER BY p.created_tick DESC,p.id LIMIT 1) prior FROM main.memories m JOIN rt10_allowed a ON a.id=m.id JOIN rt10_memory_owned z ON z.id=m.id JOIN main.events e ON e.id=m.source_event_id,root r WHERE substr(m.source,1,length(r.family)+8)=r.family||':action:' AND m.kind=r.kind AND m.text=r.text AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND e.external=0 AND e.kind=m.kind AND e.source=m.source AND e.evidence_class=m.evidence_class AND json_extract(e.payload_json,'$.text')=m.text)"
  " SELECT p.text,count(*),sum(CASE WHEN v.id=?1 THEN 1 ELSE 0 END),min(p.id) FROM visits v JOIN main.memories p ON p.id=v.prior JOIN rt10_allowed a ON a.id=p.id JOIN rt10_memory_owned z ON z.id=p.id JOIN main.events e ON e.id=p.source_event_id WHERE p.external=0 AND p.evidence_class='lived_runtime_memory' AND e.external=0 AND e.kind=p.kind AND e.source=p.source AND e.evidence_class=p.evidence_class AND json_extract(e.payload_json,'$.text')=p.text GROUP BY p.text ORDER BY p.text",-1,&v,NULL)==SQLITE_OK&&sqlite3_bind_text(v,1,id,-1,SQLITE_TRANSIENT)==SQLITE_OK);
  int vr;
  while((vr=sqlite3_step(v))==SQLITE_ROW){
   const char *full=col_text(v,0);int count=sqlite3_column_int(v,1),contains=sqlite3_column_int(v,2);size_t len=strlen(full), starts[32]={0},ends[32];int ns=0;
   for(size_t i=0;i<len&&ns<31;i++)if(full[i]=='.'&&(i+1==len||full[i+1]==' ')){ends[ns++]=i+1;if(i+2<len)starts[ns]=i+2;}
   /* Every proper contiguous sentence excerpt, preserving original words. */
   for(int a=0;a<ns;a++)for(int b=a;b<ns;b++){
    if(a==0&&b==ns-1)continue;
    char *cue=sqlite3_mprintf("%.*s",(int)(ends[b]-starts[a]),full+starts[a]),*r=NULL;
    assert(cue&&mn_p4_candidate(db,text,cue,id,finger,event,&t,0,&ep,&r)==1);
    assert(sqlite3_prepare_v2(db,"SELECT json_object('root',?1,'context_id',?2,'occurrences',?3,'root_context',?4,'cue',?5,'receipt',json(?6),'full_context',?7,'exact_root_context',?8)",-1,&o,NULL)==SQLITE_OK&&sqlite3_bind_text(o,1,id,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(o,2,col_text(v,3),-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_int(o,3,count)==SQLITE_OK&&sqlite3_bind_int(o,4,contains)==SQLITE_OK&&sqlite3_bind_text(o,5,cue,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(o,6,r,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_text(o,7,full,-1,SQLITE_TRANSIENT)==SQLITE_OK&&sqlite3_bind_int(o,8,!strcmp(cue,own))==SQLITE_OK&&sqlite3_step(o)==SQLITE_ROW);
    puts(col_text(o,0));sqlite3_finalize(o);o=NULL;sqlite3_free(r);sqlite3_free(cue);cues++;
   }
  }
  assert(vr==SQLITE_DONE);sqlite3_finalize(v);v=NULL;sqlite3_free(own);sqlite3_free(text);sqlite3_free(event);mn_episode_free(&ep);
 }
 assert(rc==SQLITE_DONE&&roots>0&&cues>0);sqlite3_finalize(q);
 assert(minimus_state_digest(db,after)&&!strcmp(before,after)&&EXEC("ROLLBACK"));sqlite3_close(db);
 printf("{\"roots\":%d,\"cues\":%d,\"source_unchanged\":true}\n",roots,cues);return 0;
}
