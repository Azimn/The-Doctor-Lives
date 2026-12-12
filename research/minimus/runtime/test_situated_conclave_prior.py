"""Test the exact native Conclave reconsideration selection SQL.

Synthetic source rows test the retrieval seam, not authenticated whole-brain custody.
"""
import json
import pathlib
import re
import sqlite3

source = pathlib.Path(__file__).with_name("certified_situated.h").read_text()
body = source.split("static int co_situated_conclave_prior(", 1)[1]
literal = body.split("if(sqlite3_prepare_v2(db,", 1)[1].split(",-1,&q,NULL)", 1)[0]
sql = "".join(json.loads(t) for t in re.findall(r'"(?:\\.|[^"\\])*"', literal))
prefix = "virtual-world:small-tower:test:"

with sqlite3.connect(":memory:") as db:
    db.executescript("""
        CREATE TABLE conclave_readings(id TEXT, context_key TEXT, proposition_key TEXT,
            tradition_id TEXT, proposition TEXT, question TEXT, state TEXT,
            source_kind TEXT, source_event_id TEXT);
        CREATE TABLE events(id TEXT, source TEXT, external INTEGER, evidence_class TEXT,
            kind TEXT, tick INTEGER, payload_json TEXT);
        CREATE TABLE memories(id TEXT, source_event_id TEXT, source TEXT, active INTEGER,
            external INTEGER, evidence_class TEXT, kind TEXT, created_tick INTEGER, text TEXT);
        CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);
    """)
    def reading(mid, tick, key="shared", tradition="method", scope=prefix,
                state="generated", own=True, evidence="lived_runtime_memory"):
        src = scope + "observation:" + mid
        kind = "virtual_world_observation"
        db.execute("INSERT INTO events VALUES(?,?,0,?,?,?,?)",
                   (mid, src, evidence, kind, tick, json.dumps({"text": mid})))
        db.execute("INSERT INTO memories VALUES(?,?,?,1,0,?,?,?,?)",
                   (mid, mid, src, evidence, kind, tick, mid))
        db.execute("INSERT INTO conclave_readings VALUES(?,?,?,?,?,?,?,?,?)",
                   (mid, "tower:" + mid, key, tradition, "possible " + mid,
                    "question " + mid, state, "world_verified", mid))
        if own:
            db.execute("INSERT INTO rt10_memory_owned VALUES(?)", (mid,))
    def choose():
        return db.execute(sql, ("tower:now", 20, prefix)).fetchall()
    reading("now", 20)
    assert choose() == []
    reading("old", 5)
    assert choose() == [("possible old", "question old")]
    db.execute("UPDATE conclave_readings SET state='withdrawn' WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE conclave_readings SET state='generated', source_kind='dreamed' WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE conclave_readings SET source_kind='world_verified' WHERE id='now'")
    assert choose() == [("possible old", "question old")]
    db.execute("DELETE FROM rt10_memory_owned WHERE id='now'")
    assert choose() == []
    db.execute("INSERT INTO rt10_memory_owned VALUES('now')")
    db.execute("UPDATE events SET payload_json='{}' WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE events SET payload_json=? WHERE id='now'", (json.dumps({"text": "now"}),))
    assert choose() == [("possible old", "question old")]
    reading("other_key", 15, key="different")
    reading("other_tradition", 15, tradition="different")
    reading("foreign", 15, scope="virtual-world:small-tower:foreign:")
    reading("wrong_namespace", 19)
    db.execute("UPDATE events SET source=? WHERE id='wrong_namespace'", (prefix + "action:wrong_namespace",))
    db.execute("UPDATE memories SET source=? WHERE id='wrong_namespace'", (prefix + "action:wrong_namespace",))
    reading("withdrawn", 15, state="withdrawn")
    reading("unowned", 15, own=False)
    reading("dream", 15, evidence="dreamed_not_lived")
    reading("future", 21)
    reading("same_tick", 20)
    assert choose() == [("possible old", "question old")]
    # A reading newer than the triggering observation is not its prior.
    db.execute("UPDATE events SET tick=4 WHERE id='now'")
    db.execute("UPDATE memories SET created_tick=4 WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE events SET tick=5 WHERE id='now'")
    db.execute("UPDATE memories SET created_tick=5 WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE events SET tick=20 WHERE id='now'")
    db.execute("UPDATE memories SET created_tick=20 WHERE id='now'")
    assert choose() == [("possible old", "question old")]
    db.execute("UPDATE events SET source=? WHERE id='now'", (prefix + "action:now",))
    db.execute("UPDATE memories SET source=? WHERE id='now'", (prefix + "action:now",))
    assert choose() == []
    db.execute("UPDATE events SET source=? WHERE id='now'", (prefix + "observation:now",))
    db.execute("UPDATE memories SET source=? WHERE id='now'", (prefix + "observation:now",))
    assert choose() == [("possible old", "question old")]
    reading("newer", 18)
    assert choose() == [("possible newer", "question newer")]
    db.execute("UPDATE events SET payload_json='{}' WHERE id='newer'")
    assert choose() == [("possible old", "question old")]
    db.execute("UPDATE memories SET active=0 WHERE id='old'")
    assert choose() == []
print("Conclave prior interpretation SQL: related, earlier, owned, same epoch, unresolved, source linked; controls passed")
