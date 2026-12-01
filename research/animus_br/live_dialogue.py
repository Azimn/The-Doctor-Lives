"""Actual renderer and host-acknowledged conversational observations.

Controlled fixture history is not a witnessed Small Tower event. The renderer
is the production donor; the wrapper records exact request/response bytes.
Every arm uses a separate cold-reopened instance. No human score is inferred.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from doctor_lives.cognition import PretoriusBrain
from doctor_lives.conversation_renderer import ConversationRenderer
from doctor_lives.first_person_governance import admissible_output
from doctor_lives.ipseity_local import local_turn
from doctor_lives.models import Experience
from doctor_lives.speech_emission import SpeechEmissionJournal, SpeechSinkAck, digest
from synthetic_ipseity import LocalOllamaRenderer
from synthetic_ipseity.local_ollama import _local_post
from .returning_visitor import HISTORIES, PROBE, config
from .hbri import assess

PROBES = (PROBE, "What did you mean by your reply?",
          "I have another measurement. Will you consider the evidence?")


def run(root, model, output):
    rows = []
    output.write_text("", encoding="utf-8")
    for i, (condition, (text, valence)) in enumerate(HISTORIES.items()):
        # Counterbalance arm order without changing either history.
        arms = [(False,False),(True,False),(False,True),(True,True)]
        arms = arms[i:] + arms[:i]
        for focused, tasked in arms:
            state = Path(root) / f"{condition}-{int(focused)}-{int(tasked)}"
            brain = PretoriusBrain(state, neural_config=config())
            for n in range(8):
                brain.ingest(Experience(
                    text=text or "I examined the balance in silence.",
                    source=f"animus-br-fixture:{condition}:{n}", kind="outcome",
                    actor="User" if text is not None else None, valence=valence))
            brain.save()
            del brain
            outbound = []
            emitted = []

            def transport(body, timeout):
                request = json.loads(body)
                record = {"request": request}
                outbound.append(record)
                try:
                    raw = _local_post(body, timeout)
                    record["raw_response"] = json.loads(raw)
                    return raw
                except Exception as exc:
                    record["transport_error"] = type(exc).__name__ + ": " + str(exc)
                    raise

            def sink(text, key):
                emitted.append((key, text))
                return SpeechSinkAck(key, "animus-br-experimental-display", digest(text))

            renderer = (ConversationRenderer if tasked else LocalOllamaRenderer)(model, timeout=180, transport=transport)
            for n, probe in enumerate(PROBES):
                try:
                    reply = local_turn(state, user_text=probe, renderer=renderer,
                                       governed=True, emit=sink, behavioral_realism=focused)
                    reopened = PretoriusBrain(state)
                    key, delivered = emitted[-1]
                    assert reply == delivered
                    matches = [m for m in reopened.store.memories()
                               if m["source"] == "local-emission:" + key]
                    assert len(matches) == 1
                    with SpeechEmissionJournal(state) as journal:
                        receipt = journal._row(key)
                        assert receipt[1] == digest(delivered) and receipt[2] == "acknowledged"
                    assert len(outbound) == n + 1
                    packet = outbound[-1]
                    raw_reply = packet.get("raw_response", {}).get("response")
                    result = {
                        "condition":condition, "focused":focused,"tasked":tasked, "turn":n+1,
                        "probe":probe, "model":model, "packet":packet,
                        "raw_reply_first_person":bool(raw_reply and admissible_output(raw_reply)),
                        "delivered":reply, "delivered_sha256":digest(reply),
                        "governor_changed_reply":raw_reply != reply,
                        "acknowledged":True,"speech_memory":matches[0]["text"],
                        "state_digest":reopened.store.digest(),
                        "neural_tick":reopened.neural.tick,"human_rating":None,
                    }
                    del reopened
                except Exception as exc:
                    result={"condition":condition,"focused":focused,"tasked":tasked,"turn":n+1,
                            "model":model,"probe":probe,"error":str(exc),
                            "packets":outbound,"acknowledged":False,"human_rating":None}
                with output.open("a",encoding="utf-8") as out:
                    out.write(json.dumps(result, ensure_ascii=False)+"\n")
                rows.append(result)
                if "error" in result:
                    break
    summary={"schema":"animus-br-live-v1","model":model,
             "planned_turns":len(HISTORIES)*4*len(PROBES),"recorded_turns":len(rows),
             "acknowledged_turns":sum(r["acknowledged"] for r in rows),
             "governor_fallbacks":sum(r.get("governor_changed_reply",False) for r in rows),
             "human_assessment":assess({})}
    return summary


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--model",required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as root:
        summary=run(root,a.model,a.out)
    a.out.with_suffix(".summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in summary.items() if k!="human_assessment"}))
    if summary["acknowledged_turns"] != summary["planned_turns"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
