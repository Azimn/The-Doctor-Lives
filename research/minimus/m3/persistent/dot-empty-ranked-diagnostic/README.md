# Failed P4 runs should distinguish an empty ranked set from an absent policy

Executed Dec 19, 12:11 AM Central. Baseline 928402db5d82acbffee7bfd51a0a4ab9ae14045c; diagnostic candidate 509e87cae1b9df3a8c7a2e71245b89b4999e4611.
The existing inner json_each join silently dropped situated policies with no
candidates. Keep those policies visible with zero candidates and null rank
via a left join. Count a JSON null entry as a malformed slot rather than
treating it as evidence that the ranked array was empty. Report the number
and first rank of older labeled lived candidates that also have a matching
event's class, ownership flag, source, kind and text, plus a named acquisition
record. This is structural evidence, not a verified fingerprint or P4 pass.

Exact SQL extracted from the two harnesses and executed on SQLite:
```text
baseline: [('null-entry', 13, 0, 0, None), ('mixed', 14, 5, 3, 0)]
candidate: [('empty', 12, 0, 0, None, 0, None), ('null-entry', 13, 1, 0, None, 0, None), ('mixed', 14, 5, 3, 0, 1, 1)]
7/7 diagnostic checks; no raw fixture text emitted
```

Python syntax passed. Fixture includes no usable older record, a clean older
source, older labels without matching source, an out-of-scope policy and a
current-tick trace. Original gate/assertion, ranking, corpus and campaign
branch unchanged. No actual Tower rerun or protected selection claimed. No
new CI for the exact campaign head was returned at this wake. Next authentic
failed run can separate no slots, no older candidate and missing source
binding without exporting memory text.

Save below as replay.py; run against the named baseline and candidate
test_autonomous_tower_life.py files.

```python
import ast, sqlite3, sys
def query(path):
    t=ast.parse(open(path, encoding="utf-8").read())
    for n in ast.walk(t):
        if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=="ranked" for x in n.targets):
            if isinstance(n.value,ast.Call) and len(n.value.args)>1 and isinstance(n.value.args[1],ast.Constant):
                s=n.value.args[1].value
                if isinstance(s,str) and "candidate_record_ids_json" in s:return s
    raise AssertionError("query not found")
db=sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE policy_decisions(id,tick,candidate_record_ids_json,trigger);
CREATE TABLE memories(id,active,external,evidence_class,created_tick,source_event_id,source,kind,text);
CREATE TABLE events(id,external,evidence_class,source,kind,payload_json);
CREATE TABLE meta(key);
INSERT INTO policy_decisions VALUES('empty',12,'[]','situated-context'),
 ('null-entry',13,'[null]','situated-context'),('mixed',14,'["old","bound","founder","fresh","mismatched"]','situated-context'),
 ('irrelevant',15,'["bound"]','other');
INSERT INTO memories VALUES('old',1,0,'lived_runtime_memory',2,NULL,'tower','seen','marker A'),
 ('bound',1,0,'lived_runtime_memory',3,'event-b','tower','seen','marker B'),
 ('founder',1,0,'reconstructed_preawakening_memory',1,NULL,'tower','seen','marker C'),
 ('fresh',1,0,'lived_runtime_memory',14,NULL,'tower','seen','marker D'),
 ('mismatched',1,0,'lived_runtime_memory',2,'event-x','tower','seen','marker E');
INSERT INTO events VALUES('event-b',0,'lived_runtime_memory','tower','seen','{"text":"marker B"}'),
 ('event-x',0,'lived_runtime_memory','tower','seen','{"text":"different"}');
INSERT INTO meta VALUES('ipseity:tower-history:acquisition:bound'),
 ('ipseity:tower-history:acquisition:mismatched');
""")
original=db.execute(query(sys.argv[1])).fetchall()
new=db.execute(query(sys.argv[2])).fetchall()
print("baseline:",original)
print("candidate:",new)
checks=[
 not any(r[0]=="empty" for r in original),
 new[0]==("empty",12,0,0,None,0,None),
 new[1]==("null-entry",13,1,0,None,0,None),
 new[2]==("mixed",14,5,3,0,1,1),
 len(new)==3,
 original[-1]==new[-1][:5],
]
assert all(checks),checks
assert all("marker" not in repr(row) for row in new)
print("7/7 diagnostic checks; no raw fixture text emitted")
```
