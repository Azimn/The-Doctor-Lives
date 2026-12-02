#include "vernaculator.h"
#include <string.h>

/* Deliberately narrow reversible surface rules. Avoid I'd, it's, blanket
 * synonyms, certainty, added social acts, and positive terminal contractions. */
typedef struct { const char *formal, *casual; } rule;
static const rule rules[VN_RULES] = {
    {"do not","don't"}, {"does not","doesn't"}, {"did not","didn't"},
    {"cannot","can't"}, {"could not","couldn't"}, {"would not","wouldn't"},
    {"is not","isn't"}, {"are not","aren't"}, {"was not","wasn't"},
    {"were not","weren't"}, {"have not","haven't"}, {"had not","hadn't"}
};
static int letter(unsigned char c) { return (c>='a'&&c<='z')||(c>='A'&&c<='Z'); }
static int word(unsigned char c) { return letter(c)||(c>='0'&&c<='9')||c=='_'||c=='\''||c=='-'; }
static unsigned char lower(unsigned char c) { return c>='A'&&c<='Z'?(unsigned char)(c+('a'-'A')):c; }
static int length(const char *s,size_t *n) {
    size_t i;
    if(!s) return 0;
    for(i=0;i<=VN_MAX_TEXT;++i) {
        unsigned char c=(unsigned char)s[i];
        if(!c){*n=i;return 1;}
        if(c<32 && c!='\n' && c!='\t' && c!='\r') return 0;
        if(c==127) return 0;
    }
    return 0;
}
/* Conservative abstention: quoted, marked-up, or non-ASCII text is copied
 * exactly. ASCII apostrophes within words are allowed. No UTF-8 mutation. */
static int protected_text(const char *s,size_t n) {
    size_t i;
    for(i=0;i<n;++i) {
        unsigned char c=(unsigned char)s[i];
        if(c>=128||c=='"'||c=='`'||c=='<'||c=='>'||c=='['||c==']'||c=='{'||c=='}'||c=='/'||c=='\\'||c==':'||c=='@') return 1;
        if(c=='\'' && (!i||i+1==n||!letter((unsigned char)s[i-1])||!letter((unsigned char)s[i+1]))) return 1;
    }
    return 0;
}
static size_t match(const char *s,size_t n,size_t i,const char *pat) {
    size_t j,k=strlen(pat);
    if((i&&word((unsigned char)s[i-1]))||k>n-i||(i+k<n&&word((unsigned char)s[i+k]))) return 0;
    for(j=0;j<k;++j) {
        unsigned char c=(unsigned char)s[i+j];
        if(lower(c)!=(unsigned char)pat[j]||(j&&c>='A'&&c<='Z')) return 0;
    }
    return k;
}
/* Require an explicit preceding subject pronoun. Inverted questions such as
 * "Don't you agree?" must not become "Do not you agree?". */
static int subject_before(const char *s,size_t i) {
    static const char *const pronouns[]={"i","you","he","she","it","we","they","there"};
    size_t end=i,start,j,k;
    if(!i||s[i-1]!=' ')return 0;
    while(end&&s[end-1]==' ')--end;
    start=end;
    while(start&&letter((unsigned char)s[start-1]))--start;
    if(start&&word((unsigned char)s[start-1]))return 0;
    for(j=0;j<sizeof pronouns/sizeof pronouns[0];++j){
        if(end-start!=strlen(pronouns[j]))continue;
        for(k=0;k<end-start;++k)if(lower((unsigned char)s[start+k])!=(unsigned char)pronouns[j][k])break;
        if(k==end-start)return 1;
    }
    return 0;
}
static void bump(uint16_t *a,uint16_t *b) {
    if(*a==UINT16_MAX){*a=(uint16_t)(*a/2u);*b=(uint16_t)(*b/2u);}
    ++*a;
}
void vn_init(vn_profile *p){ if(p) memset(p,0,sizeof *p); }
int vn_learn(vn_profile *p,const char *s) {
    size_t i,n,k,j; int hits=0;
    if(!p||!length(s,&n)) return VN_INVALID;
    if(protected_text(s,n)) return 0;
    for(i=0;i<n;) {
        for(j=0;j<VN_RULES;++j) {
            if((k=match(s,n,i,rules[j].formal))!=0){bump(&p->formal[j],&p->casual[j]);break;}
            if((k=match(s,n,i,rules[j].casual))!=0){bump(&p->casual[j],&p->formal[j]);break;}
        }
        if(j<VN_RULES){i+=k;++hits;}else ++i;
    }
    return hits;
}
int vn_save(const vn_profile *p,uint8_t *out,size_t cap) {
    size_t j,k;
    if(!p||!out||cap<VN_PROFILE_BYTES) return VN_INVALID;
    memcpy(out,"VNP1",4);
    for(j=0;j<VN_RULES;++j){k=4+4*j;out[k]=(uint8_t)p->formal[j];out[k+1]=(uint8_t)(p->formal[j]>>8);out[k+2]=(uint8_t)p->casual[j];out[k+3]=(uint8_t)(p->casual[j]>>8);}
    return (int)VN_PROFILE_BYTES;
}
int vn_load(vn_profile *p,const uint8_t *in,size_t len) {
    size_t j,k;
    if(!p||!in||len!=VN_PROFILE_BYTES||memcmp(in,"VNP1",4)) return VN_INVALID;
    for(j=0;j<VN_RULES;++j){k=4+4*j;p->formal[j]=(uint16_t)(in[k]|((uint16_t)in[k+1]<<8));p->casual[j]=(uint16_t)(in[k+2]|((uint16_t)in[k+3]<<8));}
    return 0;
}
/* A rule is preferred only after three examples and >= 75% support. */
static int prefers(uint16_t a,uint16_t b) {return a>=3u && (uint32_t)a>=3u*(uint32_t)b;}
vn_status vn_render(const vn_profile *p,const char *s,char *out,size_t cap,unsigned *edits) {
    size_t i,n,j,k,w=0,r; unsigned count=0; const char *to;
    int protect;
    if(edits)*edits=0;
    if(!out||!cap)return VN_INVALID;
    out[0]=0;
    if(!p||!length(s,&n))return VN_INVALID;
    if(cap>VN_MAX_TEXT+1u)cap=VN_MAX_TEXT+1u;
    protect=protected_text(s,n);
    for(i=0;i<n;) {
        to=0;k=0;
        if(!protect&&subject_before(s,i))for(j=0;j<VN_RULES;++j){
            if(prefers(p->formal[j],p->casual[j])&&(k=match(s,n,i,rules[j].casual))!=0){to=rules[j].formal;break;}
            if(prefers(p->casual[j],p->formal[j])&&(k=match(s,n,i,rules[j].formal))!=0){to=rules[j].casual;break;}
        }
        r=to?strlen(to):1u;
        if(r>=cap-w){out[0]=0;return VN_NOSPACE;}
        if(to){memcpy(out+w,to,r);if(s[i]>='A'&&s[i]<='Z')out[w]=(char)(out[w]-('a'-'A'));i+=k;++count;}
        else out[w]=s[i++];
        w+=r;
    }
    out[w]=0;
    if(edits)*edits=count;
    return count?VN_CHANGED:VN_UNCHANGED;
}
