"""Production actor-context selection SQL: no inferred statement truth or identity."""
import json
import pathlib
import re
import sqlite3

source = pathlib.Path(__file__).with_name("certified_situated.h").read_text()
body = source.split("static int co_situated_social_recall(", 1)[1]
literal = body.split("if(sqlite3_prepare_v2(db,", 1)[1].split(",-1,&q,NULL)", 1)[0]
sql = "".join(json.loads(x) for x in re.findall(r'"(?:\\.|[^"\\])*"', literal))
prefix = "virtual-world:small-tower:test:observation:"
with sqlite3.connect(":memory:") as db:
    db.executescript("""
    CREATE TABLE memories(id TEXT PRIMARY KEY,source TEXT,source_event_id TEXT,created_tick INTEGER,kind TEXT,active INTEGER,external INTEGER,evidence_class TEXT,text TEXT,tags_json TEXT);
    CREATE TABLE events(id TEXT PRIMARY KEY,source TEXT,tick INTEGER,kind TEXT,external INTEGER,evidence_class TEXT,payload_json TEXT);
    CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);
    CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT);
    """)
    def encounter(mid, actor, tick, scope=prefix, own=True, tags="[]"):
        src = scope + mid
        msg = "I hear a claim that is not independently verified."
        db.execute("INSERT INTO memories VALUES(?,?,?,?,'social',1,0,'lived_runtime_memory',?,?)",(mid,src,mid,tick,msg,tags))
        db.execute("INSERT INTO events VALUES(?,?,?,'social',0,'lived_runtime_memory',?)",(mid,src,tick,json.dumps(dict(actor=actor,text=msg))))
        if own:
            db.execute("INSERT INTO rt10_memory_owned VALUES(?)",(mid,))
    def ids(observation, tick=20, offer=None):
        return [r[0] for r in db.execute(sql,(prefix,tick,observation,offer))]
    encounter("clara","Clara Mercer",5)
    encounter("edith","Edith Vale",6)
    encounter("future","Clara Mercer",21)
    encounter("foreign","Clara Mercer",18,scope="virtual-world:small-tower:other:observation:")
    encounter("unowned","Clara Mercer",17,own=False)
    encounter("private","Clara Mercer",16,tags='["private_only"]')
    encounter("action","Clara Mercer",15,scope="virtual-world:small-tower:test:action:")
    assert ids("I see Clara Mercer.") == ["clara"]
    assert ids("I see Edith Vale.") == ["edith"]
    assert ids("I see someone.") == []
    assert ids("I see Clara Mercerfield.") == []
    assert ids("I see XClara Mercer.") == []
    assert ids("I see CLARA MERCER.") == ["clara"]
    # Most recent generic recall is Edith, but the winning signed offer
    # names Clara and only her pending question may bind.
    for mid,actor in (("clara","Clara Mercer"),("edith","Edith Vale")):
        db.execute("INSERT INTO meta VALUES(?,?)",("expression:event-intent:"+mid,json.dumps(dict(memory_id=mid,actor=actor,status="unresolved",intent="consider_reply"))))
    scene="I see Clara Mercer here with me. I see Edith Vale here with me."
    assert ids(scene)==["edith","clara"]
    assert ids(scene,offer="I could speak with Clara Mercer.")==["clara"]
    assert ids(scene,offer="I could converse with Edith Vale.")==["edith"]
    assert ids(scene,offer="I could converse.")==[]
    assert ids("I remember Clara Mercer.",offer="I could speak with Clara Mercer.")==[]
    assert ids("I see Clara Mercerfield.",offer="I could speak with Clara Mercer.")==[]
    # Keep the other visitor available even when Clara's evidence is invalid.
    def selected():
        return ids(scene, offer="I could speak with Clara Mercer.")
    failures = []
    def probe(label, statement, args=()):
        db.execute("SAVEPOINT probe")
        try:
            if label == "nontext testimony":
                db.execute("UPDATE memories SET text='123' WHERE id='clara'")
            db.execute(statement, args)
            assert db.execute("SELECT changes()").fetchone()[0] == 1
            result = selected()
            if result or ids(scene, offer="I could converse with Edith Vale.") != ["edith"]:
                failures.append((label, result))
        except sqlite3.DatabaseError as exc:
            failures.append((label, str(exc)))
        finally:
            db.execute("ROLLBACK TO probe")
            db.execute("RELEASE probe")
        assert selected() == ["clara"]
    for fragment in ("ÉClara Mercer", "Clara Merceré", "Clara Mercer\u0301"):
        if ids(fragment):
            failures.append(("partial Unicode name", fragment))
    assert ids("“Clara Mercer”") == ["clara"]
    assert ids("ÉClara Mercer, then Clara Mercer.") == ["clara"]
    for tags in ('[" PRIVATE_ONLY "]', '[["protected"]]', '{"private_only":true}', 'null', '{'):
        probe("privacy " + tags, "UPDATE memories SET tags_json=? WHERE id='clara'", (tags,))
    for table, field, where, keys in (
        ("events", "payload_json", "id='clara'", ("actor", "text")),
        ("meta", "value", "key='expression:event-intent:clara'", ("actor", "memory_id", "status", "intent")),
    ):
        update = f"UPDATE {table} SET {field}=? WHERE {where}"
        original = db.execute(f"SELECT {field} FROM {table} WHERE {where}").fetchone()[0]
        for key in keys:
            probe("duplicate " + key, update, (original[:-1] + ', "' + key + '":"other"}',))
        probe("malformed " + table, update, ("{",))
    probe("nontext testimony", "UPDATE events SET payload_json=json_set(payload_json,'$.text',123) WHERE id='clara'", ())
    assert not failures, failures
    print("Unicode boundaries, privacy, testimony, intent and malformed-row isolation passed")
    db.execute("UPDATE meta SET value=json_set(value,'$.intent','defer') WHERE key='expression:event-intent:clara'")
    assert ids(scene,offer="I could speak with Clara Mercer.")==[]
    db.execute("UPDATE meta SET value=json_set(value,'$.intent','consider_reply','$.status','superseded') WHERE key='expression:event-intent:clara'")
    assert ids(scene,offer="I could speak with Clara Mercer.")==[]
    db.execute("UPDATE events SET payload_json=json_set(payload_json,'$.text','different') WHERE id='clara'")
    assert ids("I see Clara Mercer.") == []
print("Situated social recall: actor matching, source ownership, chronology, privacy and source linkage passed")
