#include "reply_turn_guard.h"
#include "dialogue_moves.h"
#include <string.h>

static int boundary(unsigned char c){
    return !(c>=128 || (c>='a'&&c<='z') || (c>='A'&&c<='Z') || (c>='0'&&c<='9') || c=='_');
}
static int match(const char *s,size_t n,const char *p){
    size_t i=0;
    for(;p[i];++i){
        unsigned char c;
        if(i>=n)return 0;
        c=(unsigned char)s[i];
        if(c>='A'&&c<='Z')c=(unsigned char)(c+32);
        if(c!=(unsigned char)p[i])return 0;
    }
    return i==n || boundary((unsigned char)s[i]);
}
static size_t spaces(const char *s,size_t n,size_t p){
    while(p<n&&(s[p]==' '||s[p]=='\n'||s[p]=='\t'||s[p]=='\r'))++p;
    return p;
}
static int revision(const char *s,size_t n){
    static const char *const flags[]={"actually","rather","correction","on second thought","i take that back","i mean","no,"};
    size_t j;
    for(j=0;j<sizeof flags/sizeof *flags;++j)if(match(s,n,flags[j]))return 1;
    return 0;
}
static int uncertainty(const char *s,size_t n){
    static const char *const flags[]={"maybe","perhaps","probably","possibly","might","could","guess",
        "not","never","no","said","says","reportedly","can't","couldn't","didn't","wasn't",
        "can’t","couldn’t","didn’t","wasn’t","i think","i suppose","i believe"};
    size_t i,j;
    for(i=0;i<n;++i)if(!i||boundary((unsigned char)s[i-1]))
        for(j=0;j<sizeof flags/sizeof *flags;++j)if(match(s+i,n-i,flags[j]))return 1;
    return 0;
}
Rtg rtg_location(const RtgAnchor *a,const char *s,size_t n){
    MdMove moves[MD_MAX_MOVES];
    size_t j,first;
    int count;
    if(!a||!a->current||!a->acknowledged||!a->visitor||!*a->visitor||
       !a->recipient||strcmp(a->visitor,a->recipient)||!a->delivered_question_event||!*a->delivered_question_event)
        return RTG_NO_ANCHOR;
    count=md_segment(s,n,moves);
    if(count<1)return RTG_OUTSIDE;
    for(j=0;j<(size_t)count;++j)
        if(moves[j].flags&(MD_QUESTION|MD_QUOTED))return RTG_OUTSIDE;
    for(j=1;j<(size_t)count;++j)
        if(revision(s+moves[j].offset,moves[j].length))return RTG_REVISION;
    for(j=0;j<n;++j)if(s[j]==','){
        size_t p=spaces(s,n,j+1);
        if(p<n&&revision(s+p,n-p))return RTG_REVISION;
    }
    first=spaces(s,n,0);
    /* Explicit first-clause No, marks correction, not negated evidence. */
    if(n-first>=3&&(s[first]=='N'||s[first]=='n')&&(s[first+1]=='o'||s[first+1]=='O')&&s[first+2]==',')
        first+=3;
    if(uncertainty(s+first,n-first))return RTG_UNCERTAIN;
    return RTG_PASS;
}
