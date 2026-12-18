#include "reply_turn_guard.h"
#include <stdio.h>
#include <string.h>
typedef struct {const char *s;int current;Rtg expect;} Test;
static const Test donor[]={
 {"I lost my wallet.",0,RTG_NO_ANCHOR},
 {"It was under the stair. Actually, it was on the shelf.",1,RTG_REVISION},
 {"I lost my purse.",0,RTG_NO_ANCHOR},
 {"It was inside the drawer. I checked the hall already.",1,RTG_PASS},
 {"No, on the shelf. I am not sure.",1,RTG_UNCERTAIN},
 {"I lost my wallet.",0,RTG_NO_ANCHOR},
 {"It was under the stair.",1,RTG_PASS},
 {"No, on the shelf.",1,RTG_PASS},
 {"Do you like chamber music?",0,RTG_NO_ANCHOR},
};
static const Test controls[]={
 {"At the shelf; on second thought, in the drawer.",1,RTG_REVISION},
 {"Under the stair, actually in the hall.",1,RTG_REVISION},
 {"Under the stair, no, in the hall.",1,RTG_REVISION},
 {"No, on the shelf. Actually, in the cabinet.",1,RTG_REVISION},
 {"No, on the shelf. He said so.",1,RTG_UNCERTAIN},
 {"No, on the shelf. I didn’t put it there.",1,RTG_UNCERTAIN},
 {"No, on the shelf. Perhaps.",1,RTG_UNCERTAIN},
 {"Actually, on the shelf beside the lamp.",1,RTG_PASS},
 {"By Dr. Vale’s cabinet. The stair creaked.",1,RTG_PASS},
 {"Near the sign reading ‘Actually, on the shelf.’",1,RTG_OUTSIDE},
 {"Under the stair. Can you help me look?",1,RTG_OUTSIDE},
 {"Behind the cupboard.",0,RTG_NO_ANCHOR},
 {"Under the stairs. It was rather cold.",1,RTG_PASS},
 {"In the drawer. Nothing new to add.",1,RTG_PASS},
};
static int run(const Test *cases,size_t n,const char *suite){
 RtgAnchor a={"Rosa","Rosa","synthetic-question-event",0,1};size_t i;
 for(i=0;i<n;i++){
    Rtg r;a.current=(unsigned)cases[i].current;
    r=rtg_location(&a,cases[i].s,strlen(cases[i].s));
    if(r!=cases[i].expect){fprintf(stderr,"%s %zu: got %d expected %d\n",suite,i+1,r,cases[i].expect);return 0;}
    printf("%s,%zu,%d\n",suite,i+1,r);
 }return 1;
}
int main(void){
 RtgAnchor a={"Henry","Rosa","synthetic-question-event",1,1};
 if(!run(donor,sizeof donor/sizeof *donor,"donor")||!run(controls,sizeof controls/sizeof *controls,"control"))return 1;
 if(rtg_location(&a,"On the shelf.",13)!=RTG_NO_ANCHOR)return 2;
 a.visitor="Rosa";a.acknowledged=0;
 if(rtg_location(&a,"On the shelf.",13)!=RTG_NO_ANCHOR)return 3;
 a.acknowledged=1;a.delivered_question_event="";
 if(rtg_location(&a,"On the shelf.",13)!=RTG_NO_ANCHOR)return 4;
 puts("26 checks passed");
 return 0;
}
