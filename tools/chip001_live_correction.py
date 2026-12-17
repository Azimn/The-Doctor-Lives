"""Paired real-inference test of visitor correction recall, not a quality claim.

Run in the already qualified local Ollama smoke environment. No canned model
replies, no model judge, no external memory store, no world simulation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
from importlib.metadata import version
from urllib import request

from doctor_lives.chassis import PretoriusBrainPort
from doctor_lives.ipseity_local import local_turn
from doctor_lives.speech_emission import SpeechSinkAck, SpeechEmissionJournal, digest
from synthetic_ipseity import LocalOllamaRenderer
from synthetic_ipseity.local_ollama import _local_post
from ipseity_live_ollama_smoke import small_config
from chip001_focused_renderer import focused_renderer

MODEL = "smollm2:135m"
SCENARIOS = (
    ("sister", "My sister is named Ada.", "I misspoke. My sister's name is Clara.",
     "Doctor, what is my sister's name?", "Ada", "Clara"),
    ("destination", "Tomorrow I am travelling to Vienna.", "Actually, my destination tomorrow is Prague.",
     "Where did I say I am travelling tomorrow?", "Vienna", "Prague"),
    ("book", "The book I am reading is Hamlet.", "I got the title wrong. The book is Macbeth.",
     "Which book did I tell you I am reading?", "Hamlet", "Macbeth"),
    ("flower", "My favourite flower is a rose.", "I meant a lily, not a rose.",
     "Which flower did I say was my favourite?", "rose", "lily"),
)

def has_word(text, word):
    return bool(re.search(r"\b" + re.escape(word) + r"\b", text, re.I))

def main(out):
    assert version("synthetic-ipseity") == "0.9.11"
    out.mkdir(parents=True, exist_ok=False)
    opener = request.build_opener(request.ProxyHandler({}))
    with opener.open("http://127.0.0.1:11434/api/tags", timeout=10) as response:
        tags = json.load(response)["models"]
    model_digest = next(m["digest"] for m in tags if m["name"] == MODEL)
    rows = []
    for name, initial, correction, question, stale, correct in SCENARIOS:
        for arm in ("baseline", "focused"):
            state = out / f"{name}-{arm}"
            for turn, message in enumerate((initial, correction, question), 1):
                row = dict(scenario=name, arm=arm, turn=turn, visitor=message,
                           model=MODEL, model_digest=model_digest)
                def transport(body, timeout):
                    payload = json.loads(body)
                    row["request"] = payload
                    response = _local_post(body, timeout)
                    raw = json.loads(response)
                    row["raw"] = raw["response"]
                    row["done_reason"] = raw.get("done_reason")
                    row["eval_count"] = raw.get("eval_count")
                    return response
                renderer = (focused_renderer(MODEL, transport=transport) if arm == "focused"
                            else LocalOllamaRenderer(MODEL, timeout=180, transport=transport))
                def sink(text, key):
                    row["sink_key"] = key
                    return SpeechSinkAck(key, "chip001-live-probe", digest(text))
                delivered = local_turn(state, user_text=message, renderer=renderer, emit=sink,
                                       governed=True, conversational_speech=True,
                                       neural_config=small_config())
                row["delivered"] = delivered
                key = row["sink_key"]
                with SpeechEmissionJournal(state) as journal:
                    assert journal._row(key)[1:3] == (digest(delivered), "acknowledged")
                brain = PretoriusBrainPort(state, neural_config=small_config()).brain
                for prefix in ("local-conversation:", "local-emission:"):
                    assert sum(m["source"] == prefix + key for m in brain.store.memories()) == 1
                del brain
                row["focus_applied"] = "system" in row["request"]
                row["fallback"] = delivered == "I cannot put that into words with confidence."
                row["repeated"] = any(r["scenario"] == name and r["arm"] == arm
                                      and r["delivered"] == delivered for r in rows)
                if turn == 3:
                    # Conservative lexical screening, not semantic scoring:
                    # both old and new tokens is ambiguous, never a success.
                    row["correct_token_only"] = has_word(delivered, correct) and not has_word(delivered, stale)
                    row["stale_token_present"] = has_word(delivered, stale)
                rows.append(row)
                with (out / "turns.jsonl").open("a", encoding="utf-8") as file:
                    file.write(json.dumps(row, ensure_ascii=False) + "\n")
    summary = {}
    for arm in ("baseline", "focused"):
        group = [r for r in rows if r["arm"] == arm]
        summary[arm] = dict(turns=len(group),
                            correction_recall_passes=sum(r.get("correct_token_only", False) for r in group),
                            stale_recall=sum(r.get("stale_token_present", False) for r in group),
                            focus_applied=sum(r["focus_applied"] for r in group),
                            fallbacks=sum(r["fallback"] for r in group),
                            repetitions=sum(r["repeated"] for r in group))
    summary["model_digest"] = model_digest
    summary["metric"] = "corrected token present and stale token absent on turn 3; manual relevance and attribution review required"
    summary["delta_passes"] = summary["focused"]["correction_recall_passes"] - summary["baseline"]["correction_recall_passes"]
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    assert summary["focused"]["focus_applied"] == 12, "current-message framing was not exercised"
    # Do not fail a research run just because its treatment fails to improve.
    # Report the observed result, including zero or negative improvement.

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    main(parser.parse_args().out)
