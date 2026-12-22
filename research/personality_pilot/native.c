#include <math.h>
#include <stdint.h>
static int trit(const uint8_t *p,int i){
    static const int pow3[]={1,3,9,27,81};
    return (p[i/5]/pow3[i%5])%3-1;
}
/* Test harness provides validated dimensions, row-major matrices and buffers. */
void predict(int n,int h,const float *x,const float *b,const float *c,
             const float *scale,const uint8_t *u,const uint8_t *w,float *out){
    for(int i=0;i<n;i++){
        float hidden[h];
        for(int j=0;j<h;j++){
            float a=0;
            for(int k=0;k<10;k++) a+=x[i*10+k]*trit(u,k*h+j);
            hidden[j]=tanhf(b[j]+scale[0]*a);
        }
        for(int j=0;j<7;j++){
            float a=0;
            for(int k=0;k<h;k++) a+=hidden[k]*trit(w,k*7+j);
            out[i*7+j]=c[j]+scale[1]*a;
        }
    }
}
