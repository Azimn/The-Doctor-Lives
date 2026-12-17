"""Execute exact native question-history SQL. Synthetic custody rows only."""
import json
import pathlib
import re
import sqlite3

source = pathlib.Path(__file__).with_name("certified_situated.h").read_text()
body = source.split("static int expression_prepare_conversation(",1)[1]
sql = body.split('sqlite3_prepare_v2(db,"SELECT coalesce(max(CASE',1)[1].split('",-1,&q,NULL)',1)[0]
sql = "SELECT coalesce(max(CASE" + sql
question = "Good day. What brings you to the tower today?"
addressed = "Rosa, what brings you to the tower today?"
prefix = "I see my words appear in the conversation: “"
suffix = "”"

with sqlite3.connect(":memory:") as db:
    db.executescript("""
    CREATE TABLE emissions(delivery_key TEXT, state TEXT, sink_id TEXT,
        before_tick INTEGER, before_neural_tick INTEGER, content TEXT);
    CREATE TABLE memories(id TEXT,source TEXT,source_event_id TEXT,active INTEGER,
        external INTEGER,kind TEXT,evidence_class TEXT,created_tick INTEGER,text TEXT);
    CREATE TABLE events(id TEXT,source TEXT,kind TEXT,external INTEGER,
        evidence_class TEXT,tick INTEGER,payload_json TEXT);
    CREATE TABLE minimus_native_requests(id TEXT,prior_tick INTEGER,final_tick INTEGER);
    CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);
    """)
    def asked():
        return db.execute(sql,(20,prefix,suffix,question,addressed)).fetchone()[0]
    def add(content):
        key="tower-conversation:p"; src="local-emission:"+key
        text=prefix+content+suffix
        db.execute("INSERT INTO emissions VALUES(?,?,?,?,?,?)",(key,"acknowledged","local-written-transcript",10,8,content))
        db.execute("INSERT INTO memories VALUES(?,?,?,1,0,'confirmed_written_utterance','lived_runtime_memory',11,?)",("m",src,"e",text))
        db.execute("INSERT INTO events VALUES(?,?,'confirmed_written_utterance',0,'lived_runtime_memory',11,?)",("e",src,json.dumps({"text":text})))
        db.execute("INSERT INTO minimus_native_requests VALUES('tower-expression:p',8,9)")
        db.execute("INSERT INTO rt10_memory_owned VALUES('m')")
    assert asked()==0
    add("Good day.")
    assert asked()==0
    db.execute("UPDATE emissions SET content=?",(question,))
    assert asked()==0 # altered output is not self-heard
    text=prefix+question+suffix
    db.execute("UPDATE memories SET text=?",(text,))
    assert asked()==0 # mismatched event
    db.execute("UPDATE events SET payload_json=?",(json.dumps({"text":text}),))
    assert asked()==1
    assert db.execute(sql,(20,prefix,suffix,question,addressed)).fetchone()==(1,11)
    db.execute("DELETE FROM rt10_memory_owned")
    assert asked()==0
    db.execute("INSERT INTO rt10_memory_owned VALUES('m')")
    assert asked()==1
    db.execute("UPDATE emissions SET content=content")
    assert asked()==1
    controls=(
        ("UPDATE emissions SET state='prepared'","UPDATE emissions SET state='acknowledged'"),
        ("UPDATE emissions SET sink_id='other'","UPDATE emissions SET sink_id='local-written-transcript'"),
        ("UPDATE emissions SET before_tick=20","UPDATE emissions SET before_tick=10"),
        ("UPDATE memories SET active=0","UPDATE memories SET active=1"),
        ("UPDATE memories SET external=1","UPDATE memories SET external=0"),
        ("UPDATE memories SET evidence_class='dreamed_not_lived'","UPDATE memories SET evidence_class='lived_runtime_memory'"),
        ("UPDATE events SET external=1","UPDATE events SET external=0"),
        ("UPDATE minimus_native_requests SET final_tick=8","UPDATE minimus_native_requests SET final_tick=9"),
    )
    for bad,restore in controls:
        db.execute(bad)
        assert asked()==0,bad
        db.execute(restore)
        assert asked()==1,restore
    db.execute("DELETE FROM events")
    db.execute("DELETE FROM memories")
    db.execute("DELETE FROM emissions")
    db.execute("DELETE FROM minimus_native_requests")
    db.execute("DELETE FROM rt10_memory_owned")
    add(addressed)
    assert asked()==1  # an owned addressed question also inhibits repetition
print("Expression question history: intact, lesion, sham, restoration and 8 receipt controls passed")
