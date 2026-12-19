# Expression: a quoted object is not the same as a quoted question

Executed 12/18/2026, 9:13:35 PM CST. Baseline `aa1f8339d64a3c0b9e55517e6b69698a2ed5d955`; isolated candidate `9c371721973f786189cce5414a9ab3beb100fc21`. This is an Expression seam, not a change to the still-red Mnemosyne P4 gate. The native lookahead initially aborted at any quotation mark. That hid the boundary of a direct visitor question naming a quoted object, such as a folio title. The candidate traverses balanced quote spans without treating an internal question mark as a live request. Direct exterior punctuation still determines the move boundary.

Strict C99 with UBSan: actual `md_segment` produced expected flags and spans in 15/15 matched fixtures, versus 9/15 on baseline. Six recovered boundaries; nine controls unchanged. Reported questions and unclosed quotations remain non-requests or malformed. Byte spans reconstruct the original exact text. A pair of immediately adjacent curly closing delimiters remains unsupported in both arms; a spaced nested case passes. This is lexical decomposition only: no delivered replies, authority change, recipient writes, or claim about actual visitor conversation.

Donor calibration revisited: [Cerf’s original PARRY/DOCTOR transcript](https://www.rfc-editor.org/rfc/rfc439.html) illustrates why a punctuation cue without speaker ownership is not enough; transcript only. [Wilcox’s ChatScript tutorial](https://github.com/ChatScript/ChatScript/blob/master/WIKI/OVERVIEWS-AND-TUTORIALS/ChatScript-Tutorial.md) separates rejoinder context from ordinary routing, and the [stock control source](https://github.com/ChatScript/ChatScript/blob/master/RAWDATA/HARRY/simplecontrol.top) enables quote-sensitive parsing. MIT engine from its [upstream repository](https://github.com/ChatScript/ChatScript); no competition dialogue rights assumed. [Wallace’s ALICE source](https://github.com/drwallace/aiml-en-us-foundation-alice/blob/master/atomic.aiml) carries its GPL notice and treats an older utterance as a separately addressable record. No copied content or historic bot execution in this wake. No film playback claimed.

## Reproduce

Save as `replay.py` and run from the candidate checkout:
```sh
root=research/minimus/runtime
git show aa1f8339d64a3c0b9e55517e6b69698a2ed5d955:$root/dialogue_moves.c > /tmp/md-before.c
CPATH="$root" python3 replay.py /tmp/md-before.c "$root/dialogue_moves.c"
```

```python
from pathlib import Path
import ctypes, subprocess, tempfile, sys
class Move(ctypes.Structure):
    _fields_=[('offset',ctypes.c_size_t),('length',ctypes.c_size_t),('flags',ctypes.c_uint)]
tests=[
 ("quoted object","I saw a ledger, but where is the 'blue folio'?",2,7),
 ("curly object","I saw a ledger, but where is the “blue folio”?",2,7),
 ("nested object","I saw a ledger, but where is “Vale's ‘blue folio’ ”?",2,7),
 ("embedded punctuation","I saw a ledger, but where is the “Who goes there?” manuscript?",2,7),
 ("second question after attributed quotation",'“The lamp is gone.” Where is the “blue folio”?',2,3),
 ("question only inside quotation",'I saw a ledger, but where is marked “Who goes there?”',1,2),
 ("reported question not a new request",'I saw a ledger, and you quoted “Where is the folio?”',1,2),
 ("actual quote then attribution",'“Did you see it?” asked Rosa.',1,2),
 ("unclosed quotation",'I saw a ledger, but where is the “blue folio?',-1,0),
 ("outside period before later question",'I saw a ledger, and where is on the note “Vale”. Where is the folio?',2,1),
 ("ordinary contrast",'I saw a ledger, but where is the folio?',2,5),
 ("standalone quoted-object request",'Where is the “blue folio”?',1,3),
 ("apostrophe is not quote","I saw Vale's ledger, but where is Rosa's folio?",2,5),
 ("embedded apostrophe within quotes","I saw a ledger, but where is ‘Vale’s notes’?",2,7),
 ("adjacent curly closing marks remain unsupported","I saw a ledger, but where is “Vale's ‘blue folio’”?",-1,0),
]
before=[]
with tempfile.TemporaryDirectory() as temp:
 for arm,path in zip(('baseline','candidate'),sys.argv[1:]):
  lib=Path(temp)/f'{arm}.so'
  subprocess.run(['gcc','-std=c99','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC','-fsanitize=undefined','-fno-sanitize-recover=undefined','-I.',path,'-o',str(lib)],check=True)
  segment=ctypes.CDLL(str(lib)).md_segment
  segment.argtypes=(ctypes.c_char_p,ctypes.c_size_t,ctypes.POINTER(Move))
  segment.restype=ctypes.c_int
  changes=[]
  for name,utterance,expected,flags in tests:
   data=utterance.encode()
   out=(Move*16)()
   if expected==-1:
    for m in out: m.flags=99
   count=segment(data,len(data),out)
   seen=out[count-1].flags if count>0 else 0
   spans=[(m.offset,m.length,m.flags) for m in out[:max(0,count)]]
   if count>0:
    assert b''.join(data[a:a+l] for a,l,_ in spans)==data
   else: assert out[0].flags==99
   ok=(count,seen)==(expected,flags)
   print(f'{arm}\t{name}\t{count}\t{seen}\t{ok}\t{spans}')
   if arm=='baseline':before.append(spans)
   else:
    assert ok,name
    if spans!=before[len(changes)]: changes.append(True)
    else:changes.append(False)
  if arm=='candidate':
   assert changes==[True]*5+[False]*8+[True,False],changes
```

## Actual spans

```text
baseline	quoted object	1	3	False	[(0, 46, 3)]
baseline	curly object	1	3	False	[(0, 50, 3)]
baseline	nested object	1	3	False	[(0, 60, 3)]
baseline	embedded punctuation	1	3	False	[(0, 66, 3)]
baseline	second question after attributed quotation	1	3	False	[(0, 54, 3)]
baseline	question only inside quotation	1	2	True	[(0, 57, 2)]
baseline	reported question not a new request	1	2	True	[(0, 56, 2)]
baseline	actual quote then attribution	1	2	True	[(0, 33, 2)]
baseline	unclosed quotation	-1	0	True	[]
baseline	outside period before later question	2	1	True	[(0, 53, 2), (53, 19, 1)]
baseline	ordinary contrast	2	5	True	[(0, 16, 0), (16, 23, 5)]
baseline	standalone quoted-object request	1	3	True	[(0, 30, 3)]
baseline	apostrophe is not quote	2	5	True	[(0, 21, 0), (21, 26, 5)]
baseline	embedded apostrophe within quotes	1	3	False	[(0, 50, 3)]
baseline	adjacent curly closing marks remain unsupported	-1	0	True	[]
candidate	quoted object	2	7	True	[(0, 16, 0), (16, 30, 7)]
candidate	curly object	2	7	True	[(0, 16, 0), (16, 34, 7)]
candidate	nested object	2	7	True	[(0, 16, 0), (16, 44, 7)]
candidate	embedded punctuation	2	7	True	[(0, 16, 0), (16, 50, 7)]
candidate	second question after attributed quotation	2	3	True	[(0, 24, 2), (24, 30, 3)]
candidate	question only inside quotation	1	2	True	[(0, 57, 2)]
candidate	reported question not a new request	1	2	True	[(0, 56, 2)]
candidate	actual quote then attribution	1	2	True	[(0, 33, 2)]
candidate	unclosed quotation	-1	0	True	[]
candidate	outside period before later question	2	1	True	[(0, 53, 2), (53, 19, 1)]
candidate	ordinary contrast	2	5	True	[(0, 16, 0), (16, 23, 5)]
candidate	standalone quoted-object request	1	3	True	[(0, 30, 3)]
candidate	apostrophe is not quote	2	5	True	[(0, 21, 0), (21, 26, 5)]
candidate	embedded apostrophe within quotes	2	7	True	[(0, 16, 0), (16, 34, 7)]
candidate	adjacent curly closing marks remain unsupported	-1	0	True	[]
```
