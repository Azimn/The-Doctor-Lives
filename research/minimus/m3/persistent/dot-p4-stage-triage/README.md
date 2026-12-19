# P4 gate triage: the authentic run never selected lived memory

Executed Dec 18, 2026 at 7:07 p.m. Central, on the 7:10 flexible wake. Compared exact campaign head `aa1f8339d64a3c0b9e55517e6b69698a2ed5d955` against the [original Tower acquisition run](https://github.com/Azimn/The-Doctor-Lives/actions/runs/50386866939). The [GCC P4 log](https://github.com/Azimn/The-Doctor-Lives/actions/runs/50386866939/job/155454182000) and [Clang P4 log](https://github.com/Azimn/The-Doctor-Lives/actions/runs/50386866939/job/155454182106) each contain 24 distinct waking policies and 96 selection rows. Every row was reconstructed preawakening memory; zero had a matching lived event or an acquisition binding. The two toolchains reproduce one trajectory, not two independent behavioral trials. The renderer had no eligible selected lived source; prior late-slot and apostrophe fixes cannot explain or repair that particular trajectory. The log does not establish where sources fell out of consideration before selection. The workflow exposes no downloadable cartridge for the failed run.

Separate [GCC Telos](https://github.com/Azimn/The-Doctor-Lives/actions/runs/50386866939/job/155454182158) and [Clang Telos](https://github.com/Azimn/The-Doctor-Lives/actions/runs/50386866939/job/155454182248) authentic logs did close the same retained goal after linked failure and retry and passed deferral resumption. Do not describe the entire authentic suite as passing. The P4 gate remains red.

## Bounded change

`44b3719baa30b4a24007ed049e60f5c9380067f2` adds one read-only diagnostic on a failed P4 gate. It counts structurally bound older lived records in storage, in the policy candidate list, and in the selected first four. Those counts distinguish lack of eligible stock, pre-ranking exclusion and final-ranking starvation; selected-but-no-render remains separately detectable rather than assumed. Metadata presence is not an ownership or fingerprint proof. Diagnostic does not admit a record, seed a memory, touch policy or relax any gate. No source text leaves the cartridge. The new diagnostic was not run on an actual cartridge in this wake.

## Replay

Save the block as `replay.py`, run `python3 replay.py research/minimus/runtime/test_autonomous_tower_life.py` in the candidate checkout. Executed the actual patched diagnostic against SQLite fixtures, also passed `python3 -m py_compile` on the modified test harness.

```python
import pathlib, sqlite3, sys
p=pathlib.Path(sys.argv[1]).read_text()
src=p[p.index('def p4_stage_counts('):p.index('def verify_native_p4(')] if 'def verify_native_p4(' in p else p
def table(db, query): return list(db.execute(query))
exec(compile(src,'<runtime diagnostic>','exec'))
db=sqlite3.connect(':memory:')
db.executescript("""
create table memories(id,created_tick,source,kind,active,external,evidence_class,source_event_id,text);
create table events(id,source,kind,external,evidence_class,payload_json);
create table memory_classifications(memory_id,autobiographical_class,material_category);
create table meta(key,value);
create table policy_decisions(id,tick,trigger,candidate_record_ids_json,selected_record_ids_json);
insert into memories values
 ('m',3,'actor','outcome',1,0,'lived_runtime_memory','event','I heard the bell.'),
 ('future',88,'actor2','outcome',1,0,'lived_runtime_memory','future-event','I saw the rain.'),
 ('unbound',2,'actor3','outcome',1,0,'lived_runtime_memory','bad','I saw the rain.'),
 ('dream',2,'actor4','outcome',1,0,'dreamed_not_lived','dream-event','I saw the rain.'),
 ('external',2,'actor5','outcome',1,1,'lived_runtime_memory','external-event','I saw the rain.'),
 ('design',2,'actor6','outcome',1,0,'lived_runtime_memory','design-event','I saw the rain.');
insert into events select source_event_id,source,kind,external,evidence_class,json_object('text',text) from memories;
insert into memory_classifications values ('design','lived_runtime_memory','design_material');
insert into meta select 'ipseity:tower-history:acquisition:'||id,'binding fixture only' from memories where id<>'unbound';
insert into policy_decisions values
 ('no-earlier',3,'situated-context','["m"]','["m"]'),
 ('earlier-not-pooled',10,'situated-context','["unbound","dream","external","design","future"]','["unbound","dream"]'),
 ('pooled-not-selected',11,'situated-context','["m","unbound"]','["unbound"]'),
 ('only-fifth',12,'situated-context','["m","unbound"]','["a","b","c","d","m"]'),
 ('selected-duplicate',13,'situated-context','["m","m"]','["m","m"]'),
 ('ignore-world-policy',14,'native_situated_source_choice','["m"]','["m"]');
""")
before=list(db.iterdump()); rows=p4_stage_counts(db); after=list(db.iterdump())
assert before==after
assert rows==[('no-earlier',3,0,0,0),('earlier-not-pooled',10,1,0,0),('pooled-not-selected',11,1,1,0),('only-fifth',12,1,1,0),('selected-duplicate',13,1,1,1)],rows
for row in rows: print(*row,sep="\t")
print("PASS: five stages, world-policy exclusion, unchanged database")
```

```text
no-earlier	3	0	0	0
earlier-not-pooled	10	1	0	0
pooled-not-selected	11	1	1	0
only-fifth	12	1	1	0
selected-duplicate	13	1	1	1
PASS: five stages, world-policy exclusion, unchanged database
```
