"""ALC-B return visit. Run with the certified WSL venv, from an empty output directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import time

from doctor_lives.first_person_governance import admissible_output
from doctor_lives.ipseity_local import local_turn
from doctor_lives.small_tower import run_tower_life
from doctor_lives.speech_emission import SpeechSinkAck, digest

SMALL = "smollm2:135m"
LARGE = "gemma4:12b"
PERSONA = ("Speak as Doctor Septimus Pretorius to the visitor in natural first person. "
          "Distinguish the visitor's words, your own words, direct experience and reconstruction. "
          "Answer from what matters to you. You may disagree or be uncertain.")
parser = argparse.ArgumentParser()
parser.add_argument("base", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
out = args.output
out.mkdir(exist_ok=False)
source = args.base / "trial-foreground-20261129-173513"
runner = Path(__file__).with_name("run_animus_return_visit.sh").read_text()
questions = re.findall(r"^talk [\w-]+ '(.+)'$", runner, re.M)
assert len(questions) == 4

def save(name, obj):
    (out / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2))

def manifest():
    return {str(p.relative_to(source)): hashlib.file_digest(p.open("rb"), "sha256").hexdigest()
            for p in sorted(source.rglob("*")) if p.is_file()}

initial = manifest()
save("initial.json", initial)

def api(model, route, data=None):
    native = model == LARGE
    curl = "/mnt/c/Windows/System32/curl.exe" if native else "/usr/bin/curl"
    port = 11434 if native else 11440
    cmd = [curl, "--noproxy", "*", "--fail-with-body", "-sS", "--max-time", "35",
           f"http://127.0.0.1:{port}/api/{route}"]
    if data is not None:
        cmd += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
    proc = subprocess.run(cmd, input=json.dumps(data).encode(), capture_output=True)
    if proc.returncode:
        raise RuntimeError((proc.stderr + proc.stdout).decode(errors="replace"))
    return json.loads(proc.stdout)

def generate(row, model, prompt, system=None):
    req = dict(model=model, prompt=prompt, options=dict(temperature=0, num_predict=64), stream=False)
    if row.get("arm") == "gemma-budget128":
        req["options"]["num_predict"] = 128
    if system:
        req["system"] = system
    if model == LARGE:
        req["think"] = False
    row.update(request=req)
    start = time.monotonic()
    try:
        result = api(model, "generate", req)
    finally:
        row["seconds"] = time.monotonic() - start
    row["response"] = result
    row["resident_models_after"] = api(model, "ps")
    return result["response"].strip()

def dialogue(frame, history, question):
    return json.dumps(dict(available_first_person_material=frame.splitlines(),
                           conversation=history, visitor_now=question), ensure_ascii=False)

frames = []
arms = ["original-small", "original-gemma", "specialized", "standalone", "relaxed"]
if os.environ.get("ALC_B_BUDGET_ONLY") == "1":
    arms = ["gemma-budget128"]
for arm in arms:
    state = out / arm
    if arm != "standalone":
        shutil.copytree(source, state)
    history = []
    for i, question in enumerate(questions):
        row = dict(arm=arm, turn=i+1, visitor=question)
        def render(frame):
            row["frame"] = frame
            if arm == "specialized":
                frames.append(frame)
                # Bounded Expression runs on a single owned line. Its diagnostic
                # output has no authority over the conversational answer.
                selected = next((line for line in frame.splitlines() if line.startswith("I feel ")), None)
                if selected:
                    expr = row["bounded_expression"] = {"input": selected}
                    wording = generate(expr, SMALL, selected, "Express this feeling in first person. Preserve its meaning.")
                    expr["form_accepted"] = admissible_output(wording)
            if arm in ("specialized", "standalone"):
                return generate(row, LARGE, dialogue(frame, history, question), PERSONA)
            return generate(row, SMALL if arm == "original-small" else LARGE, frame,
                            PERSONA if arm == "relaxed" else None)
        def sink(text, key):
            (out / f"{arm}-{i+1}.speech").open("x").write(text)
            row["sink_key"] = key
            return SpeechSinkAck(key, "alc-b-file", digest(text))
        try:
            if arm == "standalone":
                # Yoked access to the same starting material. Replace the integrated
                # arm's post-treatment speech memories with this arm's own transcript.
                frame = "\n".join(s for s in frames[i].splitlines()
                                  if "my words appear in the conversation" not in s)
                speech = render(frame)
                sink(speech, f"standalone-{i+1}")
            else:
                speech = local_turn(state/"doctor", user_text=question, renderer=render,
                                    governed=True, emit=sink)
            row["delivered"] = speech
            if arm != "standalone":
                with sqlite3.connect(f"file:{state}/doctor/speech_emission.sqlite3?mode=ro", uri=True) as db:
                    row["receipt"] = db.execute("select state,content_sha256,before_tick,before_neural_tick from emissions where delivery_key=?", (row["sink_key"],)).fetchone()
                with sqlite3.connect(f"file:{state}/doctor/brain.sqlite3?mode=ro", uri=True) as db:
                    row["memory_consequences"] = db.execute("select source,kind,created_tick from memories where source in (?,?) order by created_tick", ("local-conversation:"+row["sink_key"],"local-emission:"+row["sink_key"])).fetchall()
                assert row["receipt"][:2] == ("acknowledged", digest(speech))
                assert len(row["memory_consequences"]) == 2
            raw = row["response"]["response"].strip()
            row["form_accepted"] = admissible_output(raw)
            row["intervened"] = raw != speech
            history.extend([dict(speaker="visitor", text=question), dict(speaker="Pretorius", text=speech)])
            if arm != "standalone" and i == 1:
                world = run_tower_life(state/"doctor", args.base/"source/pinned-tower",
                                       state/"tower.json", authorize=True, opportunities=3,
                                       steps=100, require_phantasmagorium=True)
                save(arm+"-between.json", world)
        except Exception as error:
            row["error"] = repr(error)
            save(f"{arm}-{i+1}.json", row)
            break
        save(f"{arm}-{i+1}.json", row)
# Separate bounded Expression probe, using verbatim admitted lines from the run.
if frames:
    lines = frames[0].splitlines()
    for i, prefix in enumerate(("I am in my laboratory.", "I feel curious", "I still intend")):
        line = next((s for s in lines if s.startswith(prefix)), None)
        row = dict(source=line)
        if line:
            try:
                generate(row, SMALL, line, "Put this one owned experience into words in first person. Preserve its meaning.")
                row["form_accepted"] = admissible_output(row["response"]["response"])
            except Exception as error:
                row["error"] = repr(error)
        save(f"expression-{i+1}.json", row)
assert initial == manifest(), "trial source changed"
save("source-verified.json", True)
