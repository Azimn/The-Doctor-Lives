#include "dialogue_moves.h"
#include <string.h>
#include <stdint.h>
static int space(unsigned char c){return c==' '||c=='\t'||c=='\r'||c=='\n';}
static int word(unsigned char c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c>=128;}
/* Only curly closing quote glyphs are excluded from the existing byte
 * word heuristic here. Keep the broader scanner's UTF-8 policy unchanged. */
static int apostrophe_right_word(const char *s,size_t n,size_t i){
 const unsigned char *p=(const unsigned char*)s;
 if(i>=n)return 0;
 if(n-i>=3&&p[i]==0xe2&&p[i+1]==0x80&&(p[i+2]==0x99||p[i+2]==0x9d))return 0;
 return word(p[i]);
}
static unsigned char lower(unsigned char c){return c>='A'&&c<='Z'?c+32:c;}
static int match(const char *s,size_t n,size_t i,const char *p){size_t j;for(j=0;p[j];j++)if(i+j>=n||lower((unsigned char)s[i+j])!=(unsigned char)p[j])return 0;return 1;}
static int cp(const unsigned char *s,size_t n,size_t *i,uint32_t *v){unsigned a=s[(*i)++],k,min;uint32_t c;
 if(a<128){c=a;k=0;min=0;}else if(a>=194&&a<=223){c=a&31;k=1;min=128;}else if(a>=224&&a<=239){c=a&15;k=2;min=2048;}else if(a>=240&&a<=244){c=a&7;k=3;min=65536;}else return 0;
 if(k>n-*i)return 0;
 while(k--){a=s[(*i)++];if((a&192)!=128)return 0;c=(c<<6)|(a&63);}
 if(c<min||c>0x10ffff||(c>=0xd800&&c<=0xdfff)||!c)return 0;
 *v=c;return 1;
}
static int abbreviation(const char *s,size_t start,size_t dot){
 static const char *const words[]={"dr","mr","mrs","ms","prof","st","sr","jr","vs","etc","e.g","i.e"};
 size_t p=dot,j;while(p>start&&(word((unsigned char)s[p-1])||s[p-1]=='.'))p--;
 if(dot-p==1&&word((unsigned char)s[p]))return 1;
 for(j=0;j<sizeof words/sizeof *words;j++)if(strlen(words[j])==dot-p&&match(s,dot,p,words[j]))return 1;
 return 0;
}
static int question_head(const char *s,size_t n,size_t p){
 static const char *const heads[]={"would you ","could you ","can you ","will you ","may i ","shall we ","do you ","did you ","are you ","have you ","is ","who ","where ","when ","which ","what ","why ","how "};
 size_t j;
 for(j=0;j<sizeof heads/sizeof *heads;j++)if(match(s,n,p,heads[j]))return 1;
 return 0;
}
static int request_after(const char *s,size_t n,size_t p){
 return (match(s,n,p,"but ")||match(s,n,p,"and "))&&question_head(s,n,p+4);
}
/* Confirm an outside question mark in the same clause. A balanced quoted
 * object is allowed, but a quotation's own punctuation never asks a question. */
static int interrogative_tail(const char *s,size_t n,size_t i){
 uint32_t c,quotes[8],close;size_t at,start=i;unsigned depth=0;
 while(i<n){at=i;if(!cp((const unsigned char*)s,n,&i,&c))return 0;
  if(c=='\''||c==0x2019){
   if(at&&word((unsigned char)s[at-1])&&apostrophe_right_word(s,n,i))continue;
   if(!(depth&&quotes[depth-1]==c)&&(c==0x2019||(at&&word((unsigned char)s[at-1]))))continue;
  }
  if(depth&&quotes[depth-1]==c){depth--;continue;}
  close=0;
  if(c=='"'||c=='\'')close=c;else if(c==0x201c)close=0x201d;else if(c==0x2018)close=0x2019;
  if(close){if(depth==8)return 0;quotes[depth++]=close;continue;}
  if(depth)continue;
  if(c=='?')return 1;
  if(c=='.'&&(abbreviation(s,start,at)||(at&&i<n&&s[at-1]>='0'&&s[at-1]<='9'&&s[i]>='0'&&s[i]<='9')))continue;
  if(c=='.'||c=='!'||c==';'||c==0x201d)return 0;
 }
 return 0;
}
static int emit(MdMove *a,size_t *count,size_t start,size_t end,unsigned flags){if(end<=start||*count>=MD_MAX_MOVES)return 0;a[*count]=(MdMove){start,end-start,flags};(*count)++;return 1;}
int md_segment(const char *s,size_t n,MdMove out[MD_MAX_MOVES]){
 MdMove tmp[MD_MAX_MOVES];size_t i=0,start=0,count=0,j,p,quoted_terminal_end=0;uint32_t c,quotes[8],close;unsigned flags=0,depth=0;int visible=0;
 if(!s||!out||!n||n>MD_MAX_BYTES)return -1;
 while(i<n){p=i;if(!cp((const unsigned char*)s,n,&i,&c)|| (c<32&&!space((unsigned char)c))||c==127)return -1;
  if(c>=128||!space((unsigned char)c))visible=1;
  if(c=='\''||c==0x2019){
   /* Internal apostrophes and unquoted trailing possessives are not quotation. */
   if(p&&word((unsigned char)s[p-1])&&apostrophe_right_word(s,n,i))continue;
   if(!(depth&&quotes[depth-1]==c)&&(c==0x2019||(p&&word((unsigned char)s[p-1]))))continue;
  }
  if(depth&&quotes[depth-1]==c){
   int terminal=p&&((s[p-1]=='.'||s[p-1]=='?'||s[p-1]=='!')||quoted_terminal_end==p);
   quoted_terminal_end=terminal?i:0;
   depth--;
   /* A quoted sentence followed by an explicit interrogative is distinct;
    * a possible attribution remains attached to its quotation. */
   if(!depth&&terminal){
    j=i;while(j<n&&space((unsigned char)s[j]))j++;
    if(j>i&&j<n&&question_head(s,n,j)){
     if(interrogative_tail(s,n,j)){if(!emit(tmp,&count,start,j,flags))return -1;start=j;i=j;flags=0;}
    }
   }
   continue;
  }
  close=0;
  if(c=='"'||c=='\'')close=c;else if(c==0x201c)close=0x201d;else if(c==0x2018)close=0x2019;
  if(close){if(depth==8)return -1;quotes[depth++]=close;flags|=MD_QUOTED;continue;}
  if(depth)continue;
  if(c=='?')flags|=MD_QUESTION;
  if(c==','){
   j=i;while(j<n&&space((unsigned char)s[j]))j++;
   if(j<n&&request_after(s,n,j)){
    /* Only split if the candidate clause has a visible question mark before
     * the next sentence boundary; uncertain declarations stay together. */
    if(interrogative_tail(s,n,j)){if(!emit(tmp,&count,start,j,flags))return -1;start=j;i=j;flags=MD_CONTRAST;continue;}
   }
  }
  if(c=='.'||c=='?'||c=='!'||c==';'){
   if(c=='.'&&(abbreviation(s,start,p)||(p&&i<n&&s[p-1]>='0'&&s[p-1]<='9'&&s[i]>='0'&&s[i]<='9')))continue;
   j=i;while(j<n&&(s[j]=='.'||s[j]=='?'||s[j]=='!')){if(s[j]=='?')flags|=MD_QUESTION;j++;}
   if(j<n&&!space((unsigned char)s[j]))continue;
   while(j<n&&space((unsigned char)s[j]))j++;
   if(j<n){if(!emit(tmp,&count,start,j,flags))return -1;start=j;i=j;flags=0;}
  }
 }
 if(depth||!visible||!emit(tmp,&count,start,n,flags))return -1;
 memcpy(out,tmp,count*sizeof *out);return (int)count;
}
