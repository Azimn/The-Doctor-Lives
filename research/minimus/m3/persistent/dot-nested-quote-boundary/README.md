# Expression: preserve the request outside adjacent nested quotations

Executed Dec 18, 10:12 PM Central. Baseline 9c371721973f786189cce5414a9ab3beb100fc21 (prior isolated Expr candidate);
candidate 38fc7f227132a4313a1879b822323b5947569157. The contextual-attention campaign head was
928402db5d82acbffee7bfd51a0a4ab9ae14045c; left unchanged. This is a
portable parallel Expression seam; it does not qualify Mnemosyne P4.

The byte-oriented word test misclassified an inner closing curly apostrophe
before a second curly closing glyph. Exclude those closing glyphs from the
right-word check in both the parser and its lookahead, without changing the
general word detector. Preserve a sentence-final marker through *adjacent*
closing delimiters so a subsequent explicit question can split; quoted
questions with an attribution still do not ask the current listener.

Strict GCC C99 with UBSan: 18/21 → 21/21. Two direct contrast questions no
longer reject and one separately addressed question now splits after a nested
quote. The other 18 cases retained byte-identical spans or unchanged rejection,
including malformed quote, quoted report, internal apostrophe and possessive.
Clang was unavailable. No actual recipient delivery, actual Tower conversation,
or P4 activation tested.

Reproduce with the candidate's dialogue_moves.h in the working directory:
save patched current source as after.c, baseline source as before.c, save the
following as replay.py and run python3 replay.py gcc before.c after.c.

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
 ("adjacent curly closing marks","I saw a ledger, but where is “Vale's ‘blue folio’”?",2,7),
]

tests += [
 ("internal contraction before closing quotes","I saw her, but where is “the ‘isn’t it’”? ",2,7),
 ("French word retains internal apostrophe","I saw her, but where is ‘l’œil’?",2,7),
 ("quote-only adjacent nested punctuation",'“She asked ‘Where is it?’” said Rosa.',1,2),
 ("unclosed outer quotation","I saw her, but where is “the ‘folio’?",-1,0),
 ("possessive outside a quote","I saw the doctors’ folio, but where is it?",2,5),
 ("quoted question followed by live request",'“She asked ‘Where is it?’” Where is the folio?',2,1),
]
results={}
with tempfile.TemporaryDirectory() as temp:
 for path in sys.argv[2:]:
  lib=Path(temp)/(Path(path).stem+'.so')
  subprocess.run([sys.argv[1],'-std=c99','-Wall','-Wextra','-Werror','-pedantic','-shared','-fPIC','-fsanitize=undefined','-fno-sanitize-recover=undefined','-I.',path,'-o',str(lib)],check=True)
  segment=ctypes.CDLL(str(lib)).md_segment
  segment.argtypes=(ctypes.c_char_p,ctypes.c_size_t,ctypes.POINTER(Move))
  segment.restype=ctypes.c_int
  results[path]=[]
  for name,utterance,expected,flags in tests:
   data=utterance.encode(); out=(Move*16)()
   for m in out: m.flags=99
   count=segment(data,len(data),out); seen=out[count-1].flags if count>0 else 0
   spans=[(m.offset,m.length,m.flags) for m in out[:max(0,count)]]
   if count>0: assert b''.join(data[a:a+l] for a,l,_ in spans)==data
   else: assert all(m.flags==99 for m in out)
   results[path].append(((count,seen)==(expected,flags),spans))
   if not results[path][-1][0]: print(path,name,'observed',(count,seen),'expected',(expected,flags))
  print(path,sum(ok for ok,_ in results[path]),'/',len(tests))
 a,b=(results[k] for k in sys.argv[2:]); assert all(ok for ok,_ in b)
 assert all(x[1]==y[1] for x,y in zip(a,b) if x[0])

```
