# MINIMUS P4: an unused selection cannot veto the late recall

Executed Dec 18, 2026, 6:15 p.m. Central. Baseline `aa1f8339d64a3c0b9e55517e6b69698a2ed5d955`, isolated candidate `d1c990c7a879cfeebab7c4aae48fa91022faf87e`. This is downstream of the campaign's late-source fix, not a replacement for it. The source recheck used the pinned MINIMUS integration register and actual native thought renderer. Prior historical donor review supports separating the chosen context from everything merely retrieved; no historical material is incorporated.

The renderer visited every selected row before deciding which to emit. In two fixtures a third or fourth record that would never be displayed failed first-person rendering, causing the whole thought to be rejected even when both displayed leads and the authenticated-selection slot's projected content were eligible. The candidate ignores only those unused rows during a certified late P4 projection, still counts them toward the four-selection limit, and binds replacement to both memory ID and selection slot. Without a late P4 receipt the skip path does not run. No new retention/admission or source authority.

The exact runtime function, native first-person implementation and platform SQLite ran in both arms under strict C99 + UBSan. Nine matched fixtures returned expected outcomes: two recovered the same complete waking thought, one repeated-ID stress fixture stopped repeating the reconstructed text, and six controls stayed byte-identical. Invalid displayed lead and invalid projected recall still reject; an over-cap selection also rejects. Synthetic selected rows do not establish real policy frequency, valid repeated IDs in production, or Tower transaction effects. No actual provider, canonical memory/transaction changes, or live dialogue. No merge.

## Replay

Save the block as `replay.py`. From the candidate checkout:

```sh
root=research/minimus
git show aa1f8339d64a3c0b9e55517e6b69698a2ed5d955:$root/runtime/thought_lifecycle.h > /tmp/old-thought.h
python3 replay.py /tmp/old-thought.h "$root/runtime/thought_lifecycle.h" "$root/m2"
```

```python
"""Exact rt11_thought, rt11_render, SQLite and first-person replay."""
from pathlib import Path
import json
import os
import sqlite3
import subprocess
import sys
import tempfile

baseline, candidate, m2 = map(Path, sys.argv[1:])
m2 = m2.resolve()
prelude = r'''
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "first_person.h"
/* Public SQLite ABI subset; link the platform library rather than a stub. */
typedef struct sqlite3 sqlite3;
typedef struct sqlite3_stmt sqlite3_stmt;
typedef void (*sqlite3_destructor_type)(void*);
#define SQLITE_OK 0
#define SQLITE_ROW 100
#define SQLITE_DONE 101
extern int sqlite3_open(const char *,sqlite3 **);
extern int sqlite3_close(sqlite3 *);
extern int sqlite3_prepare_v2(sqlite3 *,const char *,int,sqlite3_stmt **,const char **);
extern int sqlite3_bind_text(sqlite3_stmt *,int,const char *,int,sqlite3_destructor_type);
extern int sqlite3_step(sqlite3_stmt *);
extern int sqlite3_finalize(sqlite3_stmt *);
extern const unsigned char *sqlite3_column_text(sqlite3_stmt *,int);
extern int sqlite3_column_int(sqlite3_stmt *,int);
extern char *sqlite3_mprintf(const char *,...);
extern void sqlite3_free(void *);
extern void *sqlite3_malloc64(unsigned long long);
#define TEXT(P,V) (sqlite3_bind_text(q,P,V,-1,(sqlite3_destructor_type)-1)==SQLITE_OK)
static const char *col_text(sqlite3_stmt *q,int column){return (const char *)sqlite3_column_text(q,column);}
'''
driver=r'''
int main(int argc,char **argv){
 sqlite3 *db=NULL;char *v;
 if(argc!=4||sqlite3_open(argv[1],&db)!=SQLITE_OK)return 2;
 v=rt11_thought(db,argv[2],atoi(argv[3]));
 puts(v?v:"<rejected>");
 sqlite3_free(v);return sqlite3_close(db)!=SQLITE_OK;
}
'''
decoder = next(l for l in (m2/'state_digest.h').read_text().splitlines() if l.startswith('static int sd_utf8('))
cases=[
 ('late slot 3, valid unused neighbor',['lead','second','valid','recall'],3,'recall',True),
 ('late slot 3, non-first-person unused neighbor',['lead','second','invalid','recall'],3,'recall',True),
 ('late slot 2, non-first-person unused tail',['lead','second','recall','invalid'],2,'recall',True),
 ('late slot 3, bad lead still rejected',['invalid','second','valid','recall'],3,'recall',True),
 ('late slot 3, bad recall still rejected',['lead','second','valid','recall'],3,'recall',True,'The groundskeeper returned.'),
 ('no P4 receipt keeps original',['lead','second','invalid'],None,None,True),
 ('three healthy without P4 receipt',['lead','second','valid'],None,None,True),
 ('too many selections still rejected',['lead','second','valid','recall','fifth'],3,'recall',True),
 ('repeated id in fixture binds reconstruction once',['recall','second','valid','recall'],3,'recall',True),
]
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    with sqlite3.connect(root/'fixture.db') as db:
        db.executescript("create table memories(id text primary key,text text);create table memory_classifications(memory_id text primary key,autobiographical_class text,material_category text);")
        db.executemany("insert into memories values(?,?)",[
            ('lead','I see the window.'),('second','I hear the rain.'),
            ('valid','I smell the ink.'),('invalid','The groundskeeper returned.'),
            ('recall','I previously inspected the folio.'),('fifth','I notice the table.')])
    answers={}
    for name,path in [('baseline',baseline),('candidate',candidate)]:
        h=path.read_text()
        h=h[h.index('static int rt11_space'):h.index('static int rt11_audit')].replace('#include "mnemosyne_reconstruction.h"','')
        (root/'probe.c').write_text(prelude+decoder+'\n'+h+driver)
        subprocess.run([os.environ.get("CC","gcc"),'-std=c99','-Wall','-Wextra','-Werror','-pedantic','-fsanitize=undefined','-fno-sanitize-recover=undefined',str(root/'probe.c'),str(m2/'first_person.c'),'-I'+str(m2),'-l:libsqlite3.so.0','-lpcre2-8','-o',str(root/'probe')],check=True)
        out=[]
        for label,ids,slot,mid,cert,*special in cases:
            state={} if slot is None else {'mnemosyne_p4':{'selected_slot':slot,'memory_id':mid,'candidate_text': special[0] if special else 'I remember examining the folio.'}}
            selection=json.dumps({'selected_record_ids':ids,'state_pressure':state})
            text=subprocess.check_output([str(root/'probe'),str(root/'fixture.db'),selection,str(int(cert))],text=True).strip()
            out.append(text)
            print(name,label,text,sep='\t')
        answers[name]=out
    b,c=answers['baseline'],answers['candidate']
    assert all(b[i]==c[i] for i in [0,3,4,5,6,7])
    assert all(c[i]=='<rejected>' for i in [3,4,5,7])
    assert c[0]==c[1]==c[2] and 'I remember examining the folio.' in c[0]
    assert b[1]==b[2]=='<rejected>'
    assert c[8].count('I remember examining the folio.')==1 and 'I previously inspected the folio.' in c[8]
    assert b[8].count('I remember examining the folio.')==2
```

## Raw outputs

```text
baseline	late slot 3, valid unused neighbor	I keep coming back to this thought: I see the window. Another thought pulls at me too: I hear the rain. I also notice another thought: I remember examining the folio.
baseline	late slot 3, non-first-person unused neighbor	<rejected>
baseline	late slot 2, non-first-person unused tail	<rejected>
baseline	late slot 3, bad lead still rejected	<rejected>
baseline	late slot 3, bad recall still rejected	<rejected>
baseline	no P4 receipt keeps original	<rejected>
baseline	three healthy without P4 receipt	I keep coming back to this thought: I see the window. Another thought pulls at me too: I hear the rain.
baseline	too many selections still rejected	<rejected>
baseline	repeated id in fixture binds reconstruction once	I keep coming back to this thought: I remember examining the folio. Another thought pulls at me too: I hear the rain. I also notice another thought: I remember examining the folio.
candidate	late slot 3, valid unused neighbor	I keep coming back to this thought: I see the window. Another thought pulls at me too: I hear the rain. I also notice another thought: I remember examining the folio.
candidate	late slot 3, non-first-person unused neighbor	I keep coming back to this thought: I see the window. Another thought pulls at me too: I hear the rain. I also notice another thought: I remember examining the folio.
candidate	late slot 2, non-first-person unused tail	I keep coming back to this thought: I see the window. Another thought pulls at me too: I hear the rain. I also notice another thought: I remember examining the folio.
candidate	late slot 3, bad lead still rejected	<rejected>
candidate	late slot 3, bad recall still rejected	<rejected>
candidate	no P4 receipt keeps original	<rejected>
candidate	three healthy without P4 receipt	I keep coming back to this thought: I see the window. Another thought pulls at me too: I hear the rain.
candidate	too many selections still rejected	<rejected>
candidate	repeated id in fixture binds reconstruction once	I keep coming back to this thought: I previously inspected the folio. Another thought pulls at me too: I hear the rain. I also notice another thought: I remember examining the folio.
```
