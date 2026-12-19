/* Linked against the unchanged native donor, not a model or rank stub. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "extract.h"
static int failures, checks;
static void expect(int ok,const char *name){
 checks++; printf("%s %s\n",ok?"PASS":"FAIL",name); failures+=!ok;
}
static size_t rank(const char *s,const char *cue,char *out){
 const char *p[8];size_t z[8],n=mn_parts(s,p,z),i;
 MnInput in[8];MnOutput metrics[8];uint32_t sel[8],count; double conf;
 int vivid,flags;const double q[]={.6,.6,.5};
 static const char *ids[]={"detail-0","detail-1","detail-2","detail-3","detail-4","detail-5","detail-6","detail-7"};
 if(!n)return 0;
 for(i=0;i<n;i++){
  in[i]=(MnInput){ids[i],0,0,0,{.6,1.,.6,1.,.5,1.,1.}};
  if(!mn_overlap(cue,p[i],z[i],&in[i].common,&in[i].cues))return 0;
 }
 if(mn_rank(in,(uint32_t)n,q,1,3,.1,metrics,sel,&count,&conf,&vivid,&flags)||!count)return 0;
 mn_trim(&p[sel[0]],&z[sel[0]]);
 snprintf(out,128,"%.*s",(int)z[sel[0]],p[sel[0]]);
 return n;
}
int main(void){
 char out[128];
 expect(rank("I heard rain. I saw a telescope.","rain",out)==2&&!strcmp(out,"I heard rain"),"ordinary rain");
 expect(rank("I heard rain. I saw a telescope.","telescope",out)==2&&!strcmp(out,"I saw a telescope"),"ordinary telescope");
 expect(rank("I didn't hear rain. I saw a telescope.","telescope",out)==2&&!strcmp(out,"I saw a telescope"),"ASCII contraction");
 expect(rank("I didn’t hear rain. I saw a telescope.","rain",out)==2&&!strcmp(out,"I didn’t hear rain"),"curly contraction");
 expect(rank("I heard her say 'You are late. I was here first.' I saw a telescope.","telescope",out)==1,"preserve straight quotation");
 expect(rank("I heard ‘You are late. I was here first.’ I saw a telescope.","telescope",out)==1,"preserve curly quotation");
 expect(rank("I heard \"You are late. I was here first.\" I saw a telescope.","telescope",out)==1,"preserve double quotation");
 expect(rank("I heard James' clock. I saw a telescope.","telescope",out)==1,"conservatively preserve ambiguous apostrophe");
 expect(rank("I heard rain. My telescope shook.","telescope",out)==2&&!strcmp(out,"My telescope shook"),"My detail remains eligible");
 printf("%d/%d\n",checks-failures,checks);
 return failures!=0;
}
