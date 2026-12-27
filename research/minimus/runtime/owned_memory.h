/* AS-004: certified read-only memory ownership. A plane declaration alone is
 * never admission. Scratch rows derive solely from the authenticated history
 * and actual memory/event/provenance rows in the caller's SQLite snapshot. */
#ifndef MINIMUS_OWNED_MEMORY_H
#define MINIMUS_OWNED_MEMORY_H
/* Structural chain is validated by the existing canonical audit, extended
 * for form_version 2. Use the frozen v1 matcher for legacy entries. */
static int co_history_check(sqlite3 *db,void *fp,sqlite3_int64 *entries,sqlite3_int64 *lines){
 sqlite3_stmt *q=NULL;int rc,form,valid,ok=0;const unsigned char *s0;
 if(!audit_format(db,entries,1))return 0;
 if(sqlite3_prepare_v2(db,"SELECT json_type(m.value,'$.form_version'),json_extract(i.value,'$.text'),json_type(i.value,'$.text'),json_type(i.value,'$.diary_fragment')='true' FROM main.meta m,json_each(m.value,'$.content') i WHERE substr(m.key,1,length('ipseity:tower-history:'))='ipseity:tower-history:'",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  form=sqlite3_column_type(q,0)!=SQLITE_NULL;s0=sqlite3_column_text(q,1);
  if(!s0||!col_text(q,2)||strcmp(col_text(q,2),"text"))goto done;
  valid=form?minimus_fp_subject_v2(fp,s0,(size_t)sqlite3_column_bytes(q,1),sqlite3_column_int(q,3)):minimus_fp_unchanged(fp,s0,(size_t)sqlite3_column_bytes(q,1));
  if(valid!=1||*lines==LLONG_MAX)goto done;
  (*lines)++;
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(q);return ok;
}
/* SQL mirrors _eligible_memory_entry; no inferred ownership from arbitrary
 * references. Typed rows must additionally match the compact fingerprints. */
static int om_eligible(sqlite3 *db,const char *mid,const char *key,const char *phase,const char *content){
 sqlite3_stmt *q=NULL;int rc=-1;
 const char *sql="SELECT CASE "
 "WHEN ?3='preawakening_import' THEN ?2='preawakening:'||m.id AND m.evidence_class='reconstructed_preawakening_memory' AND m.authored<>0 AND m.external=0 AND m.source_event_id IS NULL AND json_array_length(?4)=1 AND (SELECT count(*) FROM json_each(?4,'$[0]'))=6 AND json_extract(?4,'$[0].organ')='Mnemosyne' AND json_extract(?4,'$[0].text')=m.text AND json_extract(?4,'$[0].mode')='recollection' AND json_extract(?4,'$[0].attribution')='inferred' AND json_type(?4,'$[0].external')='false' AND json_array_length(?4,'$[0].source_refs')=1 AND json_extract(?4,'$[0].source_refs[0]')=m.id "
 "WHEN ?3 IN ('acquisition','communication') THEN ?2=?3||':'||m.id AND json_array_length(?4)=1 AND json_extract(?4,'$[0].text')=m.text AND e.id IS NOT NULL AND e.source=m.source AND e.kind=m.kind AND e.evidence_class=m.evidence_class AND e.external=m.external AND CASE "
 "WHEN ?3='communication' THEN substr(m.source,1,19)='local-conversation:' AND json_array_length(?4,'$[0].source_refs')=1 AND json_extract(?4,'$[0].source_refs[0]')=m.id AND json_extract(?4,'$[0].organ')='Sensus' AND json_extract(?4,'$[0].mode')='percept' AND json_extract(?4,'$[0].attribution')='told' AND json_type(?4,'$[0].external')='true' "
 "ELSE json_extract(?4,'$[0].source_refs[0]')=m.id AND json_extract(?4,'$[0].source_refs[1]')=e.id AND CASE WHEN m.evidence_class='self_observed_expression' THEN json_extract(?4,'$[0].organ')='Expression' AND json_extract(?4,'$[0].mode')='self_perception' AND json_extract(?4,'$[0].attribution')='self_observed' AND json_type(?4,'$[0].external')='false' ELSE m.evidence_class IN ('lived_runtime_memory','external_statement') AND json_extract(e.payload_json,'$.text')=m.text AND json_extract(?4,'$[0].mode') IN ('percept','bodily_sensation','recollection','self_perception') AND (m.external=0 OR json_type(?4,'$[0].external')='true') END END "
 "WHEN ?3='imagination' THEN m.evidence_class='dreamed_not_lived' AND substr(m.source,1,length('phantasmagorium:dream-recollection:'))='phantasmagorium:dream-recollection:' AND ?2='imagination:'||substr(m.source,length('phantasmagorium:dream-recollection:')+1) AND m.external<>0 AND EXISTS(SELECT 1 FROM json_each(?4) i WHERE json_extract(i.value,'$.organ')='Phantasmagorium' AND json_extract(i.value,'$.mode')='recollection' AND json_extract(i.value,'$.attribution')='dreamed' AND json_type(i.value,'$.external')='true' AND json_extract(i.value,'$.text')=m.text AND json_array_length(i.value,'$.source_refs')=2 AND json_extract(i.value,'$.source_refs[1]')=m.id) ELSE 0 END FROM main.memories m LEFT JOIN main.events e ON e.id=m.source_event_id WHERE m.id=?1";
 if(sqlite3_prepare_v2(db,sql,-1,&q,NULL)==SQLITE_OK&&TEXT(1,mid)&&TEXT(2,key)&&TEXT(3,phase)&&TEXT(4,content)&&sqlite3_step(q)==SQLITE_ROW){rc=sqlite3_column_int(q,0)!=0;if(sqlite3_step(q)!=SQLITE_DONE)rc=-1;}
 sqlite3_finalize(q);return rc;
}
static int rt10_owned_memory_ids(sqlite3 *db,void *fp,int *required){
 sqlite3_stmt *q=NULL,*v=NULL;int rc,ok=0,valid;char hash[65];sqlite3_int64 entries=0,lines=0;
 if(sqlite3_get_autocommit(db)||!EXEC("CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY)"))return 0;
 if(sqlite3_prepare_v2(db,"SELECT EXISTS(SELECT 1 FROM main.meta WHERE key IN ('small-tower:world-binding-v1','ipseity:laboratory-ownership-required:v1'))",-1,&q,NULL)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_ROW)goto done;
 *required=sqlite3_column_int(q,0);sqlite3_finalize(q);q=NULL;
 if(!*required){ok=1;goto done;}
 if(!co_history_check(db,fp,&entries,&lines))goto done;
 if(sqlite3_prepare_v2(db,"WITH h AS (SELECT substr(key,length('ipseity:tower-history:')+1) k,value, json_extract(value,'$.phase') phase,json_extract(value,'$.content') content,json_extract(value,'$.memory_binding') binding,json_type(value,'$.form_version') form FROM main.meta WHERE substr(key,1,length('ipseity:tower-history:'))='ipseity:tower-history:'), candidates AS (SELECT h.*,json_extract(binding,'$.id') mid FROM h WHERE binding IS NOT NULL UNION ALL SELECT h.*,substr(k,instr(k,':')+1) FROM h WHERE binding IS NULL AND form IS NULL AND phase IN ('acquisition','communication') UNION ALL SELECT h.*,json_extract(i.value,'$.source_refs[1]') FROM h,json_each(h.content) i WHERE binding IS NULL AND form IS NULL AND phase='imagination' AND json_extract(i.value,'$.organ')='Phantasmagorium' AND json_array_length(i.value,'$.source_refs')=2) SELECT m.id,c.k,c.phase,c.content,c.binding,m.text,json_extract(coalesce(p.value,'{}'),'$.plane'),json_type(coalesce(p.value,'{}'),'$.diary_fragment')='true',json_extract(c.binding,'$.fingerprint'),json_extract(c.binding,'$.canonical_source.metadata_sha256'),json_extract(c.binding,'$.canonical_source.manifest_fingerprint'),(SELECT value FROM main.meta WHERE key='canonical_evidence_manifest_fingerprint') FROM candidates c JOIN main.memories m ON m.id=c.mid AND m.active=1 LEFT JOIN main.meta p ON p.key='ipseity:memory-plane:v1:'||m.id",-1,&q,NULL)!=SQLITE_OK)goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *mid=col_text(q,0),*key=col_text(q,1),*phase=col_text(q,2),*content=col_text(q,3),*plane=col_text(q,6),*finger=col_text(q,8),*meta=col_text(q,9),*proof=col_text(q,10),*manifest=col_text(q,11);const unsigned char *line=sqlite3_column_text(q,5);
  if(!mid||!key||!phase||!content||!line)goto done;
  if(plane&&!strcmp(plane,"evidence"))continue;
  if(sqlite3_column_type(q,4)!=SQLITE_NULL){if(!plane||strcmp(plane,"owned")||!finger)continue;if(!co_memory_fingerprint(db,mid,hash))goto done;if(strcmp(hash,finger))continue;}
  if(!strcmp(phase,"preawakening_import")){if(!meta||!proof||!manifest||strcmp(proof,manifest))continue;if(!co_metadata_fingerprint(db,mid,hash))goto done;if(strcmp(hash,meta))continue;}
  valid=minimus_fp_subject_v2(fp,line,(size_t)sqlite3_column_bytes(q,5),sqlite3_column_int(q,7));if(valid<0)goto done;if(!valid)continue;
  valid=om_eligible(db,mid,key,phase,content);if(valid<0)goto done;if(!valid)continue;
  if(sqlite3_prepare_v2(db,"INSERT OR IGNORE INTO rt10_memory_owned VALUES(?1)",-1,&v,NULL)!=SQLITE_OK||sqlite3_bind_text(v,1,mid,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(v)!=SQLITE_DONE)goto done;
  sqlite3_finalize(v);v=NULL;
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_finalize(v);sqlite3_finalize(q);return ok;
}
#endif
