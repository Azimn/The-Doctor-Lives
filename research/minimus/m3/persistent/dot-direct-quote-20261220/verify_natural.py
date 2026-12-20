"""Verify matched post-delivery arms, emitting only fictional test evidence."""
import json
import pathlib
import sys
import sqlite3

record = json.loads(pathlib.Path(sys.argv[1]).read_text())
out = {}
for tag in ("off", "identity_only"):
    turn, = record["arms"][tag]["paired_continuation"]["arms"]["topic"]
    assert turn["intent"] == "attributed_rejoinder"
    assert len(turn["post_delivery_matched"]) == 2
    stock = turn["after_public_rejoinder"]
    guarded = turn["after_public_rejoinder_dedup"]
    quiet = turn["after_public_rejoinder_quiet"]
    assert len(stock) == len(guarded) == len(quiet) == 4
    assert [x["choice"] for x in stock] == [x["choice"] for x in guarded] == [x["choice"] for x in quiet]
    for a,b,c in zip(stock, guarded, quiet):
        assert a["completed"] == b["completed"] == c["completed"]
        if a["choice"] == "converse":
            assert a["completed"] and a["same_bytes_as_rejoinder"]
            assert b["intent"] == "greeting" and not b["same_bytes_as_rejoinder"]
            assert c["withheld"] == "already_acknowledged_testimony"
            assert c["emission"] is False and c["self_heard"] is False
    opportunities = sum(x["choice"] == "converse" for x in quiet)
    assert opportunities == (4 if tag == "off" else 0)
    events = [x["receipt_evidence"]["event_id"] for x in stock if "receipt_evidence" in x]
    assert len(set(events + [turn["receipt_evidence"]["event_id"]])) == opportunities + 1
    qdb = pathlib.Path(sys.argv[2]) / tag / "same-input-topic" / "same-delivered-quiet" / "native.sqlite3"
    with sqlite3.connect(qdb.resolve().as_uri() + "?mode=ro", uri=True) as db:
        rows = db.execute("""
          SELECT m.source_event_id, m.text, json_extract(e.payload_json,'$.actor')
          FROM meta h JOIN policy_decisions d ON h.key='expression:tower-withheld:'||d.id
          JOIN memories m ON m.id=json_extract(d.state_pressure_json,'$.social_context.memory_id')
          JOIN events e ON e.id=m.source_event_id WHERE h.value='already_acknowledged_testimony'
          ORDER BY d.tick
        """).fetchall()
    assert len(rows) == opportunities
    assert len({r[0] for r in rows}) == opportunities
    assert all(r[1] == stock[0]["selected_context"][0][0] and r[2] == "Rosa Brandl" for r in rows)
    out[tag] = {"matched":turn["post_delivery_matched"],"initial_delivery":turn["exact_written"],
                "incoming_event_ids_without_guard":events,"quiet_selected_event_ids":[r[0] for r in rows],"unfiltered":stock,"guarded":guarded,"quiet":quiet}
print(json.dumps(out, indent=2, ensure_ascii=False))


