# Can a final-slot tie explain P4 starvation?

Run 12/18/2026, 8:14:48 PM CST. Pinned campaign source `aa1f8339d64a3c0b9e55517e6b69698a2ed5d955`, `runtime/deliberation_retrieval.h` blob `b9729dfea55bb7375525a03e9e7da7466143a9c8`. The [prior verified Tower evidence](https://github.com/Azimn/The-Doctor-Lives/blob/37353a4790739006a61442b2a8aaf40ce11cffab/research/minimus/m3/persistent/dot-p4-stage-triage/README.md) found 0/96 lived selections, but did not record the ranked inputs. This probe tests one narrow option, not a new explanation for that run.

Executed the exact production SQL for the preliminary rank cap and final top four in SQLite. Tested an observational tie-break replay after qualifying source eligibility separately. The candidate can displace only the fourth reconstructed archive entry, only when no older eligible lived record is already selected, and only at exact final-score equality. It cannot reach a candidate excluded by the initial top-48 cap, cannot overpower even a small score deficit, cannot displace a current observation, and cannot make a same-tick observation eligible. **Two fixture selections changed; eight did not.** Scoring/select SQL from pinned source, scoring inputs and lexical callbacks supplied by fixtures, not the full cartridge. Source admission, persistence, and natural conversation were not executed.

**Disposition:** do not enable it. First run the stage diagnostic against a real cartridge and establish whether an older lived source reached ranking and what its actual score gap was. A 48-slot exclusion is not a final-slot tie; using a wider cap simply to make P4 light up would be a different hypothesis. No gate change, no production changes, and no claim of Tower recovery.

## Reproduce

Save the block as `replay.py`. From a checkout at the pinned campaign revision run `python3 replay.py research/minimus/runtime/deliberation_retrieval.h`.

```python
import json, pathlib, sqlite3, sys
source=pathlib.Path(sys.argv[1]).read_text()
upstream=next(l for l in source.splitlines() if '"CREATE TEMP TABLE rt10_ranked AS' in l).split('"')[1]
final=next(l for l in source.splitlines() if 'ok=rt10_ids(db,out,"SELECT id FROM rt10_ranked r' in l).split('"')[1]
value=final.split(' ORDER BY ',1)[1].split(' DESC,updated_tick',1)[0]
scored=final.replace('SELECT id FROM',f'SELECT id, ({value}) AS final_score FROM',1)
# A dry run never changes selection or storage. Only consider the fourth slot
# when an already shortlisted, independently eligible lived source tied it.
def shadow(selected, scored_all, eligible, replaceable):
    ids=[x[0] for x in selected]
    if len(ids)!=4 or any(i in eligible for i in ids) or ids[-1] not in replaceable:
        return ids
    for mid,score in scored_all:
        if mid in eligible and mid not in ids and score==selected[-1][1]:
            return ids[:3]+[mid]
    return ids

def run(name, archived, life, life_tick, admitted, n=5, include_current=False, winner=0, cue=False):
    db=sqlite3.connect(':memory:')
    # Fixture callback behavior; no claim of production lexical parity.
    db.create_function('rt09_overlap',2,lambda t,w:int(w.lower() in t.lower().split()))
    db.create_function('rt10_lower',1,str.lower)
    db.create_function('rt10_slug',1,lambda t:t.lower().replace(' ','_'))
    db.executescript("""
      CREATE TABLE rt10_direct(id,kind,text,tags_json,external,score,access,updated_tick,created_tick);
      CREATE TABLE rt10_bonus(memory,bonus);
      CREATE TABLE rt10_cue(word);CREATE TABLE relationships(display_name);
    """)
    prefs=set()
    for i in range(n):
        ident=f'archive-{i:02d}'
        db.execute('INSERT INTO rt10_direct VALUES(?,?,?,?,?,?,?,?,?)',(ident,'owned_trace','archived account','[]',0,archived,1,30+i,0))
        prefs.add(ident)
    if include_current:
        for i in range(4):
            db.execute('INSERT INTO rt10_direct VALUES(?,?,?,?,?,?,?,?,?)',(f'current-{i}','owned_trace','current point','[]',0,archived,1,500+i,50))
    db.execute('INSERT INTO rt10_direct VALUES(?,?,?,?,?,?,?,?,?)',('lived','owned_trace','owned brass folio','[]',0,life,1,life_tick,life_tick))
    if cue: db.execute("INSERT INTO rt10_cue VALUES('brass')")
    db.execute(upstream,(48,))
    seed={i for (i,) in db.execute('SELECT id FROM rt10_ranked')}
    eligible={'lived'} if admitted and life_tick<50 and 'lived' in seed else set()
    baseline=[r[0] for r in db.execute(final,(winner,))]
    selected=list(db.execute(scored,(winner,)))
    assert baseline==[r[0] for r in selected]
    before=list(db.iterdump())
    result=shadow(selected,list(db.execute(scored.removesuffix(' LIMIT 4'),(winner,))),eligible,prefs)
    assert before==list(db.iterdump())
    assert result[:3]==baseline[:3]
    if result!=baseline:
        assert result[-1]=='lived' and 'lived' in eligible
    print(json.dumps(dict(case=name,pool_contains_lived='lived' in seed,baseline=baseline,shadow=result,changed=result!=baseline)))
    return result!=baseline

out=[
 run("exact final-score tie",.5,.5,20,True),
 run("lived a little weaker",.5,.4999,20,True),
 run("lived stronger and already selected",.5,.51,20,True),
 run("rank cap excludes lived despite score tie",.5,.5,20,True,n=48),
 run("uncorroborated lived-looking record",.5,.5,20,False),
 run("same-tick observation is not past recall",.5,.5,50,True),
 run("do not displace current observations",.5,.5,20,True,include_current=True),
 run("short selection is left alone",.5,.5,20,True,n=2),
 run("matched cue already promotes sufficient lived record",.5,.49,20,True,cue=True),
 run("cue produces exact final-score tie",.5,.425,20,True,cue=True),
]
assert out==[True,False,False,False,False,False,False,False,False,True],out
```

## Actual replay output

```jsonl
{"case": "exact final-score tie", "pool_contains_lived": true, "baseline": ["archive-04", "archive-03", "archive-02", "archive-01"], "shadow": ["archive-04", "archive-03", "archive-02", "lived"], "changed": true}
{"case": "lived a little weaker", "pool_contains_lived": true, "baseline": ["archive-04", "archive-03", "archive-02", "archive-01"], "shadow": ["archive-04", "archive-03", "archive-02", "archive-01"], "changed": false}
{"case": "lived stronger and already selected", "pool_contains_lived": true, "baseline": ["lived", "archive-04", "archive-03", "archive-02"], "shadow": ["lived", "archive-04", "archive-03", "archive-02"], "changed": false}
{"case": "rank cap excludes lived despite score tie", "pool_contains_lived": false, "baseline": ["archive-47", "archive-46", "archive-45", "archive-44"], "shadow": ["archive-47", "archive-46", "archive-45", "archive-44"], "changed": false}
{"case": "uncorroborated lived-looking record", "pool_contains_lived": true, "baseline": ["archive-04", "archive-03", "archive-02", "archive-01"], "shadow": ["archive-04", "archive-03", "archive-02", "archive-01"], "changed": false}
{"case": "same-tick observation is not past recall", "pool_contains_lived": true, "baseline": ["lived", "archive-04", "archive-03", "archive-02"], "shadow": ["lived", "archive-04", "archive-03", "archive-02"], "changed": false}
{"case": "do not displace current observations", "pool_contains_lived": true, "baseline": ["current-3", "current-2", "current-1", "current-0"], "shadow": ["current-3", "current-2", "current-1", "current-0"], "changed": false}
{"case": "short selection is left alone", "pool_contains_lived": true, "baseline": ["archive-01", "archive-00", "lived"], "shadow": ["archive-01", "archive-00", "lived"], "changed": false}
{"case": "matched cue already promotes sufficient lived record", "pool_contains_lived": true, "baseline": ["lived", "archive-04", "archive-03", "archive-02"], "shadow": ["lived", "archive-04", "archive-03", "archive-02"], "changed": false}
{"case": "cue produces exact final-score tie", "pool_contains_lived": true, "baseline": ["archive-04", "archive-03", "archive-02", "archive-01"], "shadow": ["archive-04", "archive-03", "archive-02", "lived"], "changed": true}
```
