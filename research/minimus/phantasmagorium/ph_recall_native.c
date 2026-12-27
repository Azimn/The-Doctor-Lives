/* Original Phantasmagorium v0.5 recall selection and text realization.
 * Caller supplies donor journal entries and one original MT19937 uniform draw.
 * Read-only computational participant: no dream generation or memory authority. */
#include <stddef.h>
#include <stdint.h>
#include <math.h>
#include <string.h>
#define PH_RECALL_MAX 90
#define PH_JOURNAL_MAX 10000
#define PH_TEXT_MAX 2820
/* Index of selected entry, -1 no recollection, -2 invalid input.
 * Input order is the donor journal order, including equal-day ties. */
int ph_recall_index(const int64_t *days,const double *strengths,const int *v2,size_t n,
                    unsigned recent,double threshold,double draw){
 size_t i,j,k=0,idx[PH_RECALL_MAX];double cumulative[PH_RECALL_MAX],total=0,target;
 if(n>PH_JOURNAL_MAX||(n&&(!days||!strengths||!v2))||recent<1||recent>PH_RECALL_MAX||
    !isfinite(threshold)||threshold<0||threshold>1||!isfinite(draw)||draw<0||draw>=1)return -2;
 for(i=0;i<n;i++){
  if(days[i]<0||!isfinite(strengths[i])||strengths[i]<0||strengths[i]>1||(v2[i]!=0&&v2[i]!=1))return -2;
  if(!v2[i]||strengths[i]<threshold)continue;
  j=k;while(j&&days[idx[j-1]]<days[i])j--;
  if(j>=recent)continue;
  if(k<recent)k++;
  memmove(idx+j+1,idx+j,(k-j-1)*sizeof *idx);idx[j]=i;
 }
 if(!k)return -1;
 for(i=0;i<k;i++){total+=fmax(.01,strengths[idx[i]])/(double)(1+i);cumulative[i]=total;}
 target=draw*total;
 /* Python random.choices bisect_right with hi=len-1. */
 for(i=0;i+1<k&&target>=cumulative[i];i++){}
 return (int)idx[i];
}
/* Exact donor [:700] Unicode code-point truncation. Bounded UTF-8 output.
 * On invalid input leave output untouched. Null report means no recollection. */
int ph_recall_text(const char *report,char *out,size_t cap){
 static const char prefix[]="I recall a dream: ";
 static const char absent[]="I cannot recall a particular dream just now.";
 char local[PH_TEXT_MAX];size_t i=0,count=0,cut=0,n,k,j;uint32_t c,min;
 if(!out)return -1;
 if(!report){if(cap<sizeof absent)return -1;memcpy(out,absent,sizeof absent);return 0;}
 n=strlen(report);if(n>8000000)return -1;
 while(i<n){unsigned a=(unsigned char)report[i++];
  if(a<128){c=a;k=0;min=0;}else if(a>=194&&a<=223){c=a&31;k=1;min=128;}else if(a>=224&&a<=239){c=a&15;k=2;min=2048;}else if(a>=240&&a<=244){c=a&7;k=3;min=65536;}else return -1;
  if(k>n-i)return -1;
  for(j=0;j<k;j++){a=(unsigned char)report[i++];if((a&192)!=128)return -1;c=(c<<6)|(a&63);}
  if(c<min||c>0x10ffff||(c>=0xd800&&c<=0xdfff))return -1;
  if(++count<=700)cut=i;
 }
 if(sizeof prefix+cut>sizeof local||cap<sizeof prefix+cut)return -1;
 memcpy(local,prefix,sizeof prefix-1);memcpy(local+sizeof prefix-1,report,cut);local[sizeof prefix-1+cut]=0;
 memcpy(out,local,sizeof prefix+cut);return 1;
}
