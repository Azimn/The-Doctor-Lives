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
        CREATE TABLE conclave_support(reading_id TEXT,evidence_ref TEXT,direction TEXT,source_kind TEXT,note TEXT,utc_time TEXT);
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
        return db.execute(sql, ("tower:now", 20, prefix, "now")).fetchall()
    reading("now", 20)
    assert choose() == []
    reading("old", 5)
    assert choose() == [("possible old", "question old", 0)]
    db.execute("UPDATE conclave_readings SET state='withdrawn' WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE conclave_readings SET state='generated', source_kind='dreamed' WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE conclave_readings SET source_kind='world_verified' WHERE id='now'")
    assert choose() == [("possible old", "question old", 0)]
    db.execute("DELETE FROM rt10_memory_owned WHERE id='now'")
    assert choose() == []
    db.execute("INSERT INTO rt10_memory_owned VALUES('now')")
    db.execute("UPDATE events SET payload_json='{}' WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE events SET payload_json=? WHERE id='now'", (json.dumps({"text": "now"}),))
    assert choose() == [("possible old", "question old", 0)]
    for substitute, tick in (("wrong_event", 20), ("stale_event", 19)):
        db.execute("SAVEPOINT substitute")
        reading(substitute, tick, key="unrelated")
        db.execute("UPDATE conclave_readings SET source_event_id=? WHERE id='now'", (substitute,))
        assert choose() == [], substitute
        db.execute("ROLLBACK TO substitute")
        db.execute("RELEASE substitute")
    db.execute("SAVEPOINT stale")
    db.execute("UPDATE events SET tick=19 WHERE id='now'")
    db.execute("UPDATE memories SET created_tick=19 WHERE id='now'")
    assert choose() == []
    db.execute("ROLLBACK TO stale")
    db.execute("RELEASE stale")
    assert choose() == [("possible old", "question old", 0)]
    print("Substituted events and stale wake rejected, original restored")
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
    assert choose() == [("possible old", "question old", 0)]
    # A reading newer than the triggering observation is not its prior.
    db.execute("UPDATE events SET tick=4 WHERE id='now'")
    db.execute("UPDATE memories SET created_tick=4 WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE events SET tick=5 WHERE id='now'")
    db.execute("UPDATE memories SET created_tick=5 WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE events SET tick=20 WHERE id='now'")
    db.execute("UPDATE memories SET created_tick=20 WHERE id='now'")
    assert choose() == [("possible old", "question old", 0)]
    db.execute("UPDATE events SET source=? WHERE id='now'", (prefix + "action:now",))
    db.execute("UPDATE memories SET source=? WHERE id='now'", (prefix + "action:now",))
    assert choose() == []
    db.execute("UPDATE events SET source=? WHERE id='now'", (prefix + "observation:now",))
    db.execute("UPDATE memories SET source=? WHERE id='now'", (prefix + "observation:now",))
    assert choose() == [("possible old", "question old", 0)]
    reading("newer", 18)
    assert choose() == [("possible newer", "question newer", 0)]
    db.execute("UPDATE events SET payload_json='{}' WHERE id='newer'")
    assert choose() == [("possible old", "question old", 0)]
    # Actual evidence links, not lexical similarity, establish support.
    reading("support", 12, key="unrelated")
    reading("oppose", 13, key="unrelated")
    db.execute("INSERT INTO conclave_support VALUES('old','support','for','world_verified','','')")
    assert choose() == [("possible old", "question old", 1)]
    db.execute("INSERT INTO conclave_support VALUES('old','oppose','against','world_verified','','')")
    assert choose() == [("possible old", "question old", 3)]
    # SQLite TEXT affinity can make a numeric payload equal a quoted observation.
    intact = choose()
    for mid, mask in (("now", None), ("old", None), ("support", 2), ("oppose", 1)):
        db.execute("SAVEPOINT typed_event")
        db.execute("UPDATE memories SET text='123' WHERE id=?", (mid,))
        db.execute("UPDATE events SET payload_json=? WHERE id=?", (json.dumps({"text": "123"}), mid))
        assert choose() == intact
        db.execute("UPDATE events SET payload_json=? WHERE id=?", (json.dumps({"text": 123}), mid))
        expected = [] if mask is None else [("possible old", "question old", mask)]
        actual = choose()
        assert actual == expected, (mid, actual, expected)
        db.execute("ROLLBACK TO typed_event")
        db.execute("RELEASE typed_event")
        assert choose() == intact
    # Invalid records must not erase an independent direction of evidence.
    failures = []
    for mid, mask in (("now", None), ("old", None), ("support", 2), ("oppose", 1)):
        expected = [] if mask is None else [("possible old", "question old", mask)]
        for label, payload in (("malformed", "{"), ("duplicate", '{"text":"' + mid + '","text":"other"}')):
            db.execute("SAVEPOINT damaged")
            db.execute("UPDATE events SET payload_json=? WHERE id=?", (payload, mid))
            try:
                actual = choose()
            except sqlite3.DatabaseError as error:
                actual = str(error)
            if actual != expected:
                failures.append((mid, label, actual))
            db.execute("ROLLBACK TO damaged")
            db.execute("RELEASE damaged")
            assert choose() == intact
    assert not failures, failures
    print("Eight damaged Conclave events isolated and all eight restorations exact")
    print("Conclave typed events: current, prior, support and opposition controls passed")
    db.execute("DELETE FROM rt10_memory_owned WHERE id='support'")
    assert choose() == [("possible old", "question old", 2)]
    db.execute("UPDATE conclave_support SET source_kind='dreamed' WHERE evidence_ref='oppose'")
    assert choose() == [("possible old", "question old", 0)]
    db.execute("UPDATE conclave_support SET source_kind='world_verified' WHERE evidence_ref='oppose'")
    db.execute("UPDATE events SET tick=21 WHERE id='oppose'")
    db.execute("UPDATE memories SET created_tick=21 WHERE id='oppose'")
    assert choose() == [("possible old", "question old", 0)]
    # Retain the latest distinct prior for each currently relevant tradition.
    reading("rival_old", 8, key="rival", tradition="second")
    reading("rival_new", 14, key="rival", tradition="second")
    reading("rival_now", 20, key="rival", tradition="second")
    db.execute("UPDATE conclave_readings SET context_key='tower:now',source_event_id='now' WHERE id='rival_now'")
    assert choose() == [("possible rival_new", "question rival_new", 0), ("possible old", "question old", 0)]
    db.execute("UPDATE memories SET active=0 WHERE id='rival_new'")
    assert choose() == [("possible rival_old", "question rival_old", 0), ("possible old", "question old", 0)]
    db.execute("UPDATE conclave_readings SET state='withdrawn' WHERE id='rival_now'")
    db.execute("UPDATE memories SET active=0 WHERE id='old'")
    assert choose() == []

    # A newly generated duplicate must not erase earlier authenticated
    # support. Retain both directions across identical prior readings.
    reading("retained-now", 20, key="retained")
    db.execute("UPDATE conclave_readings SET context_key='tower:now',source_event_id='now' WHERE id='retained-now'")
    reading("retained-old", 2, key="retained")
    reading("retained-new", 12, key="retained")
    db.execute("UPDATE conclave_readings SET proposition='possible retained-old',question='question retained-old' WHERE id='retained-new'")
    reading("retained-for", 7, key="evidence-only")
    reading("retained-against", 15, key="evidence-only")
    db.execute("INSERT INTO conclave_support VALUES('retained-old','retained-for','for','world_verified','','')")
    assert choose() == [("possible retained-old", "question retained-old", 1)]
    db.execute("INSERT INTO conclave_support VALUES('retained-new','retained-against','against','world_verified','','')")
    assert choose() == [("possible retained-old", "question retained-old", 3)]
    # Identical key is insufficient if the actual question changed.
    db.execute("UPDATE conclave_readings SET question='different question' WHERE id='retained-new'")
    assert choose() == [("possible retained-old", "different question", 2)]
    db.execute("UPDATE conclave_readings SET question='question retained-old' WHERE id='retained-new'")
    db.execute("DELETE FROM rt10_memory_owned WHERE id='retained-old'")
    assert choose() == [("possible retained-old", "question retained-old", 2)]
    db.execute("INSERT INTO rt10_memory_owned VALUES('retained-old')")
    assert choose() == [("possible retained-old", "question retained-old", 3)]
    # An explicit evidence link should reopen a prior interpretation even
    # when a fresh draft has no shared key, words or tradition.
    for table in ("conclave_support", "conclave_readings", "memories", "events", "rt10_memory_owned"):
        db.execute("DELETE FROM " + table)
    reading("now", 20, key="unrelated", tradition="second")
    reading("old", 5, key="prior", tradition="first")
    assert choose() == []
    db.execute("INSERT INTO conclave_support VALUES('old','now','against','world_verified','','')")
    expected = [("possible old", "question old", 2)]
    assert choose() == expected
    # Intact, lesion, sham, restored: identical input except ownership.
    db.execute("DELETE FROM rt10_memory_owned WHERE id='now'")
    assert choose() == []
    db.execute("INSERT INTO rt10_memory_owned VALUES('now')")
    assert choose() == expected
    db.execute("UPDATE conclave_readings SET proposition=proposition WHERE id='now'")
    assert choose() == expected
    # Explicit links do not bypass attribution, chronology, or source guards.
    for sql_bad, sql_restore in (
        ("UPDATE conclave_support SET source_kind='dreamed'", "UPDATE conclave_support SET source_kind='world_verified'"),
        ("UPDATE conclave_support SET direction='unknown'", "UPDATE conclave_support SET direction='against'"),
        ("UPDATE memories SET active=0 WHERE id='old'", "UPDATE memories SET active=1 WHERE id='old'"),
        ("UPDATE memories SET active=0 WHERE id='now'", "UPDATE memories SET active=1 WHERE id='now'"),
        ("UPDATE events SET external=1 WHERE id='now'", "UPDATE events SET external=0 WHERE id='now'"),
        ("UPDATE conclave_readings SET state='withdrawn' WHERE id='now'", "UPDATE conclave_readings SET state='generated' WHERE id='now'"),
    ):
        db.execute(sql_bad)
        assert choose() == [], sql_bad
        db.execute(sql_restore)
        assert choose() == expected
    db.execute("UPDATE events SET tick=19 WHERE id='now'")
    db.execute("UPDATE memories SET created_tick=19 WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE events SET tick=20 WHERE id='now'")
    db.execute("UPDATE memories SET created_tick=20 WHERE id='now'")
    assert choose() == expected
    db.execute("UPDATE events SET payload_json='{}' WHERE id='now'")
    assert choose() == []
    db.execute("UPDATE events SET payload_json=? WHERE id='now'", (json.dumps({"text": "now"}),))
    assert choose() == expected
    db.execute("INSERT INTO conclave_support VALUES('old','now','for','world_verified','','')")
    assert choose() == [("possible old", "question old", 3)]
    # Current authenticated evidence must not be masked by a newer reading
    # sharing a symbolic key but asking a different question.
    for table in ("conclave_support", "conclave_readings", "memories", "events", "rt10_memory_owned"):
        db.execute("DELETE FROM " + table)
    reading("now", 20, key="shared", tradition="first")
    reading("old", 5, key="shared", tradition="first")
    reading("newer", 15, key="shared", tradition="first")
    reading("other-old", 12, key="other", tradition="second")
    reading("other-now", 20, key="other", tradition="second")
    db.execute("UPDATE conclave_readings SET context_key='tower:now',source_event_id='now' WHERE id='other-now'")
    assert choose() == [("possible newer", "question newer", 0), ("possible other-old", "question other-old", 0)]
    db.execute("INSERT INTO conclave_support VALUES('old','now','against','world_verified','','')")
    intact = [("possible old", "question old", 2), ("possible other-old", "question other-old", 0)]
    assert choose() == intact
    # Lesion removes the specific evidence, not the underlying owned memory.
    db.execute("DELETE FROM conclave_support WHERE reading_id='old'")
    assert choose() == [("possible newer", "question newer", 0), ("possible other-old", "question other-old", 0)]
    db.execute("INSERT INTO conclave_support VALUES('old','now','against','world_verified','','')")
    assert choose() == intact
    db.execute("UPDATE conclave_support SET note=note WHERE reading_id='old'")
    assert choose() == intact
    db.execute("UPDATE conclave_support SET source_kind='reported' WHERE reading_id='old'")
    assert choose()[0] == ("possible newer", "question newer", 0)
    db.execute("UPDATE conclave_support SET source_kind='world_verified' WHERE reading_id='old'")
    assert choose() == intact
    # Conflicting evidence stays four-valued; scheduling metadata is not truth.
    db.execute("INSERT INTO conclave_support VALUES('old','now','for','world_verified','','')")
    assert choose()[0] == ("possible old", "question old", 3)
    # Independent current evidence also has priority over the three-reading
    # context budget, even when its original observation was oldest.
    for i in range(3):
        reading("distractor-old"+str(i), 16+i, key="d"+str(i), tradition="d"+str(i))
        reading("distractor-now"+str(i), 20, key="d"+str(i), tradition="d"+str(i))
        db.execute("UPDATE conclave_readings SET context_key='tower:now',source_event_id='now' WHERE id=?", ("distractor-now"+str(i),))
    assert choose() == [("possible old", "question old", 3), ("possible distractor-old2", "question distractor-old2", 0), ("possible distractor-old1", "question distractor-old1", 0)]
print("Conclave prior interpretation SQL: related, earlier, owned, same epoch, unresolved, source linked; controls passed")


# Actor recall is ordinary situated context, not proof of testimony truth.
# Execute the actual selector; receipt validation remains in native C.
social_body = source.split("static int co_situated_social_recall(", 1)[1]
social_literal = social_body.split("if(sqlite3_prepare_v2(db,", 1)[1].split(",-1,&q,NULL)", 1)[0]
social_sql = "".join(json.loads(t) for t in re.findall(r'"(?:\\.|[^"\\])*"', social_literal))
social_prefix = "virtual-world:small-tower:test:observation:"
with sqlite3.connect(":memory:") as db:
    db.executescript("""
        CREATE TABLE events(id TEXT,kind TEXT,external INTEGER,evidence_class TEXT,
            source TEXT,tick INTEGER,payload_json TEXT);
        CREATE TABLE memories(id TEXT,source TEXT,created_tick INTEGER,source_event_id TEXT,
            kind TEXT,active INTEGER,external INTEGER,evidence_class TEXT,text TEXT,tags_json TEXT);
        CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);
        CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);
    """)
    def encounter(mid, actor, tick, scope=social_prefix, tags=()):
        src = scope + mid
        line = "I recall an attributed encounter."
        db.execute("INSERT INTO events VALUES(?, 'social',0,'lived_runtime_memory',?,?,?)",
                   (mid,src,tick,json.dumps(dict(actor=actor,text=line))))
        db.execute("INSERT INTO memories VALUES(?,?,?,?,'social',1,0,'lived_runtime_memory',?,?)",
                   (mid,src,tick,mid,line,json.dumps(tags)))
        db.execute("INSERT INTO rt10_memory_owned VALUES(?)",(mid,))
    def recalls(observation, wake=100):
        return [row[0] for row in db.execute(social_sql,(social_prefix,wake,observation,None))]
    encounter("ann","Ann",1)
    encounter("anna","Anna",2)
    encounter("annlee","Ann Lee",3)
    assert recalls("Anna spoke before Ann.") == ["anna","ann"]
    assert recalls("Annabelle met ANN.") == ["ann"]
    assert recalls("Ann_2 and Ann-3") == []
    assert recalls("Annabelle only") == []
    assert recalls("Ann Lee arrived.") == ["annlee","ann"]
    assert recalls("Ann",1) == []
    encounter("foreign","Ann",5,scope="virtual-world:small-tower:foreign:observation:")
    encounter("private","Ann",6,tags=("private_only",))
    encounter("unowned","Ann",7)
    db.execute("DELETE FROM rt10_memory_owned WHERE id='unowned'")
    assert recalls("Ann") == ["ann"]
    # The C caller checks native source receipts in newest-first order.
    # No unauthenticated candidate window may hide an older valid receipt.
    for i in range(9):
        encounter("recent"+str(i),"Ann",10+i)
    assert recalls("Ann") == ["recent"+str(i) for i in reversed(range(9))]+["ann"]
print("Situated actor recall: later exact mention, boundaries, chronology, provenance and receipt-candidate coverage passed")
