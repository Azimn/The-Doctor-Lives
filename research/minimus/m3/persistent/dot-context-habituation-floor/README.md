# P4 contextual attention: a penalty cannot raise a scratch score

Executed Dec 18, 11:15 PM Central. Baseline 928402db5d82acbffee7bfd51a0a4ab9ae14045c; isolated patch 6306e94cd632f60f2a12cb9546336e646f8d47b6.
The contextual branch of the ANIMUS-derived habituation function used a hard
zero floor, so an incoming negative score could *increase*, even when the
record matched all cues or had zero access and the calculated penalty was zero.
Clamp at the lesser of zero and the incoming score, preserving the existing
positive-score floor and refusing to boost negative inputs. Legacy empty-query
habituation, eligibility, owner scope, stored scores and P4 gates are unchanged.

Strict GCC 14 C99 with UBSan, actual SQLite and native function calls:
8/11 → 11/11 contextual checks; 22/22 off and lesion checks unchanged.
Input -0.10 became 0.0 in baseline, beating an unaffected -0.05 concern;
candidate remains -0.10. Fully matching -0.20 and zero-access -0.04 also
remain unchanged instead of rising to zero. Positive partial matches and
zero floor unchanged. This is a controlled score fixture, not evidence that
negative inputs occurred on the authentic trajectory or caused previous P4
starvation. No acquisition or Telos run, Clang was not available, and the
campaign branch was not changed. The exact campaign head had no workflow
runs returned by the connector at this check.

## Reproduce
Place the exact baseline and candidate headers in before/ and after/.
Use your system SQLite development headers and link with -lsqlite3.
Save the blocks as fixture.c and test.py:

```sh
for v in before after; do
 gcc -std=c99 -Wall -Wextra -Werror -pedantic -fsanitize=undefined -fno-sanitize-recover=undefined -I"$v" fixture.c -lsqlite3 -o "$v"/run
done
python3 test.py
```

This executor used a small declarations-only header for the eight public
SQLite symbols because development headers weren't installed, and linked the
system libsqlite3.so.0. No dependency installation or live data.

```c
#include <stdio.h>
#include <assert.h>
#include "attention_habituation.h"
static int print_row(void *unused,int n,char **v,char **name){
 (void)unused;(void)n;(void)name;printf("%s %s\n",v[0],v[1]);return 0;
}
int main(void){
 sqlite3 *db=NULL;
 assert(sqlite3_open(":memory:",&db)==SQLITE_OK);
 assert(sqlite3_exec(db,
 "CREATE TABLE memories(id TEXT,authored INT,external INT,evidence_class TEXT,rehearsal_count INT,last_rehearsed_tick INT);"
 "CREATE TEMP TABLE rt10_query(word TEXT PRIMARY KEY);INSERT INTO rt10_query VALUES('folio'),('lamp');"
 "CREATE TEMP TABLE rt10_scope(required INT);INSERT INTO rt10_scope VALUES(1);"
 "CREATE TEMP TABLE rt10_memory_owned(id TEXT);"
 "CREATE TEMP TABLE rt10_direct(id TEXT,score REAL,access REAL,query_hits INT,concern_hit INT,tags_json TEXT);"
 "INSERT INTO rt10_direct VALUES('negative_partial',-.1,1,1,0,'[]'),('negative_full',-.2,1,2,0,'[]'),"
 "('positive_full',.2,1,2,0,'[]'),('positive_partial',.4,1,1,0,'[]'),('positive_floor',.1,1,1,0,'[]'),"
 "('owned_concern',-.05,1,1,1,'[]'),('unowned',-.06,1,1,0,'[]'),('past_window',-.07,1,1,0,'[]'),"
 "('future_tick',-.05,1,1,0,'[]'),('zero_access',-.04,0,1,0,'[]'),('unrehearsed',-.03,1,1,0,'[]');"
 "INSERT INTO rt10_memory_owned SELECT id FROM rt10_direct WHERE id<>'unowned';"
 "INSERT INTO memories SELECT id,0,0,'fixture',CASE WHEN id='unrehearsed' THEN 0 ELSE 1 END,"
 "CASE WHEN id='past_window' THEN 28 WHEN id='future_tick' THEN 53 ELSE 52 END FROM rt10_direct;",
 NULL,NULL,NULL)==SQLITE_OK);
 assert(identity_balance_apply(db));
 assert(habituation_apply(db,52));
 assert(sqlite3_exec(db,"SELECT id,printf('%.6f',score) FROM rt10_direct ORDER BY id",print_row,NULL,NULL)==SQLITE_OK);
 assert(sqlite3_close(db)==SQLITE_OK);
 return 0;
}
```

```python
import os, subprocess
known={"negative_partial":-.1,"negative_full":-.2,"positive_full":.2,"positive_partial":.4,"positive_floor":.1,
       "owned_concern":-.05,"unowned":-.06,"past_window":-.07,"future_tick":-.05,"zero_access":-.04,"unrehearsed":-.03}
expected=known|{"positive_partial":.1,"positive_floor":0.}
def trial(arm, flags):
    env={k:v for k,v in os.environ.items() if not k.startswith("PRETORIUS_EXPERIMENTAL_")}
    got=subprocess.check_output(["./"+arm+"/run"],env=env|flags,text=True)
    return {k:float(v) for k,v in map(str.split,got.splitlines())}
flag={"PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P4":"1"}
old,new=[trial(a,flag) for a in ("before","after")]
print("Exact old inputs and outcomes:",known,old)
print("Exact candidate outcomes:",new)
print("baseline policy checks:",sum(old[k]==v for k,v in expected.items()),"/",len(expected))
print("candidate policy checks:",sum(new[k]==v for k,v in expected.items()),"/",len(expected))
assert [k for k in expected if old[k]!=expected[k]]==["negative_partial","negative_full","zero_access"]
assert old["negative_partial"]>old["owned_concern"] and new["negative_partial"]<new["owned_concern"]
assert new==expected
for flags in ({},flag|{"PRETORIUS_EXPERIMENTAL_CONTEXT_ATTENTION_LESION":"1"}):
    assert trial("before",flags)==trial("after",flags)==known
print("OFF and lesion 22/22 controls unchanged; synthetic rank inversion removed")
```
