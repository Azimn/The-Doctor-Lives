"""Read only: verify the selected statement, attribution, and unchanged reply."""
import hashlib,json,pathlib,sqlite3,sys
root=pathlib.Path(sys.argv[1]).resolve()
run=json.loads((root/"paired.json").read_text())
result={}
for tag in ("off","identity_only"):
    pairs=run["arms"][tag]["paired_continuation"]
    assert len(pairs["frozen_fingerprint"])==len(pairs["frozen_world"])==64
    result[tag]={"input_state":pairs["frozen_fingerprint"],"input_world":pairs["frozen_world"]}
    for mode in ("off","on"):
        row,=pairs["arms"][mode]
        assert row["choice"]=="converse" and row["converse_offered"] and row["completed"]
        assert row["intent"]=="greeting" and row["reply_candidate"] is None
        selected=row["social_context"]
        assert selected["statement_truth_verified"] is False
        path=root/"paired"/tag
        if mode=="on":path=path/"same-input"
        with sqlite3.connect((path/"native.sqlite3").as_uri()+"?mode=ro",uri=True) as db:
            (body,event_id,source,tick),=db.execute("SELECT text,source_event_id,source,created_tick FROM memories WHERE id=?",(selected["memory_id"],))
            (event,),=db.execute("SELECT payload_json FROM events WHERE id=?",(event_id,))
            assert json.loads(event)["actor"]=="Rosa Brandl"
            got=db.execute("SELECT value FROM meta WHERE key=?",("expression:heard-moves:"+selected["memory_id"],)).fetchone()
            if mode=="on":
                assert event_id==row["original_visitor_event"]
                meta=json.loads(got[0]);assert meta["content_sha256"]==hashlib.sha256(body.encode()).hexdigest()
                assert meta["authority"]=="lexical_only" and meta["actor"]=="Rosa Brandl"
                assert not db.execute("SELECT value FROM meta WHERE key=?",("expression:event-intent:"+event_id,)).fetchone()
            else:assert got is None and event_id!=row["original_visitor_event"]
        result[tag][mode]=dict(source_text=body,source_event_id=event_id,source_tick=tick,
            held_as_truth=selected["statement_truth_verified"],spoken=row["exact_written"])
    assert result[tag]["off"]["spoken"]==result[tag]["on"]["spoken"]
print(json.dumps(result,ensure_ascii=False,indent=2))
