"""ALC-C-008: learn narrowly from visitor reactions to actually emitted replies.

One local host actor (User). Outcome interpretation is deliberately bounded;
generic approval/disapproval does not assert a durable visitor preference.
No additional persistent learned state, model calls, or candidate text.
"""
import argparse
import json
import re
import sqlite3
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .alc_c_boundary import DONOR
from .alc_c_plasticity import Preference, choose_variant
from .alc_c_plasticity_run import PROBES

# No feedback command names the intended response style. The sign of a
# reaction only becomes informative when paired with the actual prior reply.
REACTIONS = {"that's helpful.": 1, "that isn't helpful.": -1,
             "that was helpful.": 1, "that wasn't helpful.": -1}
INPUT = "local-conversation:"
EMISSION = "local-emission:"
USER = re.compile(r'^I read a message from User: “([^“”]+)”$')
UTTERANCE = re.compile(r'^I see my words appear in the conversation: “([^“”]+)”$')


def read_outcomes(brain, state, access):
    """Reconstruct evidence from active memory + delivered host receipt pairs.

    For now, the existing local host only identifies User. Never merge
    separately named operator testimony with these local encounters.
    Ignore other messages, intervening events, quotations, absent/uncertain
    receipts and emissions not in a mixed-form public donor opening.
    """
    from doctor_lives.speech_emission import digest
    from doctor_lives.tower_ipseity import TowerIpseity
    from contextlib import closing
    subject = TowerIpseity(brain)
    subject.verify_history()
    owned = subject.owned_memory_ids()
    rows = [m for m in brain.store.memories() if
            m["id"] in owned and not m["authored"] and m["source_event_id"]]
    unique = {}
    duplicate = set()
    for row in rows:
        source = row["source"]
        if source in unique:
            duplicate.add(source)
        unique[source] = row
    for source in duplicate:
        del unique[source]
    by_tick = {}
    for row in unique.values():
        tick = row["created_tick"]
        by_tick.setdefault(tick, []).append(row)
    outcomes = []
    if not (state / "local_turn_journal.sqlite3").is_file() or not (state / "speech_emission.sqlite3").is_file():
        return Preference(0.0, ()), outcomes
    # Read-only, no journal creation or mutating APIs in the readout.
    with closing(sqlite3.connect((state / "local_turn_journal.sqlite3").resolve().as_uri()+"?mode=ro", uri=True)) as turns, closing(sqlite3.connect((state / "speech_emission.sqlite3").resolve().as_uri()+"?mode=ro", uri=True)) as speech:
        def prior_input(source, row):
            if not source.startswith(INPUT):
                return None
            match = USER.fullmatch(row["text"])
            if not match:
                return None
            key = source.removeprefix(INPUT)
            record = turns.execute("SELECT message,message_sha256,stage,before_tick FROM turns WHERE turn_key=?", (key,)).fetchone()
            if (record is None or record[2] != "delivered"
                    or digest(record[0]) != record[1]
                    or record[3]+1 != row["created_tick"]
                    or " ".join(record[0].split()) != match[1]):
                return None
            return match[1]
        for source, reaction in unique.items():
            incoming = prior_input(source, reaction)
            sign = REACTIONS.get(incoming.casefold()) if incoming else None
            if sign is None:
                continue
            tick = reaction["created_tick"]
            # Require direct chronological adjacency and a genuine earlier
            # local turn: input at t-2, confirmed utterance at t-1.
            last = [r for r in by_tick.get(tick-1, ()) if r["source"].startswith(EMISSION)]
            if len(last) != 1:
                continue
            emitted = last[0]
            key = emitted["source"].removeprefix(EMISSION)
            prompt = unique.get(INPUT+key)
            if prompt is None or prompt["created_tick"] != tick-2:
                continue
            prior = prior_input(prompt["source"], prompt)
            match = UTTERANCE.fullmatch(emitted["text"])
            if (not prior or not match or emitted["kind"] != "confirmed_written_utterance"
                    or emitted["external"] or emitted["evidence_class"] != "lived_runtime_memory"):
                continue
            receipt = speech.execute("SELECT content,content_sha256,state,sink_id,before_tick FROM emissions WHERE delivery_key=?", (key,)).fetchone()
            if (receipt is None or receipt[2] != "acknowledged" or not receipt[3]
                    or receipt[4]+1 != emitted["created_tick"]
                    or receipt[0] != match[1] or digest(receipt[0]) != receipt[1]):
                continue
            # A reward is assigned to a demonstrated, available choice,
            # not to an unrelated question or fixed/protected response.
            native = access.choose(prior, "", [])
            if native is None:
                continue
            eligible = [lines for k,t,_,lines in access.OPEN
                        if (k,t) == native[:2] and native[2] in lines and match[1] in lines]
            if (len(eligible) != 1 or not any("?" in s for s in eligible[0])
                    or not any("?" not in s for s in eligible[0])):
                continue
            style = "question" if "?" in match[1] else "statement"
            outcomes.append(dict(tick=tick, input_id=prompt["id"], emission_id=emitted["id"],
                                 reaction_id=reaction["id"], delivery_key=key,
                                 prompt=prior, reply=match[1], reaction=incoming,
                                 style=style, reward=sign,
                                 direction=sign*(1 if style=="question" else -1)))
    score=0.0
    ids=[]
    outcomes.sort(key=lambda x: (x["tick"], x["reaction_id"]))
    for item in outcomes[-12:]:
        score=.5*score+.5*item["direction"]
        ids.append(item["reaction_id"])
    return Preference(score,tuple(ids)),outcomes


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--donor",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    donor=args.donor.resolve()
    assert subprocess.check_output(["git","-C",str(donor),"rev-parse","HEAD"],text=True).strip()==DONOR
    sys.path.insert(0,str(donor))
    from pach import Individual
    from pach_unified import RecollectionVisit
    import pach_conversation_access as access
    from doctor_lives.animus_local import research_profile, prepare_profile
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.ipseity_local import local_turn
    from doctor_lives.speech_emission import SpeechSinkAck, SpeechEmissionJournal, digest
    from doctor_lives.tower_ipseity import TowerIpseity
    args.out.mkdir(parents=True,exist_ok=True)
    original=access.choose
    rows=[]
    with TemporaryDirectory(prefix="alc-c-outcome-") as root, research_profile(), (args.out/"transcript.jsonl").open("x",encoding="utf-8") as log, (args.out/"display.jsonl").open("x",encoding="utf-8") as display:
        state=Path(root)/"brain"
        brain=PretoriusBrain(state)
        prepare_profile(brain,requested=True)
        brain.save()
        def record(item):
            rows.append(item)
            line=json.dumps(item,ensure_ascii=False)
            log.write(line+"\n")
            log.flush()
            print(line,flush=True)
        def donor_turn(prompt,pref):
            audit=[]
            def select(raw,topic,recent):
                native=original(raw,topic,recent)
                chosen=choose_variant(native,access.OPEN,recent,pref)
                if native is not None:
                    audit.append(dict(native=native,chosen=chosen))
                return chosen
            with patch.object(access,"choose",select):
                visit=RecollectionVisit(Individual(),"visitor")
                reply,trace=visit.turn(prompt)
            assert trace["calls"]==0 and visit.history[-1]==(prompt,reply)
            return reply,trace,audit
        def host_turn(prompt,pref,stage):
            captured=[]
            calls=[]
            def renderer(subject):
                reply,trace,audit=donor_turn(prompt,pref)
                calls.append((reply,trace,audit))
                return reply
            def sink(text,key):
                assert not captured
                display.write(json.dumps(dict(key=key,text=text),ensure_ascii=False)+"\n")
                display.flush()
                captured.append((key,text))
                return SpeechSinkAck(key,"alc-c-durable-display",digest(text))
            reply=local_turn(state,user_text=prompt,renderer=renderer,emit=sink,governed=True,
                             conversational_speech=True,behavioral_realism=True,animus_profile=True)
            assert len(captured)==len(calls)==1 and captured[0][1]==reply
            key=captured[0][0]
            with SpeechEmissionJournal(state) as journal:
                receipt=journal._row(key)
                assert receipt[0]==reply and receipt[1]==digest(reply) and receipt[2]=="acknowledged"
            current=PretoriusBrain(state)
            TowerIpseity(current).verify_history()
            memories={m["source"]:m for m in current.store.memories() if m["source"] in (INPUT+key,EMISSION+key)}
            assert len(memories)==2
            raw,trace,audit=calls[0]
            record(dict(kind="host_turn",stage=stage,input=prompt,raw_reply=raw,reply=reply,
                        delivery_key=key,input_id=memories[INPUT+key]["id"],
                        emission_id=memories[EMISSION+key]["id"],acknowledged=True,
                        governor_changed=reply!=raw,trace=trace.get("route"),selection=audit))
            return reply
        def read(stage):
            brain=PretoriusBrain(state)
            before=brain.store.digest()
            pref,outcomes=read_outcomes(brain,state,access)
            assert before==brain.store.digest()
            record(dict(kind="readout",stage=stage,preference=asdict(pref),outcomes=outcomes))
            return pref,outcomes
        def probes(stage,pref):
            out=[]
            for prompt in PROBES:
                reply,trace,audit=donor_turn(prompt,pref)
                row=dict(kind="probe",stage=stage,input=prompt,reply=reply,
                         style=pref.style,trace=trace.get("route"),selection=audit)
                record(row)
                out.append((prompt,reply,trace.get("route")))
            return out
        baseline,_=read("before")
        assert baseline.score==0
        b=probes("before",baseline)
        # Experimental forced choices are exposures only, never the learned
        # readout. Different styles receive different immediate reactions.
        def pair(topic,style,reaction,stage):
            pref=Preference(.75 if style=="question" else -.75,())
            reply=host_turn(topic,pref,stage)
            assert ("?" in reply)==(style=="question"), (topic,reply,style)
            host_turn(reaction,Preference(0,()),stage)
        pair("I grow roses.","question","That's helpful.","training")
        pair("It\'s rather cold tonight.","statement","That isn't helpful.","training")
        trained,positive=read("trained")
        assert len(positive)==2 and trained.score==.75, (trained,positive)
        # Counterfactual receipt lesion on independent evidence copies.
        # Actual host state is never altered or replayed.
        control=Path(root)/"receipt_control"
        control.mkdir()
        from contextlib import closing
        for name in ("local_turn_journal.sqlite3","speech_emission.sqlite3"):
            with closing(sqlite3.connect(state/name)) as src, closing(sqlite3.connect(control/name)) as dst:
                src.backup(dst)
        with closing(sqlite3.connect(control/"speech_emission.sqlite3")) as db:
            db.execute("UPDATE emissions SET state='prepared',sink_id=NULL WHERE delivery_key=?",(positive[0]["delivery_key"],))
            db.commit()
        withheld,remaining=read_outcomes(PretoriusBrain(state),control,access)
        assert len(remaining)==1 and withheld.score==.5, (withheld,remaining)
        record(dict(kind="receipt_lesion",readout=asdict(withheld),outcomes=remaining))
        p=probes("trained",trained)
        assert read("cold_reopen")[0]==trained
        assert probes("sham",trained)==p
        assert probes("lesion",Preference(0,()))==b
        assert probes("restore",trained)==p
        trained_delivered=host_turn("I cultivate orchids.",trained,"learned_probe_trained")
        assert "?" in trained_delivered
        # A reported evaluation and an unrelated utterance are not rewards.
        host_turn("I grow roses.",Preference(.75,()),"negative_control")
        host_turn("Rosa said that was helpful.",Preference(0,()),"negative_control")
        host_turn("I have another matter to discuss.",Preference(0,()),"negative_control")
        assert read("reported_and_unrelated")[0]==trained
        # Reverse the response-conditioned experience, not a preference order.
        pair("I grow roses.","question","That wasn't helpful.","reversal")
        pair("It\'s rather cold tonight.","statement","That was helpful.","reversal")
        reverse,all_outcomes=read("reversed")
        assert len(all_outcomes)==4 and reverse.score==-.5625, (reverse,all_outcomes)
        q=probes("reversed",reverse)
        reverse_delivered=host_turn("I cultivate orchids.",reverse,"learned_probe_reversed")
        assert "?" not in reverse_delivered and reverse_delivered!=trained_delivered
        assert read("post_probe")[0]==reverse
        flips=[x[0] for x,y in zip(p,q) if "?" in x[1] and "?" not in y[1] and x[1]!=y[1]]
        summary=dict(experiment="ALC-C-008",actor_scope="single local User",
                     host_turns=sum(r["kind"]=="host_turn" for r in rows),
                     probe_turns=sum(r["kind"]=="probe" for r in rows),
                     training_score=trained.score,reversal_score=reverse.score,
                     learned_outcomes=len(all_outcomes),matched_style_flips=flips,
                     cold_reopen=True,sham_lesion_restore=True,reported_control=True,receipt_lesion=True,
                     zero_model_calls=True,training_actual_acknowledged=True,
                     matched_learned_probe_delivered=[trained_delivered,reverse_delivered],
                     other_probes_authenticated_delivery=False,human_rating=None,
                     scope="scripted outcome testimony and existing donor opening selection")
        (args.out/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
        print(json.dumps(summary),flush=True)
        return 0 if flips else 1

if __name__=="__main__":
    raise SystemExit(main())
