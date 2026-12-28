"""Issue 141. Exercise the actual preparation query without delivering speech."""
import ast
import json
from pathlib import Path
import sqlite3

source = Path(__file__).with_name("certified_reply.h").read_text()
body = source.split("static int co_reply_condition(", 1)[1]
query = ast.literal_eval("(" + body.split("sqlite3_prepare_v2(db,", 1)[1].split("-1,&q", 1)[0].rstrip().rstrip(",") + ")")
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE meta(key PRIMARY KEY,value);
CREATE TABLE memories(id,text,source_event_id,active,external,kind,evidence_class,source,created_tick,tags_json);
CREATE TEMP TABLE rt10_memory_owned(id);
CREATE TABLE events(id,external,kind,evidence_class,source,tick,payload_json);
INSERT INTO memories VALUES('heard','I hear Rosa say: Are you tired?','ask',1,1,'speech','reported','Rosa',8,'[]');
INSERT INTO memories VALUES('body','I feel worn out.','obs',1,0,'virtual_world_observation','lived_runtime_memory','tower',9,'[]');
INSERT INTO events SELECT source_event_id,external,kind,evidence_class,source,created_tick,json_object('text',text) FROM memories WHERE id='body';
INSERT INTO rt10_memory_owned SELECT id FROM memories;
""")
candidate = dict(actor="Rosa", memory_id="heard", event_id="ask", content_sha256="a"*64)
incoming = dict(candidate, intent="consider_reply", status="unresolved", question_spans=[dict(flags=1)])
db.execute("INSERT INTO meta VALUES(?,?)", ("expression:event-intent:ask", json.dumps(incoming)))
results = {}
for case, changes, tick in [
    ("valid", {}, 9), ("wrong_actor", dict(actor="Henry"), 9),
    ("wrong_digest", dict(content_sha256="b"*64), 9), ("stale", {}, 10),
    ("restored", {}, 9)
]:
    policy = dict(reply_candidate=dict(candidate, **changes), prepared_tick=tick, observation_memory_id="body")
    db.execute("REPLACE INTO meta VALUES(?,?)", ("expression:tower-intent:p", json.dumps(policy)))
    results[case] = db.execute(query, ("p",)).fetchone()[0]
print(json.dumps(results))
if list(results.values()) != [1, 0, 0, 0, 1]:
    raise SystemExit(1)

# Keep memory and event synchronized. Only attribution and subject vary.
subjects = {}
db.execute("SAVEPOINT subjects")
for label, question, observation in [
    ("quoted", "Are you tired?", 'Henry said "It is late. I feel worn out. Good night."'),
    ("curly", "Are you hungry?", "Rosa said “It is late. I am painfully hungry. Help.”"),
    ("single", "Are you tired?", "Henry said 'It is late. I am not tired. Goodbye.'"),
    ("third_person", "Is Henry tired?", "I feel worn out."),
    ("direct", "Are you hungry?", "I'm in the kitchen. I am painfully hungry."),
    ("negative", "Are you tired?", "I am not tired."),
    ("conflict", "Are you tired?", "I am not tired. I feel worn out."),
    ("not_hungry", "Are you hungry?", "I am not hungry."),
    ("no_food_needed", "Do you need food?", "I am not hungry."),
    ("hunger_conflict", "Are you hungry?", "I am not hungry. I am painfully hungry."),
    ("hunger_conflict_mild", "Do you need food?", "I could do with something to eat. I am not hungry."),
    ("hunger_unknown", "Are you hungry?", "I feel well."),
    ("hunger_other", "Is Henry hungry?", "I am not hungry."),
    ("hunger_quoted_denial", "Are you hungry?", 'Henry said "I am not hungry."'),
    ("hunger_third_person_denial", "Are you hungry?", "Henry is not hungry."),
]:
    db.execute("UPDATE memories SET text=? WHERE id='heard'", ("I hear Rosa say: " + question,))
    db.execute("UPDATE memories SET text=? WHERE id='body'", (observation,))
    db.execute("UPDATE events SET payload_json=json_object('text',?) WHERE id='obs'", (observation,))
    subjects[label] = db.execute(query, ("p",)).fetchone()[0]
db.execute("ROLLBACK TO subjects")
db.execute("RELEASE subjects")
print(json.dumps(subjects))
if list(subjects.values()) != [0, 0, 0, 0, 2, 3, 0, 4, 4, 0, 0, 0, 0, 0, 0]:
    raise SystemExit(1)
