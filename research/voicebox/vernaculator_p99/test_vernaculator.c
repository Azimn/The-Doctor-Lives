#include "vernaculator.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
static char out[VN_MAX_TEXT+1];
static void check(const vn_profile *p,const char *in,const char *want){
    unsigned edits=99;
    assert(vn_render(p,in,out,sizeof out,&edits)==(strcmp(in,want)?VN_CHANGED:VN_UNCHANGED));
    assert(!strcmp(out,want));assert((edits!=0)==(strcmp(in,want)!=0));
}
int main(void){
    vn_profile formal,casual,neutral,restored;uint8_t bytes[VN_PROFILE_BYTES];
    unsigned i,edits;clock_t start;char longtext[VN_MAX_TEXT+2];
    vn_init(&formal);vn_init(&casual);vn_init(&neutral);
    for(i=0;i<3;++i){
        assert(vn_learn(&formal,"I cannot conclude. I do not know. It is not proven.")==3);
        assert(vn_learn(&casual,"I can't conclude. I don't know. It isn't proven.")==3);
    }
    check(&formal,"I can't say it isn't possible. I don't know.","I cannot say it is not possible. I do not know.");
    puts(out);
    check(&casual,"I cannot say it is not possible. I do not know.","I can't say it isn't possible. I don't know.");
    puts(out);
    check(&neutral,"I cannot say.","I cannot say.");
    check(&formal,"I'd finished the report.","I'd finished the report.");
    check(&formal,"It is not big enough.","It is not big enough.");
    check(&formal,"Don't you agree?","Don't you agree?");
    check(&formal,"Why isn't it ready?","Why isn't it ready?");
    check(&casual,"The apparatus is not ready.","The apparatus is not ready.");
    check(&formal,"I missed the deadline.","I missed the deadline.");
    check(&casual,"He said \"I do not agree.\"","He said \"I do not agree.\"");
    check(&casual,"He said 'I do not agree.'","He said 'I do not agree.'");
    check(&casual,"I cannot say; 3.5 is not 4.5.","I can't say; 3.5 is not 4.5.");
    check(&casual,"I CANNOT say.","I CANNOT say.");
    check(&casual,"cannotary and do not-like","cannotary and do not-like");
    check(&formal,"It's unclear. I'd not agree.","It's unclear. I'd not agree.");
    check(&casual,"I cannot say \xc3\xa9.","I cannot say \xc3\xa9.");
    check(&casual,"","");
    assert(vn_save(&formal,bytes,sizeof bytes)==(int)sizeof bytes);
    assert(vn_load(&restored,bytes,sizeof bytes)==0);
    check(&restored,"I can't.","I cannot.");
    assert(vn_load(&restored,bytes,sizeof bytes-1)<0);
    bytes[0]=0;assert(vn_load(&restored,bytes,sizeof bytes)<0);
    check(&restored,"I can't.","I cannot.");
    assert(vn_render(&formal,"I can't.",out,4,&edits)==VN_NOSPACE&&!out[0]&&!edits);
    assert(vn_render(&formal,"I\033",out,sizeof out,&edits)==VN_INVALID&&!out[0]);
    memset(longtext,'x',sizeof longtext-1);longtext[sizeof longtext-1]=0;
    assert(vn_render(&formal,longtext,out,sizeof out,&edits)==VN_INVALID);
    assert(vn_learn(&formal,"\"I can't.\"")==0);
    start=clock();
    for(i=0;i<100000u;++i)assert(vn_render(&formal,"I can't say it isn't possible. I don't know.",out,sizeof out,&edits)==VN_CHANGED);
    printf("All assertions passed; profile %lu bytes; 100000 short renders %.3f CPU seconds\n",(unsigned long)VN_PROFILE_BYTES,(double)(clock()-start)/CLOCKS_PER_SEC);
    return 0;
}
