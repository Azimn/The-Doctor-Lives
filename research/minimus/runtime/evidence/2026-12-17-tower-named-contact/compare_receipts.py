"""Report and verify the matched signed encounter and actual sink bytes."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

def arm(directory):
    db = directory / 'native.sqlite3'
    with sqlite3.connect(db) as c:
        (pid, offer, mid, source, observed) = c.execute(
            "SELECT p.id,json_extract(p.state_pressure_json,'$.offer_appraisals.converse.text'),"
            "m.id,m.source,m.text FROM policy_decisions p JOIN memories m "
            "ON m.id=json_extract(p.state_pressure_json,'$.observation_memory_id') "
            "WHERE p.trigger='native_situated_source_choice' AND p.selected_action='converse'").fetchone()
        intent = json.loads(c.execute("SELECT value FROM meta WHERE key=?",
            ("expression:tower-intent:"+pid,)).fetchone()[0])
        content, digest, state = c.execute(
            "SELECT content,content_sha256,state FROM emissions WHERE delivery_key=?",
            (intent["delivery_key"],)).fetchone()
        raw = (directory/"native.sqlite3.written-transcript"/(pid+".txt")).read_bytes()
        assert content.encode()==raw and hashlib.sha256(raw).hexdigest()==digest
        assert state=="acknowledged" and intent["status"]=="resolved"
        (heard, evidence) = c.execute("SELECT text,evidence_class FROM memories WHERE id=?",
                 (intent["self_heard_memory_id"],)).fetchone()
        assert content in heard and evidence=="lived_runtime_memory"
        (tick, line, line_source) = c.execute(
            "SELECT created_tick,text,source FROM memories WHERE text LIKE 'I heard Rosa Brandl say,%'"
            " AND source LIKE 'virtual-world:small-tower:%'").fetchone()
        assert tick>intent["resolved_tick"]
        return dict(policy_id=pid, observation_memory=mid, observation_source=source,
                    observation_sha256=hashlib.sha256(observed.encode()).hexdigest(),
                    observed_present=" I see Rosa Brandl here with me. " in (" "+observed+" "),
                    signed_offer=offer, observed_recipient=intent.get("observed_recipient"), content=content,
                    digest=digest, state=state, self_heard_memory=intent["self_heard_memory_id"],
                    verified_public_tick=intent["resolved_tick"],
                    later_visitor_line=line, later_visitor_source=line_source, later_visitor_tick=tick)

if __name__ == "__main__":
    b,n=(arm(Path(x)) for x in sys.argv[1:])
    for k in ("observation_source","observation_sha256","signed_offer","later_visitor_line",
              "later_visitor_source","later_visitor_tick"):
        assert b[k]==n[k],(k,b[k],n[k])
    assert b["observed_present"] and n["observed_present"]
    assert b["observed_recipient"] is None and n["observed_recipient"]=="Rosa Brandl"
    assert b["content"]=="Good day. What brings you to the tower today?"
    assert n["content"]=="Rosa, what brings you to the tower today?"
    print(json.dumps(dict(baseline=b,candidate=n,matched_source=True),indent=2))
