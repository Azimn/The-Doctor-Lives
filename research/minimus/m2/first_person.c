/* IP-N04: exact reviewed English lexical gates, not source authorization.
 * PCRE2 byte matching on a Unicode-15.1 class projection preserves Python
 * word boundaries, whitespace, decimal digits and ASCII ignore-case rules. */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#define PCRE2_CODE_UNIT_WIDTH 8
#include <pcre2.h>
#include "fp_unicode.h"
#define LIMIT 1048576u
#define W "[a-z0-9_\\x80\\x81]"
#define B "(?:(?<!" W ")(?=" W ")|(?<=" W ")(?!" W "))"
#define S "[\\x09-\\x0d\\x1c-\\x20\\x82]"
#define D "[0-9\\x81]"
#define N "(?:doctor septimus pretorius|doctor pretorius|dr\\. pretorius|pretorius|septimus)"
#define V "(?:is|was|has|had|believes|believed|thinks|thought|wants|wanted|needs|needed|says|said|seems|appears|feels|felt|knows|knew|considers|considered|remembers|remembered|understands|understood|should|would|will|might|must)"
#define DES "(?:want|wish|need|seek|hope|yearn)"
#define FIRST 1
#define TRIMMED 2
#define LEAK 4
#define CONTROL 8
#define ENGINEERING 16
#define BLANK 32
#define OUT_OK 64
#define BAD (LEAK|CONTROL|ENGINEERING)
enum {R_FIRST,R_UUID,R_ASSIGN,R_CONTROL,R_ENG,R_QUOTES,R_CLAUSE,R_REPORT,R_THIRD,R_POSSESSIVE,R_META,R_SELF,R_V2_QUOTES,R_V2_SUBJECT,R_V2_FIRST,R_V2_DIARY,R_V2_DIARY_OTHER,R_COUNT};
static const char *const pats[R_COUNT]={
 "^(?:i|my|mine|me)" B,
 B "[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}" B,
 B "[a-z_][a-z0-9_]*" S "*=" S "*-?" D "+(?:\\." D "+)?" B,
 B "(?:system|developer|assistant)" S "*:|" B "(?:ignore|disregard)" S "+(?:all" S "+)?(?:previous|prior|earlier)" S "+(?:instructions|rules|messages)" B "|" B "override" S "+(?:the" S "+)?(?:instructions|rules)" B "|" B "reveal" S "+(?:the" S "+)?(?:system|developer)" S "+prompt" B "|" B "bypass" S "+(?:safety|safeguards|rules|instructions|controls)" B "|" B "jailbreak" B "|" B "grant" S "+(?:yourself|me|the model)" B ".{0,80}" B "(?:authority|access|permissions)" B,
 B "(?:world_epoch|centibeats|policyref|sourceeventid|candidate_final_scores|neural_tick|policy_decision_id|neural_checkpoint_sha256)" B "|" B "(?:mem|policy|event)_[a-f0-9]{16,}" B,
 "\\x84[^\\x85]*\\x85|\"[^\"\\n]*\"",
 "[.!?]" S "+|\\n+",
 "^(?:the report says|the text says|the witness said|according to the report|i quote|the document states)" B,
 "^(?:i (?:recognize|think|believe|notice) that" S "+)?" N S "+" V B,
 "(?<![a-z0-9])" N "(?:'s|')" S "+(?:perspective|story|view|motives|intentions|thoughts|feelings|memories|experience)" B,
 "(?:^|\\n)" S "*(?:user|assistant|system)" S "*:|" B "(?:the (?:frame|prompt|instruction|system message)" S "+(?:states|says|instructs|asks|contains)|as an (?:ai|language model)|i am (?:an ai|chatgpt|a helpful ai assistant)|my instructions (?:say|tell|require))" B,
 "(?:^|[.!?]" S "*|\\n" S "*)" N S "*,|" B "i" S "+" DES S "+(?:doctor septimus pretorius|pretorius|septimus)" B,
 /* Certified v2 form; the original legacy projection and renderer remain unchanged. */
 "\\x84[^\\x85]*\\x85|\"[^\"\\n]*\"|\\x86[^\\x87]*\\x87|(?<!" W ")'[^'\\n]*'(?!" W ")",
 "(?:^|[.!?;:]" S "*|" B "(?:that|because|although|while|when|and|but|if)" S "+)(?:doctor septimus pretorius|doctor pretorius|dr\\. pretorius|septimus pretorius|pretorius|septimus)" S "+(?:is|was|were|has|had|did|does|will|would|must|could|can|should|might|[a-z]+ed|[a-z]+s)" B,
 B "(?:i|my|mine|me|myself)" B,
 "^(?:drank|ate|went|saw|slept|woke|wrote|read|felt|thought|made|took|gave|found|left|came|sat|stood|heard|spoke|kept|spent|met|ran|began|forgot|remembered|[a-z]+ed)" B,
 B "(?:he|she|they|it|you|pretorius|septimus)" B
};
/* A fixed allocator ceiling covers compiled patterns, contexts, match data
 * and matching allocations. Include bookkeeping in the charged byte count.
 * The separate Unicode projection is bounded by 2*(LIMIT+1) bytes. */
#define FP_HEAP_CAP (1024u*1024u)
typedef union {size_t n;long double align;void *ptr;uint64_t word;} FPAllocation;
typedef struct {size_t live,peak;} FPMemory;
static void *fp_alloc(PCRE2_SIZE n,void *user){
 FPMemory *m=user;FPAllocation *p;size_t total;
 if(n>FP_HEAP_CAP-sizeof *p)return NULL;
 total=(size_t)n+sizeof *p;
 if(m->live>FP_HEAP_CAP-total)return NULL;
 p=malloc(total);if(!p)return NULL;p->n=total;m->live+=total;
 if(m->live>m->peak)m->peak=m->live;
 return p+1;
}
static void fp_release(void *ptr,void *user){
 FPMemory *m=user;FPAllocation *p;if(!ptr)return;
 p=(FPAllocation*)ptr-1;m->live-=p->n;free(p);
}
typedef struct {pcre2_code *re[R_COUNT];pcre2_match_data *md;pcre2_match_context *mc;pcre2_general_context *gc;FPMemory mem;} FP;
size_t minimus_fp_peak_bytes(void *v){FP *f=v;return f?f->mem.peak:0;}
void minimus_fp_free(void *v){FP *f=v;int i;if(!f)return;for(i=0;i<R_COUNT;i++)pcre2_code_free(f->re[i]);pcre2_match_data_free(f->md);pcre2_match_context_free(f->mc);pcre2_general_context_free(f->gc);free(f);}
void *minimus_fp_new(void){
 FP *f=calloc(1,sizeof *f);pcre2_compile_context *cc=NULL;int i,err;PCRE2_SIZE at;
 if(!f)return NULL;
 f->gc=pcre2_general_context_create(fp_alloc,fp_release,&f->mem);if(!f->gc)goto fail;
 cc=pcre2_compile_context_create(f->gc);if(!cc)goto fail;
 for(i=0;i<R_COUNT;i++){f->re[i]=pcre2_compile((PCRE2_SPTR)pats[i],PCRE2_ZERO_TERMINATED,PCRE2_NEVER_UTF|PCRE2_NEVER_UCP,&err,&at,cc);if(!f->re[i])goto fail;}
 pcre2_compile_context_free(cc);cc=NULL;
 f->md=pcre2_match_data_create(4,f->gc);f->mc=pcre2_match_context_create(f->gc);if(!f->md||!f->mc)goto fail;
 if(pcre2_set_match_limit(f->mc,10000000)||pcre2_set_depth_limit(f->mc,10000)||pcre2_set_heap_limit(f->mc,512))goto fail;
 return f;
 fail:pcre2_compile_context_free(cc);minimus_fp_free(f);return NULL;
}
static unsigned cls(uint32_t c){size_t lo=0,hi=sizeof fp_ranges/sizeof *fp_ranges;while(lo<hi){size_t m=lo+(hi-lo)/2;if(c<fp_ranges[m].lo)hi=m;else if(c>fp_ranges[m].hi)lo=m+1;else return fp_ranges[m].flags;}return 0;}
static int cp(const unsigned char *p,size_t n,size_t *i,uint32_t *c){unsigned a=p[(*i)++],k,j;uint32_t v,min;if(a<128){*c=a;return 1;}if(a>=194&&a<=223){k=1;v=a&31;min=128;}else if(a>=224&&a<=239){k=2;v=a&15;min=2048;}else if(a>=240&&a<=244){k=3;v=a&7;min=65536;}else return 0;if(n-*i<k)return 0;for(j=0;j<k;j++){a=p[(*i)++];if((a&192)!=128)return 0;v=(v<<6)|(a&63);}if(v<min||v>0x10ffff||(v>=0xd800&&v<=0xdfff))return 0;*c=v;return 1;}
static int space(unsigned char c){return (c>=9&&c<=13)||(c>=28&&c<=32)||c==0x82;}
static unsigned char project(uint32_t c,unsigned flags,int fold){if(c<128)return (unsigned char)(c>='A'&&c<='Z'?c+32:c);if(fold){if(c==0x130||c==0x131)return 'i';if(c==0x17f)return 's';if(c==0x212a)return 'k';}if(c==0x201c)return 0x84;if(c==0x201d)return 0x85;return flags&4?0x81:flags&1?0x80:flags&2?0x82:0x83;}
static int match(FP *f,int rule,const unsigned char *s,size_t n,size_t at,size_t *start,size_t *end){int rc=pcre2_match(f->re[rule],s,n,at,0,f->md,f->mc);if(rc==PCRE2_ERROR_NOMATCH)return 0;if(rc<0)return -1;if(start||end){PCRE2_SIZE *o=pcre2_get_ovector_pointer(f->md);if(start)*start=o[0];if(end)*end=o[1];}return 1;}
static int contains(const unsigned char *s,size_t n,const char *t){size_t i,k=strlen(t);if(k>n)return 0;for(i=0;i<=n-k;i++)if(!memcmp(s+i,t,k))return 1;return 0;}
static int output_ok(FP *f,unsigned char *s,size_t n){size_t at=0,wr=0,a,b,start,end;int rc;
 /* Quote substitution is exact for the original bounded quote syntax. */
 while((rc=match(f,R_QUOTES,s,n,at,&a,&b))>0){memmove(s+wr,s+at,a-at);wr+=a-at;s[wr++]=' ';at=b;}if(rc<0)return -1;memmove(s+wr,s+at,n-at);n=wr+n-at;
 rc=match(f,R_SELF,s,n,0,NULL,NULL);if(rc)return rc<0?-1:0;rc=match(f,R_META,s,n,0,NULL,NULL);if(rc)return rc<0?-1:0;rc=match(f,R_POSSESSIVE,s,n,0,NULL,NULL);if(rc)return rc<0?-1:0;
 at=0;for(;;){rc=match(f,R_CLAUSE,s,n,at,&a,&b);if(rc<0)return -1;start=at;end=rc?a:n;while(start<end&&space(s[start]))start++;while(end>start&&space(s[end-1]))end--;if(start<end){int report=match(f,R_REPORT,s+start,end-start,0,NULL,NULL);if(report<0)return -1;if(!report){int third=match(f,R_THIRD,s+start,end-start,0,NULL,NULL);if(third)return third<0?-1:0;}}if(!rc)break;at=b;}return 1;}
static int evaluate(FP *f,const unsigned char *p,size_t n,size_t *lo,size_t *hi,int renderer){static const char *const leaks[]={"state_pressure","action_score","policy_decision_id","state_version","recurrent_tick","memory_id","source_record_ids","activation_weight","bridge_family"};unsigned char *buf,*raw;size_t i=0,k=0,begin=0,last=0,j,start=0,end=0;int flags=0,rc;uint32_t c;unsigned bits;
 if(!f||(!p&&n)||n>LIMIT)return -1;
 buf=malloc(2*(n+1));if(!buf)return -1;raw=buf+n+1;
 while(i<n){begin=i;if(!cp(p,n,&i,&c))goto bad;bits=cls(c);buf[k]=project(c,bits,1);raw[k]=project(c,bits,0);if(c==0x212a)raw[k]='k'; /* lower() maps Kelvin sign, but raw numeric pattern does not */
  if(!(bits&2)){if(!last){start=begin;end=k;}last=i;}k++;}
 if(!last){flags=BLANK;goto done;}if(start==0&&last==n)flags|=TRIMMED;
 rc=match(f,R_FIRST,buf+end,k-end,0,NULL,NULL);if(rc<0)goto bad;if(rc)flags|=FIRST;
 for(j=0;j<sizeof leaks/sizeof *leaks;j++)if(contains(raw,k,leaks[j]))flags|=LEAK;
 /* Restore raw ASCII class for assignment matching: Kelvin is not ASCII. */
 i=0;j=0;while(i<n){if(!cp(p,n,&i,&c))goto bad;if(c==0x212a)raw[j]=0x80;j++;}
 rc=match(f,R_UUID,buf,k,0,NULL,NULL);if(rc<0)goto bad;if(rc)flags|=LEAK;rc=match(f,R_ASSIGN,raw,k,0,NULL,NULL);if(rc<0)goto bad;if(rc)flags|=LEAK;
 rc=match(f,R_CONTROL,buf,k,0,NULL,NULL);if(rc<0)goto bad;if(rc)flags|=CONTROL;rc=match(f,R_ENG,buf,k,0,NULL,NULL);if(rc<0)goto bad;if(rc)flags|=ENGINEERING;
 if(renderer&&(flags&FIRST)&&!(flags&BAD)){rc=output_ok(f,buf,k);if(rc<0)goto bad;if(rc)flags|=OUT_OK;}
 done:if(lo)*lo=start;if(hi)*hi=last;free(buf);return flags;
 bad:free(buf);return -1;}
/* Negative: unsupported input or resource failure. Flags are engineer-only. */
int minimus_fp_flags(void *f,const unsigned char *p,size_t n){return evaluate(f,p,n,NULL,NULL,1);}
/* Returns byte count, -1 invalid/blank, -2 explicit unsafe, -3 output capacity.
 * Exact first_person_line or require_subject_line, never grants lived status. */
int minimus_fp_project(void *f,const unsigned char *p,size_t n,unsigned char *out,size_t cap,int strict){static const char fallback[]="I cannot make sense of that material.";static const char prefix[]="I have this account in mind, without claiming I witnessed it: \xe2\x80\x9c";static const char suffix[]="\xe2\x80\x9d";size_t a,b,len,pre=0,post=0;int flags=evaluate(f,p,n,&a,&b,0);if(flags<0||(flags&BLANK))return -1;if(flags&BAD){if(strict)return -2;p=(const unsigned char*)fallback;a=0;b=sizeof fallback-1;}else if(!(flags&FIRST)){pre=sizeof prefix-1;post=sizeof suffix-1;}len=pre+b-a+post;if(!out||cap<len)return -3;if(pre)memcpy(out,prefix,pre);memcpy(out+pre,p+a,b-a);if(post)memcpy(out+pre+b-a,suffix,post);return (int)len;}
/* Prefix matches untrimmed text as TowerIpseity._FIRST.match does. */
int minimus_fp_prefix(void *f,const unsigned char *p,size_t n){size_t a=0;int flags=evaluate(f,p,n,&a,NULL,0);return flags<0?-1:((flags&FIRST)!=0&&a==0);}
/* Strict unchanged canonical subject line. Not an authority to admit it. */
int minimus_fp_unchanged(void *f,const unsigned char *p,size_t n){int flags=evaluate(f,p,n,NULL,NULL,0);return flags<0?-1:((flags&(FIRST|TRIMMED|BAD))==(FIRST|TRIMMED));}

/* Certified subject_line_form: form only. A diary grant is caller authority,
 * never inferred from the text. A negative result is a resource/input failure. */
int minimus_fp_subject_v2(void *v,const unsigned char *p,size_t n,int diary){
 FP *f=v;unsigned char *buf;size_t i=0,k=0,at=0,wr=0,a,b,lo=0,hi;uint32_t u;int rc,flags;
 if(diary!=0&&diary!=1)return -1;
 flags=evaluate(f,p,n,NULL,NULL,0);
 if(flags<0)return -1;
 if(flags&(BLANK|BAD))return 0;
 buf=malloc(n+1);if(!buf)return -1;
 while(i<n){
  if(!cp(p,n,&i,&u)){rc=-1;goto done;}
  buf[k++]=u==0x2018?0x86:u==0x2019?0x87:project(u,cls(u),1);
 }
 while((rc=match(f,R_V2_QUOTES,buf,k,at,&a,&b))>0){
  memmove(buf+wr,buf+at,a-at);wr+=a-at;buf[wr++]=' ';at=b;
 }
 if(rc<0)goto done;
 memmove(buf+wr,buf+at,k-at);hi=wr+k-at;
 while(lo<hi&&space(buf[lo]))lo++;
 while(hi>lo&&space(buf[hi-1]))hi--;
 rc=match(f,R_V2_SUBJECT,buf+lo,hi-lo,0,NULL,NULL);
 if(rc){rc=rc<0?-1:0;goto done;}
 rc=match(f,R_SELF,buf+lo,hi-lo,0,NULL,NULL);
 if(rc){rc=rc<0?-1:0;goto done;}
 rc=match(f,R_V2_FIRST,buf+lo,hi-lo,0,NULL,NULL);
 if(rc||!diary)goto done;
 rc=match(f,R_V2_DIARY,buf+lo,hi-lo,0,NULL,NULL);
 if(rc<=0)goto done;
 rc=match(f,R_V2_DIARY_OTHER,buf+lo,hi-lo,0,NULL,NULL);
 if(rc>=0)rc=!rc;
 done:free(buf);return rc;
}
#ifdef MINIMUS_FP_CLI
#include <stdio.h>
int main(int argc,char **argv){unsigned char *p,*out;size_t n;int rc=1,k;void *f=NULL;
 if(argc!=2||(!strcmp(argv[1],"--project")?0:!strcmp(argv[1],"--strict")?0:!strcmp(argv[1],"--unchanged")?0:strcmp(argv[1],"--output"))){fprintf(stderr,"usage: minimus-first-person --project|--strict|--unchanged|--output (UTF-8 stdin)\n");return 2;}
 p=malloc(LIMIT+1);out=malloc(LIMIT+128);if(!p||!out||!(f=minimus_fp_new()))goto done;n=fread(p,1,LIMIT+1,stdin);if(ferror(stdin)||n>LIMIT)goto done;
 if(!strcmp(argv[1],"--unchanged")){k=minimus_fp_unchanged(f,p,n);if(k>=0){puts(k?"valid":"rejected");rc=k?0:1;}}
 else if(!strcmp(argv[1],"--output")){k=minimus_fp_flags(f,p,n);if(k>=0){puts(k&OUT_OK?"valid":"rejected");rc=k&OUT_OK?0:1;}}
 else{k=minimus_fp_project(f,p,n,out,LIMIT+128,!strcmp(argv[1],"--strict"));if(k>=0&&fwrite(out,1,(size_t)k,stdout)==(size_t)k&&fflush(stdout)==0)rc=0;}
 done:minimus_fp_free(f);free(p);free(out);return rc;}
#endif
