"""Inspect the genuine prospective-life run after it finishes."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

directory = Path(sys.argv[1])
with sqlite3.connect(directory/"native.sqlite3") as db:
    rows = db.execute(
        "SELECT content,content_sha256,state,before_tick,delivery_key FROM emissions ORDER BY before_tick").fetchall()
    recorded = []
    for content,digest,state,tick,key in rows:
        pid=key.removeprefix("tower-conversation:")
        public = (directory/"native.sqlite3.written-transcript"/(pid+".txt")).read_bytes()
        assert state=="acknowledged" and public==content.encode() and hashlib.sha256(public).hexdigest()==digest
        recorded.append(dict(tick=tick,policy_id=pid,words=content,sha256=digest))
assert len(recorded)>1
assert sum(x["words"]=="Rosa, what brings you to the tower today?" for x in recorded)==1
assert all(x["words"]!="Good day. What brings you to the tower today?" for x in recorded)
print(json.dumps(dict(deliveries=recorded,named_openers=1,
    generic_followups=sum(x["words"]=="Good day. I am glad to have another opportunity to talk." for x in recorded)),indent=2))
