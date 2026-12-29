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

# A broken association must not suppress other traditions or invent a cue.
for name, _ in baseline[0]:
    db.execute("SAVEPOINT empty_control")
    db.execute("UPDATE conclave_readings SET memory_cues_json='[]' WHERE id=?", (name,))
    expected = select()[1]
    db.execute("ROLLBACK TO empty_control")
    db.execute("RELEASE empty_control")
    if set(expected) != set(baseline[1]) - {(name,)}:
        raise RuntimeError("empty cue control failed")
    for payload in ('{"key":"foreign"}', '"foreign"', '{', '["foreign",42]'):
        db.execute("SAVEPOINT damaged")
        db.execute("UPDATE conclave_readings SET memory_cues_json=? WHERE id=?",
                   (payload, name))
        try:
            pairs, cues = select()
            if pairs != baseline[0] or cues != expected:
                raise RuntimeError((name, payload, cues))
        finally:
            db.execute("ROLLBACK TO damaged")
            db.execute("RELEASE damaged")
        if select() != baseline:
            raise RuntimeError("cue restoration failed")
print("20 damaged cue containers isolated and 20 exact restorations")

# A corrupt pair must neither abort healthy rivals nor contribute cues.
for name, _ in baseline[0]:
    for field in ("proposition", "question"):
        for value in (None, "", b"opaque", "hidden\0suffix", "é"*1120):
            db.execute("SAVEPOINT invalid_pair")
            db.execute(f"UPDATE conclave_readings SET {field}=? WHERE id=?", (value, name))
            pairs, cues = select()
            if (pairs != [row for row in baseline[0] if row[0] != name]
                    or set(cues) != set(baseline[1]) - {(name,)}):
                raise RuntimeError((name, field, type(value).__name__))
            db.execute("ROLLBACK TO invalid_pair")
            db.execute("RELEASE invalid_pair")
            if select() != baseline:
                raise RuntimeError("pair restoration failed")
        db.execute("SAVEPOINT boundary")
        db.execute(f"UPDATE conclave_readings SET {field}=? WHERE id=?", ("é"*1119+"x", name))
        pairs, cues = select()
        if len(pairs) != 5 or cues != baseline[1]:
            raise RuntimeError("valid 2239-byte pair lost")
        db.execute("ROLLBACK TO boundary")
        db.execute("RELEASE boundary")
print("50 damaged pairs isolated and restored, 10 valid boundary cases retained")

# Extra readings from one tradition must not displace another first reading.
for tradition, _ in baseline[0]:
    db.execute("SAVEPOINT crowded")
    for n in range(6):
        name = f"zz-extra-{n}"
        add(name)
        db.execute("UPDATE conclave_readings SET tradition_id=? WHERE id=?", (tradition, name))
    pairs, cues = select()
    print(tradition, "retained", len(set(pairs) & set(baseline[0])),
          "extra cues", len(set(cues) - set(baseline[1])))
    if [pairs, cues] != baseline:
        failures.append(tradition)
    db.execute("ROLLBACK TO crowded")
    db.execute("RELEASE crowded")
    if select() != baseline:
        raise RuntimeError("crowding restoration failed")
if failures:
    raise SystemExit(str(failures))
