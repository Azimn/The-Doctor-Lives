/* PH-N02: CPython-compatible integer MT19937 and compact free-fancy recipes. */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#define MT_N 624u
#define MT_M 397u
#define PH_MAX 512u
#define PH_PREFIX 512u
typedef struct { uint32_t w[MT_N], index; } PhRng;
static void init_gen(PhRng *s,uint32_t seed){
    uint32_t i;s->w[0]=seed;
    for(i=1;i<MT_N;i++)s->w[i]=1812433253u*(s->w[i-1]^(s->w[i-1]>>30))+i;
    s->index=MT_N;
}
int ph_rng_seed(PhRng *s,uint64_t seed){
    uint32_t key[2],i=1,j=0,k,n;
    if(!s||seed>INT64_MAX)return -1;
    key[0]=(uint32_t)seed;key[1]=(uint32_t)(seed>>32);n=key[1]?2u:1u;
    init_gen(s,19650218u);
    for(k=MT_N;k;k--){
        s->w[i]=(s->w[i]^((s->w[i-1]^(s->w[i-1]>>30))*1664525u))+key[j]+j;
        i++;j++;if(i>=MT_N){s->w[0]=s->w[MT_N-1];i=1;}if(j>=n)j=0;
    }
    for(k=MT_N-1;k;k--){
        s->w[i]=(s->w[i]^((s->w[i-1]^(s->w[i-1]>>30))*1566083941u))-i;
        i++;if(i>=MT_N){s->w[0]=s->w[MT_N-1];i=1;}
    }
    s->w[0]=0x80000000u;return 0;
}
int ph_rng_restore(PhRng *s,const uint32_t *words,size_t count,uint32_t index){
    uint32_t i,any=0;
    if(!s||!words||count!=MT_N||index>MT_N)return -1;
    for(i=0;i<MT_N;i++)any|=words[i];
    if(!any)return -1;
    memcpy(s->w,words,sizeof s->w);s->index=index;return 0;
}
static uint32_t next32(PhRng *s){
    uint32_t y,i;
    if(s->index>=MT_N){
        for(i=0;i<MT_N;i++){
            y=(s->w[i]&0x80000000u)|(s->w[(i+1)%MT_N]&0x7fffffffu);
            s->w[i]=s->w[(i+MT_M)%MT_N]^(y>>1)^((y&1u)?0x9908b0dfu:0u);
        }
        s->index=0;
    }
    y=s->w[s->index++];y^=y>>11;y^=(y<<7)&0x9d2c5680u;y^=(y<<15)&0xefc60000u;y^=y>>18;return y;
}
int ph_rng_bits(PhRng *s,uint32_t bits,uint32_t *out){
    if(!s||!out||s->index>MT_N||bits>32)return -1;
    *out=bits?next32(s)>>(32u-bits):0u;return 0;
}
int ph_rng_random(PhRng *s,double *out){
    uint32_t a,b;if(!s||!out||s->index>MT_N)return -1;
    a=next32(s)>>5;b=next32(s)>>6;
    *out=(a*67108864.0+b)*(1.0/9007199254740992.0);return 0;
}
static uint32_t below(PhRng *s,uint32_t n){
    uint32_t k=0,v=n,r;while(v){v>>=1;k++;}
    do{r=next32(s)>>(32u-k);}while(r>=n);return r;
}
/* Labels are the donor's _label result with spaces collapsed by the host.
 * Recipes encode ((target*n+source)*4+template); target==source means SOLO.
 * The optional correspondence recipe uses UINT32_MAX. No scene is authored here. */
int ph_recipe_order(PhRng *s,const char *const *labels,uint32_t n,int extra,
                    uint32_t *out,size_t capacity,uint32_t *raw_count){
    static const char *const cross[]={"made of","turning into","speaking in the voice of","shaped like"};
    static const char *const solo[]={"folding into its own shadow","growing downward into the sky","remembering a future it never had","wearing yesterday as a coat"};
    size_t lens[PH_MAX],len,upper;uint32_t *pool,count=0,t,a,k,i,j,tmp,need;
    if(!s||s->index>MT_N||n>PH_MAX||(!labels&&n)||!out||!raw_count||(extra!=0&&extra!=1)||(!n&&extra))return -1;
    for(i=0;i<n;i++){
        const unsigned char *p=(const unsigned char*)labels[i];
        if(!p)return -1;
        for(len=0;p[len];len++){
            unsigned char ch=p[len];
            if(len>=25||!((ch>='A'&&ch<='Z')||(ch>='a'&&ch<='z')||(ch>='0'&&ch<='9')||ch=='-'||ch==' '))return -1;
            if(ch==' '&&(!len||p[len-1]==' '))return -1;
        }
        if(!len||p[len-1]==' ')return -1;
        lens[i]=len;
    }
    upper=(size_t)n*n*4u+(unsigned)extra;
    need=(uint32_t)(upper<PH_PREFIX?upper:PH_PREFIX);
    if(capacity<need)return -1;
    pool=malloc((upper?upper:1)*sizeof(*pool));if(!pool)return -2;
    for(t=0;t<n;t++){
        for(a=0;a<n;a++)if(a!=t)for(k=0;k<4;k++){
            len=4+lens[t]+strlen(cross[k])+lens[a];
            if(len<=72)pool[count++]=(t*n+a)*4u+k;
        }
        for(k=0;k<4;k++){
            len=3+lens[t]+strlen(solo[k]);
            if(len<=72)pool[count++]=(t*n+t)*4u+k;
        }
    }
    if(extra)pool[count++]=UINT32_MAX;
    for(i=count;i>1;i--){j=below(s,i);tmp=pool[i-1];pool[i-1]=pool[j];pool[j]=tmp;}
    need=count<PH_PREFIX?count:PH_PREFIX;
    memcpy(out,pool,(size_t)need*sizeof(*out));*raw_count=count;free(pool);return (int)need;
}
