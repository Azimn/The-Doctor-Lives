#include <stdio.h>
#include <stdint.h>
int minimus_tower_prospective_defer(const char *,const char *,const char *,const char *,int,int,int,uint64_t,int,int,uint64_t,const char *,int);
int main(void){
 const char *const texts[]={
 "I am in my kitchen and hearth. I am painfully hungry.",
 "I am in my kitchen and hearth. I hear Henry Frankenstein say: I am painfully hungry.",
 "I am in my kitchen and hearth. I could do with something to eat.",
 "I am in my kitchen and hearth. I hear Henry Frankenstein say: I could do with something to eat.",
 "I am in my kitchen and hearth."
 };
 const int expected[]={0,1,0,1,1};int i,bad=0;
 for(i=0;i<5;i++){
  int eat=minimus_tower_prospective_defer("eat","kitchen",texts[i],0,1,0,0,0,0,0,0,0,0);
  int cook=minimus_tower_prospective_defer("cook","kitchen",texts[i],0,1,0,0,0,0,0,0,0,0);
  printf("%d %d %d %d\n",i,eat,cook,expected[i]);
  bad+=(eat!=expected[i])+(cook!=expected[i]);
 }
 return bad!=0;
}
