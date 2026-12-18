# P4: keep contractions from hiding ordinary lived detail

Actual local run: 2026-12-18 at 5:09 p.m. Central, on the 5:10 scheduled invocation (flexible timing).

Baseline `aa1f8339d64a3c0b9e55517e6b69698a2ed5d955`, candidate `ca41d03f8b70f8378fddd70435305fc3ec5eb648`. The current P4 extractor treats any straight or curly apostrophe as evidence of quotation. In five fixture records this collapses a two-sentence recollection into one indivisible detail, making the second detail unavailable as a separate rank candidate. The isolated patch allows only ASCII-letter-interior straight/right-curly apostrophes. Double quotes, left curly quotes, unmatched quote markers and ambiguous word-edge apostrophes still preserve the entire source as one unit. No ranking, ownership, P5 monitoring, host behavior, or fact-admission policy changed. Word-edge possessives and apostrophes inside non-ASCII words remain conservative on purpose.

GCC 14.2 strict C99 with UBSan compiled and ran both exact source slices. Baseline 11/16; candidate 16/16. All building blocks (P4 splitter, UTF-8 decoder, native whitespace predicate) came from the pinned runtime. The test executes segmentation, not rank choice, authenticated Tower delivery, a live conversation, or independent character fidelity. The 5 changes are overlapping fixtures of one mechanism, not five independent behavior wins. No new record was written to a memory ledger. The host-level qualification gates stay open.

## Historical calibration

- [Cerf's original PARRY/DOCTOR transcript](https://www.rfc-editor.org/rfc/rfc439.html) shows the cost of moving language across a speaker boundary without checking attribution. Transcript reference only; no reusable text or code permission assumed.
- [Bruce Wilcox's ChatScript rejoinder tutorial](https://github.com/ChatScript/ChatScript/blob/master/WIKI/OVERVIEWS-AND-TUTORIALS/ChatScript-Tutorial.md) and [stock Harry control source](https://github.com/ChatScript/ChatScript/blob/master/RAWDATA/HARRY/simplecontrol.top) separate context-bound routing from quote-sensitive tokenization. The [upstream ChatScript repository](https://github.com/ChatScript/ChatScript) identifies the engine's MIT licensing; no assumption this grants rights to competition bot dialogue.
- [Original ALICE atomic AIML](https://github.com/drwallace/aiml-en-us-foundation-alice/blob/master/atomic.aiml), whose header identifies GPL, handles prior input as a separate stored item. No copied prompts, rules or dialogue. No audiovisual film review or historical bot execution claimed in this wake.

## Reproduce

Save the Python block below as `replay.py`. In a checkout at the candidate commit:

```sh
root=research/minimus
base=aa1f8339d64a3c0b9e55517e6b69698a2ed5d955
git show "$base:$root/runtime/mnemosyne_reconstruction.h" > /tmp/mn-before.h
CC=gcc python3 replay.py /tmp/mn-before.h "$root/runtime/mnemosyne_reconstruction.h" "$root/m2/state_digest.h" "$root/runtime/thought_lifecycle.h"
```

```python
"""Run exact production P4 splitter, UTF-8 decoder and whitespace predicate."""
from pathlib import Path
import argparse
import subprocess
import tempfile
import os

p = argparse.ArgumentParser()
p.add_argument("baseline", type=Path)
p.add_argument("candidate", type=Path)
p.add_argument("decoder", type=Path)
p.add_argument("thought", type=Path)
args = p.parse_args()

cases = r'''
struct Trial {const char *name,*text; size_t expected; const char *last;} cases[] = {
 {"plain-source","I read the ledger. I heard a bell.",2,"I heard a bell."},
 {"ascii-possessive","I took the doctor's folio. I fetched a candle.",2,"I fetched a candle."},
 {"ascii-contraction","I couldn't see. I lit a candle.",2,"I lit a candle."},
 {"curly-contraction","I couldn’t see. I lit a candle.",2,"I lit a candle."},
 {"curly-possessive","I held the doctor’s folio. My candle went out.",2,"My candle went out."},
 {"curly-and-unicode-space","I saw the doctor’s desk.\xe2\x80\x83" "My candle fell.",2,"My candle fell."},
 {"double-quote","I heard her say: \"I saw a ghost. I ran.\"",1,NULL},
 {"ascii-single-quote","I heard her say: 'I saw a ghost. I ran.'",1,NULL},
 {"curly-single-quote","I heard her say: ‘I couldn’t see. I ran.’",1,NULL},
 {"curly-double-quote","I heard her say: “I saw a ghost. I ran.”",1,NULL},
 {"ambiguous-edge","I took the doctors' notes. I left.",1,NULL},
 {"unclosed-quote","I heard her say: 'I saw a ghost. I ran.",1,NULL},
 {"third-person","I set down the lamp. She kicked the door.",1,NULL},
 {"roman-numeral-token","I set down the lamp. IV is the chapter.",1,NULL},
 {"apostrophe-at-start","'Twas dark. I saw nothing.",1,NULL},
 {"bounded-details","I one. I two. I three. I four. I five. I six. I seven. I eight. I nine.",8,"I eight."},
};
int main(void) {
 for(size_t i=0;i<sizeof(cases)/sizeof(*cases);i++){
  const char *parts[8];size_t lengths[8];
  size_t n=mn_parts(cases[i].text,parts,lengths);
  int last_ok=!cases[i].last||(n>0&&strlen(cases[i].last)==lengths[n-1]&&!memcmp(cases[i].last,parts[n-1],lengths[n-1]));
  int ok=n==cases[i].expected&&last_ok;
  printf("%s\t%s\t%zu\t%zu\n",cases[i].name,ok?"PASS":"FAIL",n,cases[i].expected);
 }
}
'''
prelude = '#include <stdint.h>\n#include <stdio.h>\n#include <string.h>\n'
decoder = next(l for l in args.decoder.read_text().splitlines() if l.startswith('static int sd_utf8('))
thought = args.thought.read_text().split('static int rt11_space',1)[1].split('#include',1)[0]
sets = {}
with tempfile.TemporaryDirectory() as name:
    tmp=Path(name)
    for arm, path in [('baseline',args.baseline), ('candidate',args.candidate)]:
        source=path.read_text()
        left=source.index('static int mn_ascii_letter')
        splitter=source.index('static size_t mn_parts')
        marker='static int mn_has_quote'
        q=source.find(marker,left,splitter)
        quote='' if q<0 else source[q:source.index('/* Same extractive',q)]
        letter=source[left:source.index('static int mn_word',left)] if q>=0 else ''
        split=source[splitter:source.index('static void mn_trim',splitter)]
        (tmp/'probe.c').write_text(prelude+decoder+'\nstatic int rt11_space'+thought+letter+quote+split+cases)
        subprocess.run([os.environ.get('CC','cc'),'-std=c99','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=undefined','-fno-sanitize-recover=undefined',str(tmp/'probe.c'),'-o',str(tmp/'probe')],check=True)
        output=subprocess.check_output([str(tmp/'probe')],text=True)
        sets[arm]=dict((a,b) for a,b,*_ in (line.split('\t') for line in output.splitlines()))
        print(arm,output,sep='\n',end='')
misses={'ascii-possessive','ascii-contraction','curly-contraction','curly-possessive','curly-and-unicode-space'}
assert {n for n,status in sets['baseline'].items() if status!='PASS'}==misses
assert all(x=='PASS' for x in sets['candidate'].values())
```

## Raw results

```text
baseline
plain-source	PASS	2	2
ascii-possessive	FAIL	1	2
ascii-contraction	FAIL	1	2
curly-contraction	FAIL	1	2
curly-possessive	FAIL	1	2
curly-and-unicode-space	FAIL	1	2
double-quote	PASS	1	1
ascii-single-quote	PASS	1	1
curly-single-quote	PASS	1	1
curly-double-quote	PASS	1	1
ambiguous-edge	PASS	1	1
unclosed-quote	PASS	1	1
third-person	PASS	1	1
roman-numeral-token	PASS	1	1
apostrophe-at-start	PASS	1	1
bounded-details	PASS	8	8
candidate
plain-source	PASS	2	2
ascii-possessive	PASS	2	2
ascii-contraction	PASS	2	2
curly-contraction	PASS	2	2
curly-possessive	PASS	2	2
curly-and-unicode-space	PASS	2	2
double-quote	PASS	1	1
ascii-single-quote	PASS	1	1
curly-single-quote	PASS	1	1
curly-double-quote	PASS	1	1
ambiguous-edge	PASS	1	1
unclosed-quote	PASS	1	1
third-person	PASS	1	1
roman-numeral-token	PASS	1	1
apostrophe-at-start	PASS	1	1
bounded-details	PASS	8	8
```
