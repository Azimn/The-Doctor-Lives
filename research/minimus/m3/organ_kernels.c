/* Research candidates only: no receipt, memory, or motor authorization. */
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <math.h>

/* Corpus: exact verified-scene fatigue grammar; caller validates source. */
int m3_fatigue(const char *const *lines, size_t n, int complete, double felt, double *actual, double *next) {
    size_t i; int band=complete?1:0; double target;
    if (!actual || !next || (!lines && n) || !isfinite(felt) || (complete!=0 && complete!=1)) return -1;
    for (i=0;i<n;i++) {
        if (!lines[i]) return -1;
        if (!strcmp(lines[i],"I feel worn out and find it hard to concentrate.")) band=3;
        else if (band<2 && !strcmp(lines[i],"I am getting tired.")) band=2;
    }
    if (!band) return 0;
    target=band==3?.82:band==2?.55:.23;
    *actual=target; *next=fmax(.05,fmin(.95,felt+.65*(target-felt)));
    return band;
}

/* Telos route helper: sorted room IDs, adjacency only from admitted views.
 * 0 bedchamber, 1 garden, 2 kitchen, 3 laboratory, 4 library. */
int m3_first_step(const uint32_t *edges, int start, int target) {
    int q[5],first[5],head=0,tail=0,i,u; uint32_t seen;
    if (!edges || start<0 || start>=5 || target<0 || target>=5) return -2;
    for(i=0;i<5;i++) if(edges[i]&~UINT32_C(31)) return -2;
    if(start==target) return -1;
    seen=UINT32_C(1)<<start; q[tail]=start; first[tail++]=-1;
    while(head<tail){u=q[head];for(i=0;i<5;i++){
        uint32_t bit=UINT32_C(1)<<i; int step;
        if(!(edges[u]&bit)||(seen&bit))continue;
        step=first[head]<0?i:first[head]; if(i==target)return step;
        seen|=bit;q[tail]=i;first[tail++]=step;
    }head++;}
    return -1;
}

/* Sensus line classifier: stable enum; original line remains caller-owned. */
int m3_line_kind(const char *s) {
    if(!s)return -1;
    if(!strcmp(s,"I am painfully hungry.")||!strcmp(s,"I could do with something to eat."))return 0;
    if(!strcmp(s,"I feel worn out and find it hard to concentrate.")||!strcmp(s,"I am getting tired."))return 1;
    if(!strcmp(s,"I feel uncomfortable."))return 2;
    if(!strcmp(s,"I find the solitude wearing."))return 3;
    if(!strcmp(s,"I long for something to occupy my mind."))return 4;
    if(!strncmp(s,"I am in my ",11))return 5;
    if(!strncmp(s,"I can make my way to my ",24))return 6;
    if(!strncmp(s,"I can see ",10)||!strncmp(s,"I see ",6))return 7;
    if(!strncmp(s,"I heard ",8))return 8;
    return 9;
}

/* Mnemosyne: dream accessibility, not deletion or authorization.
 * Nonnegative canonical ticks/rehearsals, -1 absent last tick. */
int m3_dream_strength(int dream, int64_t created, int64_t now, int64_t rehearsals, int64_t last, double salience, double *strength, double *access) {
    int64_t anchor; double half,peak,s;
    if(!strength||!access||(dream!=0&&dream!=1)||created<0||now<0||rehearsals<0||last< -1||!isfinite(salience))return -1;
    if(!dream){*strength=*access=1.;return 0;}
    if(now<created)now=created;
    anchor=created;
    if(last>=0&&rehearsals){anchor=last<created?created:last; if(anchor>now)anchor=now;}
    salience=fmax(0.,fmin(1.,salience));
    half=fmin(64.,8.+16.*salience+8.*log2(1.+(double)rehearsals));
    peak=.75+.25*pow(2.,-(double)(anchor-created)/half);
    s=peak*pow(2.,-(double)(now-anchor)/half);
    *strength=s;*access=s>=.125?s:0.;return 0;
}
