/* Research-only instrumentation of the exact native replay implementation. */
#define main minimus_replay_main
#include "minimus.c"
#undef main
static double now(void){struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))exit(2);return t.tv_sec+1e-9*t.tv_nsec;}
int main(int argc,char **argv){
    FILE *ops;uint32_t count,i;unsigned char m[8];float reward,strength;int32_t learn,action;double t;
    if(argc!=4||!load(argv[1])||!durable)return 2;
    ops=fopen(argv[2],"rb");if(!ops||!readn(ops,m,8)||memcmp(m,"MINT0001",8)||!readn(ops,&count,4)||count>10000000u||(uint64_t)INT64_MAX-s.tick<count)return 2;
    for(i=0;i<count;i++){
        t=now();
        if(!read_text(ops)||!readn(ops,&reward,4)||!readn(ops,&learn,4)||!readn(ops,&action,4)||!readn(ops,&strength,4)||!finite_array(x,D)||!isfinite(reward)||fabsf(reward)>1||!isfinite(strength)||(learn!=0&&learn!=1)||action< -1||action>=A)return 2;
        step(reward,learn);reinforce(action,strength);printf("%.9f\n",now()-t);
    }
    if(fgetc(ops)!=EOF||ferror(ops)||fclose(ops)||!valid()||!save(argv[3]))return 2;
    return 0;
}
