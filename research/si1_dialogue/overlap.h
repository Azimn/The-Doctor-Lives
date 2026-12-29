static int mn_ascii_letter(unsigned char c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z');}
static int mn_word(unsigned char c){return mn_ascii_letter(c)||(c>='0'&&c<='9')||c=='\'';}
static unsigned char mn_lower(unsigned char c){return c>='A'&&c<='Z'?(unsigned char)(c+32):c;}
static int mn_same(const char *a,size_t an,const char *b,size_t bn){size_t i;if(an!=bn)return 0;for(i=0;i<an;i++)if(mn_lower((unsigned char)a[i])!=mn_lower((unsigned char)b[i]))return 0;return 1;}
/* _tokens plus the original root's [a-z]{4,} detail cue terms. */
static int mn_contains(const char *s,size_t n,const char *word,size_t wn){
 size_t i=0,j;while(i<n){if(!mn_word((unsigned char)s[i])){i++;continue;}j=i;while(i<n&&mn_word((unsigned char)s[i]))i++;if(mn_same(s+j,i-j,word,wn))return 1;}
 if(wn<4)return 0;
 i=0;while(i<n){if(!mn_ascii_letter((unsigned char)s[i])){i++;continue;}j=i;while(i<n&&mn_ascii_letter((unsigned char)s[i]))i++;if(mn_same(s+j,i-j,word,wn))return 1;}return 0;
}
static int mn_overlap(const char *cue,const char *detail,size_t len,uint32_t *common,uint32_t *count){
 size_t i=0,j,k,z,n=strlen(cue);int found;*common=*count=0;
 if(n>4096)return 0;
 while(i<n){if(!mn_word((unsigned char)cue[i])){i++;continue;}j=i;while(i<n&&mn_word((unsigned char)cue[i]))i++;
  found=0;k=0;while(k<j){if(!mn_word((unsigned char)cue[k])){k++;continue;}z=k;while(k<j&&mn_word((unsigned char)cue[k]))k++;if(mn_same(cue+z,k-z,cue+j,i-j)){found=1;break;}}
  if(found)continue;
  (*count)++;if(mn_contains(detail,len,cue+j,i-j))(*common)++;
 }return 1;
}
