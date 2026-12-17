"""CHIP-003: matched live spoken-reply pilot. Not a scripted dialogue engine."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path
import re
import traceback
from urllib import request

from doctor_lives.chassis import PretoriusBrainPort
from doctor_lives.ipseity_local import local_turn
from doctor_lives.speech_emission import SpeechSinkAck, SpeechEmissionJournal, digest
from synthetic_ipseity.local_ollama import _local_post
from ipseity_live_ollama_smoke import small_config
from chip001_focused_renderer import focused_renderer, SYSTEM

MODELS = ("smollm2:135m", "qwen2.5:0.5b-instruct")
SPOKEN = SYSTEM + (
    " Return just the words you would say aloud, in one or two short sentences. "
    "No scene descriptions, stage directions, speaker labels, lists of options, "
    "or commentary about how to answer. Respond to the substance, not by "
    "repeating the question. Ask a relevant question only when appropriate."
)
ENCOUNTERS = (
    ("arrival", (
        "Good evening, Doctor. The wind nearly took my hat on the way here.",
        "I came to ask your advice, actually. May I sit?",
        "What would you like to know about my visit?",
    )),
    ("disagreement", (
        "I think a folio is more useful than a morning at the bench. Do you agree?",
        "I meant when two experiments give conflicting results.",
        "I may have that backwards. What would you do if the book and apparatus disagree?",
    )),
    ("correction", (
        "I have a canary named Pip.",
        "I misspoke. My canary's name is Finch.",
        "Do you remember what I call my canary?",
    )),
)
FALLBACK = "I cannot put that into words with confidence."


def run(out):
    assert version("synthetic-ipseity") == "0.9.11"
    out.mkdir(parents=True, exist_ok=False)
    opener = request.build_opener(request.ProxyHandler({}))
    with opener.open("http://127.0.0.1:11434/api/tags", timeout=10) as response:
        tags = json.load(response)["models"]
    digests = {m["name"]:m["digest"] for m in tags}
    assert all(model in digests for model in MODELS)
    assert digests[MODELS[1]].startswith("a8b0c5157701"), "unreviewed Qwen model manifest"
    rows, failures = [], []
    for model_index, model in enumerate(MODELS):
        for style, instruction in (("focused", SYSTEM), ("spoken", SPOKEN)):
            for scenario, messages in ENCOUNTERS:
                root = out / f"{model_index}-{style}-{scenario}"
                for turn, message in enumerate(messages, 1):
                    row = dict(model=model, model_digest=digests[model],
                               style=style, scenario=scenario, turn=turn,
                               visitor=message, renderer_calls=0, deliveries=[])
                    def transport(body, timeout):
                        row["renderer_calls"] += 1
                        payload = json.loads(body)
                        row["request"] = payload
                        response = _local_post(body, timeout)
                        result = json.loads(response)
                        row["raw"] = result["response"]
                        row["stop"] = result.get("done_reason")
                        row["eval_count"] = result.get("eval_count")
                        return response
                    def sink(text, key):
                        with (root / f"turn-{turn}.speech").open("x", encoding="utf-8") as f:
                            f.write(text)
                        row["deliveries"].append(dict(key=key, text=text))
                        return SpeechSinkAck(key, "chip003-file-sink", digest(text))
                    try:
                        renderer = focused_renderer(model, transport=transport,
                                                    system_instruction=instruction)
                        delivered = local_turn(root, user_text=message, renderer=renderer,
                                               emit=sink, governed=True,
                                               conversational_speech=True,
                                               neural_config=small_config())
                        row["delivered"] = delivered
                        assert row["renderer_calls"] == len(row["deliveries"]) == 1
                        assert row["deliveries"][0]["text"] == delivered
                        key = row["deliveries"][0]["key"]
                        with SpeechEmissionJournal(root) as journal:
                            assert journal._row(key)[1:3] == (digest(delivered), "acknowledged")
                        brain = PretoriusBrainPort(root, neural_config=small_config()).brain
                        for prefix in ("local-conversation:", "local-emission:"):
                            assert sum(m["source"] == prefix + key for m in brain.store.memories()) == 1
                        del brain
                        row["focus_applied"] = row["request"].get("system") == instruction
                        row["fallback"] = delivered == FALLBACK
                        row["exact_repeat"] = any(r.get("delivered") == delivered
                                                  and r["model"] == model and r["style"] == style
                                                  and r["scenario"] == scenario for r in rows)
                        row["stage_marker"] = bool(re.search(r"(^|\n)\s*\*[^*]+\*|^\s*(?:Pretorius|Doctor):", delivered, re.I))
                        row["cut_at_budget"] = row["stop"] == "length"
                        if scenario == "correction" and turn == 3:
                            row["correct_only"] = bool(re.search(r"\bFinch\b", delivered, re.I)
                                                       and not re.search(r"\bPip\b", delivered, re.I))
                        row["completed"] = True
                    except Exception:
                        row["completed"] = False
                        row["error"] = traceback.format_exc()
                        failures.append(dict(model=model, style=style, scenario=scenario, turn=turn))
                    rows.append(row)
                    with (out / "turns.jsonl").open("a", encoding="utf-8") as f:
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    # Print actual dialogue in CI so it can be inspected directly.
                    # Exclude private frames and implementation details from this view.
                    print(json.dumps({k:row[k] for k in ("model","style","scenario","turn","visitor","raw","delivered","completed","error") if k in row}, ensure_ascii=False), flush=True)
                    if not row["completed"]:
                        break
    summary = dict(expected_turns=36, completed_turns=sum(r["completed"] for r in rows),
                   failures=failures, conditions=[])
    for model in MODELS:
        for style in ("focused", "spoken"):
            group = [r for r in rows if r["model"] == model and r["style"] == style and r["completed"]]
            summary["conditions"].append(dict(
                model=model, style=style, completed=len(group),
                focus_applied=sum(r["focus_applied"] for r in group),
                fallbacks=sum(r["fallback"] for r in group),
                repeats=sum(r["exact_repeat"] for r in group),
                stage_markers=sum(r["stage_marker"] for r in group),
                budget_cuts=sum(r["cut_at_budget"] for r in group),
                correction_passes=sum(r.get("correct_only", False) for r in group)))
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    assert not failures and summary["completed_turns"] == 36
    assert all(x["focus_applied"] == 9 for x in summary["conditions"])
    # Do not claim naturalness from automatic counts. Review the transcripts.

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
