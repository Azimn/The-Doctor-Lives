/* Conservative structured slot. Only one unquoted first-person observation
 * ending in an explicit clock time. No date or timezone inference. */
static char *mn_broaden(const char *s){
 const char *p=strstr(s," at "),*a;int h,m;
 if(!p||strncmp(s,"I ",2)||strpbrk(s,"\"'?!")||strspn(s,"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz ,")!=(size_t)(p-s)+4)return NULL;
 a=p+4;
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
