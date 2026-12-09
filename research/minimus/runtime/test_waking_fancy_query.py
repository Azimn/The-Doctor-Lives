"""Regression for the exact C waking-fancy SQL in the mixed-format meta store.
Synthetic rows test the query boundary, not subject custody or donor parity.
The real native Tower test separately verifies actual admitted cognition.
"""
import hashlib
import json
import pathlib
import re
import sqlite3

HERE = pathlib.Path(__file__).resolve().parent
PREFIX = "ipseity:tower-history:"
source = (HERE / "certified_situated.h").read_text()
body = source.split("static int co_situated_fancy(", 1)[1].split("static int co_situated(", 1)[0]
literal = body.split("if(sqlite3_prepare_v2(db,", 1)[1].split(",-1,&q,NULL)", 1)[0]
literal = re.sub(r"/\*.*?\*/", "", literal, flags=re.S)
literal = literal.replace(" PREFIX ", " " + json.dumps(PREFIX) + " ")
sql = "".join(json.loads(token) for token in re.findall(r'"(?:\\.|[^"\\])*"', literal))
assert "journals AS MATERIALIZED" in sql and "admissions AS MATERIALIZED" in sql

with sqlite3.connect(":memory:") as db:
    db.executescript("""
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE memories(id TEXT PRIMARY KEY, source TEXT, active INTEGER,
          external INTEGER, evidence_class TEXT, created_tick INTEGER);
        CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);
    """)
    db.executemany("INSERT INTO meta VALUES(?,?)", [
        ("tick", "2"), ("state_version", "15"), ("history_head", "unquoted-digest"),
        ("identity", "Doctor Pretorius"), ("ipseity:tower-history:state:1", "{}"),
        ("other:journal", "not JSON"),
    ])
    epoch = "test"
    prefix = "virtual-world:small-tower:test:action:"
    def selected(tick=100):
        return db.execute(sql, (prefix, tick)).fetchall()
    assert selected() == []
    def add(mid, tick, op="read", scope=prefix, external=0, owned=True, match=True, factual=False):
        src = scope + mid
        digest = hashlib.sha256(src.encode()).hexdigest()
        report = "I imagine " + mid + "."
        journal = dict(version="minimus-compact-native-v1", source_memory_id=mid,
                       source_sha256=digest, operation=op, report=report,
                       epistemic_status="hypothetical_only", factual_memory_eligible=factual,
                       world_authority=False, motor_authority=False)
        entry = dict(phase="imagination", content=[dict(
            organ="Phantasmagorium", attribution="imagined", mode="internal_thought",
            external=True, source_refs=["phantasmagorium:minimus-event:"+digest], text=report if match else "I imagine something else.")])
        db.execute("INSERT INTO memories VALUES(?,?,?,?,?,?)",
                   (mid, src, 1, external, "lived_runtime_memory", tick))
        if owned:
            db.execute("INSERT INTO rt10_memory_owned VALUES(?)", (mid,))
        db.execute("INSERT INTO meta VALUES(?,?)", ("phantasmagorium:minimus-event:"+digest, json.dumps(journal)))
        db.execute("INSERT INTO meta VALUES(?,?)", (PREFIX+"imagination:"+digest, json.dumps(entry)))
        return (report, src, digest)
    older = add("older", 10)
    latest = add("latest", 20, op="rest")
    add("foreign", 30, scope="virtual-world:small-tower:other:action:")
    add("external", 40, external=1)
    add("unowned", 50, owned=False)
    add("mismatch", 60, match=False)
    add("fiction_promoted", 70, factual=True)
    add("sleep", 80, op="sleep")
    add("future", 100)
    legacy = add("legacy_wrong_ref", 90)
    db.execute("UPDATE meta SET value=json_set(value, '$.content[0].source_refs[0]', ?) WHERE key=?",
               ("legacy_wrong_ref", PREFIX+"imagination:"+legacy[2]))
    assert selected() == [legacy]
    db.execute("UPDATE memories SET active=0 WHERE id='legacy_wrong_ref'")
    assert selected() == [latest]
    assert selected(20) == [older]
    assert selected(10) == []
    db.execute("UPDATE memories SET active=0 WHERE id='latest'")
    assert selected() == [older]
    db.execute("INSERT INTO meta VALUES(?,?)", ("phantasmagorium:minimus-event:bad", "not JSON"))
    try:
        selected()
    except sqlite3.OperationalError as err:
        assert "malformed JSON" in str(err)
    else:
        raise AssertionError("malformed journal was silently accepted")
print("Waking fancy exact native SQL: mixed metadata, empty history, latest owned record, age, epoch, external, unowned, mismatched, factual, sleep, inactive and malformed-journal controls passed")
