"""Check acknowledged topical provenance and summarize later natural choices."""
import hashlib,json,pathlib,sqlite3,sys
root=pathlib.Path(sys.argv[1]).resolve()
r=json.loads((root/"paired.json").read_text())
assert r["arms"]["full"]==r["arms"]["sham"]==r["arms"]["restored"]
out={}
for tag in ("off","identity_only"):
    match=r["arms"][tag]["paired_continuation"]
    row,=match["arms"]["topic"]
    assert row["choice"]=="converse" and row["completed"] and row["intent"]=="attributed_rejoinder"
    assert row["exact_written"]=="By weight, then. Ceremony is a remarkably poor substitute for a pair of scales."
    assert row["reply_candidate"] is None
    wit=row["receipt_evidence"]
    assert wit["event_id"]==row["original_visitor_event"] and wit["statement_truth_verified"] is False
    for mode in ("off","on","topic-no-heard"):
        control,=match["arms"][mode]
        assert control["choice"]=="converse" and control["intent"]=="greeting"
        assert control["exact_written"]=="Good day. I am glad to have another opportunity to talk."
        assert control["reply_candidate"] is None
        path=root/"paired"/tag/("same-input-"+mode)/"native.sqlite3"
        with sqlite3.connect(path.as_uri()+"?mode=ro",uri=True) as d:
            assert not d.execute("select 1 from meta where key like 'expression:tower-intent:%' and json_type(value,'$.grounded_visitor') is not null").fetchone()
    f=root/"paired"/tag/"same-input-topic"/"native.sqlite3"
    with sqlite3.connect(f.as_uri()+"?mode=ro",uri=True) as d:
        (text,src_event,tick),=d.execute("select text,source_event_id,created_tick from memories where id=?",(wit["memory_id"],))
        assert src_event==wit["event_id"] and tick==wit["source_tick"]
        assert "Coal by weight" in text
        rows=d.execute("select key,value from meta where key like 'expression:tower-intent:%' and json_extract(value,'$.grounded_visitor.event_id')=?",(src_event,)).fetchall()
        assert len(rows)==1
        k,v=rows[0];v=json.loads(v);assert v["grounded_visitor"]==wit
        delivery="tower-conversation:"+k.removeprefix("expression:tower-intent:")
        (body,state,sink),=d.execute("select content,state,sink_id from emissions where delivery_key=?",(delivery,))
        assert (body,state,sink)==(row["exact_written"],"acknowledged","local-written-transcript")
        assert v["content_sha256"]==hashlib.sha256(body.encode()).hexdigest()
        assert not d.execute("select value from meta where key=?",("expression:event-intent:"+src_event,)).fetchone()
    later=row["after_public_rejoinder"];assert len(later)==4
    out[tag]={"exact_topical_reply":body,"receipt_evidence":wit,"later":later}
print(json.dumps(out,ensure_ascii=False,indent=2))
