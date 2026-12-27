"""09A. Exercise both production SQLite selectors with competing readings."""
import json
import re
import sqlite3
from pathlib import Path

source = Path(__file__).with_name("certified_situated.h").read_text()
db = sqlite3.connect(":memory:")
db.execute("""CREATE TABLE conclave_readings(id,tradition_id,context_key,
    proposition,question,source_event_id,source_kind,state,memory_cues_json)""")


def add(name, event="owned", kind="world_verified", state="generated"):
    db.execute("INSERT INTO conclave_readings VALUES(?,?,?,?,?,?,?,?,?)",
               (name, name, "tower:test", name, name+"?", event, kind, state,
                json.dumps([name, "shared"])))


def select():
    result = []
    for start in ("SELECT proposition,question FROM main.conclave_readings",
                  "WITH ordered AS (SELECT j.value cue"):
        sql, = re.findall('"(' + re.escape(start) + '[^"]+)"', source)
        args = ("tower:test", "owned") if "?2" in sql else ("tower:test",)
        result.append(db.execute(sql, args).fetchall())
    return result


for name in ("agrippan-wheel", "llullian-ars", "brunian-memory",
             "ficinian-temperament", "geomantic-shield"):
    add(name)
baseline = select()
if [len(rows) for rows in baseline] != [5, 6]:
    raise RuntimeError("incomplete baseline")
failures = []
for name, args in (("0foreign", ("other",)), ("0reported", ("owned", "reported")),
                   ("0withdrawn", ("owned", "world_verified", "withdrawn"))):
    db.execute("SAVEPOINT probe")
    add(name, *args)
    pairs, cues = select()
    print(name, "foreign pairs", len(set(pairs)-set(baseline[0])),
          "foreign cues", len(set(cues)-set(baseline[1])))
    db.execute("ROLLBACK TO probe")
    db.execute("RELEASE probe")
    if select() != baseline:
        raise RuntimeError("restore failed")
    if [pairs, cues] != baseline:
        failures.append(name)
if failures:
    raise SystemExit(str(failures))
print("5 pairs, 6 distinct cues, all controls restored")
