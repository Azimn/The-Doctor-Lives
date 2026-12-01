/* PH-N01: private computational kernels, never an admission or action authority. */
#include <stdint.h>
#include <stddef.h>
#include <math.h>
#include <limits.h>
#include <stdlib.h>
#include <string.h>
#define TAU 6.283185307179586476925286766559
#define MAX_GRAPH 4096u

typedef struct { double phase[6], pressure, coupling; uint64_t ticks, quiet; } PhField;
static int field_valid(const PhField *s) {
    unsigned i;
    if (!s || !isfinite(s->pressure) || s->pressure<0 || s->pressure>1 ||
        !isfinite(s->coupling) || s->coupling<0 || s->coupling>2 || s->quiet>s->ticks) return 0;
    for(i=0;i<6;i++) if(!isfinite(s->phase[i]) || s->phase[i]<0 || s->phase[i]>=TAU) return 0;
    return 1;
}
/* Match CPython 3.12+ compensated float sum; reference 3.13 is the oracle. */
static double sum6(const double *v) {
    unsigned i; double hi=0,lo=0;
    for(i=0;i<6;i++) { double t=hi+v[i]; lo += fabs(hi)>=fabs(v[i]) ? (hi-t)+v[i] : (v[i]-t)+hi; hi=t; }
    return lo ? hi+lo : hi;
}
static void field_components(const PhField *s,double *c,double *v) {
    unsigned i; for(i=0;i<6;i++) {c[i]=cos(s->phase[i]);v[i]=sin(s->phase[i]);}
}
int ph_step(PhField *s,int quiet,uint32_t steps) {
    uint32_t j; unsigned i; double c[6],v[6],angle,p;
    if(!field_valid(s)||(quiet!=0&&quiet!=1)||steps<1||steps>10000||UINT64_MAX-s->ticks<steps) return -1;
    for(j=0;j<steps;j++) {
        field_components(s,c,v); angle=atan2(sum6(v)/6.,sum6(c)/6.);
        for(i=0;i<6;i++) {p=fmod((s->phase[i]+(.12+i*.017))+s->coupling*sin(angle-s->phase[i]),TAU); if(p<0) p+=TAU; s->phase[i]=p;}
        s->ticks++;
        if(quiet) {s->quiet++;s->pressure=fmax(0.,s->pressure-.025);}
        else {s->quiet=0;s->pressure=fmin(1.,s->pressure+.014);}
    }
    return 0;
}
int ph_snapshot(const PhField *s,double *coherence,int *quiescent) {
    double c[6],v[6]; if(!field_valid(s)||!coherence||!quiescent) return -1;
    field_components(s,c,v); *coherence=hypot(sum6(c),sum6(v))/6.; *quiescent=s->quiet>=3; return 0;
}
/* Caller-owned all-pairs distance cache. CSR indices correspond to sorted original node IDs. */
int ph_distances(uint32_t n,const uint32_t *row,const uint32_t *col,uint32_t edges,uint16_t *out,size_t cells) {
    uint32_t i,j,k,head,tail,cur,next,*queue; uint16_t *d;
    if(!n||n>MAX_GRAPH||!row||!col||!out||cells!=(size_t)n*n||row[0]||row[n]!=edges) return -1;
    for(i=0;i<n;i++) {if(row[i]>row[i+1]||row[i+1]>edges) return -1;
        for(j=row[i];j<row[i+1];j++) if(col[j]>=n||(j>row[i]&&col[j]<=col[j-1])) return -1;}
    /* Donor graph is undirected; reject asymmetric transport. */
    for(i=0;i<n;i++) for(j=row[i];j<row[i+1];j++) {next=col[j];for(k=row[next];k<row[next+1]&&col[k]<i;k++){} if(k==row[next+1]||col[k]!=i) return -1;}
    queue=malloc((size_t)n*sizeof(*queue)); if(!queue) return -2;
    for(i=0;i<n;i++) {d=out+(size_t)i*n;for(j=0;j<n;j++) d[j]=UINT16_MAX;
        head=0;tail=1;queue[0]=i;d[i]=0;
        while(head<tail) {cur=queue[head++];for(j=row[cur];j<row[cur+1];j++) {next=col[j];if(d[next]==UINT16_MAX){d[next]=(uint16_t)(d[cur]+1);queue[tail++]=next;}}}
    }
    free(queue);return 0;
}
int ph_shared(uint32_t n,const uint16_t *d,size_t cells,uint32_t a,uint32_t b,uint32_t *out,size_t cap) {
    uint32_t i;size_t count=0;uint16_t x,y;
    if(!n||n>MAX_GRAPH||!d||cells!=(size_t)n*n||a>=n||b>=n||!out||cap<n) return -1;
    for(i=0;i<n;i++){x=d[(size_t)a*n+i];y=d[(size_t)b*n+i];if(x>=1&&x<=2&&y>=1&&y<=2)out[count++]=i;}
    return (int)count;
}
/* -1 last means no previous nightmare; -1 post means no elevated window.
 * Supplied draws are from original independent seed streams. No RNG or scene generation here. */
int ph_night_branch(int64_t day,const int64_t *scary,size_t count,int64_t last,int enabled,
                    uint32_t cooldown,double damp,double direct,double turn,const double *post_p,
                    double draw_direct,double draw_turn,int *post) {
    size_t i;int ix=-1,ok;double p;
    if(day<0||count>3||(!scary&&count)||last< -1||last>=day||(enabled!=0&&enabled!=1)||!cooldown||cooldown>100000||!post_p||!post) return -1;
    if(!(damp>=0&&damp<=1&&direct>=0&&direct<=1&&turn>=0&&turn<=1&&draw_direct>=0&&draw_direct<1&&draw_turn>=0&&draw_turn<1)) return -1;
    for(i=0;i<3;i++) if(!(post_p[i]>=0&&post_p[i]<=1))return -1;
    for(i=0;i<count;i++){if(scary[i]<0||(i&&scary[i]<=scary[i-1]))return -1;
        if(scary[i]<day&&day-scary[i]<=3)ix=(int)(day-scary[i]-1);}
    *post=ix; if(!enabled||damp==0)return 0;
    ok=last<0 ? (day>=0) : day-last>=cooldown;
    p=(ix<0?direct:post_p[ix])*damp;
    if((ix>=0||ok)&&draw_direct<p)return 1;
    if(ok&&draw_turn<turn*damp)return 2;
    return 0;
}
