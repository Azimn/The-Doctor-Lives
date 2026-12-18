"""CHIP-004: actual upstream native chat and matched integrated comparisons."""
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
from ipseity_live_ollama_smoke import small_config
from chip003_spoken_pilot import ENCOUNTERS, FALLBACK
from chip004_chat_renderer import SYSTEM, NoRedirect, chat_request, local_chat, messages_from_admitted

MODELS = ("qwen2.5:0.5b-instruct", "qwen2.5:1.5b-instruct")
ARMS = ("upstream-chat", "integrated-current-only", "integrated-admitted-context")


def run(out):
    assert version("synthetic-ipseity") == "0.9.11"
    out.mkdir(parents=True, exist_ok=False)
    opener = request.build_opener(request.ProxyHandler({}), NoRedirect())
    with opener.open("http://127.0.0.1:11434/api/tags", timeout=10) as response:
        tags = json.load(response)["models"]
    digests = {m["name"]: m["digest"] for m in tags}
    assert all(model in digests for model in MODELS)
    assert digests[MODELS[0]].startswith("a8b0c5157701")
    # Record the newly acquired 1.5B digest; this is acquisition, not a pinned reproduction.
    print("CHIP004_MODEL_DIGESTS", json.dumps({m: digests[m] for m in MODELS}), flush=True)
    rows, failures = [], []
    for idx, model in enumerate(MODELS):
        for arm in ARMS:
            for scenario, visitors in ENCOUNTERS:
                root = out / (str(idx) + "-" + arm + "-" + scenario)
                history = [{"role": "system", "content": SYSTEM}]
                for turn, visitor in enumerate(visitors, 1):
                    row = dict(model=model, model_digest=digests[model], arm=arm,
                               scenario=scenario, turn=turn, visitor=visitor,
                               renderer_calls=0, deliveries=[])
                    def infer(messages):
                        row["renderer_calls"] += 1
                        row["request"] = chat_request(model, messages)
                        response = local_chat(row["request"])
                        row["raw"] = response["message"]["content"]
                        row["stop"] = response.get("done_reason")
                        return row["raw"]

                    def render(admitted):
                        messages = messages_from_admitted(
                            admitted, include_context=arm == "integrated-admitted-context")
                        # Never substitute the independent test input into the renderer.
                        # This assertion checks the actual admitted current item.
                        assert messages[-1]["content"] == visitor
                        row["admitted_chars"] = len(admitted)
                        return infer(messages)

                    def sink(text, key):
                        with (root / f"turn-{turn}.speech").open("x", encoding="utf-8") as f:
                            f.write(text)
                        row["deliveries"].append(dict(key=key, text=text))
                        return SpeechSinkAck(key, "chip004-file-sink", digest(text))

                    try:
                        if arm == "upstream-chat":
                            # Actual native chat, no pretorius integration or receipt claim.
                            history.append({"role": "user", "content": visitor})
                            raw = infer(list(history))
                            history.append({"role": "assistant", "content": raw})
                            row["delivered"] = raw
                            row["custody_verified"] = False
                        else:
                            delivered = local_turn(root, user_text=visitor, renderer=render,
                                                   emit=sink, governed=True,
                                                   conversational_speech=True,
                                                   neural_config=small_config())
                            row["delivered"] = delivered
                            assert len(row["deliveries"]) == 1
                            assert row["deliveries"][0]["text"] == delivered
                            key = row["deliveries"][0]["key"]
                            with SpeechEmissionJournal(root) as journal:
                                assert journal._row(key)[1:3] == (digest(delivered), "acknowledged")
                            brain = PretoriusBrainPort(root, neural_config=small_config()).brain
                            for prefix in ("local-conversation:", "local-emission:"):
                                assert sum(m["source"] == prefix + key for m in brain.store.memories()) == 1
                            del brain
                            row["custody_verified"] = True
                        assert row["renderer_calls"] == 1
                        delivered = row["delivered"]
                        row["fallback"] = delivered == FALLBACK
                        row["echo"] = delivered.strip().casefold() == visitor.strip().casefold()
                        row["self_description"] = bool(re.search(
                            r"I recognize this as part of the description I was built from|I read a message from User|I see my words appear", delivered, re.I))
                        row["exact_repeat"] = any(r.get("delivered") == delivered
                            and r["model"] == model and r["arm"] == arm
                            and r["scenario"] == scenario for r in rows)
                        row["budget_cut"] = row["stop"] == "length"
                        if scenario == "correction" and turn == 3:
                            row["correct_only"] = bool(re.search(r"\bFinch\b", delivered, re.I)
                                                       and not re.search(r"\bPip\b", delivered, re.I))
                        row["completed"] = True
                    except Exception:
                        row["completed"] = False
                        row["error"] = traceback.format_exc()
                        failures.append(dict(model=model, arm=arm, scenario=scenario, turn=turn))
                    rows.append(row)
                    with (out / "turns.jsonl").open("a", encoding="utf-8") as f:
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    print("CHIP004_TURN", json.dumps({k: row[k] for k in (
                        "model", "arm", "scenario", "turn", "visitor", "raw", "delivered",
                        "custody_verified", "completed", "error") if k in row}, ensure_ascii=False), flush=True)
                    if not row["completed"]:
                        break

    summary = dict(expected_turns=54, completed_turns=sum(r["completed"] for r in rows),
                   failures=failures, conditions=[])
    for model in MODELS:
        for arm in ARMS:
            group = [r for r in rows if r["model"] == model and r["arm"] == arm and r["completed"]]
            summary["conditions"].append(dict(model=model, arm=arm, completed=len(group),
                **{key: sum(bool(r.get(key)) for r in group) for key in (
                    "fallback", "echo", "self_description", "exact_repeat", "budget_cut",
                    "correct_only", "custody_verified")}))
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("CHIP004_SUMMARY", json.dumps(summary), flush=True)
    assert not failures and summary["completed_turns"] == summary["expected_turns"]
    assert sum(r.get("custody_verified", False) for r in rows) == 36


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
