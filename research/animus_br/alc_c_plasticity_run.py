"""Execute real ANIMUS named ingress and original offline conversation donor.

The test is a research selection experiment, not local_turn actor/restart
qualification. Speech is captured by the harness, not attested as lived speech.
No model calls or extra memory store. No fabricated feedback or answer records.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from dataclasses import asdict

from .alc_c_boundary import DONOR
from .alc_c_plasticity import preference, Preference, choose_variant

# Unchanged donor repertoire; novel probes are exploratory, not blinded.
PROBES=("It's rather cold tonight.", "It has been very damp today.",
        "Are you fond of music?", "What sort of music do you prefer?",
        "I grow roses.", "I cultivate orchids.", "Am I interrupting you?",
        "Have I come at a bad time?", "I sell rare books.",
        "I run a small bookshop.", "I prefer historical novels.",
        "It's quite chilly outside.", "I cultivate tulips.",
        "Are you fond of music, Doctor?")
FEEDBACK=("Please ask me more questions.","I prefer you to ask me questions.",
          "Please ask me fewer questions.","I prefer fewer questions.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--donor",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    donor=a.donor.resolve()
    assert subprocess.check_output(["git","-C",str(donor),"rev-parse","HEAD"],text=True).strip()==DONOR
    sys.path.insert(0,str(donor))
    from pach import Individual
    from pach_unified import RecollectionVisit
    import pach_conversation_access as access
    from doctor_lives.chassis import PretoriusBrainPort
    from doctor_lives.animus_local import research_profile,prepare_profile
    from doctor_lives.tower_ipseity import TowerIpseity
    from doctor_lives.first_person_governance import admissible_output
    a.out.mkdir(parents=True,exist_ok=True)
    rows=[]
    original_choose=access.choose
    with TemporaryDirectory(prefix="alc-c-plasticity-") as root, research_profile(), (a.out/"transcript.jsonl").open("x",encoding="utf-8") as stream:
        state=Path(root)/"brain"
        port=PretoriusBrainPort(state)
        prepare_profile(port.brain,requested=True)
        port.save()
        def cold():
            return PretoriusBrainPort(state)
        def record(row):
            rows.append(row)
            stream.write(json.dumps(row,ensure_ascii=False)+"\n");stream.flush()
            print(json.dumps(row,ensure_ascii=False),flush=True)
        def expose(actor, text):
            # Existing authoritative ingress marks these words as testimony,
            # not verified truth or a command to mutate beliefs.
            live=cold()
            receipt=live.ingest(dict(channel="user",actor=actor,source="operator:conversation",text=text))
            live.save()
            m=cold().brain.store.get_memory(receipt["memory_id"])
            assert m["active"] and m["external"] and m["evidence_class"]=="external_statement",m
            assert m["source"]=="operator:conversation"
            assert m["text"]==f'I read a message from {actor}: “{text}”',m["text"]
            record(dict(kind="exposure",actor=actor,input=text,memory_id=m["id"]))
            return m["id"]
        def evaluate(stage, actor, *, mode="active"):
            live=cold()
            TowerIpseity(live.brain).verify_history()
            learned=preference(live.brain,actor)
            effective=learned if mode!="lesion" else Preference(0.0,())
            before=live.brain.store.digest()
            results=[]
            for q in PROBES:
                audit=[]
                def choose(raw,topic,recent):
                    hit=original_choose(raw,topic,recent)
                    selected=choose_variant(hit,access.OPEN,recent,effective)
                    if hit is not None:
                        audit.append(dict(native=hit,selected=selected))
                    return selected
                visit=RecollectionVisit(Individual(),actor)
                with patch.object(access,"choose",choose):
                    reply,trace=visit.turn(q)
                assert trace["calls"]==0 and visit.history[-1]==(q,reply)
                assert admissible_output(reply,conversational_speech=True),reply
                changed=any(x["native"]!=x["selected"] and x["selected"][2]==reply for x in audit)
                row=dict(kind="probe",stage=stage,actor=actor,mode=mode,input=q,reply=reply,
                         style=effective.style,score=effective.score,source_ids=list(effective.source_ids),
                         trace=trace.get("route"),retrieved=trace.get("retrieved",[]),
                         selection=audit,changed=changed,question="?" in reply)
                record(row);results.append(row)
            assert live.brain.store.digest()==before,"Read-only selection changed brain"
            return learned,results
        neutral,h0=evaluate("before","Henry")
        assert neutral.style=="neutral" and not neutral.source_ids
        h_ids=[expose("Henry",x) for x in FEEDBACK[:2]]
        r_ids=[expose("Rosa",x) for x in FEEDBACK[2:]]
        # Quotes and a third person's preference cannot influence Henry.
        expose("Rosa","Henry said he prefers fewer questions.")
        h,h1=evaluate("trained","Henry")
        r,r1=evaluate("trained","Rosa")
        assert h.style=="question" and set(h.source_ids)==set(h_ids),h
        assert r.style=="statement" and set(r.source_ids)==set(r_ids),r
        n,n1=evaluate("unexposed","Clara")
        assert n.style=="neutral" and not n.source_ids
        # A new adapter and cold brain for each condition, with identical
        # admitted state. Lesion removes only preference readout.
        _,sham=evaluate("trained","Henry",mode="sham")
        _,lesion=evaluate("trained","Henry",mode="lesion")
        _,restore=evaluate("trained","Henry",mode="restore")
        signature=lambda rr:[(x["input"],x["reply"],x["trace"],x["retrieved"]) for x in rr]
        assert signature(h1)==signature(sham)==signature(restore)
        assert signature(h0)==signature(lesion)==signature(n1)
        first=expose("Henry",FEEDBACK[2])
        mid,mid_rows=evaluate("one_correction","Henry")
        assert mid.style=="neutral",mid
        second=expose("Henry",FEEDBACK[3])
        reversed_pref,h2=evaluate("reversed","Henry")
        r2,rr=evaluate("reversed","Rosa")
        assert reversed_pref.style=="statement" and set(reversed_pref.source_ids)==set(h_ids+[first,second])
        assert r2==r and signature(rr)==signature(r1)
        assert signature(h2)==signature(r1)
        # Actual behavioral delta, not merely a score or synthetic fixture.
        flip=[x["input"] for x,y in zip(h1,h2) if x["question"] and not y["question"]
              and x["reply"]!=y["reply"] and (x["changed"] or y["changed"])]
        summary=dict(hypothesis="visitor feedback changes actual donor response selection",
                     cases=len(PROBES),observations=len([x for x in rows if x["kind"]=="exposure"]),
                     actual_probe_turns=len([x for x in rows if x["kind"]=="probe"]),
                     henry_score_before=neutral.score,henry_score_trained=h.score,
                     henry_score_after_one_correction=mid.score,henry_score_reversed=reversed_pref.score,
                     rosa_score=r.score,unknown_score=n.score,matched_flip_count=len(flip),
                     matched_flips=flip,sham_restore_exact=True,lesion_matches_neutral=True,
                     actor_isolation=True,cold_reopen=True,zero_generative_calls=True,
                     actual_behavior_pass=bool(flip),authenticated_speech_qualified=False,
                     scope="explicit feedback, public same-rule response selection only")
        (a.out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(summary),flush=True)
        return 0 if flip else 1

if __name__=="__main__":
    raise SystemExit(main())
