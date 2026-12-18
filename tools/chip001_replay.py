"""Replay archived ALC-B drafts through actual durable local_turn.

This is a fixed-output mechanical comparison, not new model inference.
Default: fresh standalone states on CI, no world advancement.
--tower-base: independently copy the original local checkpoint for each
arm and policy, then invoke the original between-visit world runner.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import traceback

from doctor_lives.chassis import PretoriusBrainPort
from doctor_lives.ipseity_local import local_turn
from doctor_lives.neural import DEFAULT_CONFIG
from doctor_lives.speech_emission import SpeechEmissionJournal, SpeechSinkAck, digest

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "research/chip001-paired-24583aa/paired.jsonl"
ARMS = ("original-gemma", "original-small", "relaxed", "specialized")


def snapshot(root):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def replay(out, tower_base=None):
    from importlib.metadata import version
    assert version("synthetic-ipseity") == "0.9.11"
    out.mkdir(parents=True, exist_ok=False)
    baseline = [r for r in map(json.loads, ARCHIVE.read_text(encoding="utf-8").splitlines())
                if r["track"] == "B" and r["mode"] is False]
    assert len(baseline) == 16
    for arm in ARMS:
        assert sorted(r["turn"] for r in baseline if r["group"] == arm) == [1, 2, 3, 4]
    cfg = dict(DEFAULT_CONFIG)
    cfg.update(neurons=128, sensory_dim=64, avg_recurrent_degree=8,
               input_degree=4, action_population_size=8)
    source = None
    source_before = None
    if tower_base is not None:
        source = tower_base / "trial-foreground-20261129-173513"
        assert (source / "doctor/brain.sqlite3").is_file()
        assert (source / "tower.json").is_file()
        assert (tower_base / "source/pinned-tower").is_dir()
        source_before = snapshot(source)
        cfg = None  # retain checkpoint's original configuration

    rows, failures = [], []
    def write_row(row):
        rows.append(row)
        with (out / "turns.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    for mode in (False, True):
        for arm in ARMS:
            trial = out / f"{'candidate' if mode else 'strict'}-{arm}"
            if source is not None:
                shutil.copytree(source, trial)
            else:
                trial.mkdir()
            state = trial / "doctor"
            sequence = sorted((r for r in baseline if r["group"] == arm),
                              key=lambda r: r["turn"])
            for record in sequence:
                turn = record["turn"]
                row = dict(arm=arm, conversational_speech=mode, turn=turn,
                           visitor=record["visitor"], raw=record["raw"],
                           historical_strict_delivery=record["delivered"],
                           rendered_frames=[], sink_deliveries=[],
                           world_advance=None)
                def render(frame):
                    row["rendered_frames"].append(frame)
                    return record["raw"]
                def sink(text, key):
                    with (trial / f"turn-{turn}.speech").open("x", encoding="utf-8") as f:
                        f.write(text)
                    row["sink_deliveries"].append(dict(key=key, text=text))
                    return SpeechSinkAck(key, "chip001-replay-file", digest(text))
                try:
                    delivered = local_turn(
                        state, user_text=record["visitor"], renderer=render,
                        emit=sink, governed=True, conversational_speech=mode,
                        neural_config=cfg, now_ms=60000 + turn * 32000)
                    row["delivered"] = delivered
                    assert len(row["rendered_frames"]) == 1
                    assert len(row["sink_deliveries"]) == 1
                    key = row["sink_deliveries"][0]["key"]
                    assert row["sink_deliveries"][0]["text"] == delivered
                    with SpeechEmissionJournal(state) as journal:
                        receipt = journal._row(key)
                        assert receipt[1:3] == (digest(delivered), "acknowledged")
                        row["receipt_sha256"] = receipt[1]
                    brain = PretoriusBrainPort(state, neural_config=cfg).brain
                    memories = brain.store.memories()
                    received = [m for m in memories if m["source"] == "local-conversation:" + key]
                    emitted = [m for m in memories if m["source"] == "local-emission:" + key]
                    assert len(received) == len(emitted) == 1
                    row["echo"] = emitted[0]["text"]
                    row["memory_ids"] = [received[0]["id"], emitted[0]["id"]]
                    assert delivered in row["echo"]
                    if not mode:
                        assert delivered == record["delivered"], "historical strict delivery changed"
                    if mode and arm == "original-gemma" and turn == 1:
                        assert delivered == record["raw"], "known multiline reply was replaced"
                    del brain
                    if source is not None and turn == 2:
                        from doctor_lives.small_tower import run_tower_life
                        world = run_tower_life(
                            state, tower_base / "source/pinned-tower",
                            trial / "tower.json", authorize=True, opportunities=3,
                            steps=100, require_phantasmagorium=True)
                        (trial / "between.json").write_text(json.dumps(world, ensure_ascii=False, indent=2), encoding="utf-8")
                        row["world_advance"] = world
                    row["completed"] = True
                except Exception:
                    row["completed"] = False
                    row["error"] = traceback.format_exc()
                    failures.append(dict(arm=arm, mode=mode, turn=turn))
                write_row(row)
                if not row["completed"]:
                    break  # preserve the failure and continue independent arms

    if source is not None:
        assert snapshot(source) == source_before, "original checkpoint changed"
    summary = dict(
        scope="original local checkpoint plus world runner" if source else "fresh standalone brain; no world advance",
        model_calls=0, archived_sha256=hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(),
        source_checkpoint=source_before, expected_turns=32,
        completed_turns=sum(r["completed"] for r in rows),
        failures=failures, arms=[
            dict(arm=arm, mode=mode,
                 completed=sum(r["completed"] for r in rows if r["arm"] == arm and r["conversational_speech"] == mode),
                 replacements=sum(r.get("delivered") != r["raw"] for r in rows
                                  if r["arm"] == arm and r["conversational_speech"] == mode and r["completed"]))
            for mode in (False, True) for arm in ARMS])
    (out / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k:v for k,v in summary.items() if k != "source_checkpoint"}, indent=2))
    assert not failures and summary["completed_turns"] == 32, "incomplete replay; inspect turns.jsonl"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--tower-base", type=Path)
    args = parser.parse_args()
    replay(args.out.resolve(), args.tower_base.resolve() if args.tower_base else None)
