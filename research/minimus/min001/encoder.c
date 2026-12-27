/* MIN-001 B1: certified ExperienceEncoder semantics for valid UTF-8. */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#define BINS 512
#define SCALARS 12
#define ACTIONS 10
#define DIM (BINS+SCALARS+ACTIONS)

typedef struct {
    uint64_t h[8], lo, hi;
    unsigned char block[128];
    size_t used;
} Blake;
static const uint64_t iv[8]={
    UINT64_C(0x6a09e667f3bcc908),UINT64_C(0xbb67ae8584caa73b),
    UINT64_C(0x3c6ef372fe94f82b),UINT64_C(0xa54ff53a5f1d36f1),
    UINT64_C(0x510e527fade682d1),UINT64_C(0x9b05688c2b3e6c1f),
    UINT64_C(0x1f83d9abfb41bd6b),UINT64_C(0x5be0cd19137e2179)
};
static const unsigned char sigma[10][16]={
    {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15},
    {14,10,4,8,9,15,13,6,1,12,0,2,11,7,5,3},
    {11,8,12,0,5,2,15,13,10,14,3,6,7,1,9,4},
    {7,9,3,1,13,12,11,14,2,6,5,10,4,0,15,8},
    {9,0,5,7,2,4,10,15,14,1,11,12,6,8,3,13},
    {2,12,6,10,0,11,8,3,4,13,7,5,15,14,1,9},
    {12,5,1,15,14,13,4,10,0,7,6,3,9,2,8,11},
    {13,11,7,14,12,1,3,9,5,0,15,4,8,6,2,10},
    {6,15,14,9,11,3,0,8,12,2,13,7,1,4,10,5},
    {10,2,8,4,7,6,1,5,15,11,9,14,3,12,13,0}
};
static uint64_t rotr(uint64_t x,unsigned n){return (x>>n)|(x<<(64-n));}
static uint64_t le64(const unsigned char *p){
    uint64_t x=0; unsigned i;
    for(i=0;i<8;i++) x|=(uint64_t)p[i]<<(8*i);
    return x;
}
static void mix(uint64_t *v,unsigned a,unsigned b,unsigned c,unsigned d,uint64_t x,uint64_t y){
    v[a]+=v[b]+x;v[d]=rotr(v[d]^v[a],32);
    v[c]+=v[d];v[b]=rotr(v[b]^v[c],24);
    v[a]+=v[b]+y;v[d]=rotr(v[d]^v[a],16);
    v[c]+=v[d];v[b]=rotr(v[b]^v[c],63);
}
static void compress(Blake *s,int final){
    uint64_t m[16],v[16],old=s->lo; unsigned i,r;
    s->lo+=(uint64_t)s->used;if(s->lo<old)s->hi++;
    for(i=0;i<16;i++)m[i]=le64(s->block+8*i);
    for(i=0;i<8;i++){v[i]=s->h[i];v[i+8]=iv[i];}
    v[12]^=s->lo;v[13]^=s->hi;if(final)v[14]=~v[14];
    for(r=0;r<12;r++){
        const unsigned char *p=sigma[r%10];
        mix(v,0,4,8,12,m[p[0]],m[p[1]]);mix(v,1,5,9,13,m[p[2]],m[p[3]]);
        mix(v,2,6,10,14,m[p[4]],m[p[5]]);mix(v,3,7,11,15,m[p[6]],m[p[7]]);
        mix(v,0,5,10,15,m[p[8]],m[p[9]]);mix(v,1,6,11,12,m[p[10]],m[p[11]]);
        mix(v,2,7,8,13,m[p[12]],m[p[13]]);mix(v,3,4,9,14,m[p[14]],m[p[15]]);
    }
    for(i=0;i<8;i++)s->h[i]^=v[i]^v[i+8];
}
static void init(Blake *s){
    memset(s,0,sizeof *s);memcpy(s->h,iv,sizeof iv);
    s->h[0]^=UINT64_C(0x01010008); /* fanout=1, depth=1, digest length=8 */
}
static void update(Blake *s,const unsigned char *p,size_t n){
    while(n){
        size_t take;
        if(s->used==128){compress(s,0);s->used=0;}
        take=128-s->used;if(take>n)take=n;
        memcpy(s->block+s->used,p,take);s->used+=take;p+=take;n-=take;
    }
}
static uint64_t finish(Blake *s){
    memset(s->block+s->used,0,128-s->used);compress(s,1);return s->h[0];
}
/* Return 0 on success; output unchanged on invalid input. */
int minimus_hash8(const unsigned char *p,size_t n,uint64_t *out){
    Blake s;if(!out||(!p&&n))return -1;
    init(&s);update(&s,p,n);*out=finish(&s);return 0;
}
static int next_utf8(const unsigned char *p,size_t n,size_t *pos,uint32_t *cp){
    uint32_t x,min; unsigned char a=p[(*pos)++];unsigned k,i;
    if(a<0x80){*cp=a;return 1;}
    if(a>=0xc2&&a<=0xdf){x=a&31;k=1;min=0x80;}
    else if(a>=0xe0&&a<=0xef){x=a&15;k=2;min=0x800;}
    else if(a>=0xf0&&a<=0xf4){x=a&7;k=3;min=0x10000;}
    else return 0;
    if(n-*pos<k)return 0;
    for(i=0;i<k;i++){
        a=p[(*pos)++];if((a&0xc0)!=0x80)return 0;x=(x<<6)|(a&63);
    }
    if(x<min||x>0x10ffff||(x>=0xd800&&x<=0xdfff))return 0;
    *cp=x;return 1;
}
static int token(uint32_t c){return (c>='a'&&c<='z')||(c>='0'&&c<='9')||c=='\'';}
static void bin(float *x,uint64_t h){x[h%512]+=(h&(UINT64_C(1)<<8))?1.0f:-1.0f;}
/* scalars in SCALAR_KEYS order; NULL means all zero; action -1 means absent.
 * Validates the entire request before publishing any output. */
int minimus_encode(const unsigned char *text,size_t n,const double *scalars,int action,float *out){
    unsigned char *ascii;size_t i=0,j=0,k,begin,prev=0,plen=0;
    uint32_t c;float x[DIM]={0},norm=0;unsigned pass;Blake s;
    if(!out||(!text&&n)||action < -1||action>=ACTIONS||n==SIZE_MAX)return -1;
    for(k=0;k<SCALARS;k++){
        double v=scalars?scalars[k]:0;
        if(!isfinite(v))return -1;
        x[BINS+k]=(float)(v < -1 ? -1 : v > 1 ? 1 : v);
    }
    ascii=malloc(n?n:1);if(!ascii)return -2;
    while(i<n){
        if(!next_utf8(text,n,&i,&c)){free(ascii);return -1;}
        if(c>='A'&&c<='Z')c+=32;
        if(c==0x130){ascii[j++]='i';ascii[j++]=0;continue;}
        if(c==0x212a)c='k';
        ascii[j++]=token(c)?(unsigned char)c:0;
    }
    for(pass=0;pass<2;pass++){
        i=0;plen=0;
        while(i<j){
            while(i<j&&!ascii[i])i++;
            begin=i;while(i<j&&ascii[i])i++;
            if(i==begin)break;
            if(!pass||plen){
                init(&s);
                if(pass){update(&s,ascii+prev,plen);update(&s,(const unsigned char*)"::",2);}
                update(&s,ascii+begin,i-begin);bin(x,finish(&s));
            }
            prev=begin;plen=i-begin;
        }
    }
    free(ascii);
    for(k=0;k<BINS;k++)norm+=x[k]*x[k];
    norm=sqrtf(norm);if(norm>1e-8f)for(k=0;k<BINS;k++)x[k]/=norm;
    if(action>=0)x[BINS+SCALARS+action]=1;
    memcpy(out,x,sizeof x);return 0;
}
