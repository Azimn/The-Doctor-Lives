/* Prepare the original Phantasmagorium request from a verified source and
 * canonical memory. Read only. Caller owns source authentication, protected
 * history validation, donor envelope validation and SHA256(source).
 * No dream fabrication, persistence, motor or admission authority. */
#include <sqlite3.h>
#include <string.h>
#include <stdint.h>
#include <limits.h>
#define PH_PIN "31e31c0a87e155c072227b086cf012a5f1dcb5aa2de51f676b909ae8255454a8"
static int ph_id(const char *s,size_t cap){
 return s&&*s&&strlen(s)<=cap&&strspn(s,"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")==strlen(s);
}
static const char *ph_text(sqlite3_stmt *q,int col){
 const char *v=(const char*)sqlite3_column_text(q,col);
 return sqlite3_column_type(q,col)==SQLITE_TEXT&&v&&strlen(v)==(size_t)sqlite3_column_bytes(q,col)?v:NULL;
}
/* files_json and nights come from verified canonical donor envelope.
 * On success caller frees *request with sqlite3_free. On failure unchanged.
 * Exact epoch prefix rather than LIKE wildcard expansion. */
int tower_phanta_request(sqlite3 *db,const char *epoch,const char *event,const char *op,
 const char *text,const char *mid,const char *digest,const char *files_json,
 sqlite3_int64 nights,char **request){
 sqlite3_stmt *q=NULL;char *source=NULL,*prefix=NULL,*obs=NULL,*result=NULL;
 const char *v,*sql;sqlite3_int64 seed=0,tick;int i,ok=0,sleep,read;
 if(!db||sqlite3_get_autocommit(db)||!ph_id(epoch,63)||!ph_id(event,64)||
    !ph_id(mid,100)||!op||!text||!*text||!digest||strlen(digest)!=64||
    strspn(digest,"0123456789abcdef")!=64||!files_json||strlen(files_json)>8000000||
    nights<0||nights==INT64_MAX||!request)return -1;
 sleep=!strcmp(op,"sleep");read=!strcmp(op,"read");
 if(!sleep&&!read&&strcmp(op,"rest"))return -1;
 for(i=0;i<15;i++)seed=seed*16+(digest[i]<='9'?digest[i]-'0':digest[i]-'a'+10);
 prefix=sqlite3_mprintf("virtual-world:small-tower:%s:",epoch);
 if(!prefix)goto done;
 source=sqlite3_mprintf("%saction:%s",prefix,event);obs=sqlite3_mprintf("%sobservation:",prefix);
 if(!source||!obs)goto done;
 if(sqlite3_prepare_v2(db,"SELECT created_tick FROM memories WHERE id=?1 AND active=1 AND external=0 AND evidence_class='lived_runtime_memory' AND source=?2 AND text=?3 AND source_event_id IS NOT NULL AND source_event_id<>'' AND EXISTS(SELECT 1 FROM meta WHERE key='small-tower:world-binding-v1' AND json_extract(value,'$.epoch')=?4 AND json_extract(value,'$.source')='2e2ffb0658dea77da4b6cece1b783ad236bf30ff') AND json_type(?5)='object'",-1,&q,NULL)!=SQLITE_OK||
 sqlite3_bind_text(q,1,mid,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(q,2,source,-1,SQLITE_TRANSIENT)!=SQLITE_OK||
 sqlite3_bind_text(q,3,text,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(q,4,epoch,-1,SQLITE_TRANSIENT)!=SQLITE_OK||
 sqlite3_bind_text(q,5,files_json,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 tick=sqlite3_column_int64(q,0);if(tick<0||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sleep)sql="WITH recent AS (SELECT substr(text,1,1000) text,created_tick FROM memories WHERE active=1 AND external=0 AND evidence_class='lived_runtime_memory' AND substr(source,1,length(?5))=?5 AND created_tick<?6 ORDER BY created_tick DESC LIMIT 5), ordered AS (SELECT text FROM recent ORDER BY created_tick ASC), cues AS (SELECT json_insert(COALESCE(json_group_array(text),'[]'),'$[#]',?4) AS v FROM ordered) SELECT json_object('pin','" PH_PIN "','files',json(?1),'day',?2,'seed',?3,'cues',json(v),'op','night') FROM cues";
 else if(read)sql="SELECT json_object('pin','" PH_PIN "','files',json(?1),'day',?2,'seed',?3,'cues',json_array(?4),'op','fancy','scene',json_object('initial_scene',json_object('entities',json_array(json_object('id','folio','kind','book','properties',json_object('form','historical folio')),json_object('id','page','kind','page','properties',json_object('context',?4))),'relations',json('[]')),'max_fragments',4))";
 else sql="WITH impression AS (SELECT coalesce((SELECT substr(text,1,160) FROM memories WHERE active=1 AND external=0 AND evidence_class='lived_runtime_memory' AND substr(source,1,length(?5))=?5 AND created_tick<?6 ORDER BY created_tick DESC,id DESC LIMIT 1),substr(?4,1,160)) AS v) SELECT json_object('pin','" PH_PIN "','files',json(?1),'day',?2,'seed',?3,'cues',json_array(v,?4),'op','fancy','scene',json_object('initial_scene',json_object('entities',json_array(json_object('id','rest','kind','activity','properties',json_object('context',substr(?4,1,160))),json_object('id','impression','kind','memory','properties',json_object('context',v))),'relations',json('[]')),'max_fragments',4)) FROM impression";
 if(sqlite3_prepare_v2(db,sql,-1,&q,NULL)!=SQLITE_OK||
 sqlite3_bind_text(q,1,files_json,-1,SQLITE_TRANSIENT)!=SQLITE_OK||
 sqlite3_bind_int64(q,2,nights+1)!=SQLITE_OK||sqlite3_bind_int64(q,3,seed)!=SQLITE_OK||
 sqlite3_bind_text(q,4,text,-1,SQLITE_TRANSIENT)!=SQLITE_OK)goto done;
 if(!read&&(sqlite3_bind_text(q,5,sleep?prefix:obs,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_int64(q,6,tick)!=SQLITE_OK))goto done;
 if(sqlite3_step(q)!=SQLITE_ROW||!(v=ph_text(q,0))||strlen(v)>8000000||!(result=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 *request=result;result=NULL;ok=1;
 done:sqlite3_finalize(q);sqlite3_free(source);sqlite3_free(prefix);sqlite3_free(obs);sqlite3_free(result);return ok?0:-1;
}
