"""Matched held-out Expression replays without subject or sink access."""
import json
import subprocess
import sys
import time
from pathlib import Path
from doctor_lives.first_person_governance import admissible_output

root = Path(sys.argv[1])
frame = json.loads((root/"original-small-1.json").read_text())["frame"].splitlines()
for prefix in ("I am wary of", "I am not yet sure what to make of Rosa", "I have only the faintest urge"):
    line = next(s for s in frame if s.startswith(prefix))
    for model in ("smollm2:135m", "gemma4:12b"):
        native = model == "gemma4:12b"
        curl = "/mnt/c/Windows/System32/curl.exe" if native else "curl"
        host = "127.0.0.1:11434" if native else "127.0.0.1:11440"
        data = dict(model=model, prompt=line, system="Put this one owned experience into words in first person. Preserve its meaning.",
                    stream=False, options=dict(num_predict=64, temperature=0))
        if native:
            data["think"] = False
        row = dict(request=data)
        start = time.monotonic()
        try:
            raw = subprocess.check_output([curl, "-fsS", "--max-time", "35", "-H", "Content-Type: application/json",
                                          "--data-binary", "@-", "http://"+host+"/api/generate"], input=json.dumps(data).encode())
            row["response"] = json.loads(raw)
            row["form_accepted"] = admissible_output(row["response"]["response"])
            row["resident_models_after"] = json.loads(subprocess.check_output([curl,"-fsS","http://"+host+"/api/ps"]))
        except Exception as error:
            row["error"] = repr(error)
        row["seconds"] = time.monotonic()-start
        with (root/("heldout-"+prefix.split()[-1]+"-"+model.split(":")[0]+".json")).open("x") as f:
            json.dump(row, f, indent=2)

# Change only the model/backend on frozen specialist requests. This measures raw
# realization, with no feedback into the four-turn history.
for turn in range(1, 5):
    captured = json.loads((root/f"specialized-{turn}.json").read_text())
    data = dict(captured["request"], model="smollm2:135m")
    data.pop("think", None)
    row = {"request": data}
    start = time.monotonic()
    try:
        raw = subprocess.check_output(["curl","-fsS","--max-time","35","-H","Content-Type: application/json",
                                      "--data-binary","@-","http://127.0.0.1:11440/api/generate"],input=json.dumps(data).encode())
        row["response"] = json.loads(raw)
        row["form_accepted"] = admissible_output(row["response"]["response"])
        row["resident_models_after"] = json.loads(subprocess.check_output(["curl","-fsS","http://127.0.0.1:11440/api/ps"]))
    except Exception as error:
        row["error"] = repr(error)
    row["seconds"] = time.monotonic()-start
    with (root/f"small-replay-{turn}.json").open("x") as f:
        json.dump(row,f,indent=2)
