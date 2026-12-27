/* Diagnostic Linux i386 adapter, not production libc. One caller, bounded buffers. */
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#define CAP 65536u
static unsigned char input[CAP];
#ifndef LEGACY_HOST_SMOKE
static unsigned char heap[CAP];
static int occupied;
void *malloc(size_t n){if(occupied||n>CAP)return 0;occupied=1;return heap;}
void free(void *p){if(p==heap)occupied=0;}
void *memcpy(void *d,const void *s,size_t n){unsigned char *x=d;const unsigned char *y=s;while(n--)*x++=*y++;return d;}
void *memset(void *d,int c,size_t n){unsigned char *x=d;while(n--)*x++=(unsigned char)c;return d;}
float sqrtf(float x){float y;__asm__ volatile("fsqrt":"=t"(y):"0"(x));return y;}
static int syscall3(int nr,int fd,void *p,size_t n){int r;__asm__ volatile("int $0x80":"=a"(r):"0"(nr),"b"(fd),"c"(p),"d"(n):"memory");return r;}
#else
#include <unistd.h>
#include <errno.h>
static int syscall3(int nr,int fd,void *p,size_t n){ssize_t r=nr==3?read(fd,p,n):write(fd,p,n);return r<0?-errno:(int)r;}
#endif
static int io(int nr,int fd,void *p,size_t n){unsigned char *q=p;size_t total=0;while(total<n){int r=syscall3(nr,fd,q+total,n-total);if(r==-4)continue;if(r<=0)return total==0&&r==0?0:-1;total+=(size_t)r;}return 1;}
#ifndef LEGACY_HOST_SMOKE
static void quit(int code){__asm__ volatile("int $0x80"::"a"(1),"b"(code):"memory");__builtin_unreachable();}
#else
static void quit(int code){_exit(code);}
#endif
int minimus_hash8(const unsigned char*,size_t,uint64_t*);
int minimus_encode(const unsigned char*,size_t,const double*,int,float*);
#ifdef LEGACY_HOST_SMOKE
int main(void){
#else
void _start(void){
#endif
    uint32_t h[5];double scalars[12];float out[534];uint64_t hash;int rc,r;
    if(sizeof(float)!=4||sizeof(double)!=8)quit(2);
#ifndef LEGACY_HOST_SMOKE
    if(sizeof(void*)!=4)quit(2);
#endif
    for(;;){
        r=io(3,0,h,sizeof h);if(!r)quit(0);if(r<0||h[1]>CAP||h[2]>1||h[3]>1||h[0]>1)quit(2);
        if(h[2]&&h[1]&&io(3,0,input,h[1])!=1)quit(2);
        if(h[0]==0){
            hash=0;rc=minimus_hash8(h[2]?input:0,h[1],&hash);
            if(io(4,1,&rc,4)!=1||io(4,1,&hash,8)!=1)quit(2);
        }else{
            if(h[3]&&io(3,0,scalars,sizeof scalars)!=1)quit(2);
            if(io(3,0,out,sizeof out)!=1)quit(2);
            rc=minimus_encode(h[2]?input:0,h[1],h[3]?scalars:0,(int32_t)h[4],out);
            if(io(4,1,&rc,4)!=1||io(4,1,out,sizeof out)!=1)quit(2);
        }
    }
}
