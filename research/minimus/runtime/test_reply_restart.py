"""Run after compiling test_reply_restart.c as reply_test."""
import ast
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import test_reply_binding as fixture

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "reply.db"
    db = fixture.db
    # Start before candidate binding. Both incoming questions are eligible.
    db.executescript("""
        DELETE FROM memories WHERE id='heard';
        DELETE FROM rt10_memory_owned WHERE id='heard';
        DELETE FROM meta;
        CREATE TABLE thoughts(id,trigger,tick,generated_by);
        CREATE TABLE policy_decisions(id,tick,trigger,selected_action,state_pressure_json);
        INSERT INTO policy_decisions VALUES('p',9,'native_situated_source_choice','converse','{}');
        INSERT INTO meta VALUES('expression:tower-intent:p',
            '{"status":"prepared","prepared_tick":9,"observation_memory_id":"body"}');
    """)
    for actor, mid, eid, tick in [("Henry","h","other",7), ("Rosa","heard","ask",8)]:
        text = f"I hear {actor} say: Are you tired?"
        incoming = dict(fixture.incoming, actor=actor, memory_id=mid, event_id=eid,
                        source=actor, tick=tick, thought_id="t"+mid, policy_id="d"+mid,
                        content_sha256=("a" if mid == "heard" else "b")*64)
        if actor == "Henry":
            henry = incoming
        moves = dict(incoming, status="segmented", authority="lexical_only")
        db.execute("INSERT INTO meta VALUES(?,?)", ("expression:event-intent:"+eid, json.dumps(incoming)))
        db.execute("INSERT INTO meta VALUES(?,?)", ("expression:heard-moves:"+mid, json.dumps(moves)))
        db.execute("INSERT INTO memories VALUES(?,?,?,1,0,'social','lived_runtime_memory',?,?,'[]')",
                   (mid, text, eid, actor, tick))
        db.execute("INSERT INTO events VALUES(?,0,'social','lived_runtime_memory',?,?,?)",
                   (eid, actor, tick, json.dumps(dict(actor=actor, text=text))))
        db.execute("INSERT INTO rt10_memory_owned VALUES(?)", (mid,))
        db.execute("INSERT INTO thoughts VALUES(?,'event',?,?)", ("t"+mid, tick, "neural_policy:d"+mid))
        db.execute("INSERT INTO policy_decisions VALUES(?,?,'event','approach','{}')", ("d"+mid, tick))

    source = Path(__file__).with_name("certified_situated.h").read_text()
    block = source.split("PHASE141_REPLY_CANDIDATE_BEGIN", 1)[1].split("PHASE141_REPLY_CANDIDATE_END", 1)[0]
    query = ast.literal_eval("(" + block.split("sqlite3_prepare_v2(db,", 1)[1].split(",-1,", 1)[0] + ")")
    for mid, visitor, action, expected in [
        ("h", "Henry", "converse", "Henry"),
        ("heard", "Henry", "converse", None),
        ("h", "Rosa", "converse", None),
        ("heard", "Rosa", "defer", None),
        ("heard", "Rosa", "converse", "Rosa"),
    ]:
        pressure = dict(reply_context=dict(memory_id=mid),
                        offer_appraisals=dict(converse=dict(text=f"I could speak with {visitor}.")))
        db.execute("UPDATE policy_decisions SET state_pressure_json=?,selected_action=? WHERE id='p'",
                   (json.dumps(pressure), action))
        db.execute(query, ("p", 9))
        selected = db.execute("SELECT json_extract(value,'$.reply_candidate.actor') FROM meta WHERE key='expression:tower-intent:p'").fetchone()[0]
        print(mid, visitor, action, selected)
        if selected != expected:
            raise RuntimeError("wrong candidate")
        if selected == "Henry":
            db.execute("UPDATE meta SET value=json_remove(value,'$.reply_candidate') WHERE key='expression:tower-intent:p'")
    db.execute("CREATE TABLE emissions(delivery_key,state,content,content_sha256)")
    db.execute("INSERT INTO emissions VALUES('k','prepared',NULL,NULL)")
    db.commit()
    # Run independent cold-copy arms with an identical selected Rosa encounter.
    cases = (
        ("fatigue", "Are you tired?", "I feel worn out.", "Yes, I am tired."),
        ("not tired", "Are you tired?", "I am not tired.", "No, I am not tired."),
        ("hunger", "Are you hungry?", "I am painfully hungry.", "Yes, I am hungry."),
        ("not hungry", "Are you hungry?", "I am not hungry.", "No, I am not hungry."),
        ("food denial", "Do you need food?", "I am not hungry.", "No, I am not hungry."),
        ("conflict", "Are you hungry?", "I am painfully hungry. I am not hungry.",
         "I heard your question, but I cannot give you a reliable answer."),
        ("quoted denial", "Are you hungry?", 'Henry said "I am not hungry."',
         "I heard your question, but I cannot give you a reliable answer."),
        ("unknown", "Are you hungry?", "I feel well.",
         "I heard your question, but I cannot give you a reliable answer."),
    )
    for label, question, observation, expected in cases:
        disk = sqlite3.connect(path)
        db.backup(disk)
        spoken = "I hear Rosa say: " + question
        disk.execute("UPDATE memories SET text=? WHERE id='heard'", (spoken,))
        disk.execute("UPDATE events SET payload_json=json_set(payload_json,'$.text',?) WHERE id='ask'", (spoken,))
        disk.execute("UPDATE memories SET text=? WHERE id='body'", (observation,))
        disk.execute("UPDATE events SET payload_json=json_object('text',?) WHERE id='obs'", (observation,))
        digest = hashlib.sha256(spoken.encode()).hexdigest()
        disk.execute("UPDATE meta SET value=json_set(value,'$.content_sha256',?) WHERE key IN ('expression:event-intent:ask','expression:heard-moves:heard')", (digest,))
        disk.execute("CREATE TEMP TABLE rt10_memory_owned AS SELECT id FROM memories")
        disk.execute("UPDATE meta SET value=json_remove(value,'$.reply_candidate') WHERE key='expression:tower-intent:p'")
        disk.execute(query, ("p", 9))
        chosen = json.loads(disk.execute("SELECT value FROM meta WHERE key='expression:tower-intent:p'").fetchone()[0])["reply_candidate"]
        assert chosen == dict(event_id="ask", memory_id="heard", actor="Rosa", content_sha256=digest)
        disk.commit()
        disk.close()
        print(label + ": " + expected, flush=True)
        subprocess.run([Path(__file__).resolve().with_name("reply_test"), path, expected], check=True)
        disk = sqlite3.connect(path)
        rows = dict(disk.execute("SELECT key,value FROM meta"))
        if rows["expression:event-intent:other"] != json.dumps(henry):
            raise RuntimeError("Henry changed")
        if json.loads(rows["expression:event-intent:ask"])["status"] != "responded":
            raise RuntimeError("Rosa unresolved")
        disk.close()
        path.unlink()
    print("All eight arms: Rosa responded, Henry byte-identical after reopen")
