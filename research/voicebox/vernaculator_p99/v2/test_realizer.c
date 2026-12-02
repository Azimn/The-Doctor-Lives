#include "realizer.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned checks;
static void expect(const vn2_profile *p,const vn2_turn *t,const char *want){
    char out[1400];assert(vn2_realize(p,t,out,sizeof out)==VN2_REALIZED);assert(!strcmp(out,want));++checks;
}
static vn2_turn one(vn2_subject s,vn2_tense time,vn2_modal m,unsigned neg,unsigned q,const char *v,const char *comp){
    vn2_turn t;memset(&t,0,sizeof t);t.speak=1;t.count=1;
    t.clause[0]=(vn2_clause){s,time,m,neg,q,v,comp};return t;
}
static void load_file(const char *path,const char *voice,vn2_profile *p){
    uint8_t bytes[VN2_PROFILE_BYTES];FILE *f=fopen(path,"rb");assert(f);
    assert(fread(bytes,1,sizeof bytes,f)==sizeof bytes&&fgetc(f)==EOF);assert(!fclose(f));
    assert(vn2_load(p,bytes,sizeof bytes,voice)==0);assert(p->revision==1);
    assert(vn2_load(p,bytes,sizeof bytes,"other")<0);assert(!strcmp(p->voice_id,voice));
    assert(vn2_load(p,bytes,sizeof bytes-1,voice)<0);bytes[0]=0;assert(vn2_load(p,bytes,sizeof bytes,voice)<0);
    bytes[0]='V';bytes[28+65]=0xc0;assert(vn2_load(p,bytes,sizeof bytes,voice)<0);
    ++checks;
}
int main(int argc,char **argv){
    vn2_profile formal,casual;vn2_turn t;char out[1400];
    assert(argc==3);load_file(argv[1],"formal",&formal);load_file(argv[2],"casual",&casual);
    assert(formal.samples>=3&&casual.samples>=3&&formal.sentence_x100>casual.sentence_x100);
    assert(formal.words_cue[0][0]&&casual.words_cue[0][0]);
    t=one(VN2_I,VN2_PRESENT,VN2_NONE,1,0,"know","the result");
    expect(&formal,&t,"I do not know the result.");expect(&casual,&t,"I don't know the result.");
    t=one(VN2_HE,VN2_PRESENT,VN2_NONE,0,0,"study","the evidence");expect(&formal,&t,"He studies the evidence.");
    t=one(VN2_THEY,VN2_PAST,VN2_NONE,0,0,"go","home");expect(&formal,&t,"They went home.");
    t=one(VN2_SHE,VN2_PAST,VN2_NONE,1,1,"observe","the specimen");expect(&formal,&t,"Did she not observe the specimen?");
    t=one(VN2_IT,VN2_PRESENT,VN2_NONE,1,0,"be","proven");expect(&formal,&t,"It is not proven.");expect(&casual,&t,"It isn't proven.");
    t=one(VN2_WE,VN2_PAST,VN2_NONE,0,1,"be","ready");expect(&formal,&t,"Were we ready?");
    t=one(VN2_I,VN2_PRESENT,VN2_CAN,1,0,"conclude","");assert(vn2_realize(&formal,&t,out,sizeof out)==VN2_UNSUPPORTED&&!out[0]);++checks;
    t.clause[0].lemma="say";expect(&formal,&t,"I cannot say.");expect(&casual,&t,"I can't say.");
    t=one(VN2_HE,VN2_PRESENT,VN2_MAY,0,0,"be","mistaken");expect(&formal,&t,"He may be mistaken.");
    t=one(VN2_I,VN2_PRESENT,VN2_NONE,0,0,"doubt","the result");t.count=2;t.relation=VN2_BUT;
    t.clause[1]=one(VN2_WE,VN2_PRESENT,VN2_NONE,0,0,"need","another measurement").clause[0];
    expect(&formal,&t,"I doubt the result, but we need another measurement.");
    expect(&casual,&t,"I doubt the result. But we need another measurement.");
    assert(vn2_realize(&casual,&t,out,4)==VN2_NOSPACE&&!out[0]);++checks;
    t.clause[1].question=1;assert(vn2_realize(&formal,&t,out,sizeof out)==VN2_UNSUPPORTED&&!out[0]);++checks;
    t=one(VN2_I,VN2_PRESENT,VN2_NONE,0,0,"say","he is not ready");expect(&casual,&t,"I say he is not ready.");
    t.clause[0].complement="\"a quotation\"";assert(vn2_realize(&formal,&t,out,sizeof out)==VN2_UNSUPPORTED&&!out[0]);++checks;
    t=one(VN2_I,VN2_PAST,VN2_WILL,0,0,"say","");assert(vn2_realize(&formal,&t,out,sizeof out)==VN2_UNSUPPORTED&&!out[0]);++checks;
    memset(&t,0,sizeof t);assert(vn2_realize(&formal,&t,out,sizeof out)==VN2_SILENT&&!out[0]);++checks;
    t.count=1;assert(vn2_realize(&formal,&t,out,sizeof out)==VN2_INVALID&&!out[0]);++checks;
#ifdef VN2_EXTRA_VERBS_HEADER
    t=one(VN2_SHE,VN2_PAST,VN2_NONE,0,0,"write","a letter");expect(&formal,&t,"She wrote a letter.");
    t=one(VN2_IT,VN2_PRESENT,VN2_NONE,0,0,"freeze","");expect(&formal,&t,"It freezes.");
    t=one(VN2_HE,VN2_PAST,VN2_NONE,1,1,"read","the report");expect(&formal,&t,"Did he not read the report?");
    t=one(VN2_I,VN2_PRESENT,VN2_NONE,0,0,"lie","");assert(vn2_realize(&formal,&t,out,sizeof out)==VN2_UNSUPPORTED&&!out[0]);++checks;
#endif
    printf("%u grouped checks passed; %lu-byte profile; %lu-byte in-memory profile\n",checks,(unsigned long)VN2_PROFILE_BYTES,(unsigned long)sizeof(vn2_profile));return 0;
}
