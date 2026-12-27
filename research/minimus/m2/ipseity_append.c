/* IP-N01: trusted same-connection mutation only; original host owns admission. */
#include <sqlite3ext.h>
SQLITE_EXTENSION_INIT1
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
#include <limits.h>
#define HEAD "ipseity:tower-history-head:v1"
#define TAIL "ipseity:tower-history-tail-key:v1"
#define PREFIX "ipseity:tower-history:"
static const uint32_t K[64]={
0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
static uint32_t rr(uint32_t x,unsigned n){return (x>>n)|(x<<(32-n));}
static void block(uint32_t h[8],const unsigned char p[64]){
 uint32_t w[64],a,b,c,d,e,f,g,z,t,u;unsigned i;
 for(i=0;i<16;i++)w[i]=((uint32_t)p[4*i]<<24)|((uint32_t)p[4*i+1]<<16)|((uint32_t)p[4*i+2]<<8)|p[4*i+3];
 for(;i<64;i++)w[i]=w[i-16]+(rr(w[i-15],7)^rr(w[i-15],18)^(w[i-15]>>3))+w[i-7]+(rr(w[i-2],17)^rr(w[i-2],19)^(w[i-2]>>10));
 a=h[0];b=h[1];c=h[2];d=h[3];e=h[4];f=h[5];g=h[6];z=h[7];
 for(i=0;i<64;i++){t=z+(rr(e,6)^rr(e,11)^rr(e,25))+((e&f)^((~e)&g))+K[i]+w[i];u=(rr(a,2)^rr(a,13)^rr(a,22))+((a&b)^(a&c)^(b&c));z=g;g=f;f=e;e=d+t;d=c;c=b;b=a;a=t+u;}
 h[0]+=a;h[1]+=b;h[2]+=c;h[3]+=d;h[4]+=e;h[5]+=f;h[6]+=g;h[7]+=z;
}
static void hex_digest(const unsigned char *p,size_t n,char out[65]){
 uint32_t h[8]={0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
 unsigned char last[128]={0};uint64_t bits=(uint64_t)n*8;size_t left=n,i,end;const char *hex="0123456789abcdef";
 while(left>=64){block(h,p);p+=64;left-=64;}
 memcpy(last,p,left);last[left]=0x80;end=left<56?64:128;
 for(i=0;i<8;i++)last[end-1-i]=(unsigned char)(bits>>(i*8));
 block(h,last);if(end==128)block(h,last+64);
 for(i=0;i<64;i++)out[i]=hex[(h[i/8]>>(28-4*(i%8)))&15];
 out[64]=0;
}
static int get(sqlite3 *db,const char *key,char **out){
 sqlite3_stmt *s=NULL;int rc;*out=NULL;
 rc=sqlite3_prepare_v2(db,"SELECT value FROM meta WHERE key=?1",-1,&s,NULL);if(rc!=SQLITE_OK)return rc;
 if((rc=sqlite3_bind_text(s,1,key,-1,SQLITE_TRANSIENT))==SQLITE_OK){rc=sqlite3_step(s);if(rc==SQLITE_ROW){const unsigned char *v=sqlite3_column_text(s,0);if(!v||strlen((const char *)v)!=(size_t)sqlite3_column_bytes(s,0))rc=SQLITE_MISMATCH;else{*out=sqlite3_mprintf("%s",v);rc=*out?SQLITE_OK:SQLITE_NOMEM;}}else if(rc==SQLITE_DONE)rc=SQLITE_OK;}
 sqlite3_finalize(s);return rc;
}
static int valid_int(const char *p,sqlite3_int64 *v){
 char *end;long long x;if(!p){*v=0;return 1;}if(!*p||strspn(p,"0123456789")!=strlen(p)||(*p=='0'&&p[1]))return 0;
 errno=0;x=strtoll(p,&end,10);if(errno||*end||x<0||x==LLONG_MAX)return 0;*v=(sqlite3_int64)x;return 1;
}
static void append(sqlite3_context *ctx,int argc,sqlite3_value **v){
 sqlite3 *db=sqlite3_context_db_handle(ctx);sqlite3_stmt *s=NULL;const char *a[5];char hash[65];char *head=NULL,*tail=NULL,*old=NULL,*rev=NULL,*anchor=NULL;sqlite3_int64 version;int i,rc=SQLITE_ERROR,ok=0;const char *err="invalid native admission";
 if(argc!=5||sqlite3_get_autocommit(db)){err="owning transaction required";goto done;}
 for(i=0;i<5;i++){a[i]=(const char *)sqlite3_value_text(v[i]);if(sqlite3_value_type(v[i])!=SQLITE_TEXT||!a[i]||strlen(a[i])!=(size_t)sqlite3_value_bytes(v[i]))goto done;}
 if(strncmp(a[0],PREFIX,sizeof(PREFIX)-1)||!a[0][sizeof(PREFIX)-1])goto done;
 hex_digest((const unsigned char *)a[2],strlen(a[2]),hash);
 if(get(db,HEAD,&head)||get(db,TAIL,&tail)||get(db,a[0],&old)||get(db,"state_version",&rev)||old||!valid_int(rev,&version)){err="invalid or duplicate history state";goto done;}
 if(strcmp(head?head:"{\"sequence\":0,\"sha256\":null}",a[3])){err="stale history head";goto done;}
 if(tail&&(strncmp(tail,PREFIX,sizeof(PREFIX)-1)||get(db,tail,&anchor)||!anchor)){err="invalid tail anchor";goto done;}
 /* Original host verifies the full cold chain and canonical first-person frame.
    SQL checks exact payload bytes, successor relation and previous tail binding. */
 rc=sqlite3_prepare_v2(db,"SELECT json_valid(?2) AND json_valid(?3) AND json_valid(?4) AND json_valid(?5) AND json_remove(?2,'$.sha256')=?3 AND json_extract(?2,'$.sha256')=?6 AND json_extract(?2,'$.key')=?1 AND json_extract(?2,'$.subject')='pretorius' AND json_type(?2,'$.sequence')='integer' AND json_type(?4,'$.sequence')='integer' AND json_extract(?4,'$.sequence')>=0 AND json_extract(?4,'$.sequence')<9223372036854775807 AND json_extract(?2,'$.sequence')=json_extract(?4,'$.sequence')+1 AND json_extract(?2,'$.previous_sha256') IS json_extract(?4,'$.sha256') AND json_type(?2,'$.content')='array' AND json_type(?2,'$.phase')='text' AND json_type(?2,'$.tick')='integer' AND json_object('sequence',json_extract(?2,'$.sequence'),'sha256',?6)=?5 AND CASE WHEN ?7 IS NULL THEN json_extract(?4,'$.sequence')=0 AND json_type(?4,'$.sha256')='null' AND NOT EXISTS(SELECT 1 FROM meta WHERE key LIKE 'ipseity:tower-history:%') ELSE json_extract(?8,'$.key')=?7 AND json_extract(?8,'$.subject')='pretorius' AND json_extract(?8,'$.sequence')=json_extract(?4,'$.sequence') AND json_extract(?8,'$.sha256')=json_extract(?4,'$.sha256') END",-1,&s,NULL);
 if(rc!=SQLITE_OK)goto done;
 for(i=0;i<5;i++)if(sqlite3_bind_text(s,i+1,a[i],-1,SQLITE_TRANSIENT)!=SQLITE_OK)goto done;
 if(sqlite3_bind_text(s,6,hash,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(s,7,tail,-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(s,8,anchor,-1,SQLITE_TRANSIENT)!=SQLITE_OK)goto done;
 if(sqlite3_step(s)!=SQLITE_ROW||sqlite3_column_int(s,0)!=1){err="invalid entry digest, sequence or predecessor";goto done;}
 sqlite3_finalize(s);s=NULL;
 rc=sqlite3_prepare_v2(db,"INSERT OR REPLACE INTO meta(key,value) VALUES(?1,?2),('" HEAD "',?3),('" TAIL "',?1),('state_version',CAST(?4 AS TEXT))",-1,&s,NULL);if(rc!=SQLITE_OK)goto done;
 if(sqlite3_bind_text(s,1,a[0],-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(s,2,a[1],-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_text(s,3,a[4],-1,SQLITE_TRANSIENT)!=SQLITE_OK||sqlite3_bind_int64(s,4,version+1)!=SQLITE_OK)goto done;
 if(sqlite3_step(s)!=SQLITE_DONE){err="native admission write failed; rollback parent";goto done;}ok=1;
 done:sqlite3_finalize(s);sqlite3_free(head);sqlite3_free(tail);sqlite3_free(old);sqlite3_free(rev);sqlite3_free(anchor);if(ok)sqlite3_result_int(ctx,1);else sqlite3_result_error(ctx,err,-1);
}
int sqlite3_extension_init(sqlite3 *db,char **err,const sqlite3_api_routines *api){(void)err;SQLITE_EXTENSION_INIT2(api);return sqlite3_create_function_v2(db,"minimus_ipseity_append",5,SQLITE_UTF8|SQLITE_DIRECTONLY,NULL,append,NULL,NULL,NULL);}
