"""Exercise actual default dream association SQL against temporal cue leakage."""
import json
import pathlib
import re
import sqlite3

source = pathlib.Path(__file__).with_name("retrieval_scope.h").read_text()
literal = source.split("static int dream_association_apply(", 1)[1].split("const char *sql_parts[]={", 1)[1].split("\n };", 1)[0]
sql = "".join(json.loads(x) for x in re.findall(r'"(?:\\.|[^"\\])*"', literal))
with sqlite3.connect(":memory:") as db:
    db.executescript("""
    CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);
    CREATE TABLE memories(id TEXT PRIMARY KEY,source TEXT,text TEXT,active INTEGER,external INTEGER,kind TEXT,evidence_class TEXT,created_tick INTEGER,tags_json TEXT);
    CREATE TEMP TABLE rt10_direct(id TEXT PRIMARY KEY,access REAL,score REAL,query_hits INTEGER,dream_bonus REAL DEFAULT 0);
    CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);
    CREATE TEMP TABLE rt10_query(word TEXT);
    CREATE TEMP TABLE rt10_scope(required INTEGER);
    INSERT INTO rt10_scope VALUES(1);
    """)
    # The ordinary metadata store includes non-JSON identity and custody values.
    # Exercise the production journal isolation with the same retrieval query.
    db.executemany("INSERT INTO meta VALUES(?,?)", [
        ("identity", "Doctor Pretorius"),
        ("history_head", "unquoted-digest"),
        ("phantasmagorium:minimus-event", "not a journal"),
        ("phantasmagorium:minimus-event;outside", "not JSON"),
    ])
    key = "phantasmagorium:minimus-event:abc"
    journal = dict(version="minimus-compact-native-v1",operation="sleep",source_sha256="abc",source_memory_id="sleep",night=1,report="association",epistemic_status="dreamed_not_lived",factual_memory_eligible=False,world_authority=False,motor_authority=False,recollection_memory_id="recall",recalled_event_key=key,recalled_source_memory_id="sleep",recalled_night=1,cue_ids=["old","future"],recalled_cue_ids=["old","future"])
    db.execute("INSERT INTO meta VALUES(?,?)",(key,json.dumps(journal)))
    for mid,tick in (("sleep",10),("old",9),("future",11),("recall",10)):
        recall = mid == "recall"
        db.execute("INSERT INTO memories VALUES(?,?,?,?,?,?,?,?,?)",(mid,"phantasmagorium:dream-recollection:abc" if recall else mid,"I recall a dream: association" if recall else mid,1,int(recall),"dream_recollection" if recall else "action","dreamed_not_lived" if recall else "lived_runtime_memory",tick,"[]"))
        db.execute("INSERT INTO rt10_memory_owned VALUES(?)",(mid,))
        db.execute("INSERT INTO rt10_direct(id,access,score,query_hits) VALUES(?,1,0,1)",(mid,))
    def scores(tick=12):
        db.execute("UPDATE rt10_direct SET score=0,dream_bonus=0")
        db.execute(sql,(tick,))
        return dict(db.execute("SELECT id,score FROM rt10_direct"))
    assert all(v == 0 for v in scores(9).values()), "future recollection cannot influence retrieval"
    assert scores(10)["old"] > 0, "sealed same-tick recall must be accessible to retrieval previews"
    # A malformed in-scope journal must fail closed, unlike unrelated metadata.
    db.execute("INSERT INTO meta VALUES(?,?)", ("phantasmagorium:minimus-event:bad", "not JSON"))
    try:
        scores()
    except sqlite3.OperationalError as err:
        assert "malformed JSON" in str(err)
    else:
        raise AssertionError("malformed dream journal was silently accepted")
    db.execute("DELETE FROM meta WHERE key='phantasmagorium:minimus-event:bad'")
    assert scores()["old"] > 0

    result=scores()
    assert result["old"]>0 and result["future"]==0, result
    db.execute("UPDATE memories SET created_tick=9 WHERE id='future'")
    assert scores()["future"]>0
    # A query-relevant lived cue can activate a lexically unrelated dream.
    db.execute("INSERT INTO rt10_query VALUES('old')")
    db.execute("UPDATE rt10_direct SET query_hits=0")
    db.execute("UPDATE rt10_direct SET query_hits=1 WHERE id='old'")
    assert scores()["old"]>0
    # A fully inaccessible cue must not activate its accessible partner.
    db.execute("UPDATE rt10_direct SET access=0 WHERE id='old'")
    assert scores()["future"]==0
    db.execute("UPDATE rt10_direct SET access=1 WHERE id='old'")
    assert scores()["future"]>0
    assert db.execute("SELECT dream_bonus FROM rt10_direct WHERE id='future'").fetchone()[0]>0
    db.execute("UPDATE rt10_direct SET query_hits=0")
    assert scores()["old"]==0
    db.execute("UPDATE rt10_direct SET query_hits=1 WHERE id='old'")
    db.execute("UPDATE memories SET tags_json='[\"private_only\"]' WHERE id='old'")
    assert scores()["future"]==0
    db.execute("UPDATE memories SET tags_json='[]' WHERE id='old'")
    # A later recollection of an older dream cannot use a post-night cue
    # to activate its otherwise eligible partner.
    prior_key = "phantasmagorium:minimus-event:prior"
    prior = dict(journal, source_sha256="prior", source_memory_id="prior_sleep", night=0)
    db.execute("INSERT INTO memories VALUES(?,?,?,?,?,?,?,?,?)",("prior_sleep","prior_sleep","prior sleep",1,0,"action","lived_runtime_memory",8,"[]"))
    db.execute("INSERT INTO rt10_memory_owned VALUES('prior_sleep')")
    db.execute("INSERT INTO meta VALUES(?,?)",(prior_key,json.dumps(prior)))
    journal.update(recalled_event_key=prior_key,recalled_source_memory_id="prior_sleep",recalled_night=0)
    db.execute("UPDATE meta SET value=? WHERE key=?",(json.dumps(journal),key))
    db.execute("UPDATE memories SET created_tick=7 WHERE id='future'")
    assert scores()["future"]==0, "post-night trigger must not activate an older dream"
    db.execute("UPDATE memories SET created_tick=7 WHERE id='old'")
    assert scores()["future"]>0
    db.execute("DELETE FROM rt10_query")
    db.execute("DELETE FROM rt10_memory_owned WHERE id='future'")
    assert scores()["future"]==0
print("Default dream association: temporal cue exclusion and restoration passed")

# Exercise the actual waking policy admission query with the same retrieval
# output. This is a SQL seam regression, not an autonomous decision test.
policy = pathlib.Path(__file__).with_name("certified_policy.h").read_text()
queries = [json.loads(x) for x in re.findall(r'"(?:\\.|[^"\\])*"', policy)
           if x.startswith('"CREATE TEMP TABLE co_policy_history AS')]
assert len(queries) == 3
situated, waking, neutral = queries
with sqlite3.connect(":memory:") as db:
    db.executescript("""
        CREATE TABLE memory_classifications(memory_id TEXT PRIMARY KEY, autobiographical_class TEXT);
        CREATE TEMP TABLE co_policy_direct(id TEXT PRIMARY KEY, external INTEGER,
            query_hits INTEGER, dream_bonus REAL, score REAL, updated_tick INTEGER, created_tick INTEGER, access REAL DEFAULT 1, text TEXT DEFAULT '', tags_json TEXT DEFAULT '[]');
        INSERT INTO co_policy_direct(id,external,query_hits,dream_bonus,score,updated_tick,created_tick) VALUES
            ('direct',0,1,0,1,1,1),('associated',0,0,.1,2,1,1),
            ('dream',1,0,.2,3,1,1),('unclassified',0,0,.2,4,1,1),
            ('unrelated',0,0,0,5,1,1);
        INSERT INTO memory_classifications VALUES
            ('direct','lived'),('associated','lived'),('dream','lived'),('unrelated','lived');
    """)
    db.execute("CREATE TEMP TABLE rt10_query(word TEXT)")
    db.execute("INSERT INTO rt10_query VALUES('experiment')")
    db.create_function("rt10_token_hit", 2, lambda text, word: int(word in text.split()))
    db.create_function("rt10_tag_hit", 2, lambda tag, word: int(tag == word))
    db.execute("UPDATE co_policy_direct SET text='experiment' WHERE id='direct'")
    def admitted(query):
        db.execute(query)
        result = [r[0] for r in db.execute("SELECT id FROM co_policy_history ORDER BY score DESC")]
        db.execute("DROP TABLE co_policy_history")
        return result
    assert admitted(neutral) == ["direct"]
    assert admitted(waking) == ["associated", "direct"]
    db.execute("UPDATE co_policy_direct SET dream_bonus=0 WHERE id='associated'")
    assert admitted(waking) == ["direct"]
    db.execute("UPDATE co_policy_direct SET dream_bonus=.1 WHERE id='associated'")
    assert admitted(waking) == ["associated", "direct"]
    db.execute("UPDATE co_policy_direct SET access=0 WHERE id='associated'")
    assert admitted(waking) == ["direct"]
    db.execute("UPDATE co_policy_direct SET access=1 WHERE id='associated'")
    assert admitted(waking) == ["associated", "direct"]
    # Situated offers use shared retrieval but their own lexical query.
    assert admitted(situated) == ["associated", "direct"]
    db.execute("UPDATE co_policy_direct SET dream_bonus=0 WHERE id='associated'")
    assert admitted(situated) == ["direct"]
    db.execute("UPDATE co_policy_direct SET dream_bonus=.1 WHERE id='associated'")
    assert admitted(situated) == ["associated", "direct"]
    db.execute("UPDATE co_policy_direct SET access=0 WHERE id='associated'")
    assert admitted(situated) == ["direct"]
    db.execute("UPDATE co_policy_direct SET access=1 WHERE id='associated'")
    db.execute("UPDATE rt10_query SET word='unmatched'")
    assert admitted(situated) == ["associated"]
    db.execute("UPDATE co_policy_direct SET tags_json='[\"unmatched\"]' WHERE id='direct'")
    assert admitted(situated) == ["associated", "direct"]
print("Situated policy: offer-specific lexical admission and dream lesion/restoration passed")
