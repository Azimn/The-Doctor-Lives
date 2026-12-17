"""Export reviewable outputs; keep private source frames, identities and checkpoints local."""
import hashlib
import json
import sys
from pathlib import Path

root, dest = map(Path, sys.argv[1:3])
dest.mkdir(exist_ok=True, parents=True)
def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()

def generation(raw):
    request = raw.get("request", {})
    models = raw.get("resident_models_after", {}).get("models", [])
    return dict(model=request.get("model"), options=request.get("options"),
                thinking=request.get("think"), system=request.get("system"),
                prompt_hash=sha(request.get("prompt", "")),
                raw=raw.get("response",{}).get("response"),
                inference={k:v for k,v in raw.get("response", {}).items() if k in
                           ("done_reason","eval_count","prompt_eval_count","total_duration","load_duration","prompt_eval_duration","eval_duration")},
                residency=[{k:m.get(k) for k in ("name","digest","size","size_vram","context_length")} for m in models if m.get("name")==request.get("model")],
                seconds=raw.get("seconds"), error=raw.get("error"))

rows=[]
for path in sorted(root.glob("*.json")):
    r=json.loads(path.read_text(encoding="utf-8"))
    if isinstance(r,dict) and "visitor" in r:
        x=dict(arm=r["arm"],turn=r["turn"],visitor=r["visitor"], delivered=r.get("delivered"),
               form_accepted=r.get("form_accepted"),intervened=r.get("intervened"),
               receipt=r.get("receipt"), memories=[m[1:] for m in r.get("memory_consequences",[])],
               generation=generation(r))
        if "bounded_expression" in r:
            expr=r["bounded_expression"]
            x["bounded_expression"]=dict(input=expr["input"],generation=generation(expr),form_accepted=expr.get("form_accepted"))
        rows.append(x)
    elif path.name.startswith(("heldout-", "expression-", "small-replay-")):
        rows.append(dict(probe=path.stem, input=None if path.stem.startswith("small-replay") else r.get("request",{}).get("prompt"), generation=generation(r),form_accepted=r.get("form_accepted")))
    elif path.name.endswith("-between.json"):
        rows.append(dict(arm=path.stem,world={k:r[k] for k in ("status","new_source_ticks","opportunities_completed")}, actions=[(p["choice"],p["source_ticks"]) for p in r["pulses"]]))
(dest/"results.json").write_text(json.dumps(rows,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
