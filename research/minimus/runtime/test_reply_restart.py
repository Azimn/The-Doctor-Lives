"""Run after compiling test_reply_restart.c as reply_test."""
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import test_reply_binding as fixture

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "reply.db"
    db = fixture.db
    henry = dict(fixture.incoming, actor="Henry", event_id="other", memory_id="h",
                 content_sha256="b"*64)
    db.execute("INSERT INTO meta VALUES('expression:event-intent:other',?)", (json.dumps(henry),))
    db.execute("UPDATE meta SET value=json_set(value,'$.status','prepared') WHERE key='expression:tower-intent:p'")
    db.execute("CREATE TABLE emissions(delivery_key,state,content,content_sha256)")
    db.execute("INSERT INTO emissions VALUES('k','prepared',NULL,NULL)")
    db.commit()
    disk = sqlite3.connect(path)
    db.backup(disk)
    disk.close()
    subprocess.run([Path(__file__).resolve().with_name("reply_test"), path], check=True)
    disk = sqlite3.connect(path)
    rows = dict(disk.execute("SELECT key,value FROM meta"))
    if rows["expression:event-intent:other"] != json.dumps(henry):
        raise RuntimeError("Henry changed")
    if json.loads(rows["expression:event-intent:ask"])["status"] != "responded":
        raise RuntimeError("Rosa unresolved")
    disk.close()
    print("Rosa responded, Henry byte-identical after reopen")
