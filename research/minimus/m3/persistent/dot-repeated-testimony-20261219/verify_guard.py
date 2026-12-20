"""Verify the delivery-matched continuation and its repetition outcome."""
import json,pathlib,sqlite3,sys
root=pathlib.Path(sys.argv[1]).resolve()
trace=json.loads((root/"paired.json").read_text())
out={}
for tag in ("off","identity_only"):
    a,=trace["arms"][tag]["paired_continuation"]["arms"]["topic"]
    assert all(len(v)==64 for v in a["post_delivery_matched"].values())
    original=a["receipt_evidence"]
    base,guard=a["after_public_rejoinder"],a["after_public_rejoinder_dedup"]
    assert len(base)==len(guard)==4
    actions=[x["choice"] for x in base]
    assert actions==[x["choice"] for x in guard]
    turns=sum(x=="converse" for x in actions)
    assert turns==(4 if tag=="off" else 0),actions
    spoken_base=[x for x in base if x["choice"]=="converse"]
    spoken_guard=[x for x in guard if x["choice"]=="converse"]
    assert all(x["completed"] and x["same_bytes_as_rejoinder"] for x in spoken_base)
    assert all(x["completed"] and not x["same_bytes_as_rejoinder"] for x in spoken_guard)
    assert all(x["receipt_evidence"] is None for x in spoken_guard)
    assert len({original["event_id"],*(x["receipt_evidence"]["event_id"] for x in spoken_base)})==1+turns
    if turns:
        assert all(x["selected_context"][0][0]==spoken_base[0]["selected_context"][0][0] for x in spoken_guard+spoken_base)
    loc=root/"paired"/tag/"same-input-topic"/"same-delivered"
    with sqlite3.connect((loc/"native.sqlite3").as_uri()+"?mode=ro",uri=True) as db:
        (n,),=db.execute("select count(*) from meta where key like 'expression:tower-intent:%' and json_extract(value,'$.grounded_visitor.event_id') is not null")
        assert n==1
    out[tag]={"source":original,"state":a["post_delivery_matched"],"repeat_opportunities":turns,"repeats_without_guard":turns,"repeats_with_guard":0,"actions":actions,
        "guarded_written":[x["text"] for x in spoken_guard]}
print(json.dumps(out,ensure_ascii=False,indent=2))
