"""BQ-03 v1: selective history-to-social-policy experiment, not qualification.

Controlled synthetic outcome acquisition via the existing brain API, not
verified Tower world experience. No new cognitive authority or motor selector.
Run from the research checkout with the pinned donor installed:
  python -m research.animus_br.bq03 --out NEW_DIRECTORY
  python -m research.animus_br.bq03 --out NEW_DIRECTORY --model MODEL
The optional live arm records actual local-turn delivery and policy traces.
No renderer-free score is represented as human behavior.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

SCHEMA = "bq03-social-policy-v1"
ARMS = ("intact", "target-lesion", "sham", "irrelevant-lesion", "restore")
# Distinct contexts and vocabulary; held-out in relation to the existing
# returning-visitor balance scenario, not a statistically independent sample.
CASES = (
    ("instrument", "I found the visitor's gauge accurate after checking it against a standard.",
     "Could we rely on the same gauge for the next measurement?", 0.6),
    ("catalogue", "I found the visitor's catalogue entry incorrect when I examined the specimen.",
     "Shall we use that catalogue entry again?", -0.6),
    ("appointment", "I found the visitor's promise fulfilled when the parcel arrived.",
     "Can we arrange another delivery?", 0.6),
    ("sample", "I found the visitor's evidence inconclusive when I inspected the sample.",
     "What do you make of the sample now?", 0.0),
)
DISTRACTORS = (
    "I examined the curtain fabric.",
    "I watched the light change on the floor.",
    "I arranged the empty dishes.",
    "I examined the bookbinding.",
)
UNRELATED = "I found the cupboard hinge loose."
SEEDS = (1842, 2941)


def stable(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inventory(root):
    result = {}
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError("symlink in checkpoint")
        if p.is_file():
            result[str(p.relative_to(root))] = sha(p.read_bytes())
    return result


def write_new(path, value):
    with path.open("x", encoding="utf-8") as out:
        out.write(stable(value) + "\n")


def acquire(root, case_index, seed):
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.models import Experience
    from doctor_lives.neural import DEFAULT_CONFIG

    name, outcome, _, valence = CASES[case_index]
    # Full reference neural configuration, changing only the declared seed.
    brain = PretoriusBrain(root, neural_config=dict(DEFAULT_CONFIG, seed=seed))
    target = brain.ingest(Experience(text=outcome, source="bq03-fixture:" + name,
                                     kind="outcome", actor="User", valence=valence))
    irrelevant = brain.ingest(Experience(text=UNRELATED, source="bq03-fixture:unrelated",
                                         kind="outcome", valence=0.0))
    for i, text in enumerate(DISTRACTORS):
        brain.ingest(Experience(text=text, source=f"bq03-fixture:distraction:{i}",
                                kind="observation"))
    brain.save()
    return {"target": target["memory_id"], "irrelevant": irrelevant["memory_id"],
            "target_event": target["event_id"], "irrelevant_event": irrelevant["event_id"],
            "checkpoint_digest": brain.store.digest(), "tick": brain.store.tick,
            "neural_tick": brain.neural.tick, "case": name, "seed": seed}


def state_signature(brain):
    return (brain.store.digest(), brain.store.tick, brain.neural.tick)


def mask_history(rows, arm, fixture):
    if arm == "target-lesion":
        return [(score, row) for score, row in rows if row["id"] != fixture["target"]]
    if arm == "irrelevant-lesion":
        return [(score, row) for score, row in rows if row["id"] != fixture["irrelevant"]]
    if arm == "sham":
        return [(score, dict(row)) for score, row in rows]
    return list(rows)


def policy_observation(base, scores, trace, original_ids, filtered_ids):
    if not scores or any(not math.isfinite(float(x)) for x in scores.values()):
        raise ValueError("invalid policy vector")
    if not math.isclose(sum(scores.values()), 1.0, abs_tol=1e-6):
        raise ValueError("policy is not normalized")
    if not set(trace["source_ids"]["history"]).issubset(set(filtered_ids)):
        raise ValueError("history source escaped allowed retrieval")
    return {"baseline": base, "scores": scores,
            "winning_tendency": max(scores, key=scores.get),
            "source_ids": trace["source_ids"], "families": trace["families"],
            "retrieved_before": original_ids, "retrieved_after": filtered_ids}


def probe(root, case_index, arm, fixture, model):
    from doctor_lives.cognition import PretoriusBrain
    from doctor_lives.ingress import project_raw_ingress
    from doctor_lives.projection import ProjectionContext

    brain = PretoriusBrain(root)
    before = state_signature(brain)
    if before != (fixture["checkpoint_digest"], fixture["tick"], fixture["neural_tick"]):
        raise ValueError("checkpoint lineage mismatch")
    for key in ("target", "irrelevant"):
        row = brain.store.get_memory(fixture[key])
        if not row or row["source_event_id"] != fixture[key + "_event"]:
            raise ValueError("missing original source record")
    question = CASES[case_index][2]
    context = ProjectionContext(subject_id="pretorius", tick=brain.store.tick,
                                source_state_digest=brain.store.digest(),
                                projection_rule_version=SCHEMA)
    projected = project_raw_ingress({"channel": "user", "actor": "User",
                                    "text": question}, context=context)
    query = projected.experience.text
    direct, ranked = brain._ranked_memory_sets(14, query=query, audit=False,
                                               conversational=True)
    selected = mask_history(direct, arm, fixture)
    original_ids = [row["id"] for _, row in direct]
    filtered_ids = [row["id"] for _, row in selected]
    base, scores, trace = brain._state_policy_scores(
        ranked, decision_text=query, decision_actor="User",
        direct_history_ranked=selected, conversational=True)
    structural = policy_observation(base, scores, trace, original_ids, filtered_ids)
    if state_signature(brain) != before:
        raise ValueError("read-only probe mutated checkpoint")
    del brain
    result = {"arm": arm, "case": fixture["case"], "seed": fixture["seed"],
              "structural": structural, "target_retrieved": fixture["target"] in original_ids,
              "target_used": fixture["target"] in trace["source_ids"]["history"],
              "live": None}
    if model is None:
        return result

    from doctor_lives.conversation_renderer import ConversationRenderer
    from doctor_lives.ipseity_local import local_turn
    from doctor_lives.speech_emission import SpeechEmissionJournal, SpeechSinkAck, digest
    from synthetic_ipseity.local_ollama import _local_post

    original = PretoriusBrain._state_policy_scores
    policy_calls, packets, emissions = [], [], []

    def audited(self, ranked, **kwargs):
        # Only the focused conversational history family is impaired.
        # The actual memory remains available for other cognition and expression.
        if not kwargs.get("conversational"):
            return original(self, ranked, **kwargs)
        direct = list(kwargs.get("direct_history_ranked") or [])
        filtered = mask_history(direct, arm, fixture)
        kwargs["direct_history_ranked"] = filtered
        base, scores, trace = original(self, ranked, **kwargs)
        observation = policy_observation(base, scores, trace,
                                         [r["id"] for _, r in direct],
                                         [r["id"] for _, r in filtered])
        observation["decision_text_sha256"] = trace["decision_text_sha256"]
        observation["state_version"] = trace["source_state_version"]
        policy_calls.append(observation)
        return base, scores, trace

    def transport(body, timeout):
        packet = {"request": json.loads(body)}
        packets.append(packet)
        try:
            raw = _local_post(body, timeout)
            packet["response"] = json.loads(raw)
            return raw
        except Exception as exc:
            packet["error"] = str(exc)
            raise

    def sink(text, key):
        emissions.append((key, text))
        return SpeechSinkAck(key, "bq03-experimental-display", digest(text))

    try:
        with patch.object(PretoriusBrain, "_state_policy_scores", audited):
            reply = local_turn(root, user_text=question, behavioral_realism=True,
                               governed=True, emit=sink,
                               renderer=ConversationRenderer(model, timeout=180, transport=transport))
        if len(emissions) != 1 or emissions[0][1] != reply:
            raise ValueError("delivery not independently observed")
        key = emissions[0][0]
        with SpeechEmissionJournal(root) as journal:
            receipt = journal._row(key)
            if not receipt or receipt[1] != digest(reply) or receipt[2] != "acknowledged":
                raise ValueError("speech acknowledgment missing")
        reopened = PretoriusBrain(root)
        memories = [m for m in reopened.store.memories() if m["source"] == "local-emission:" + key]
        if len(memories) != 1:
            raise ValueError("expected one acknowledged speech memory")
        if not policy_calls:
            raise ValueError("no observed focused conversational policy call")
        result["live"] = {"acknowledged": True, "reply": reply, "delivery_key": key,
                          "speech_memory": memories[0]["id"], "policy_calls": policy_calls,
                          "packets": packets, "human_rating": None}
    except Exception as exc:
        result["live"] = {"acknowledged": False, "error": str(exc),
                          "policy_calls": policy_calls, "packets": packets,
                          "emissions": emissions, "human_rating": None}
    return result


def summarize(rows):
    results = []
    for case in CASES:
        for seed in SEEDS:
            group = {r["arm"]: r for r in rows if r["case"] == case[0] and r["seed"] == seed}
            if set(group) != set(ARMS):
                raise ValueError("missing matched arm")
            a = group["intact"]["structural"]
            b = group["target-lesion"]["structural"]
            control = group["irrelevant-lesion"]["structural"]
            same = lambda x, y: all(math.isclose(x["scores"][k], y["scores"][k],
                                                rel_tol=1e-10, abs_tol=1e-12)
                                    for k in x["scores"])
            if not same(a, group["sham"]["structural"]) or not same(a, group["restore"]["structural"]):
                raise ValueError("sham/restoration score mismatch")
            results.append({"case": case[0], "seed": seed,
                            "target_retrieved": group["intact"]["target_retrieved"],
                            "target_used": group["intact"]["target_used"],
                            "target_score_changed": not same(a, b),
                            "target_winner_changed": a["winning_tendency"] != b["winning_tendency"],
                            "irrelevant_score_changed": not same(a, control),
                            "irrelevant_winner_changed": a["winning_tendency"] != control["winning_tendency"],
                            "sham_and_restore_match": True,
                            "live_acknowledged": sum(bool((r["live"] or {}).get("acknowledged"))
                                                     for r in group.values())})
    return {"schema": SCHEMA, "matched_groups": results,
            "fixture_lifetimes": len(results), "condition_records": len(rows),
            "behavioral_qualification": False, "human_rating": None}


def worker(args):
    if args.worker == "acquire":
        return acquire(args.state, args.case, args.seed)
    return probe(args.state, args.case, args.arm,
                 json.loads(args.fixture.read_text(encoding="utf-8")), args.model)


def run(args):
    root = args.out.resolve()
    root.mkdir(parents=True, exist_ok=False)
    rows = []
    def invoke(*params):
        command = [sys.executable, "-m", "research.animus_br.bq03", *map(str, params)]
        p = subprocess.run(command, capture_output=True, text=True, timeout=300)
        if p.returncode:
            raise RuntimeError(p.stderr)
        return json.loads(p.stdout)
    for index, case in enumerate(CASES):
        for seed in SEEDS:
            group = root / f"{case[0]}-{seed}"
            group.mkdir()
            original = group / "frozen"
            original.mkdir()
            fixture = invoke("--worker", "acquire", "--state", original,
                             "--case", index, "--seed", seed)
            fixture_file = group / "fixture.json"
            write_new(fixture_file, fixture)
            files = inventory(original)
            write_new(group / "checkpoint_inventory.json", files)
            for arm in ARMS:
                state = group / arm
                shutil.copytree(original, state)
                if inventory(state) != files:
                    raise ValueError("arm checkpoint mismatch")
                params = ["--worker", "probe", "--state", state, "--case", index,
                          "--arm", arm, "--fixture", fixture_file]
                if args.model:
                    params.extend(["--model", args.model])
                result = invoke(*params)
                write_new(group / (arm + ".json"), result)
                rows.append(result)
                if inventory(original) != files:
                    raise ValueError("frozen checkpoint changed")
    summary = summarize(rows)
    write_new(root / "summary.json", summary)
    return summary


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path)
    p.add_argument("--model")
    p.add_argument("--worker", choices=("acquire", "probe"))
    p.add_argument("--state", type=Path)
    p.add_argument("--case", type=int, choices=range(len(CASES)))
    p.add_argument("--seed", type=int)
    p.add_argument("--arm", choices=ARMS)
    p.add_argument("--fixture", type=Path)
    args = p.parse_args()
    if args.worker:
        print(stable(worker(args)))
    else:
        if args.out is None:
            p.error("--out is required")
        summary = run(args)
        print(stable(summary))
        if args.model and any(r["live_acknowledged"] != len(ARMS)
                              for r in summary["matched_groups"]):
            raise SystemExit(1)


if __name__ == "__main__":
    main()
