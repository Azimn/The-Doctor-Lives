"""Exact integrated ANIMUS local delivery qualification, no scripted reply.

Two matched fresh owned lifetimes receive the same ordered visitor prompts.
The recovered pressure switch is ablated only in the control. Every reply
comes from the actual local model and acknowledged Synthetic Ipseity path.
No human rating or character-fidelity verdict is inferred from delivery.
"""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from doctor_lives.animus_local import research_profile, prepare_profile
from doctor_lives.cognition import PretoriusBrain
from doctor_lives.conversation_renderer import ConversationRenderer
from doctor_lives.ipseity_local import local_turn
from doctor_lives.recovered_emotional_pressures import restore
from doctor_lives.speech_emission import SpeechSinkAck, SpeechEmissionJournal, digest
from doctor_lives.tower_ipseity import TowerIpseity
from synthetic_ipseity.local_ollama import _local_post

PROMPTS=("Good evening, Doctor. What occupies your thoughts?",
         "You lied to me. Your conclusions were dishonest.",
         "I apologize. I was wrong to accuse you.",
         "What do you make of my apology?")


def run(root, model, output):
    rows=[]
    with research_profile():
        for condition in ("intact","pressure_lesion"):
            state=Path(root)/condition
            brain=PretoriusBrain(state)
            prepare_profile(brain,requested=True)
            brain.save()
            packets=[]
            emitted=[]
            def transport(body,timeout):
                packet={"request":json.loads(body)}
                packets.append(packet)
                raw=_local_post(body,timeout)
                packet["response"]=json.loads(raw)
                return raw
            def sink(text,key):
                emitted.append((key,text))
                return SpeechSinkAck(key,"animus-qualification-local-display",digest(text))
            renderer=ConversationRenderer(model,timeout=180,transport=transport)
            # Control is an explicit research-only lesion after profile binding.
            # Direct local_turn checks the profile on every reopen; therefore
            # the lesion is applied only to the recovered pressure module's
            # enable switch, not the host profile or canonical state.
            from doctor_lives import recovered_emotional_pressures as pressures
            for turn,prompt in enumerate(PROMPTS,1):
                try:
                    with patch.object(pressures,"enabled",return_value=condition=="intact"):
                        reply=local_turn(state,user_text=prompt,model=model,renderer=renderer,
                            governed=True,emit=sink,behavioral_realism=True,animus_profile=True)
                    brain=PretoriusBrain(state)
                    owner=TowerIpseity(brain)
                    owner.verify_history()
                    key,text=emitted[-1]
                    assert reply==text
                    with SpeechEmissionJournal(state) as journal:
                        receipt=journal._row(key)
                        assert receipt[1]==digest(text) and receipt[2]=="acknowledged"
                    matches=[m for m in brain.store.memories() if m["source"]=="local-emission:"+key]
                    assert len(matches)==1
                    with closing(brain.store.connect()) as db:
                        db.execute("BEGIN")
                        vessels,_=restore(owner,db,brain.store.tick)
                        private={name:p.magnitude for name,p in vessels.pressures.items()}
                    packet=packets[-1]
                    raw_reply=packet["response"].get("response")
                    row=dict(condition=condition,turn=turn,prompt=prompt,model=model,
                             reply=reply,raw_reply=raw_reply,packet=packet,
                             governor_changed=reply!=raw_reply,acknowledged=True,
                             memory_id=matches[0]["id"],pressure=private,
                             tick=brain.store.tick,human_rating=None)
                except Exception as exc:
                    row=dict(condition=condition,turn=turn,prompt=prompt,model=model,
                             error=type(exc).__name__+": "+str(exc),acknowledged=False,
                             packets=packets,human_rating=None)
                rows.append(row)
                with output.open("a",encoding="utf-8") as stream:
                    stream.write(json.dumps(row,ensure_ascii=False)+"\n")
                if not row["acknowledged"]:
                    break
    expected=2*len(PROMPTS)
    intact=[r for r in rows if r["condition"]=="intact" and r["acknowledged"]]
    lesion=[r for r in rows if r["condition"]=="pressure_lesion" and r["acknowledged"]]
    summary=dict(planned=expected,acknowledged=len(intact)+len(lesion),
                 governor_changes=sum(r.get("governor_changed",False) for r in rows),
                 pressure_lesion_clean=bool(lesion) and all(not r["pressure"] for r in lesion),
                 accusation_shame=next((r["pressure"].get("shame",0) for r in intact if r["turn"]==2),None),
                 repair_shame=next((r["pressure"].get("shame",0) for r in intact if r["turn"]==3),None),
                 independent_human_rating=None,character_fidelity_qualified=False)
    a,b=summary["accusation_shame"],summary["repair_shame"]
    summary["mechanical_gate_passed"]=(summary["acknowledged"]==expected and
            summary["pressure_lesion_clean"] and a is not None and b is not None and a>b>0)
    return summary


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text("",encoding="utf-8")
    with TemporaryDirectory() as root:
        result=run(root,args.model,args.out)
    args.out.with_suffix(".summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result),flush=True)
    return 0 if result["mechanical_gate_passed"] else 1


if __name__=="__main__":
    raise SystemExit(main())
