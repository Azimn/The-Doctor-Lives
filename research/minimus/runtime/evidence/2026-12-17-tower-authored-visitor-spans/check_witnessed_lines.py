"""Compare new native lexical records against the unchanged Tower provider."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

from doctor_lives.small_tower import SmallTowerSource

tower, directory, executable, run_log = (Path(s).resolve() for s in sys.argv[1:])
provider=SmallTowerSource(tower,directory/"world.json")
dbfile=directory/"native.sqlite3"
provider_lines={}
other_rosa={}
for e in provider.snapshot()["events"]:
    if e["epistemic"]!="witnessed_experience" or e["actor"]!="Rosa Brandl":
        continue
    receipt=provider.event_receipt(e)
    assert provider.verify_receipt(receipt)
    target=provider_lines if e["kind"]=="visitor_conversation" else other_rosa
    target[receipt.event_id]=receipt.first_person
assert provider_lines and other_rosa
prefix="virtual-world:small-tower:minimus-autonomous-life:observation:"
results=[]
with sqlite3.connect(f"{dbfile.as_uri()}?mode=ro",uri=True) as db:
    rows=db.execute("""
       SELECT h.value, m.id, m.source, m.text, m.kind, m.external, m.created_tick,
              e.id,e.payload_json
       FROM meta h JOIN memories m ON h.key='expression:witnessed-authored-moves:'||m.id
       JOIN events e ON e.id=m.source_event_id ORDER BY m.created_tick
    """).fetchall()
    assert len(rows)==len(provider_lines)
    seen=set()
    for raw,mid,source,body,kind,external,tick,eid,event in rows:
        assert source.startswith(prefix) and source[len(prefix):] in provider_lines
        assert body==provider_lines[source[len(prefix):]] and source not in seen
        seen.add(source)
        assert kind=="social" and external==0
        assert json.loads(event)["actor"]=="Rosa Brandl"
        audit=json.loads(raw)
        data=body.encode("utf-8")
        assert audit==dict(memory_id=mid,event_id=eid,source=source,actor="Rosa Brandl",
                           tick=tick,content_sha256=hashlib.sha256(data).hexdigest(),
                           status="segmented",spans=audit["spans"],authority="authored_witness_lexical_only")
        moves=[data[s["offset"]:s["offset"]+s["length"]].decode("utf-8") for s in audit["spans"]]
        assert len(moves)==2 and moves[0].startswith("Coal by weight")
        assert "".join(moves)==body.removeprefix("I heard Rosa Brandl say, “").removesuffix("”")
        assert all(not (s["flags"]&1) for s in audit["spans"])
        assert not db.execute("SELECT 1 FROM meta WHERE key IN (?,?)",
                              ("expression:heard-moves:"+mid,"expression:event-intent:"+eid)).fetchone()
        results.append(dict(body=body,moves=moves,source=source,spans=audit["spans"],
                            either_live_projection_created=False))
    assert any(db.execute("SELECT 1 FROM memories WHERE source=?",(prefix+k,)).fetchone()
               for k in other_rosa)
    assert not db.execute("SELECT 1 FROM meta WHERE key LIKE 'expression:event-intent:%'").fetchone()
cold=subprocess.run([executable,"certified-expression-opportunity",dbfile,"Rosa Brandl"],
                    text=True,capture_output=True,check=True,timeout=60)
assert json.loads(cold.stdout)["opportunity"] is None
last=json.loads(run_log.read_text().splitlines()[-1])
previous=json.loads((Path(__file__).resolve().parents[2]/"evidence/2026-12-17-tower-one-sided-opening/native-run.jsonl").read_text().splitlines()[-1])
assert last["choices"]==previous["choices"] and last["cold_reservation_replays"]==16
print(json.dumps(dict(actual_provider_lines=results,other_rosa_provider_events=len(other_rosa),
                      live_question_opportunity=None,matched_choices=16),indent=2))
