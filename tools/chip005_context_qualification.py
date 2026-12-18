"""CHIP-005: real Qwen 1.5B full-context comparison and new qualification set."""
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
from chip004_chat_renderer import NoRedirect, chat_request, local_chat
from chip005_context_renderer import context_messages

MODEL = "qwen2.5:1.5b-instruct"
MODEL_DIGEST = "65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b"
ARMS = ("chip004-full-context", "chip005-labelled-context")
CORPUS = Path(__file__).resolve().parents[1] / "research/chip001-paired-24583aa/chip005-holdout.json"


def run(out):
    assert version("synthetic-ipseity") == "0.9.11"
    out.mkdir(parents=True, exist_ok=False)
    opener = request.build_opener(request.ProxyHandler({}), NoRedirect())
    with opener.open("http://127.0.0.1:11434/api/tags", timeout=10) as response:
        tags = json.load(response)["models"]
    digests = {m["name"]: m["digest"] for m in tags}
    assert digests.get(MODEL) == MODEL_DIGEST, "Model digest changed"
    holdout = json.loads(CORPUS.read_text(encoding="utf-8"))
    assert sum(len(e["turns"]) for e in holdout["encounters"]) == 20
    holdout_encounters = [(e["scenario"], tuple(t["visitor"] for t in e["turns"]))
                          for e in holdout["encounters"]]
    batches = (("development", ENCOUNTERS), ("holdout", holdout_encounters))
    rows, failures = [], []
    for batch, encounters in batches:
        for arm in ARMS:
            for scenario, visitors in encounters:
                root = out / batch / arm / scenario
                for turn, visitor in enumerate(visitors, 1):
                    row = dict(model=MODEL, model_digest=MODEL_DIGEST, batch=batch, arm=arm,
                               scenario=scenario, turn=turn, visitor=visitor,
                               renderer_calls=0, deliveries=[])
                    def render(admitted):
                        msgs = context_messages(admitted, revised=arm == ARMS[1])
                        assert msgs[-1] == {"role": "user", "content": visitor}
                        row["admitted_chars"] = len(admitted)
                        payload = chat_request(MODEL, msgs)
                        # Equal decode settings for both arms. The old 64-token
                        # run remains an historical comparison, not a matched control.
                        payload["options"]["num_predict"] = 96
                        row["request"] = payload
                        row["renderer_calls"] += 1
                        response = local_chat(payload)
                        row["raw"] = response["message"]["content"]
                        row["stop"] = response.get("done_reason")
                        return row["raw"]

                    def sink(text, key):
                        with (root / f"turn-{turn}.speech").open("x", encoding="utf-8") as f:
                            f.write(text)
                        row["deliveries"].append(dict(key=key, text=text))
                        return SpeechSinkAck(key, "chip005-file-sink", digest(text))

                    try:
                        delivered = local_turn(root, user_text=visitor, renderer=render,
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
                        row["custody_verified"] = True
                        row["fallback"] = delivered == FALLBACK
                        row["echo"] = delivered.strip().casefold() == visitor.strip().casefold()
                        row["recitation_marker"] = bool(re.search(
                            r"I recognize this as part of the description I was built from|I read a message from User|I see my words appear", delivered, re.I))
                        row["budget_cut"] = row["stop"] == "length"
                        row["visitor_label"] = bool(re.search(r"\bUser\b", delivered))
                        row["exact_repeat"] = any(r.get("delivered") == delivered and
                            r["batch"] == batch and r["arm"] == arm and r["scenario"] == scenario
                            for r in rows)
                        row["completed"] = True
                    except Exception:
                        row["completed"] = False
                        row["error"] = traceback.format_exc()
                        failures.append(dict(batch=batch, arm=arm, scenario=scenario, turn=turn))
                    rows.append(row)
                    with (out / "turns.jsonl").open("a", encoding="utf-8") as f:
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    print("CHIP005_TURN", json.dumps({k: row[k] for k in (
                        "batch", "arm", "scenario", "turn", "visitor", "raw", "delivered",
                        "custody_verified", "completed", "error") if k in row}, ensure_ascii=False), flush=True)
                    if not row["completed"]:
                        break
    summary = dict(model=MODEL, digest=MODEL_DIGEST, expected_turns=58,
                   completed_turns=sum(r["completed"] for r in rows),
                   failures=failures, conditions=[], manual_quality_score=None)
    for batch, _ in batches:
        for arm in ARMS:
            group = [r for r in rows if r["batch"] == batch and r["arm"] == arm and r["completed"]]
            summary["conditions"].append(dict(batch=batch, arm=arm, completed=len(group),
                **{key: sum(bool(r.get(key)) for r in group) for key in (
                    "fallback", "echo", "recitation_marker", "budget_cut", "visitor_label",
                    "exact_repeat", "custody_verified")}))
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("CHIP005_SUMMARY", json.dumps(summary), flush=True)
    assert not failures and summary["completed_turns"] == summary["expected_turns"]
    assert sum(r.get("custody_verified", False) for r in rows) == summary["expected_turns"]
    # Infrastructure success is not the naturalness acceptance gate.


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    run(parser.parse_args().out)
