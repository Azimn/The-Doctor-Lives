#define main minima_main
#include "donors/minima.c"
#undef main
#pragma GCC diagnostic ignored "-Wreturn-type"
#define main repay_main
#include "donors/repay_min.c"
#undef main

size_t payload(void){return sizeof(State);}
void fact(void *image,char *input,char *output){
    State state;
    memcpy(&state,image,sizeof state);
    turn(&state,3,roles,input,output);
    memcpy(image,&state,sizeof state);
}
int last(unsigned char *image,unsigned i,int event){
    if(event)put(image,i,1,event==DEFAULT);
    return !bits(image,i,1);
}
