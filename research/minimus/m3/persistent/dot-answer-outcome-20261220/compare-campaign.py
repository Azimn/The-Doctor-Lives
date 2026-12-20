"""Summarize matched fixture gates without assigning a conversation score."""
import json
import sys

keys = ("off", "full", "identity_only", "rehearsal_only", "both_removed", "sham", "restored")
out = {}
for mode, trial, evidence in (("before",sys.argv[1],sys.argv[2]),("after",sys.argv[3],sys.argv[4])):
    d=json.load(open(trial,encoding="utf-8")); arms=d["arms"]
    assert set(arms)==set(keys)
    assert arms["sham"]==arms["restored"]==arms["full"]
    raw=json.load(open(evidence,encoding="utf-8"))
    positive=raw["off"]
    assert len(positive["quiet"])==4 and len(positive["quiet_selected_event_ids"])==4
    assert all(x["choice"]=="converse" and x["completed"] and x["emission"] is False for x in positive["quiet"])
    public=positive["initial_delivery"]
    outcomes={k:[dict(choice=t["choice"],completed=t["completed"],text=t.get("text"),withheld=t.get("withheld")) for t in positive[k]] for k in ("guarded","quiet","unfiltered")}
    out[mode]=dict(arms=list(keys),full_matches_sham_and_restored=True,initial_delivery=public,repeats=outcomes)
assert out["before"]==out["after"]
print(json.dumps(out,indent=2,ensure_ascii=False))
