"""Compile the exact source gate and move scanner with review-only inputs."""
from pathlib import Path
import subprocess, tempfile, sys
r=Path(sys.argv[1]).resolve()
s=(r/'sensory_lifecycle.h').read_text()
a=s.index("static int sensory_dialogue_source("); b=s.index("\n}",a)+2
test=r'''
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "dialogue_moves.h"
'''
test+=s[a:b]+r'''
int main(void){
  const char *rows[]={
    "I heard Rosa Brandl say, “Coal by weight, Doctor.”",
    "I heard Rosa Brandl say, “Are you tired?”",
    "I heard Rosa Brandl say, “",
    "I heard Rosa Brandl say, “”",
    "I greeted Rosa Brandl.",
    "I hear Rosa Brandl say: Are you tired?"
  };
  const int expected[]={1,1,0,0,0,1};
  for(int i=0;i<6;i++){
    const char *s=rows[i];size_t n=strlen(s);
    assert(sensory_dialogue_source("Rosa Brandl","observation","",(const unsigned char*)s,n)==expected[i]);
    assert(!sensory_dialogue_source("Henry","observation","",(const unsigned char*)s,n));
    assert(!sensory_dialogue_source("Rosa Brandl","observation","read",(const unsigned char*)s,n));
    assert(!sensory_dialogue_source(NULL,"observation","",(const unsigned char*)s,n));
  }
  MdMove m[MD_MAX_MOVES];
  int n=md_segment(rows[1],strlen(rows[1]),m);assert(n==1&&(m[0].flags&2)&&!(m[0].flags&1));
  puts("25 projection/quotation assertions passed");
}
'''
with tempfile.TemporaryDirectory() as d:
    p=Path(d); (p/'x.c').write_text(test)
    subprocess.run(['gcc','-std=c99','-Wall','-Wextra','-Werror','-DMINIMUS_EXPERIMENT_TOWER_SPEECH_PROJECTION',
                    '-I'+str(r),str(p/'x.c'),str(r/'dialogue_moves.c'),'-o',str(p/'x')],check=True)
    subprocess.run([str(p/'x')],check=True)
