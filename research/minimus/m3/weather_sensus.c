/* MINIMUS research: default Affectus dynamics and Sensus candidate kernels. */
#include <stdint.h>
#include <stddef.h>
#include <math.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#define D 4
#define K 8
#define N 624
#define W 8
#define MAX_DRIVER 64
#define MAX_SET 256
#define MAX_CAND 64

#include "weather_sensus.h"
typedef M3WeatherRng RNG;
typedef M3Weather Weather;
typedef M3WeatherDriver Driver;
typedef M3WeatherReceipt Receipt;
static const double weights[K][D]={{-.3,.6,0,0},{.6,0,.4,0},{-.6,.3,0,0},{.5,0,.5,0},{0,.5,0,0},{0,-.4,0,.4},{0,0,-.4,.5},{0,-.2,0,-.5}};
static double clamp(double x,double a,double b){return fmax(a,fmin(b,x));}
static uint32_t word(RNG *r){uint32_t y;unsigned i;if(r->index==N){for(i=0;i<N;i++){y=(r->mt[i]&UINT32_C(0x80000000))|(r->mt[(i+1)%N]&UINT32_C(0x7fffffff));r->mt[i]=r->mt[(i+397)%N]^(y>>1)^((y&1)?UINT32_C(0x9908b0df):0);}r->index=0;}y=r->mt[r->index++];y^=y>>11;y^=(y<<7)&UINT32_C(0x9d2c5680);y^=(y<<15)&UINT32_C(0xefc60000);y^=y>>18;return y;}
static double uniform(RNG *r){uint32_t a=word(r)>>5,b=word(r)>>6;return (a*67108864.0+b)*(1.0/9007199254740992.0);}
static double gaussian(RNG *r){double z,x,g;if(r->cached){r->cached=0;z=r->cache;r->cache=0;return z*.004;}x=uniform(r)*6.283185307179586476925286766559;g=sqrt(-2.0*log(1.0-uniform(r)));z=cos(x)*g;r->cache=sin(x)*g;r->cached=1;return z*.004;}
static double rounded(double x,int n){char b[96];(void)snprintf(b,sizeof b,"%.*f",n,x);return strtod(b,NULL);}
static int valid(const Weather *w){unsigned i,j;uint32_t nz=0;if(!w||w->count>W||w->tick< -1||w->rng.index>N||w->rng.cached<0||w->rng.cached>1||!isfinite(w->rng.cache))return 0;for(i=0;i<N;i++)nz|=w->rng.mt[i];if(!nz)return 0;for(i=0;i<D;i++)if(!isfinite(w->state[i])||fabs(w->state[i])>1)return 0;for(i=0;i<K;i++)if(!isfinite(w->sens[i])||w->sens[i]<0||w->sens[i]>1||!isfinite(w->opp[i]))return 0;for(i=0;i<w->count;i++)for(j=0;j<D;j++)if(!isfinite(w->traj[i][j])||fabs(w->traj[i][j])>1)return 0;return 1;}
int m3_weather_step(Weather *w,int64_t tick,const Driver *drivers,size_t n,Receipt *out){Weather v;Receipt rec[MAX_DRIVER];unsigned i,j,driven=0;double s,e,p;if(!valid(w)||tick<=w->tick||tick<0||n>MAX_DRIVER||(!drivers&&n)||(!out&&n)||w->seq>UINT64_MAX-n)return -1;for(i=0;i<n;i++)if(drivers[i].kind<0||drivers[i].kind>=K||!isfinite(drivers[i].magnitude)||fabs(drivers[i].magnitude)>1)return -1;v=*w;for(i=0;i<n;i++){unsigned k=(unsigned)drivers[i].kind;driven|=1u<<k;s=v.sens[k];e=drivers[i].magnitude*s;p=e*.08;for(j=0;j<D;j++)if(weights[k][j]!=0)v.state[j]+=p*weights[k][j];v.opp[k]+=e*fabs(e)*.025;v.sens[k]*=(1.-.10);v.seq++;rec[i].kind=(int)k;rec[i].magnitude=drivers[i].magnitude;rec[i].sensitivity=rounded(s,6);for(j=0;j<D;j++)rec[i].after[j]=rounded(v.state[j],6);}
for(i=0;i<K;i++){if(!(driven&(1u<<i))){s=v.sens[i];v.sens[i]=s+(1.-s)*.03;}p=v.opp[i]*.08;for(j=0;j<D;j++)if(weights[i][j]!=0)v.state[j]-=p*weights[i][j];v.opp[i]*=(1.-.02);}for(j=0;j<D;j++){s=v.state[j]*(1.-.002);s+=gaussian(&v.rng);if(!isfinite(s))return -1;v.state[j]=clamp(s,-1,1);}if(v.count==W){memmove(v.traj,v.traj+1,(W-1)*sizeof v.traj[0]);v.count--;}memcpy(v.traj[v.count++],v.state,sizeof v.state);v.tick=tick;if(!valid(&v))return -1;*w=v;if(n)memcpy(out,rec,n*sizeof *out);return 0;}
/* FE_TONEAREST/default rounding expected; quarter-level ties to even. */
int m3_weather_read(const Weather *w,double *levels,char *directions,double *mod,double *confidence){unsigned i;double delta,strength=0;if(!valid(w)||!levels||!directions||!mod||!confidence)return -1;for(i=0;i<D;i++){levels[i]=clamp(nearbyint(w->state[i]/.25)*.25,-1,1);if(levels[i]==0)levels[i]=0;delta=w->count<2?0:w->traj[w->count-1][i]-w->traj[0][i];directions[i]=delta>.02?'^':delta<-.02?'v':'~';strength=fmax(strength,fabs(w->state[i]));}mod[0]=rounded(1.+.5*w->state[1],4);mod[1]=rounded(.5*w->state[0]-.3*w->state[3],4);mod[2]=rounded(.5*w->state[0],4);mod[3]=rounded(clamp(1.-.25*w->state[1],.5,1.5),4);*confidence=rounded(fmin(.9,.4+strength),3);return 0;}
/* Sensus: caller interns exact feature pairs into unique nonzero IDs.
 * Candidate order is lexicographic object ID order, not numeric object age. */
static int set_ok(const uint32_t *a,size_t n){size_t i;if(n>MAX_SET||(!a&&n))return 0;for(i=0;i<n;i++)if(!a[i]||(i&&a[i]<=a[i-1]))return 0;return 1;}
int m3_similarity(const uint32_t *a,size_t n,const uint32_t *b,size_t m,double *out){size_t i=0,j=0,c=0;if(!out||!set_ok(a,n)||!set_ok(b,m))return -1;while(i<n&&j<m){if(a[i]==b[j]){c++;i++;j++;}else if(a[i]<b[j])i++;else j++;}*out=n&&m?rounded((double)c/(double)(n+m-c),6):0;return 0;}
/* Select index of matched prior object; -1 new, -2 ambiguous, -3 invalid.
 * Excluded/expired prior entries must be filtered by caller. */
int m3_identity(const double *scores,size_t n,double threshold,double margin){size_t i;int best=-1;double top=0,runner=0;if(n>MAX_CAND||(!scores&&n)||!isfinite(threshold)||threshold<0||threshold>1||!isfinite(margin)||margin<0||margin>1)return -3;for(i=0;i<n;i++){double s=scores[i];if(!isfinite(s)||s<0||s>1)return -3;if(s>top){runner=top;top=s;best=(int)i;}else if(s>runner)runner=s;}if(best<0)return -1;return top>=threshold&&top-runner>=margin?best:-2;}
/* Conflict per attribute. 0 no conflict, 1 uncertain, 2 vetoed. */
int m3_conflict(const uint32_t *values,const int *observed,const double *conf,size_t n,double threshold){size_t i;uint32_t first=0,hard=0;int mixed=0,veto=0;if(n>MAX_SET||(!values&&n)||(!observed&&n)||(!conf&&n)||!isfinite(threshold)||threshold<0||threshold>1)return -1;for(i=0;i<n;i++){if(!values[i]||(observed[i]!=0&&observed[i]!=1)||!isfinite(conf[i])||conf[i]<0||conf[i]>1)return -1;if(!i)first=values[i];else if(first!=values[i])mixed=1;if(observed[i]&&conf[i]>=threshold){if(!hard)hard=values[i];else if(hard!=values[i])veto=1;}}return mixed?(veto?2:1):0;}

int m3_match_features(M3FeatureSet cue, const M3FeatureSet *prior, size_t count,
                      double threshold, double margin) {
    double scores[MAX_CAND];
    if (count > MAX_CAND || (!prior && count) || !set_ok(cue.ids, cue.count))
        return -3;
    for (size_t i = 0; i < count; ++i) {
        if (m3_similarity(cue.ids, cue.count, prior[i].ids, prior[i].count,
                          &scores[i]) != 0)
            return -3;
    }
    return m3_identity(count ? scores : NULL, count, threshold, margin);
}

int m3_match_eligible(M3FeatureSet cue, const M3IdentityRow *rows, size_t count,
                      double threshold, double margin) {
    M3FeatureSet active[MAX_CAND];
    int original[MAX_CAND];
    size_t n = 0;
    if (count > MAX_CAND || (count && !rows)) return -3;
    for (size_t i = 0; i < count; ++i) {
        const M3IdentityRow *row = &rows[i];
        if (!row->object_id || !*row->object_id ||
            (i && strcmp(rows[i-1].object_id, row->object_id) >= 0) ||
            (row->eligible != 0 && row->eligible != 1)) return -3;
        if (!row->eligible) continue;
        original[n] = (int)i;
        active[n++] = row->features;
    }
    int match = m3_match_features(cue, n ? active : NULL, n, threshold, margin);
    return match < 0 ? match : original[match];
}

int m3_match_checked(M3FeatureSet cue, const M3IdentityRow *rows, size_t count,
                     double threshold, double margin, const M3RowEvidence *evidence,
                     double confidence_threshold, int *conflict) {
    if (!conflict || (count && !evidence) || !isfinite(confidence_threshold) ||
        confidence_threshold < 0 || confidence_threshold > 1) return -3;
    int winner = m3_match_eligible(cue, rows, count, threshold, margin);
    if (winner < 0) return winner;
    const M3RowEvidence *row = &evidence[winner];
    if (row->count > MAX_SET || (row->count && !row->groups)) return -3;
    int worst = 0;
    for (size_t i = 0; i < row->count; ++i) {
        const M3AttributeEvidence *group = &row->groups[i];
        int status = m3_conflict(group->values, group->observed, group->confidence,
                                 group->count, confidence_threshold);
        if (status < 0) return -3;
        if (status > worst) worst = status;
    }
    *conflict = worst;
    return worst == 2 ? -4 : winner;
}

int m3_match_by_id(M3FeatureSet cue, const M3IdentityRow *rows, size_t count,
                   double threshold, double margin, const M3ObjectEvidence *records,
                   size_t record_count, double confidence_threshold, int *conflict) {
    M3RowEvidence aligned[MAX_CAND] = {{0}};
    unsigned char bound[MAX_CAND] = {0};
    if (count > MAX_CAND || record_count > count || (count && !rows) ||
        (record_count && !records)) return -3;
    for (size_t i = 0; i < record_count; ++i) {
        const char *id = records[i].object_id;
        if (!id || !*id) return -3;
        size_t j = 0;
        while (j < count && rows[j].object_id && strcmp(rows[j].object_id, id)) ++j;
        if (j == count || !rows[j].object_id || !rows[j].eligible || bound[j]) return -3;
        aligned[j] = records[i].evidence;
        bound[j] = 1;
    }
    for (size_t i = 0; i < count; ++i)
        if (rows[i].eligible && !bound[i]) return -3;
    return m3_match_checked(cue, rows, count, threshold, margin, aligned,
                            confidence_threshold, conflict);
}

int m3_group_observations(const char *object_id, const M3Observation *items,
                          size_t count, M3EvidenceBuffer *buffer, M3ObjectEvidence *out) {
    size_t order[M3_OBSERVATION_LIMIT];
    if (!object_id || !*object_id || !buffer || !out || (count && !items) ||
        count > M3_OBSERVATION_LIMIT || count > MAX_SET) return -3;
    /* Sort indices locally so a bad trailing observation cannot replace
     * part of a previously usable record. Keep repeated observations. */
    for (size_t i = 0; i < count; ++i) {
        const M3Observation *item = &items[i];
        if (!item->attribute || !item->value ||
            (item->observed != 0 && item->observed != 1) ||
            !isfinite(item->confidence) || item->confidence < 0 ||
            item->confidence > 1) return -3;
        size_t j = i;
        while (j && items[order[j-1]].attribute > item->attribute) {
            order[j] = order[j-1];
            --j;
        }
        order[j] = i;
    }
    size_t groups = 0;
    for (size_t i = 0; i < count; ++i) {
        const M3Observation *item = &items[order[i]];
        if (!i || item->attribute != items[order[i-1]].attribute) {
            buffer->groups[groups++] = (M3AttributeEvidence){
                buffer->values+i, buffer->observed+i, buffer->confidence+i, 0
            };
        }
        buffer->values[i] = item->value;
        buffer->observed[i] = item->observed;
        buffer->confidence[i] = item->confidence;
        buffer->groups[groups-1].count++;
    }
    *out = (M3ObjectEvidence){object_id, {groups ? buffer->groups : NULL, groups}};
    return 0;
}
