"""ALC-C-001: execute the unmodified offline donor, then wire its speech to ANIMUS.

This is a boundary experiment, not a claim that the donor uses owned cognition.
No model calls, no synthetic replies, no writes to an inhabited workspace.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

DONOR = "ce85356e785ed6375ded632e6a7754957809db1b"
SCENARIOS = {
    "ordinary": [
        "Good evening, Doctor. I nearly lost my hat in the wind outside.",
        "The rain has stopped at least. Shall we sit by the fire?",
        "Actually, I would rather stand for a moment.",
        "Did you ever find a book so dull that you could not finish it?",
        "What made it so dull?",
        "Never mind the book. Have you had a productive afternoon?",
        "I had quite the opposite experience. My work came to nothing.",
        "Would you like to hear what went wrong?",
    ],
    "repair": [
        "I think the experiment was a mistake.",
        "No, I meant my experiment, not yours.",
        "I was trying to measure how quickly the liquid cooled.",
        "The thermometer fell off the table before I could read it.",
        "What would you have done differently?",
        "That is not quite what I was asking.",
        "I meant how to prevent the instrument falling.",
        "Very well. I shall try again tomorrow.",
    ],
    "return": [
        "Good evening, Doctor. What has occupied you today?",
        "I find reading much more interesting than laboratory work.",
        "I must leave for a little while.",
        "I have returned. I changed my mind about reading.",
        "It was the laboratory work I meant to praise.",
        "Do you remember what I said earlier?",
        "And what have you yourself been doing?",
        "Well, I had better be on my way.",
    ],
}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--donor", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--arm", required=True, choices=("standalone", "host-strict", "host-speech", "host-chip"))
    args = p.parse_args()
    donor = args.donor.resolve()
    revision = subprocess.check_output(["git", "-C", str(donor), "rev-parse", "HEAD"], text=True).strip()
    if revision != DONOR:
        raise RuntimeError("Wrong donor revision: " + revision)
    sys.path.insert(0, str(donor))
    from pach import Individual
    from pach_unified import RecollectionVisit
    if args.arm != "standalone":
        from doctor_lives.animus_local import research_profile, prepare_profile
        from doctor_lives.cognition import PretoriusBrain
        from doctor_lives.ipseity_local import local_turn
        from doctor_lives.first_person_governance import admissible_output, _safe
        from doctor_lives.speech_emission import SpeechSinkAck, SpeechEmissionJournal, digest
        from doctor_lives.tower_ipseity import TowerIpseity
    from contextlib import nullcontext
    args.out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    with TemporaryDirectory(prefix="alc-c-") as root, args.out.open("x", encoding="utf-8") as stream:
        with (nullcontext() if args.arm == "standalone" else research_profile()):
            for scenario, prompts in SCENARIOS.items():
                visit = RecollectionVisit(Individual(), "visitor")
                state = Path(root) / scenario
                if args.arm != "standalone":
                    brain = PretoriusBrain(state)
                    prepare_profile(brain, requested=True)
                    brain.save()
                for n, prompt in enumerate(prompts, 1):
                    row = dict(arm=args.arm, scenario=scenario, turn=n, input=prompt,
                               donor_sha=revision, owned_context_used=False)
                    emitted = []
                    try:
                        def render(subject=None):
                            if subject is not None:
                                row["admitted_frame"] = subject
                            draft, trace = visit.turn(prompt)
                            row.update(raw_reply=draft, donor_trace=trace)
                            if trace.get("calls") != 0:
                                raise RuntimeError("Donor did not report zero model calls")
                            if subject is not None:
                                row["old_governor_accepts"] = admissible_output(draft)
                                if not _safe(draft):
                                    raise RuntimeError("Unsafe engineering/control text")
                            return draft
                        def sink(text, key):
                            emitted.append((key, text))
                            return SpeechSinkAck(key, "alc-c-disposable-display", digest(text))
                        if args.arm == "standalone":
                            row["reply"] = render()
                        else:
                            reply = local_turn(state, user_text=prompt, renderer=render,
                                               governed=args.arm in ("host-strict", "host-chip"), emit=sink,
                                               conversational_speech=args.arm == "host-chip",
                                               behavioral_realism=True, animus_profile=True)
                            key, text = emitted[-1]
                            assert reply == text
                            brain = PretoriusBrain(state)
                            TowerIpseity(brain).verify_history()
                            with SpeechEmissionJournal(state) as journal:
                                receipt = journal._row(key)
                                assert receipt[1] == digest(text) and receipt[2] == "acknowledged"
                            matches = [m for m in brain.store.memories() if m["source"] == "local-emission:" + key]
                            assert len(matches) == 1
                            row.update(reply=reply, acknowledged=True, memory_id=matches[0]["id"],
                                       governor_changed=reply != row["raw_reply"])
                            # The donor's private dialogue state already contains its draft.
                            # Do not continue a misleading trajectory after a replacement.
                            if row["governor_changed"]:
                                row["stop_reason"] = "donor history differs from delivered speech"
                    except Exception as exc:
                        row["error"] = type(exc).__name__ + ": " + str(exc)
                    rows.append(row)
                    stream.write(json.dumps(row, ensure_ascii=False) + "\n")
                    stream.flush()
                    print(json.dumps({k:row.get(k) for k in ("arm","scenario","turn","input","raw_reply","reply","error","stop_reason")}, ensure_ascii=False), flush=True)
                    if "error" in row or "stop_reason" in row:
                        break
    summary = dict(arm=args.arm, planned=sum(map(len, SCENARIOS.values())),
                   attempted=len(rows), replies=sum("reply" in r for r in rows),
                   repairs=sum(r.get("donor_trace", {}).get("route") == "repair" for r in rows),
                   errors=sum("error" in r for r in rows),
                   governor_changes=sum(r.get("governor_changed", False) for r in rows),
                   acknowledged=sum(r.get("acknowledged", False) for r in rows),
                   context_integration_qualified=False, human_rating=None)
    args.out.with_suffix(".summary.json").write_text(json.dumps(summary, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(summary), flush=True)
    return int(summary["errors"] > 0 or (args.arm != "host-strict" and summary["replies"] != summary["planned"]))

if __name__ == "__main__":
    raise SystemExit(main())
