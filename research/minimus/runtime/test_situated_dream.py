"""Exercise the production situated dream-selection SQL, not an alternate model.

Synthetic rows isolate provenance, ownership, epoch and chronology. Whole
brain custody, source digest validation and changed decisions require native tests.
"""
import hashlib
import json
import pathlib
import re
import sqlite3

source = pathlib.Path(__file__).with_name("certified_situated.h").read_text()
body = source.split("static int co_situated_dream_owned(", 1)[1].split('#include "certified_prospective.h"', 1)[0]
literal = body.split("if(sqlite3_prepare_v2(db,", 1)[1].split(",-1,&q,NULL)", 1)[0]
sql = "".join(json.loads(t) for t in re.findall(r'"(?:\\.|[^"\\])*"', literal))
prefix = "virtual-world:small-tower:test:action:"
journal_prefix = "phantasmagorium:minimus-event:"

with sqlite3.connect(":memory:") as db:
    db.executescript("""
        CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
        CREATE TABLE memories(id TEXT PRIMARY KEY,source TEXT,text TEXT,
          active INTEGER,external INTEGER,kind TEXT,evidence_class TEXT,created_tick INTEGER);
        CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);
        INSERT INTO meta VALUES('tick','not JSON');
    """)
    def owned(mid):
        db.execute("INSERT INTO rt10_memory_owned VALUES(?)", (mid,))
    def night(mid, tick, scope=prefix, prior=None, day=None):
        day = tick if day is None else day
        src = scope + mid
        digest = hashlib.sha256(src.encode()).hexdigest()
        key = journal_prefix + digest
        db.execute("INSERT INTO memories VALUES(?,?,?,1,0,'action','lived_runtime_memory',?)",
                   (mid, src, "sleep", tick))
        owned(mid)
        report = "A possible association " + mid
        data = dict(version="minimus-compact-native-v1", source_memory_id=mid,
                    source_sha256=digest, operation="sleep", report=report, night=day,
                    epistemic_status="dreamed_not_lived", factual_memory_eligible=False,
                    world_authority=False, motor_authority=False)
        if prior is not None:
            prior_key, prior_id, prior_report = prior
            prior_day = day if prior_key == key else json.loads(db.execute("SELECT value FROM meta WHERE key=?", (prior_key,)).fetchone()[0])["night"]
            recall = "recall_" + mid
            data.update(recollection_memory_id=recall, recalled_event_key=prior_key,
                        recalled_source_memory_id=prior_id, recalled_night=prior_day)
            db.execute("INSERT INTO memories VALUES(?,?,?,1,1,'dream_recollection','dreamed_not_lived',?)",
                       (recall, "phantasmagorium:dream-recollection:" + digest,
                        "I recall a dream: " + prior_report, tick))
            owned(recall)
        db.execute("INSERT INTO meta VALUES(?,?)", (key, json.dumps(data)))
        return key, mid, report
    def select(wake=100):
        return db.execute(sql, (prefix, wake)).fetchall()
    assert select() == []
    prior = night("prior", 10)
    assert select() == []
    current = night("current", 20, prior=prior)
    result = select()
    assert len(result) == 1 and result[0][0] == "I recall a dream: " + prior[2]
    assert result[0][1] == prefix + "current" and result[0][3] == prefix + "prior"
    assert result[0][5] == "recall_current"
    assert select(20) == []
    night("foreign", 30, scope="virtual-world:small-tower:foreign:action:", prior=prior)
    assert select() == result
    db.execute("DELETE FROM rt10_memory_owned WHERE id='recall_current'")
    assert select() == []
    owned("recall_current")
    db.execute("UPDATE meta SET value=json_set(value,'$.factual_memory_eligible',json('true')) WHERE key=?", (prior[0],))
    assert select() == []
    db.execute("UPDATE meta SET value=json_set(value,'$.factual_memory_eligible',json('false')) WHERE key=?", (prior[0],))
    assert select() == result
    db.execute("UPDATE memories SET text='I recall a dream: unlinked' WHERE id='recall_current'")
    assert select() == []
    db.execute("UPDATE memories SET text=? WHERE id='recall_current'", (result[0][0],))
    db.execute("UPDATE memories SET created_tick=21 WHERE id='prior'")
    assert select() == []
    db.execute("UPDATE memories SET created_tick=10 WHERE id='prior'")
    assert select() == result
    db.execute("UPDATE memories SET created_tick=20 WHERE id='prior'")
    assert select() == []
    db.execute("UPDATE memories SET created_tick=10 WHERE id='prior'")
    assert select() == result
    # The native donor can recall the just-completed night. It is a genuine
    # nonfactual recollection, not a circular factual claim.
    db.execute("UPDATE meta SET value=json_set(value,'$.recalled_event_key',?,'$.recalled_source_memory_id','current','$.recalled_night',20) WHERE key=?", (current[0], current[0]))
    db.execute("UPDATE memories SET text=? WHERE id='recall_current'", ("I recall a dream: " + current[2],))
    immediate = select()
    assert len(immediate) == 1 and immediate[0][0] == "I recall a dream: " + current[2]
    assert immediate[0][1] == immediate[0][3] == prefix + "current"
    assert immediate[0][5] == "recall_current"
    assert select(20) == []
    db.execute("UPDATE meta SET value=json_set(value,'$.recalled_night',10) WHERE key=?", (current[0],))
    assert select() == []
    db.execute("UPDATE meta SET value=json_set(value,'$.recalled_event_key',?,'$.recalled_source_memory_id','prior','$.recalled_night',10) WHERE key=?", (prior[0], current[0]))
    db.execute("UPDATE memories SET text=? WHERE id='recall_current'", (result[0][0],))
    assert select() == result
print("Situated dream SQL: empty history, immediate and earlier recall, chronology, epoch, ownership, factual promotion and report linkage passed")
