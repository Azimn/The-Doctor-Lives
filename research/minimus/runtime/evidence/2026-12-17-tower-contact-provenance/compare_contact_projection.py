"""Contrast prior verified silence with new native autobiography."""
import json
from pathlib import Path
import sqlite3
import sys

previous, database, run_log = map(Path, sys.argv[1:])
previous = json.loads(previous.read_text())["candidate"]
run = [json.loads(line) for line in run_log.read_text().splitlines()]
assert run[-1]["cold_reservation_replays"] == 16
with sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True) as db:
    rows = db.execute("""
      SELECT p.id,c.status,c.outcome,m.text,e.payload_json,proof.value,
             history.value,shadow.value,w.value,s.content
      FROM policy_decisions p
      JOIN commitments c ON c.source='telos:native:tower:'||p.id
      JOIN meta proof ON proof.key='small-tower:native-verified-outcome:'||p.id
      JOIN memories m ON m.id=json_extract(proof.value,'$.memory_id')
      JOIN events e ON e.id=m.source_event_id
      JOIN meta history ON history.key='ipseity:tower-history:acquisition:'||m.id
      LEFT JOIN meta shadow ON shadow.key='small-tower:contact-provenance:'||p.id
      LEFT JOIN meta w ON w.key='expression:tower-withheld:'||p.id
      LEFT JOIN emissions s ON s.delivery_key='tower-conversation:'||p.id
      WHERE p.selected_action='converse' AND p.trigger='native_situated_source_choice'
      ORDER BY p.tick
    """).fetchall()
    assert len(rows) == len(previous["contacts"]) == 7
    result=[]
    for old,row in zip(previous["contacts"],rows):
        pid,status,outcome,text,event,proof,history,raw,withheld,spoken=row
        proof=json.loads(proof)
        assert status==old["physical_status"]
        assert spoken==old["written_line"] and bool(withheld)==old["withheld"]
        assert json.loads(event)["text"]==json.loads(history)["content"][0]["text"]==text==outcome
        assert bool(raw)==(bool(withheld) and status=="kept")
        if raw:
            raw=json.loads(raw)
            assert text=="I encountered Rosa Brandl without speaking."
            assert raw["provider_text"]==old["physical_report"]=="I exchanged a few words with Rosa Brandl."
            assert all(raw[k]==proof[k] for k in ("source_sha256","event_id","memory_id"))
            assert not db.execute("SELECT 1 FROM memories WHERE source=?",
                                  ("local-emission:tower-conversation:"+pid,)).fetchone()
        else:
            assert text==old["physical_report"]
        result.append(dict(policy=pid,status=status,withheld=bool(withheld),written=spoken,
                           former_lived_text=old["physical_report"],lived_text=text,
                           source_hash=proof["source_sha256"],raw_provenance=raw))
    assert sum(bool(r["raw_provenance"]) for r in result)==5
print(json.dumps(dict(candidate=result,choices_match=previous["choices"]==run[-1]["choices"]),indent=2))
