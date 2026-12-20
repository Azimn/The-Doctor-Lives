"""Verify actual matched Tower output and selected evidence from read-only cartridges."""
import hashlib,json,pathlib,sqlite3,sys
root=pathlib.Path(sys.argv[1]).resolve()
r=json.loads((root/"paired.json").read_text())
assert r["arms"]["full"]==r["arms"]["sham"]==r["arms"]["restored"]
out={}
for tag in ("off","identity_only"):
    match=r["arms"][tag]["paired_continuation"]
    result={}
    for mode in ("off","on","topic","topic-no-heard"):
        row,=match["arms"][mode]
        assert row["choice"]=="converse" and row["completed"] and row["converse_offered"]
        assert row["reply_candidate"] is None
        ctx=row["social_context"];assert ctx["statement_truth_verified"] is False
        db=root/"paired"/tag/("same-input-"+mode)/"native.sqlite3"
        with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as d:
            (body,source,created),=d.execute("SELECT text,source_event_id,created_tick FROM memories WHERE id=?",(ctx["memory_id"],))
            assert (source==row["original_visitor_event"])==(mode in ("on","topic"))
            (p,t,e),=d.execute("SELECT p.id,t.value,m.content FROM policy_decisions p JOIN meta t ON t.key='expression:tower-intent:'||p.id JOIN emissions m ON m.delivery_key='tower-conversation:'||p.id WHERE p.selected_action='converse' AND p.trigger='native_situated_source_choice' AND m.state='acknowledged' ORDER BY p.tick DESC LIMIT 1")
            t=json.loads(t)
            assert t["content_sha256"]==hashlib.sha256(e.encode()).hexdigest()
            assert e==row["exact_written"]
            if mode=="topic":assert row["intent"]=="attributed_rejoinder" and "By weight" in e and "?" not in e
            else:assert row["intent"]=="greeting" and e=="Good day. I am glad to have another opportunity to talk."
        result[mode]={"source_text":body,"source_event":source,"source_tick":created,"prior_public_tick":t["prior_public_tick"],"actual_written_line":e}
    assert result["topic"]["source_event"]==result["on"]["source_event"]
    out[tag]={"frozen_fingerprint":match["frozen_fingerprint"],"frozen_world":match["frozen_world"],"arms":result}
print(json.dumps(out,ensure_ascii=False,indent=2))
