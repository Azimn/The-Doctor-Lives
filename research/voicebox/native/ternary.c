#include "ternary.h"
#include <limits.h>
size_t vb_tbytes(size_t n) { return n/5u + (n%5u != 0u); }
int vb_tpack(const int8_t *w, size_t n, uint8_t *out, size_t cap) {
    size_t i,j,k=0; unsigned byte,place;
    if (!w || !out || !n || cap<vb_tbytes(n)) return -1;
    for(i=0;i<n;++i) if(w[i]<-1 || w[i]>1) return -1;
    for(i=0;i<n;) {
        byte=0; place=1;
        for(j=0;j<5 && i<n;++j,++i) {
            byte+=(w[i]<0?2u:(unsigned)w[i])*place; place*=3u;
        }
        out[k++]=(uint8_t)byte;
    }
    return 0;
}
int vb_tdot(const uint8_t *w, size_t len, const int8_t *x, size_t n, int32_t *out) {
    size_t i=0,j,k; unsigned byte,trit; int32_t sum=0;
    if(!w || !x || !out || !n || n>(size_t)(INT32_MAX/128) || len!=vb_tbytes(n)) return -1;
    for(k=0;k<len;++k) {
        byte=w[k]; if(byte>=243u) return -1;
        for(j=0;j<5 && i<n;++j,++i) {
            trit=byte%3u; byte/=3u;
            if(trit==1u) sum+=(int32_t)x[i];
            else if(trit==2u) sum-=(int32_t)x[i];
        }
        if(byte) return -1;
    }
    *out=sum; return 0;
}
