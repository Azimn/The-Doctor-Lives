/* Independent neural operations; same legacy numerical engine and envelope. */
#define main minimus_combined_main
#include "minimus.c"
#undef main

static int event_text(FILE *fp) {
    uint32_t n; unsigned char *raw; double scalars[12]; long at,end; int ok;
    if(!readn(fp,&n,4))return 0;
    at=ftell(fp);if(at<0||fseek(fp,0,SEEK_END)!=0)return 0;
    end=ftell(fp);if(end<at||(uint64_t)(end-at)<(uint64_t)n+sizeof scalars+8||fseek(fp,at,SEEK_SET)!=0)return 0;
    raw=malloc(n?n:1);if(!raw)return 0;
    ok=readn(fp,raw,n)&&readn(fp,scalars,sizeof scalars)&&minimus_encode(raw,n,scalars,-1,x)==0;
    free(raw);return ok;
}
int main(int argc,char **argv) {
    FILE *ops=NULL,*out=NULL;uint32_t count,i,opcode,endian=1;
    unsigned char m[8];float value;int32_t flag;int ok=0;
    if(argc!=5||sizeof(float)!=4||sizeof(double)!=8||FLT_RADIX!=2||*(unsigned char*)&endian!=1)return 2;
    if(!load(argv[1])||!durable||!paths_safe(argv))return 2;
    ops=fopen(argv[2],"rb");
    if(!ops||!readn(ops,m,8)||memcmp(m,"MINE0001",8)||!readn(ops,&count,4)||count>10000000u)goto done;
    if(strcmp(argv[4],"none")){out=fopen(argv[4],"wb");if(!out)goto done;}
    for(i=0;i<count;i++) {
        if(!readn(ops,&opcode,4))goto done;
        if(opcode==1) {
            if(s.tick>=INT64_MAX||!event_text(ops)||!readn(ops,&value,4)||!readn(ops,&flag,4)||
               !finite_array(x,D)||!isfinite(value)||fabsf(value)>1||(flag!=0&&flag!=1))goto done;
            step(value,flag);
        } else if(opcode==2) {
            if(!readn(ops,&flag,4)||!readn(ops,&value,4)||flag<0||flag>=A||!isfinite(value))goto done;
            scores();reinforce(flag,value);
        } else if(opcode==3) scores();
        else goto done;
        if(out&&!trace(out))goto done;
    }
    if(fgetc(ops)!=EOF||ferror(ops)||!valid())goto done;
    if(fclose(ops)!=0){ops=NULL;goto done;}ops=NULL;
    if(out){if(fclose(out)!=0){out=NULL;goto done;}out=NULL;}
    if(!save(argv[3]))goto done;
    ok=1;
done:
    if(ops)fclose(ops);
    if(out)fclose(out);
    return ok?0:2;
}
