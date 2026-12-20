import json,sys
from pathlib import Path
a=json.loads(Path(sys.argv[1]).read_text())["arms"]
assert set(a)=={"off","full","identity_only","rehearsal_only","both_removed","sham","restored"}
summ={}
for name in ("off","identity_only"):
    x=a[name]
    seq=x["autonomous_continuation"]
    assert x["dispatch"]["acknowledged"] and x["generated_visitor_evidence"]["lexically_indexed"]
    assert 1<=len(seq)<=12
    assert all(i["choice"]!="converse" for i in seq[:-1])
    original=x["generated_visitor_evidence"]["source_event_id"]
    ending=seq[-1]
    summ[name]=dict(actions=[i["choice"] for i in seq],
       offered=[i["wake"] for i in seq if i["converse_offered"]],
       first_line=x["dispatch"]["written_transcript"],
       provider_visitor_statement=x["generated_visitor_evidence"]["text"],
       second_line=ending.get("exact_written"),intent=ending.get("intent"),
       related_reply=bool((ending.get("reply_candidate") or {}).get("event_id")==original),
       authored_incoming_questions=0)
print(json.dumps(summ,indent=2))
