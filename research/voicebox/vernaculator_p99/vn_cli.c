#include "vernaculator.h"
#include <stdio.h>
#include <string.h>
/* A host utility only. The reusable core has no file or console dependency. */
static int read_text(char *buf,int line) {
    size_t n=0; int c;
    while((c=fgetc(stdin))!=EOF) {
        if(line&&c=='\n')break;
        if(!c||n==VN_MAX_TEXT)return -1;
        buf[n++]=(char)c;
    }
    if(ferror(stdin))return -1;
    buf[n]=0;
    return c==EOF&&n==0?0:1;
}
static int fail(const char *msg){fprintf(stderr,"vernaculator: %s\n",msg);return 1;}
int main(int argc,char **argv){
    vn_profile profile;uint8_t data[VN_PROFILE_BYTES];FILE *f;
    static char input[VN_MAX_TEXT+1],out[VN_MAX_TEXT+1];
    int rc;unsigned edits;size_t n;int extra;
    if(argc!=3)return fail("usage: vernaculator learn|format PROFILE < INPUT");
    if(!strcmp(argv[1],"learn")){
        vn_init(&profile);
        while((rc=read_text(input,1))>0)if(vn_learn(&profile,input)<0)return fail("invalid approved sample");
        if(rc<0)return fail("invalid or oversized approved sample");
        if(vn_save(&profile,data,sizeof data)<0)return fail("cannot encode profile");
        f=fopen(argv[2],"wb");if(!f)return fail("cannot open profile for writing");
        n=fwrite(data,1,sizeof data,f);rc=fclose(f);
        if(n!=sizeof data||rc)return fail("profile write failed");
        return 0;
    }
    if(strcmp(argv[1],"format"))return fail("expected learn or format");
    f=fopen(argv[2],"rb");if(!f)return fail("cannot open profile");
    n=fread(data,1,sizeof data,f);extra=fgetc(f);rc=ferror(f);fclose(f);
    if(n!=sizeof data||extra!=EOF||rc||vn_load(&profile,data,sizeof data)<0)return fail("invalid profile");
    rc=read_text(input,0);if(rc<0)return fail("invalid or oversized utterance");
    if(vn_render(&profile,input,out,sizeof out,&edits)<0)return fail("formatting failed");
    if(fputs(out,stdout)==EOF||fflush(stdout))return fail("output failed");
    return 0;
}
