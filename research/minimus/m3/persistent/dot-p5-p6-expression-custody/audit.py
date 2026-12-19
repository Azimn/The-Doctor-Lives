#!/usr/bin/env python3
"""Read-only cross-arm comparison of native Mnemosyne and written Expression."""
import argparse
from collections import Counter
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

def digest(data):
    return sha256(data).hexdigest()

def gate(condition, code):
    if not condition:
        raise ValueError(code)

def verify_bytes(payload, raw, commitment, private):
    gate(raw == payload and digest(raw) == commitment, "sink_mismatch")
    gate(not any(token and token.encode() in raw for token in private),
         "direct_private_trace_in_sink")

def custody(count, proved, acq):
    gate(count == 1 and proved and acq, "self_hearing_binding")

def inspect(root, require_p5):
    db = root / "native.sqlite3"
    initial = digest(db.read_bytes())
    with closing(sqlite3.connect(db.resolve().as_uri()+"?mode=ro&immutable=1", uri=True)) as con:
        q = con.execute
        steps = [row[0] for row in q("""SELECT selected_action FROM policy_decisions
                 WHERE trigger='native_situated_source_choice' ORDER BY tick,id""")]
        gate(len(steps) == 24, "incomplete_natural_life")
        audited = [json.loads(row[0]) for row in q("""SELECT state_pressure_json
            FROM policy_decisions WHERE json_type(state_pressure_json,'$.mnemosyne_p4')='object'""")]
        gate(len(audited) > 0, "no_protected_retrieval")
        p5s = [x["mnemosyne_p5"] for x in audited if "mnemosyne_p5" in x]
        p6s = [x["mnemosyne_p6"] for x in audited if "mnemosyne_p6" in x]
        gate((len(p5s), len(p6s)) == ((len(audited),len(audited)) if require_p5 else (0,0)),
             "wrong_ablation")
        private = [x["mnemosyne_p4"][k] for x in audited for k in
                   ("memory_id","source_event_id","candidate_text")]
        private += [x["finalized_text"] for x in p5s] + [x["successor"] for x in p6s]
        outputs = []
        contemporaneous = {"p4":0,"p5":0,"p6":0}
        for i,(pid,) in enumerate(q("""SELECT id FROM policy_decisions WHERE
                   trigger='native_situated_source_choice' AND selected_action='converse' ORDER BY tick,id"""),1):
            own = json.loads(q("SELECT state_pressure_json FROM policy_decisions WHERE id=?",(pid,)).fetchone()[0])
            actor = q("SELECT state_pressure_json FROM policy_decisions WHERE id=?",
                      (own["abstract_policy_id"],)).fetchone()
            gate(actor is not None,"unbound_abstract_policy")
            abstract = json.loads(actor[0])
            for name in contemporaneous:
                contemporaneous[name] += int(isinstance(abstract.get("mnemosyne_"+name),dict))
            key = "tower-conversation:"+pid
            rows = list(q("""SELECT content,content_sha256,sink_id,state,before_tick
                     FROM emissions WHERE delivery_key=?""", (key,)))
            gate(len(rows) == 1, "emission_custody")
            payload, commitment, sink, state, before = rows[0]
            gate((sink,state)==("local-written-transcript","acknowledged"),"wrong_sink")
            raw = (Path(str(db)+".written-transcript")/(pid+".txt")).read_bytes()
            verify_bytes(payload.encode(), raw, commitment, private)
            intent = json.loads(q("SELECT value FROM meta WHERE key=?",("expression:tower-intent:"+pid,)).fetchone()[0])
            receivers = list(q("""SELECT m.id,m.created_tick,m.source_event_id,m.text,m.external,
                      e.tick,e.source,e.kind,json_extract(e.payload_json,'$.text'),e.external,
                      m.evidence_class,e.evidence_class
                      FROM memories m JOIN events e ON e.id=m.source_event_id
                      WHERE m.source=? AND m.kind='confirmed_written_utterance'""",("local-emission:"+key,)))
            if len(receivers)==1:
                mid, mt, eid, words, mx, et, es, ek, etxt, ex, mc, ec = receivers[0]
                proved = (mt==et==before+1 and es=="local-emission:"+key and mx==ex==0
                          and ek=="confirmed_written_utterance" and etxt==words
                          and words=="I see my words appear in the conversation: “"+payload+"”"
                          and mc==ec=="lived_runtime_memory"
                          and intent["self_heard_memory_id"]==mid and intent["self_heard_event_id"]==eid)
                acqrows = list(q("SELECT value FROM meta WHERE key=?",("ipseity:tower-history:acquisition:"+mid,)))
                acq = len(acqrows)==1 and json.loads(acqrows[0][0])["memory_binding"]["id"]==mid
            else:
                proved = acq = False
            custody(len(receivers), proved, acq)
            # Spoken callback was not induced. Preserve only public local simulated speech.
            outputs.append({"ordinal":i,"intent":intent["intent"],"written":payload,
                            "sha256":commitment,"one_bound_self_hearing":True})
        gate(len(outputs) == steps.count("converse") > 0, "no_eligible_delivery")
    gate(digest(db.read_bytes())==initial,"original_database_changed")
    return {"actions":steps,"p4":len(audited),"p5":len(p5s),"p6":len(p6s),
            "coincident_private_stages":contemporaneous,"direct_private_field_matches":0,"p5_attribution":dict(Counter(x["subjective_source"] for x in p5s)),
            "acknowledged":outputs}

def score(a,b):
    return {"same_actions":a["actions"]==b["actions"],
            "same_exact_deliveries":a["acknowledged"]==b["acknowledged"],
            "intents":dict(Counter(x["intent"] for x in b["acknowledged"]))}

def falsify(a,b):
    hit=0
    for requested,fn,arg in [
        ("sink_mismatch",verify_bytes,(b"hello",b"wrong",digest(b"hello"),[])),
        ("direct_private_trace_in_sink",verify_bytes,(b"private001",b"private001",digest(b"private001"),["private001"])),
        ("self_hearing_binding",custody,(2,True,True)),
        ("self_hearing_binding",custody,(1,False,True)),
        ("self_hearing_binding",custody,(1,True,False))]:
        try:
            fn(*arg)
        except ValueError as ex:
            gate(str(ex)==requested,"wrong_control_result")
            hit+=1
        else:
            raise AssertionError("negative control passed")
    mutated={"actions":b["actions"],"acknowledged":[dict(x) for x in b["acknowledged"]]}
    mutated["acknowledged"][0]["written"]+="?"
    gate(not score(a,mutated)["same_exact_deliveries"],"missed_dialogue_difference")
    return hit+1

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("control",type=Path)
    p.add_argument("candidate",type=Path)
    args=p.parse_args()
    a,b=inspect(args.control,False),inspect(args.candidate,True)
    print(json.dumps({"scope":"natural Tower C99, same revision, archived local written sink",
                      "control_p4_only":a,"candidate_p4_p5_p6":b,"comparison":score(a,b),
                      "negative_controls":falsify(a,b),"full_organ_qualified":False},indent=2))
