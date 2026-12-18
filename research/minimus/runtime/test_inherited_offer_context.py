"""Check production gate SQL at the owned-history seam, with synthetic rows.

Exact native token projection is separately exercised by matched Tower runs.
The ASCII cases here use the same stop list and equality rule.
"""
import json
import pathlib
import re
import sqlite3

here = pathlib.Path(__file__).resolve().parent
source = (here/"certified_policy.h").read_text()
sql = json.loads(re.search(r'"INSERT INTO co_history_context_held SELECT[^"]+"',source)[0])
stop = set(re.findall(r'"([a-z]+)"',
                     (here/"policy_bridge.h").read_text().split("const char *stop[]={",1)[1].split("};",1)[0]))
def words(s):
    return set(re.findall(r"[a-z0-9']{3,}", s.lower()))-stop
with sqlite3.connect(":memory:") as db:
    db.create_function("rt10_exact_overlap",2,lambda text,context: int(bool(words(text)&words(context))))
    db.executescript("""CREATE TABLE co_policy_history(id TEXT PRIMARY KEY, kind TEXT NOT NULL, text TEXT NOT NULL);
    CREATE TABLE co_history_context_held(id TEXT PRIMARY KEY);""")
    db.executemany("INSERT INTO co_policy_history VALUES(?,?,?)",[
        ("inherited","relationship_history","Henry praised my research as evidence for a new world."),
        ("lived","virtual_world_observation","I walked through the garden."),
        ("private_lived","self_note","The note was not about Henry."),
        ("another","relationship_history","Elizabeth studied the folios."),
    ])
    def held(context):
        db.execute("DELETE FROM co_history_context_held")
        db.execute(sql,(context,))
        return {i for i, in db.execute("SELECT id FROM co_history_context_held")}
    assert held("I see a garden. I could walk.") == {"inherited","another"}
    assert held("I see Henry. I could converse.") == {"another"}
    assert held("I could read the folios.") == {"inherited"}
    assert held("I am with the other.") == {"inherited","another"}
    assert held("I am with Henryson.") == {"inherited","another"}
    assert db.execute("SELECT count(*) FROM co_policy_history").fetchone()==(4,)
print("Offer pressure gate: ungrounded, directly grounded, neutral, boundary, and no history mutation passed")
