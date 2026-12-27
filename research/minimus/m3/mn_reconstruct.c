/* MN-N02: native reconstruction of a nonfinal subjective candidate. */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define MN_LIMIT 65536u
typedef struct { const char *id; uint32_t trace,common,cues; double v[7]; } MnInput;
typedef struct { double score,overlap; uint32_t rank,cause,temporal,association; } MnOutput;
typedef struct { uint32_t index,trace; const char *id; double score; } Rank;
typedef struct { double hi,lo; } Sum;
static int unit(double x){return isfinite(x)&&x>=0&&x<=1;}
static double clamp(double x){return fmax(0.,fmin(1.,x));}
static void add(Sum *s,double x){double t=s->hi+x;s->lo+=fabs(s->hi)>=fabs(x)?(s->hi-t)+x:(x-t)+s->hi;s->hi=t;}
static double total(Sum s){return s.lo?s.hi+s.lo:s.hi;}
static int cmp(const void *a,const void *b){const Rank *x=a,*y=b;int c;
    if(x->score!=y->score)return x->score>y->score?-1:1;
    if(x->trace!=y->trace)return x->trace<y->trace?-1:1;
    c=strcmp(x->id,y->id);return c>0?-1:c<0?1:0;
}
/* quality triples: strength,accessibility,familiarity. Cause 0 included,
 * 1 capacity,2 cue mismatch,3 threshold. Temporal/context: 0 low,1 mid,2 high. */
int mn_rank(const MnInput *in,uint32_t n,const double *quality,uint32_t traces,
            uint32_t capacity,double threshold,MnOutput *out,uint32_t *selected,
            uint32_t *count,double *confidence,int *vividness,int *flags){
    uint32_t i,j,k=0;double average,mean,v;Sum q={0,0},m={0,0};Rank *r;
    if(n>MN_LIMIT||!traces||traces>MN_LIMIT||!quality||(!in&&n)||(!out&&n)||(!selected&&n)||!count||!confidence||!vividness||!flags||!unit(threshold))return -1;
    for(i=0;i<traces;i++){for(j=0;j<3;j++)if(!unit(quality[3*i+j]))return -1;add(&q,(quality[3*i]+quality[3*i+1]+quality[3*i+2])/3.);}
    for(i=0;i<n;i++){if(!in[i].id||!*in[i].id||in[i].trace>=traces||in[i].common>in[i].cues)return -1;for(j=0;j<7;j++)if(!unit(in[i].v[j]))return -1;}
    r=malloc((n?n:1)*sizeof(*r));if(!r)return -2;
    for(i=0;i<n;i++){
        const double *x=in[i].v;double o=in[i].cues?(double)in[i].common/in[i].cues:0.;
        double base=.45*x[0]*x[1]+.30*x[2]*x[3]+.15*x[4]*x[5]+.10*o*x[5];
        out[i].score=clamp(base+.35*o);out[i].overlap=o;out[i].temporal=x[6]>=.75?2:x[6]>=.4?1:0;out[i].association=x[5]>=.75?2:x[5]>=.4?1:0;
        r[i]=(Rank){i,in[i].trace,in[i].id,out[i].score};
    }
    qsort(r,n,sizeof(*r),cmp);*flags=0;
    for(i=0;i<n;i++){
        j=r[i].index;out[j].rank=i;
        if(out[j].score>=threshold&&k<capacity){out[j].cause=0;selected[k++]=j;add(&m,out[j].score);if(out[j].temporal==0)*flags|=1;else if(out[j].temporal==1)*flags|=2;if(out[j].association==0)*flags|=4;}
        else out[j].cause=out[j].score>=threshold?1:in[j].cues&&out[j].overlap==0?2:3;
    }
    free(r);average=total(q)/traces;mean=k?total(m)/k:average*.5;
    *confidence=clamp(.6*average+.4*mean);v=clamp(.45*average+.35*mean+.20*fmin(1.,(double)k/(capacity?capacity:1)));
    *vividness=v<.25?0:v<.50?1:v<.78?2:3;*count=k;return 0;
}
/* Host normalizes Unicode whitespace and periods using exact reference semantics.
 * Explicit byte lengths preserve embedded NUL in scene text. */
int mn_scene(const char *const *parts,const size_t *lengths,size_t n,int flags,char *out,size_t cap,size_t *needed){
    static const char *const suffix[]={" The timing feels uncertain."," The timing feels approximate."," Some details feel weakly connected to the surrounding context."};
    size_t i,len=1,nonempty=0,at=0;const char *timing=flags&1?suffix[0]:flags&2?suffix[1]:NULL;
    if(n>MN_LIMIT*2u||(!parts&&n)||(!lengths&&n)||flags<0||flags>7||!needed)return -1;
    for(i=0;i<n;i++){if(lengths[i]&&!parts[i])return -1;if(lengths[i]){if(lengths[i]>SIZE_MAX-len-2)return -1;len+=lengths[i]+(nonempty?2:0);nonempty++;}}
    if(len>SIZE_MAX-100)return -1;
    if(timing)len+=strlen(timing);
    if(flags&4)len+=strlen(suffix[2]);
    *needed=len;
    if(!out||cap<len)return -2;
    nonempty=0;
    for(i=0;i<n;i++)if(lengths[i]){if(nonempty++){memcpy(out+at,". ",2);at+=2;}memcpy(out+at,parts[i],lengths[i]);at+=lengths[i];}
    out[at++]='.';if(timing){size_t z=strlen(timing);memcpy(out+at,timing,z);at+=z;}if(flags&4){size_t z=strlen(suffix[2]);memcpy(out+at,suffix[2],z);at+=z;}
    return at==len?0:-1;
}
