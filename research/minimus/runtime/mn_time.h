/* Conservative structured slot. Only one unquoted first-person observation
 * ending in an explicit clock time. No date or timezone inference. */
static char *mn_broaden(const char *s){
 const char *p=strstr(s," at "),*a;int h,m;
 if(!p||strncmp(s,"I ",2)||strpbrk(s,"\"'?!")||strspn(s,"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz ,")!=(size_t)(p-s)+4)return NULL;
 a=p+4;
 if(strlen(a)==5&&a[0]=='@'&&a[1]>='0'&&a[1]<='9'&&a[2]>='0'&&a[2]<='9'&&a[3]>='0'&&a[3]<='9'&&a[4]=='.'){
  h=((a[1]-'0')*100+(a[2]-'0')*10+a[3]-'0')*24/1000;
  return sqlite3_mprintf("%.*s sometime that %s.",(int)(p-s),s,h<5?"night":h<12?"morning":h<18?"afternoon":h<22?"evening":"night");
 }
 if(*a<'1'||*a>'9')return NULL;
 h=*a++-'0';
 if(*a>='0'&&*a<='9')h=h*10+(*a++-'0');
 if(h>12||*a++!=':'||a[0]<'0'||a[0]>'5'||a[1]<'0'||a[1]>'9')return NULL;
 m=!strcmp(a+2," PM.");
 if(!m&&strcmp(a+2," AM."))return NULL;
 if(mn_contains(s,(size_t)(p-s),"pm",2)||mn_contains(s,(size_t)(p-s),"am",2))return NULL;
 h=h%12+12*m;
 return sqlite3_mprintf("%.*s sometime that %s.",(int)(p-s),s,h<5?"night":h<12?"morning":h<18?"afternoon":h<22?"evening":"night");
}
/* Competing observations of the same activity with distinct clock readings.
 * The later authenticated observation provides interference. Only a change
 * of daypart also supplies a mismatch in temporal context. */
static int mn_competition(sqlite3 *db,const char *mid,const char *s,double d[3]){
 sqlite3_stmt *q=NULL;char *b=mn_broaden(s);int rc,ok=0;
 if(!b)return 1;
 if(sqlite3_prepare_v2(db,"SELECT m.text FROM memories m JOIN rt10_allowed a ON a.id=m.id JOIN rt10_memory_owned o ON o.id=m.id JOIN events e ON e.id=m.source_event_id JOIN memories r ON r.id=?1 WHERE m.created_tick>r.created_tick AND m.source=r.source AND m.kind=r.kind AND m.external=0 AND m.evidence_class='lived_runtime_memory' AND e.external=0 AND e.kind=m.kind AND e.source=m.source AND e.evidence_class=m.evidence_class AND json_extract(e.payload_json,'$.text')=m.text AND m.text<>r.text",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,mid))goto done;
 while((rc=sqlite3_step(q))==SQLITE_ROW){
  const char *other=col_text(q,0);char *alt=mn_broaden(other);
  if(alt&&strstr(other," at ")-other==strstr(s," at ")-s&&!strncmp(other,s,(size_t)(strstr(s," at ")-s))){
   d[0]=d[1]=1.;if(strcmp(alt,b))d[2]=1.;
  }
  sqlite3_free(alt);
 }
 ok=rc==SQLITE_DONE;
 done:sqlite3_free(b);sqlite3_finalize(q);return ok;
}

/* Recording-time representation, not a claim about physical world time.
 * The source event, owned acquisition tick and native UTC/BMT recording
 * metadata must agree. An ordinary action's exact time is a separate
 * detail, so omitting it cannot erase the underlying action. */
typedef struct {char date[11],beat[5];char *rival,*before,*rival_before;} MnEpisode;
static void mn_episode_free(MnEpisode *e){
 sqlite3_free(e->rival);sqlite3_free(e->before);sqlite3_free(e->rival_before);memset(e,0,sizeof *e);
}
static int mn_episode(sqlite3 *db,const char *id,MnEpisode *ep,double context[3]){
 sqlite3_stmt *q=NULL;int rc,ok=0;const char *d,*b;
 memset(ep,0,sizeof *ep);
 /* The legacy small C fixture has no recording timecodes. */
 if(sqlite3_prepare_v2(db,"SELECT 1 FROM sqlite_master WHERE type='table' AND name='memory_timecodes'",-1,&q,NULL)!=SQLITE_OK)goto done;
 rc=sqlite3_step(q);sqlite3_finalize(q);q=NULL;if(rc==SQLITE_DONE)return 1;if(rc!=SQLITE_ROW)goto done;
 if(sqlite3_prepare_v2(db,"SELECT t.recorded_bmt_date,t.recorded_beat FROM memories m JOIN events e ON e.id=m.source_event_id JOIN memory_timecodes t ON t.memory_id=m.id WHERE m.id=?1 AND m.kind='virtual_world_observation' AND m.source LIKE 'virtual-world:small-tower:%:action:%' AND m.created_tick=e.tick AND t.recorded_tick=m.created_tick AND t.recording_status='runtime_recorded' AND julianday(t.recorded_utc)=julianday(e.created_at) AND t.recorded_bmt_date=date(e.created_at,'+1 hour') AND t.recorded_beat=printf('@%03d',((CAST(strftime('%s',e.created_at,'+1 hour') AS INTEGER)%86400+86400)%86400)*1000/86400)",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_DONE){ok=1;goto done;}
 if(rc!=SQLITE_ROW||!(d=col_text(q,0))||!(b=col_text(q,1))||strlen(d)!=10||strlen(b)!=4)goto done;
 memcpy(ep->date,d,11);memcpy(ep->beat,b,5);
 sqlite3_finalize(q);q=NULL;
 /* Different actual episodes of the same observed action. Both contexts
  * are the nearest prior owned perceptions in the same Tower epoch.
  * A changed surrounding perception is a contextual mismatch proxy. */
 if(sqlite3_prepare_v2(db,
 "WITH root AS(SELECT *,substr(source,1,instr(source,':action:')-1) family FROM memories WHERE id=?1),"
 "eligible AS(SELECT m.* FROM memories m JOIN rt10_allowed a ON a.id=m.id JOIN rt10_memory_owned o ON o.id=m.id JOIN events e ON e.id=m.source_event_id WHERE m.external=0 AND m.evidence_class='lived_runtime_memory' AND e.external=0 AND e.kind=m.kind AND e.source=m.source AND e.evidence_class=m.evidence_class AND json_extract(e.payload_json,'$.text')=m.text),"
 "visits AS(SELECT m.id,m.created_tick,(SELECT p.id FROM eligible p WHERE substr(p.source,1,length(r.family)+13)=r.family||':observation:' AND p.created_tick<m.created_tick ORDER BY p.created_tick DESC,p.id LIMIT 1) preceding FROM eligible m,root r WHERE substr(m.source,1,length(r.family)+8)=r.family||':action:' AND m.kind=r.kind AND m.text=r.text),"
 "pairs AS(SELECT v.id rival,a.preceding before_id,v.preceding rival_before_id, CASE WHEN x.text<>y.text THEN 1 ELSE 0 END mismatch,v.created_tick FROM visits a JOIN visits v ON v.id<>a.id AND v.created_tick<>a.created_tick JOIN eligible x ON x.id=a.preceding JOIN eligible y ON y.id=v.preceding WHERE a.id=?1)"
 "SELECT rival,before_id,rival_before_id,mismatch FROM pairs ORDER BY mismatch DESC,created_tick DESC,rival LIMIT 1",-1,&q,NULL)!=SQLITE_OK||!TEXT(1,id))goto done;
 rc=sqlite3_step(q);if(rc==SQLITE_DONE){ok=1;goto done;}
 if(rc!=SQLITE_ROW)goto done;
 ep->rival=sqlite3_mprintf("%s",col_text(q,0));ep->before=sqlite3_mprintf("%s",col_text(q,1));ep->rival_before=sqlite3_mprintf("%s",col_text(q,2));
 if(!ep->rival||!ep->before||!ep->rival_before)goto done;
 context[0]=context[1]=1.;context[2]=sqlite3_column_int(q,3)?1.:0.;ok=1;
 done:sqlite3_finalize(q);if(!ok)mn_episode_free(ep);return ok;
}
static const char *mn_beat_daypart(const char *beat){
 int h=((beat[1]-'0')*100+(beat[2]-'0')*10+beat[3]-'0')*24/1000;
 return h<5?"night":h<12?"morning":h<18?"afternoon":h<22?"evening":"night";
}
