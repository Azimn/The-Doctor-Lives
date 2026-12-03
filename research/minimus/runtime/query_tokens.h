/* Certified _tokens: ASCII [a-z0-9']{3,} after Python lower().
 * Only U+212A and U+0130 have non-ASCII lowercase mappings contributing
 * ASCII bytes; the latter is followed by a combining dot (token boundary).
 * Keep explicit lengths, including embedded NUL. No approximate index. */
#ifndef MINIMUS_QUERY_TOKENS_H
#define MINIMUS_QUERY_TOKENS_H
static int rt10_project(const unsigned char *p0,size_t n,char **out,size_t *length){
 size_t at=0,k=0;uint32_t c;char *r;
 if((!p0&&n)||n>SIZE_MAX-1)return 0;
 r=sqlite3_malloc64((sqlite3_uint64)n+1);if(!r)return 0;
 while(at<n){
  if(!sd_utf8(p0,n,&at,&c)){sqlite3_free(r);return 0;}
  if(c==0x130){r[k++]='i';r[k++]=' ';continue;}
  if(c==0x212a)c='k';
  if(c>='A'&&c<='Z')c+=32;
  r[k++]=(char)(c<128&&bridge_word((unsigned char)c)?c:' ');
 }
 r[k]=0;*out=r;*length=k;return 1;
}
static int rt10_has_token(const char *text,size_t n,const char *word,size_t wn){
 size_t i=0,start;
 while(i<n){
  while(i<n&&text[i]==' ')i++;
  start=i;while(i<n&&text[i]!=' ')i++;
  if(i-start==wn&&!memcmp(text+start,word,wn))return 1;
 }
 return 0;
}
static void rt10_token_hit(sqlite3_context *ctx,int argc,sqlite3_value **v){
 const unsigned char *p0=sqlite3_value_text(v[0]),*word=sqlite3_value_text(v[1]);char *text=NULL;size_t n;
 (void)argc;
 if(!p0||!word||!rt10_project(p0,(size_t)sqlite3_value_bytes(v[0]),&text,&n)){sqlite3_result_error(ctx,"invalid UTF-8 retrieval token",-1);return;}
 sqlite3_result_int(ctx,rt10_has_token(text,n,(const char*)word,(size_t)sqlite3_value_bytes(v[1])));sqlite3_free(text);
}
/* Full tag comparison, not a tokenized tag. A query token is ASCII, so
 * other Unicode lowercase results cannot equal it. */
static void rt10_tag_hit(sqlite3_context *ctx,int argc,sqlite3_value **v){
 const unsigned char *p0=sqlite3_value_text(v[0]),*word=sqlite3_value_text(v[1]);size_t at=0,k=0,n,wn;uint32_t c;
 (void)argc;
 if(!p0||!word){sqlite3_result_int(ctx,0);return;}
 n=(size_t)sqlite3_value_bytes(v[0]);wn=(size_t)sqlite3_value_bytes(v[1]);
 while(at<n){
  if(!sd_utf8(p0,n,&at,&c)){sqlite3_result_error(ctx,"invalid UTF-8 tag",-1);return;}
  if(c==0x212a)c='k';
  if(c>='A'&&c<='Z')c+=32;
  if(k>=wn||c!=word[k++]){sqlite3_result_int(ctx,0);return;}
 }
 sqlite3_result_int(ctx,k==wn);
}
static void rt10_overlap_exact(sqlite3_context *ctx,int argc,sqlite3_value **v){
 char *a=NULL,*b=NULL;size_t an,bn,i=0,start;int yes=0;
 const unsigned char *x=sqlite3_value_text(v[0]),*y=sqlite3_value_text(v[1]);(void)argc;
 if(!x||!y||!rt10_project(x,(size_t)sqlite3_value_bytes(v[0]),&a,&an)||!rt10_project(y,(size_t)sqlite3_value_bytes(v[1]),&b,&bn)){
  sqlite3_result_error(ctx,"invalid UTF-8 retrieval text",-1);goto done;
 }
 while(i<an){
  while(i<an&&a[i]==' ')i++;
  start=i;while(i<an&&a[i]!=' ')i++;
  if(i-start>=3&&!bridge_stop(a+start,i-start)&&rt10_has_token(b,bn,a+start,i-start)){yes=1;break;}
 }
 sqlite3_result_int(ctx,yes);
 done:sqlite3_free(a);sqlite3_free(b);
}
static int rt10_query_terms(sqlite3 *db,const unsigned char *query,size_t n){
 static const char prefix[]="I have this account in mind, without claiming I witnessed it: \xe2\x80\x9c";
 static const char suffix[]="\xe2\x80\x9d";
 sqlite3_stmt *q=NULL;char *p0=NULL;size_t len,i=0,start;int ok=0;
 if(!EXEC("CREATE TEMP TABLE rt10_query(word TEXT PRIMARY KEY)"))return 0;
 if(n>=sizeof prefix-1+sizeof suffix-1&&!memcmp(query,prefix,sizeof prefix-1)&&!memcmp(query+n-(sizeof suffix-1),suffix,sizeof suffix-1)){
  query+=sizeof prefix-1;n-=sizeof prefix-1+sizeof suffix-1;
 }
 if(!rt10_project(query,n,&p0,&len)||sqlite3_prepare_v2(db,"INSERT OR IGNORE INTO rt10_query VALUES(?1)",-1,&q,NULL)!=SQLITE_OK)goto done;
 while(i<len){
  while(i<len&&p0[i]==' ')i++;
  start=i;while(i<len&&p0[i]!=' ')i++;
  if(i-start<3||bridge_stop(p0+start,i-start))continue;
  if(i-start>INT_MAX||sqlite3_bind_text(q,1,p0+start,(int)(i-start),SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_step(q)!=SQLITE_DONE||sqlite3_reset(q)!=SQLITE_OK)goto done;
 }
 ok=1;
 done:sqlite3_finalize(q);sqlite3_free(p0);return ok;
}
#endif
