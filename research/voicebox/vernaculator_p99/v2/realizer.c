#include "realizer.h"
#include <string.h>

static uint32_t le32(const uint8_t *p) {
    return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static int idchar(unsigned char c) {
    return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='.';
}
/* Canonical fixed string: UTF-8, no ASCII controls, zero padding. */
static int field(const uint8_t *s,size_t n,int id) {
    size_t i=0,k; unsigned c,need; uint32_t u,min;
    while(i<n && s[i]) {
        c=s[i++];
        if(id){if(!idchar((unsigned char)c))return 0;continue;}
        if(c<128){if(c<32||c==127)return 0;continue;}
        if(c>=194&&c<=223){need=1;u=c&31u;min=128;}
        else if(c>=224&&c<=239){need=2;u=c&15u;min=2048;}
        else if(c>=240&&c<=244){need=3;u=c&7u;min=65536;}
        else return 0;
        if(need>=n-i)return 0;
        for(k=0;k<need;++k){c=s[i++];if((c&192u)!=128u)return 0;u=(u<<6)|(c&63u);}
        if(u<min||u>0x10ffffu||(u>=0xd800u&&u<=0xdfffu))return 0;
    }
    if(i==n||(id&&!i))return 0;
    while(i<n)if(s[i++])return 0;
    return 1;
}
int vn2_load(vn2_profile *out,const uint8_t *d,size_t n,const char *expected) {
    vn2_profile p;size_t i,pos=28;
    if(!out||!d||!expected||n!=VN2_PROFILE_BYTES||memcmp(d,"VNP2",4))return -1;
    memset(&p,0,sizeof p);
    p.revision=le32(d+4);p.samples=le32(d+8);p.words=le32(d+12);
    p.sentence_x100=le32(d+16);p.contractions_x1000=le32(d+20);p.questions_x100=le32(d+24);
    if(!p.revision||p.samples>4096u||p.contractions_x1000>1000u||
       (!p.samples&&(p.words||p.sentence_x100||p.contractions_x1000||p.questions_x100))||
       (p.samples&&(!p.words||!p.sentence_x100)))return -1;
    if(!field(d+pos,65,1)||strcmp((const char*)d+pos,expected))return -1;
    memcpy(p.voice_id,d+pos,65);pos+=65;
    for(i=0;i<VN2_CUE_WORDS;++i){if(!field(d+pos,41,0))return -1;memcpy(p.words_cue[i],d+pos,41);pos+=41;}
    for(i=0;i<VN2_CUE_PAIRS;++i){if(!field(d+pos,65,0))return -1;memcpy(p.pairs_cue[i],d+pos,65);pos+=65;}
    if(vn_load(&p.contractions,d+pos,n-pos)<0)return -1;
    *out=p;return 0;
}
typedef struct {const char *base,*third,*past;} verb;
static const verb verbs[]={
    {"be","is","was"},{"have","has","had"},{"do","does","did"},
    {"go","goes","went"},{"know","knows","knew"},{"think","thinks","thought"},
    {"believe","believes","believed"},{"doubt","doubts","doubted"},{"need","needs","needed"},
    {"want","wants","wanted"},{"see","sees","saw"},{"say","says","said"},
    {"try","tries","tried"},{"work","works","worked"},{"study","studies","studied"},
    {"examine","examines","examined"},{"measure","measures","measured"},
    {"observe","observes","observed"},{"agree","agrees","agreed"},
    {"understand","understands","understood"},{"make","makes","made"},
    {"take","takes","took"},{"find","finds","found"},{"feel","feels","felt"},
    {"test","tests","tested"},{"consider","considers","considered"},
    {"remember","remembers","remembered"},{"prefer","prefers","preferred"},
    {"return","returns","returned"},{"begin","begins","began"},{"end","ends","ended"}
};
/* Optional compiled, sorted inflections. Built-ins retain precedence.
 * The generator is offline; no additional runtime parser or dependency. */
#ifdef VN2_EXTRA_VERBS_HEADER
static const verb extra_verbs[] = {
#include VN2_EXTRA_VERBS_HEADER
};
static const verb *find_extra(const char *lemma) {
    size_t lo=0,hi=sizeof extra_verbs/sizeof extra_verbs[0];
    while(lo<hi){size_t m=lo+(hi-lo)/2;int cmp=strcmp(lemma,extra_verbs[m].base);
        if(!cmp)return &extra_verbs[m];
        if(cmp<0)hi=m;else lo=m+1;}
    return 0;
}
#endif
static const char *const subjects[]={"I","you","he","she","it","we","they"};
static const char *const modals[]={"","can","may","must","should","could","would","might","will"};
static int append(char *out,size_t cap,size_t *n,const char *s) {
    size_t k=strlen(s);if(k>=cap-*n)return 0;memcpy(out+*n,s,k+1);*n+=k;return 1;
}
static int word(char *out,size_t cap,size_t *n,const char *s) {
    return (!*n||append(out,cap,n," "))&&append(out,cap,n,s);
}
static unsigned count_words(const char *s) {
    unsigned n=0;int prev=0;for(;*s;++s){int cur=*s!=' ';if(cur&&!prev)++n;prev=cur;}return n;
}
/* A supported complement is an opaque phrase without sentence delimiters.
 * This is intentionally narrow; ambiguous syntax belongs to another backend. */
static int complement_ok(const char *s) {
    size_t i;unsigned char c;if(!s)return 0;
    for(i=0;i<=512;++i){c=(unsigned char)s[i];if(!c)return !i||(s[0]!=' '&&s[i-1]!=' ');
        if(i==512||c<32||c>=127||c=='.'||c=='?'||c=='!'||c==';'||c==':'||c=='"'||c=='<'||c=='>'||c=='['||c==']'||c=='{'||c=='}')return 0;}
    return 0;
}
static const char *be_form(const vn2_clause *c) {
    if(c->tense==VN2_PAST)return c->subject==VN2_I||(c->subject>=VN2_HE&&c->subject<=VN2_IT)?"was":"were";
    return c->subject==VN2_I?"am":c->subject>=VN2_HE&&c->subject<=VN2_IT?"is":"are";
}
static void capitalize(char *s){if(*s>='a'&&*s<='z')*s=(char)(*s-'a'+'A');}
static vn2_status clause(const vn2_profile *p,const vn2_clause *c,char *out,size_t cap) {
    const verb *v=0;const char *aux=0,*main=0,*sub;size_t i,n=0;int third;
    char prefix[128],styled[128];unsigned edits;
    if((unsigned)c->subject>VN2_THEY||(unsigned)c->tense>VN2_PAST||(unsigned)c->modal>VN2_WILL||c->negative>1||c->question>1||!c->lemma||!c->complement)return VN2_INVALID;
    if(!complement_ok(c->complement)||(c->modal&&c->tense==VN2_PAST))return VN2_UNSUPPORTED;
    for(i=0;i<sizeof verbs/sizeof verbs[0];++i)if(!strcmp(c->lemma,verbs[i].base)){v=&verbs[i];break;}
#ifdef VN2_EXTRA_VERBS_HEADER
    if(!v)v=find_extra(c->lemma);
#endif
    if(!v)return VN2_UNSUPPORTED;
    sub=subjects[c->subject];third=c->subject>=VN2_HE&&c->subject<=VN2_IT;prefix[0]=0;
    if(c->modal){aux=modals[c->modal];main=v->base;}
    else if(v==&verbs[0])aux=be_form(c);
    else if(c->negative||c->question){aux=c->tense==VN2_PAST?"did":third?"does":"do";main=v->base;}
    else main=c->tense==VN2_PAST?v->past:third?v->third:v->base;
    if(c->question){if(!word(prefix,sizeof prefix,&n,aux)||!word(prefix,sizeof prefix,&n,sub))return VN2_NOSPACE;}
    else {if(!word(prefix,sizeof prefix,&n,sub))return VN2_NOSPACE;
        if(aux&&!word(prefix,sizeof prefix,&n,c->modal==VN2_CAN&&c->negative?"cannot":aux))return VN2_NOSPACE;}
    if(c->negative&&(c->question||c->modal!=VN2_CAN)&&!word(prefix,sizeof prefix,&n,"not"))return VN2_NOSPACE;
    if(main&&!word(prefix,sizeof prefix,&n,main))return VN2_NOSPACE;
    /* Do not run substitutions on opaque complement or inverted questions. */
    if(!c->question){vn_status rc=vn_render(&p->contractions,prefix,styled,sizeof styled,&edits);if(rc<0)return VN2_INVALID;}
    else memcpy(styled,prefix,n+1);
    out[0]=0;n=0;
    if(!append(out,cap,&n,styled)||(*c->complement&&!word(out,cap,&n,c->complement)))return VN2_NOSPACE;
    return VN2_REALIZED;
}
vn2_status vn2_realize(const vn2_profile *p,const vn2_turn *t,char *out,size_t cap) {
    char a[641],b[641];size_t n=0;vn2_status rc;int split=0;
    if(!out||!cap)return VN2_INVALID;
    out[0]=0;
    if(!p||!t||t->speak>1)return VN2_INVALID;
    if(!t->speak)return t->count?VN2_INVALID:VN2_SILENT;
    if(t->count<1||t->count>2||(t->count==1&&t->relation!=VN2_SINGLE)||(t->count==2&&t->relation!=VN2_AND&&t->relation!=VN2_BUT))return VN2_INVALID;
    if(t->count==2&&(t->clause[0].question||t->clause[1].question))return VN2_UNSUPPORTED;
    rc=clause(p,&t->clause[0],a,sizeof a);if(rc<0)return rc;
    if(t->count==2){rc=clause(p,&t->clause[1],b,sizeof b);if(rc<0)return rc;
        /* A shorter learned sentence length favors two independent clauses.
         * Retain the explicit discourse relation even after splitting. */
        split=p->samples>=3&&p->sentence_x100>0&&100u*(count_words(a)+count_words(b)+1u)>p->sentence_x100;
    }
    capitalize(a);
    if(!append(out,cap,&n,a))goto space;
    if(t->count==2){if(!append(out,cap,&n,t->relation==VN2_BUT?(split?". But ":", but "):(split?". And ":", and "))||!append(out,cap,&n,b))goto space;}
    if(!append(out,cap,&n,t->clause[0].question?"?":"."))goto space;
    return VN2_REALIZED;
space:out[0]=0;return VN2_NOSPACE;
}
