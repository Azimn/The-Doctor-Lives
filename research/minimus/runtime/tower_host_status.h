#ifndef MINIMUS_TOWER_HOST_STATUS_H
#define MINIMUS_TOWER_HOST_STATUS_H
/* Read only, checked inside the sealed canonical transaction. Exposes the
 * single pending immediate intention and source receipts for restart.
 * The original provider remains the only physical effect authority. */
static int co_tower_status(sqlite3 *db,const Boundary *b,const char *epoch){
 sqlite3_stmt *q=NULL;char *prefix=NULL,*result=NULL;const char *v;int ok=0;
 if(!b->world||!*b->world||!sensory_id(epoch)||strlen(epoch)>63)goto done;
 prefix=sqlite3_mprintf("virtual-world:small-tower:%s:",epoch);
 if(!prefix||sqlite3_prepare_v2(db,"SELECT json_extract(?1,'$.epoch')=?2 AND json_extract(?1,'$.source')='2e2ffb0658dea77da4b6cece1b783ad236bf30ff'",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,b->world)||!TEXT(2,epoch)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,0)!=1)goto done;
 sqlite3_finalize(q);q=NULL;
 if(sqlite3_prepare_v2(db,"WITH pending AS (SELECT p.id pid,p.selected_action choice,json_extract(p.state_pressure_json,'$.tower_revision') revision,coalesce(json_extract(p.state_pressure_json,'$.tower_dispatch_steps'),1000) dispatch_steps,c.id commitment_id FROM commitments c JOIN policy_decisions p ON c.source='telos:native:tower:'||p.id AND c.id='telos_tower_'||p.id WHERE c.status IN ('open','overdue') AND p.trigger='native_situated_source_choice' AND length(json_extract(p.state_pressure_json,'$.tower_revision'))=64), seen AS (SELECT substr(source,length(?1)+1) receipt FROM memories WHERE active=1 AND external=0 AND evidence_class='lived_runtime_memory' AND substr(source,1,length(?1))=?1) SELECT json_object('scope','sealed_tower_host_status','pending',json((SELECT json_object('policy',pid,'choice',choice,'revision',revision,'commitment_id',commitment_id,'dispatch_steps',dispatch_steps) FROM pending)),'seen',json((SELECT json_group_array(receipt) FROM (SELECT receipt FROM seen LIMIT 4096))),'seen_truncated',json(CASE WHEN (SELECT count(*) FROM seen)>4096 THEN 'true' ELSE 'false' END)),(SELECT count(*) FROM pending),(SELECT count(*) FROM seen),(SELECT count(*) FROM commitments WHERE status IN ('open','overdue') AND substr(source,1,length('telos:native:tower:'))='telos:native:tower:')",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,prefix)||sqlite3_step(q)!=SQLITE_ROW||sqlite3_column_int(q,1)>1||sqlite3_column_int(q,1)!=sqlite3_column_int(q,3)||!(v=col_text(q,0))||!(result=sqlite3_mprintf("%s",v))||sqlite3_step(q)!=SQLITE_DONE)goto done;
 sqlite3_finalize(q);q=NULL;if(!EXEC("COMMIT"))goto done;
 puts(result);ok=1;
 done:sqlite3_finalize(q);sqlite3_free(prefix);sqlite3_free(result);return ok;
}
#endif
