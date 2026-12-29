/* MIN-001: certified legacy_v04 replay, optional native durable envelope. */
#ifndef _WIN32
#define _POSIX_C_SOURCE 200809L
#endif
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <float.h>
#include <time.h>
#ifndef _WIN32
#include <unistd.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/stat.h>
#endif

int minimus_encode(const unsigned char *,size_t,const double *,int,float *);

enum { N=4096, D=534, A=10, WMAX=N*32, IMAX=N*10+720 };
typedef struct {
    uint32_t nw, ni;
    uint64_t tick;
    uint32_t wr[N+1], wc[WMAX], ir[N+1], ic[IMAX];
    unsigned char exc[N];
    float w[WMAX], in[IMAX], elig[WMAX], v[N], rate[N], bias[N], mw[A*N], mb[A];
} State;
static State s;
static float x[D], f[N];
static double p[A];
static const unsigned char magic[8]={'M','I','N','A','0','0','0','1'};
static int readn(FILE *fp, void *v, size_t n) { return fread(v,1,n,fp)==n; }
static int writen(FILE *fp,const void *v,size_t n) { return fwrite(v,1,n,fp)==n; }
static int finite_array(const float *v,size_t n) {
    size_t i; for(i=0;i<n;i++) if(!isfinite(v[i])) return 0; return 1;
}
static int csr(const uint32_t *r,const uint32_t *col,uint32_t count,uint32_t dim) {
    uint32_t i,j;
    if(r[0]!=0 || r[N]!=count) return 0;
    for(i=0;i<N;i++) {
        if(r[i]>r[i+1] || r[i+1]>count) return 0;
        for(j=r[i];j<r[i+1];j++)
            if(col[j]>=dim || (j>r[i] && col[j]<=col[j-1])) return 0;
    }
    return 1;
}
static int valid(void) {
    uint32_t i;
    if(!s.nw || s.nw>WMAX || !s.ni || s.ni>IMAX ||
       !csr(s.wr,s.wc,s.nw,N) || !csr(s.ir,s.ic,s.ni,D)) return 0;
    for(i=0;i<N;i++) if(s.exc[i]>1 || s.rate[i]<0 || s.rate[i]>1) return 0;
    for(i=0;i<s.nw;i++) if(fabsf(s.w[i])>.75f ||
        (s.exc[s.wc[i]] ? s.w[i]<0 : s.w[i]>0)) return 0;
    return finite_array(s.w,s.nw)&&finite_array(s.in,s.ni)&&
      finite_array(s.elig,s.nw)&&finite_array(s.v,N)&&finite_array(s.rate,N)&&
      finite_array(s.bias,N)&&finite_array(s.mw,A*N)&&finite_array(s.mb,A);
}
#define IO_FIELDS(OP) (OP(fp,s.wr,sizeof s.wr)&&OP(fp,s.wc,4*s.nw)&& \
 OP(fp,s.ir,sizeof s.ir)&&OP(fp,s.ic,4*s.ni)&&OP(fp,s.exc,sizeof s.exc)&& \
 OP(fp,s.w,4*s.nw)&&OP(fp,s.in,4*s.ni)&&OP(fp,s.elig,4*s.nw)&& \
 OP(fp,s.v,sizeof s.v)&&OP(fp,s.rate,sizeof s.rate)&&OP(fp,s.bias,sizeof s.bias)&& \
 OP(fp,s.mw,sizeof s.mw)&&OP(fp,s.mb,sizeof s.mb))
#include "durable.h"
static float clip(float a,float lo,float hi) { return a<lo?lo:(a>hi?hi:a); }
static float dot(const float *a,const float *b,uint32_t n) {
    float sum=0; uint32_t i;
    for(i=0;i<n;i++) sum+=a[i]*b[i];
    return sum;
}
static void scores(void) {
    int i,j; float norm; double max=-DBL_MAX,sum=0;
    for(i=0;i<N;i++) f[i]=s.rate[i]-.08f;
    norm=sqrtf(dot(f,f,N));
    if(norm>1e-8f) for(i=0;i<N;i++) f[i]/=norm;
    for(j=0;j<A;j++) {
        float logit=dot(s.mw+j*N,f,N)+s.mb[j];
        p[j]=(double)logit; if(p[j]>max) max=p[j];
    }
    for(j=0;j<A;j++) { p[j]=exp((p[j]-max)/.3); sum+=p[j]; }
    for(j=0;j<A;j++) p[j]/=sum;
}
static void step(float reward,int learn) {
    uint32_t i,j; float mean=0,global;
    for(i=0;i<N;i++) mean+=s.rate[i];
    global=(float)(1.7*fmax((double)(mean/N)-.08,0.0));
    for(i=0;i<N;i++) {
        float syn=0,ext=0,z;
        for(j=s.wr[i];j<s.wr[i+1];j++) syn+=s.w[j]*s.rate[s.wc[j]];
        for(j=s.ir[i];j<s.ir[i+1];j++) ext+=s.in[j]*x[s.ic[j]];
        s.v[i]+=(float)(1.0/12.0)*((-s.v[i]+(syn+ext))+s.bias[i]-global);
        z=clip(s.v[i],-10,10);
        f[i]=1.0f/(1.0f+expf(-z));
    }
    memcpy(s.rate,f,sizeof f);
    s.tick++;
    if(learn && s.tick%8==0) {
        float rl=(float)(.0012*(double)reward);
        for(i=0;i<N;i++) {
            float post=s.rate[i]-.08f;
            for(j=s.wr[i];j<s.wr[i+1];j++) {
                float corr=(s.rate[s.wc[j]]-.08f)*post;
                float delta;
                s.elig[j]=s.elig[j]*.92f+corr;
                delta=(.00035f*corr+rl*s.elig[j])-2e-5f*s.w[j];
                s.w[j]+=delta;
                s.w[j]=s.exc[s.wc[j]]?clip(s.w[j],0,.75f):clip(s.w[j],-.75f,0);
            }
            s.bias[i]+=8e-5f*(.08f-s.rate[i]);
        }
    }
    scores();
}
static void reinforce(int action,float strength) {
    int j,i;
    if(action<0) return;
    for(j=0;j<A;j++) {
        float err=((j==action?1.0f:0.0f)-(float)p[j])*clip(strength,-1,1);
        for(i=0;i<N;i++) {
            size_t k=(size_t)j*N+i;
            s.mw[k]*=(float)(1.0-2e-5);
            s.mw[k]+=.025f*(err*f[i]);
        }
        s.mb[j]+=.0025f*err;
    }
    scores();
}
static int trace(FILE *fp) {
    return writen(fp,&s.tick,8)&&writen(fp,s.v,sizeof s.v)&&
      writen(fp,s.rate,sizeof s.rate)&&writen(fp,s.bias,sizeof s.bias)&&
      writen(fp,s.w,4*s.nw)&&writen(fp,s.elig,4*s.nw)&&
      writen(fp,s.mw,sizeof s.mw)&&writen(fp,s.mb,sizeof s.mb)&&
      writen(fp,p,sizeof p);
}
/* Text stream: MINT0001, count, then length-prefixed UTF-8 and scalar doubles.
 * Verify length against the actual file before allocating. No silent truncation. */
static int read_text(FILE *fp) {
    uint32_t n; unsigned char *raw; double scalars[12]; long at,end; int ok;
    if(!readn(fp,&n,4)) return 0;
    at=ftell(fp); if(at<0 || fseek(fp,0,SEEK_END)!=0) return 0;
    end=ftell(fp); if(end<at || (uint64_t)(end-at)<(uint64_t)n+sizeof scalars+16 ||
       fseek(fp,at,SEEK_SET)!=0) return 0;
    raw=malloc(n?n:1); if(!raw) return 0;
    ok=readn(fp,raw,n)&&readn(fp,scalars,sizeof scalars)&&
       minimus_encode(raw,n,scalars,-1,x)==0;
    free(raw);return ok;
}
#ifndef _WIN32
/* Raw replay may reuse ordinary outputs, but must preserve both inputs. */
static int raw_paths_safe(char **argv) {
    int i, last = strcmp(argv[4], "none") ? 4 : 3;
    struct stat st;
    for (i = 3; i <= last; ++i) {
        if (alias(argv[i], argv[1]) || alias(argv[i], argv[2])) return 0;
        /* A dangling symlink can name the other, as yet absent output. */
        if (lstat(argv[i], &st) == 0) {
            if (!S_ISREG(st.st_mode)) return 0;
        } else if (errno != ENOENT) return 0;
    }
    return last == 3 || !alias(argv[3], argv[4]);
}
#endif

int main(int argc,char **argv) {
    FILE *ops,*out=NULL; uint32_t count,i,endian=1; float reward,strength;
    int32_t learn,action; clock_t start; double elapsed=0;
    int text_mode=argc==6 && !strcmp(argv[5],"--text"); unsigned char tm[8];
    if((argc!=5 && !text_mode) || sizeof(float)!=4 || sizeof(double)!=8 || FLT_RADIX!=2 ||
       *(unsigned char*)&endian!=1) {
        fprintf(stderr,"usage: minimus input.bin ops.bin output.bin trace.bin|none [--text]\n"); return 2;
    }
    if(!load(argv[1])) { fprintf(stderr,"invalid checkpoint\n"); return 2; }
#ifndef _WIN32
    if (!durable && !raw_paths_safe(argv)) {
        fprintf(stderr, "unsafe raw replay paths\n");
        return 2;
    }
#endif
    if(durable&&!paths_safe(argv)) { fprintf(stderr,"unsafe checkpoint/operation/trace paths\n"); return 2; }
    /* Raw replay must remain restorable by the signed NPZ clock too. */
    if(s.tick>(uint64_t)INT64_MAX) return 2;
    ops=fopen(argv[2],"rb");
    if(!ops || (text_mode && (!readn(ops,tm,8)||memcmp(tm,"MINT0001",8))) || !readn(ops,&count,4) || count>10000000u || (uint64_t)INT64_MAX-s.tick<count) {
        if(ops) fclose(ops);
        return 2;
    }
    if(strcmp(argv[4],"none")) { out=fopen(argv[4],"wb"); if(!out) return 2; }
    for(i=0;i<count;i++) {
        if(!(text_mode?read_text(ops):readn(ops,x,sizeof x))||!readn(ops,&reward,4)||!readn(ops,&learn,4)||
           !readn(ops,&action,4)||!readn(ops,&strength,4)||!finite_array(x,D)||
           !isfinite(reward)||fabsf(reward)>1||!isfinite(strength)||
           (learn!=0&&learn!=1)||action< -1||action>=A) {
            fprintf(stderr,"invalid operation %u\n",i); return 2;
        }
        start=clock(); step(reward,learn); elapsed+=(double)(clock()-start)/CLOCKS_PER_SEC;
        if(out&&!trace(out)) return 2;
        start=clock(); reinforce(action,strength); elapsed+=(double)(clock()-start)/CLOCKS_PER_SEC;
        if(out&&!trace(out)) return 2;
    }
    if(fgetc(ops)!=EOF || ferror(ops) || fclose(ops)!=0 || !valid()) return 2;
    if(out&&fclose(out)!=0) return 2;
    if(!save(argv[3])) return 2;
    printf("ticks=%u cpu_seconds=%.9f state_bytes=%zu\n",count,elapsed,sizeof s);
    return 0;
}
