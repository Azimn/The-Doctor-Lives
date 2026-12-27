/* Research-only sequential adapter; original Python host retains NPZ authority. */
#define main minimus_cli_main
#include "minimus.c"
#undef main
int bridge_call(const char *input,const char *output,int op,const unsigned char *text,size_t length,const double *scalars,float value,int flag,double *result){
    uint32_t endian=1;
    if(sizeof(float)!=4||sizeof(double)!=8||FLT_RADIX!=2||*(unsigned char*)&endian!=1||!load(input)||durable)return 0;
    if(op==1){
        if(s.tick>=INT64_MAX||!isfinite(value)||fabsf(value)>1||(flag!=0&&flag!=1)||minimus_encode(text,length,scalars,-1,x)!=0||!finite_array(x,D))return 0;
        step(value,flag);
    }else if(op==2){
        if(flag<0||flag>=A||!isfinite(value))return 0;
        scores();reinforce(flag,value);
    }else if(op==3)scores();else return 0;
    if(!valid()||(op!=3&&!save(output)))return 0;
    memcpy(result,p,sizeof p);return 1;
}
