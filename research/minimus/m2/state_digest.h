/* IP-N03: exact original BrainStore.digest stream. Include after IP-N01 SHA256
 * block() and SQLite declarations. No new canonical tables or writes. */
#ifndef MINIMUS_STATE_DIGEST_H
#define MINIMUS_STATE_DIGEST_H
#include <stdio.h>
#include <math.h>
#include <float.h>
#include <locale.h>
#include <fenv.h>
#include <inttypes.h>

static const char *const sd_tables[]={
 "meta","events","memories","relationships","relationship_events","concerns","concern_events",
 "commitments","self_model","thoughts","policy_decisions","associations","needs","action_values",
 "sleep_fragments","archive","memory_provenance","memory_classifications","canon_authority",
 "synthesis_admissions","conflict_resolutions","source_custody","withheld_claims","reference_material",
 "history_nodes","history_edges"};
typedef struct {uint32_t h[8];unsigned char buf[64];size_t used;uint64_t n;} SDHash;
static void sd_init(SDHash *h){static const uint32_t iv[]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};memset(h,0,sizeof *h);memcpy(h->h,iv,sizeof iv);}
static void sd_add(SDHash *h,const void *p0,size_t n){const unsigned char *p=p0;size_t take;h->n+=(uint64_t)n;while(n){take=64-h->used;if(take>n)take=n;memcpy(h->buf+h->used,p,take);h->used+=take;p+=take;n-=take;if(h->used==64){block(h->h,h->buf);h->used=0;}}}
static void sd_str(SDHash *h,const char *s){sd_add(h,s,strlen(s));}
static void sd_char(SDHash *h,unsigned char c){sd_add(h,&c,1);}
static void sd_final(SDHash *h,char out[65]){static const char hex[]="0123456789abcdef";uint64_t bits=h->n*8;unsigned i;h->buf[h->used++]=128;if(h->used>56){memset(h->buf+h->used,0,64-h->used);block(h->h,h->buf);h->used=0;}memset(h->buf+h->used,0,56-h->used);for(i=0;i<8;i++)h->buf[63-i]=(unsigned char)(bits>>(8*i));block(h->h,h->buf);for(i=0;i<64;i++)out[i]=hex[(h->h[i/8]>>(28-4*(i%8)))&15];out[64]=0;}
static int sd_utf8(const unsigned char *p,size_t n,size_t *i,uint32_t *c){unsigned a=p[(*i)++],k,j;uint32_t v,min;if(a<128){*c=a;return 1;}if(a>=194&&a<=223){k=1;v=a&31;min=128;}else if(a>=224&&a<=239){k=2;v=a&15;min=2048;}else if(a>=240&&a<=244){k=3;v=a&7;min=65536;}else return 0;if(n-*i<k)return 0;for(j=0;j<k;j++){a=p[(*i)++];if((a&192)!=128)return 0;v=(v<<6)|(a&63);}if(v<min||v>0x10ffff||(v>=0xd800&&v<=0xdfff))return 0;*c=v;return 1;}
static void sd_u16(SDHash *h,uint32_t c){static const char hex[]="0123456789abcdef";char b[6]={'\\','u',0,0,0,0};unsigned i;for(i=0;i<4;i++)b[2+i]=hex[(c>>(12-4*i))&15];sd_add(h,b,6);}
static void sd_json_char(SDHash *h,uint32_t c){switch(c){case '"':sd_str(h,"\\\"");return;case '\\':sd_str(h,"\\\\");return;case '\b':sd_str(h,"\\b");return;case '\f':sd_str(h,"\\f");return;case '\n':sd_str(h,"\\n");return;case '\r':sd_str(h,"\\r");return;case '\t':sd_str(h,"\\t");return;default:break;}if(c<32||(c>=127&&c<=0xffff))sd_u16(h,c);else if(c>0xffff){c-=0x10000;sd_u16(h,0xd800+(c>>10));sd_u16(h,0xdc00+(c&1023));}else sd_char(h,(unsigned char)c);}
static int sd_text(SDHash *h,const unsigned char *p,size_t n){size_t i=0;uint32_t c;if(!p&&n)return 0;sd_char(h,'"');while(i<n){if(!sd_utf8(p,n,&i,&c))return 0;sd_json_char(h,c);}sd_char(h,'"');return 1;}
/* Python json default=str on bytes uses bytes.__repr__ (ASCII). */
static void sd_blob(SDHash *h,const unsigned char *p,size_t n){size_t i;unsigned char q='\'',c;const char hex[]="0123456789abcdef";if(n&&memchr(p,'\'',n)&&!memchr(p,'"',n))q='"';sd_char(h,'"');sd_json_char(h,'b');sd_json_char(h,q);for(i=0;i<n;i++){c=p[i];if(c==q||c=='\\'){sd_json_char(h,'\\');sd_json_char(h,c);}else if(c=='\n'||c=='\r'||c=='\t'){sd_json_char(h,'\\');sd_json_char(h,c=='\n'?'n':c=='\r'?'r':'t');}else if(c<32||c>=127){sd_json_char(h,'\\');sd_json_char(h,'x');sd_json_char(h,hex[c>>4]);sd_json_char(h,hex[c&15]);}else sd_json_char(h,c);}sd_json_char(h,q);sd_char(h,'"');}
/* Binary64 shortest round-trip decimal. Find minimum significant digits using
 * correctly rounded C-locale snprintf/strtod under FE_TONEAREST. Adjacent
 * decimal candidates cover asymmetric binary rounding intervals at powers of 2.
 * Python notation uses scientific below -4 or at/above 16. */
static int sd_roundtrips(uint64_t sig,int power,double v){char b[64],*end;double r;int n=snprintf(b,sizeof b,"%" PRIu64 "e%d",sig,power);if(n<1||(size_t)n>=sizeof b)return 0;r=strtod(b,&end);return *end==0&&r==v;}
static int sd_double(double v,char out[64]){char temp[64],digits[32],*ep,*p;uint64_t sig=0;int power=0,precision,k,n,exp,neg=signbit(v)!=0,found=0,j,pos=0;
 if(isnan(v)){strcpy(out,"NaN");return 1;}if(isinf(v)){strcpy(out,neg?"-Infinity":"Infinity");return 1;}if(v==0){strcpy(out,neg?"-0.0":"0.0");return 1;}if(neg)v=-v;
 for(precision=1;precision<=17;precision++){
  k=snprintf(temp,sizeof temp,"%.*e",precision-1,v);if(k<1||(size_t)k>=sizeof temp||!(ep=strchr(temp,'e')))return 0;
  exp=(int)strtol(ep+1,&p,10);if(*p)return 0;sig=0;n=0;for(p=temp;p<ep;p++){if(*p=='.')continue;if(*p<'0'||*p>'9')return 0;sig=sig*10+(unsigned)(*p-'0');n++;}if(n!=precision||!sig)return 0;power=exp-(n-1);
  if(sd_roundtrips(sig,power,v)){found=1;break;}
  if(sig>1&&sd_roundtrips(sig-1,power,v)){sig--;found=1;break;}
  if(sd_roundtrips(sig+1,power,v)){sig++;found=1;break;}
 }
 if(!found)return 0;
 while(sig%10==0){sig/=10;power++;}n=snprintf(digits,sizeof digits,"%" PRIu64,sig);if(n<1||n>17)return 0;exp=power+n-1;
 if(neg)out[pos++]='-';
 if(exp< -4||exp>=16){out[pos++]=digits[0];if(n>1){out[pos++]='.';memcpy(out+pos,digits+1,(size_t)n-1);pos+=n-1;}k=snprintf(out+pos,64-(size_t)pos,"e%+03d",exp);return k>0&&(size_t)k<64-(size_t)pos;}
 if(exp<0){out[pos++]='0';out[pos++]='.';for(j=-1;j>exp;j--)out[pos++]='0';memcpy(out+pos,digits,(size_t)n);pos+=n;}
 else{for(j=0;j<=exp;j++)out[pos++]=j<n?digits[j]:'0';out[pos++]='.';if(n>exp+1){memcpy(out+pos,digits+exp+1,(size_t)(n-exp-1));pos+=n-exp-1;}else out[pos++]='0';}
 out[pos]=0;return 1;}
static int sd_domain(void){return FLT_RADIX==2&&DBL_MANT_DIG==53&&DBL_MAX_EXP==1024&&sizeof(double)==8&&!strcmp(localeconv()->decimal_point,".")&&fegetround()==FE_TONEAREST;}
static int sd_value(SDHash *h,sqlite3_stmt *q,int i){char b[64];const unsigned char *p;int n;switch(sqlite3_column_type(q,i)){case SQLITE_NULL:sd_str(h,"null");return 1;case SQLITE_INTEGER:n=snprintf(b,sizeof b,"%lld",(long long)sqlite3_column_int64(q,i));if(n<1||(size_t)n>=sizeof b)return 0;sd_str(h,b);return 1;case SQLITE_FLOAT:if(!sd_double(sqlite3_column_double(q,i),b))return 0;sd_str(h,b);return 1;case SQLITE_TEXT:p=sqlite3_column_text(q,i);n=sqlite3_column_bytes(q,i);return p&&sd_text(h,p,(size_t)n);case SQLITE_BLOB:p=sqlite3_column_blob(q,i);n=sqlite3_column_bytes(q,i);if(!p&&n)return 0;sd_blob(h,p,(size_t)n);return 1;default:return 0;}}
/* Caller-held SQLite transaction ensures one coherent snapshot. The original
 * Python digest reads the same committed rows; no operational ledger included. */
static int minimus_state_digest(sqlite3 *db,char out[65]){SDHash h;sqlite3_stmt *q=NULL;size_t t;int n,i,j,k,rc,ok=0;int *order=NULL;char sql[128];const char *name;
 if(!db||!out||sqlite3_get_autocommit(db)||!sd_domain())return 0;
 sd_init(&h);
 for(t=0;t<sizeof sd_tables/sizeof *sd_tables;t++){
  k=snprintf(sql,sizeof sql,"SELECT * FROM main.%s ORDER BY rowid",sd_tables[t]);if(k<1||(size_t)k>=sizeof sql||sqlite3_prepare_v2(db,sql,-1,&q,NULL)!=SQLITE_OK)goto done;
  n=sqlite3_column_count(q);if(n<1||n>2048)goto done;order=malloc((size_t)n*sizeof *order);if(!order)goto done;
  for(i=0;i<n;i++){name=sqlite3_column_name(q,i);if(!name)goto done;for(j=i;j>0&&strcmp(sqlite3_column_name(q,order[j-1]),name)>0;j--)order[j]=order[j-1];order[j]=i;}
  for(i=1;i<n;i++)if(!strcmp(sqlite3_column_name(q,order[i-1]),sqlite3_column_name(q,order[i])))goto done;
  while((rc=sqlite3_step(q))==SQLITE_ROW){sd_str(&h,sd_tables[t]);sd_char(&h,'{');for(j=0;j<n;j++){i=order[j];name=sqlite3_column_name(q,i);if(j)sd_str(&h,", ");if(!sd_text(&h,(const unsigned char*)name,strlen(name)))goto done;sd_str(&h,": ");if(!sd_value(&h,q,i))goto done;}sd_char(&h,'}');}
  if(rc!=SQLITE_DONE)goto done;
  sqlite3_finalize(q);q=NULL;free(order);order=NULL;
 }
 sd_final(&h,out);ok=1;
 done:sqlite3_finalize(q);free(order);return ok;
}
#endif
