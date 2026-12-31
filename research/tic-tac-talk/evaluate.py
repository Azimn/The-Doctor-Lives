import json
import sys
from pathlib import Path
from subprocess import check_output
from pilot import turn, fresh, parse, render

if "--step" in sys.argv:
    print(json.dumps(turn(*json.load(sys.stdin))))
    sys.exit()

rows = [line.split("\t") for line in Path("cases.tsv").read_text().splitlines()]
# Retrieval uses only development examples and no history.
def words(s):
    return set(s.lower().strip(".?").split())

bank = [(words(x), y) for split, _, prompts, targets in rows if split == "dev"
        for x, y in zip(prompts.split("|"), targets.split("|"), strict=True)]


def retrieve(raw):
    query = words(raw)
    scores = [(len(query & k) / len(query | k), v) for k, v in bank]
    top = max(s for s, _ in scores)
    candidates = {v for s, v in scores if s == top}
    return candidates.pop() if top and len(candidates) == 1 else "repair:-"


base = []
for arm in ("full", "one", "no_pending", "unsigned", "retrieve", "replay", "restore"):
    logs = []
    for split, name, prompts, targets in rows:
        state, history = fresh(), []
        for raw, goal in zip(prompts.split("|"), targets.split("|"), strict=True):
            history.append(raw)
            if arm == "retrieve":
                plan = retrieve(raw)
                answer = render(plan.split(":"))
            elif arm == "replay":
                state = fresh()
                for text in history:
                    state, plan, answer = turn(state, text)
            else:
                result = turn(state, raw, arm)
                if arm == "full":
                    new = json.loads(check_output([sys.executable, __file__, "--step"],
                                                  input=json.dumps([state, raw]).encode()))
                    assert new == list(result)
                state, plan, answer = result
            logs.append(dict(split=split, case=name, text=raw, expected=goal,
                             plan=plan, reply=answer, state=state, ok=goal == plan))
    if arm == "full":
        base = logs
    if arm in ("restore", "replay"):
        assert logs == base
    for split in ("dev", "challenge"):
        subset = [r for r in logs if r["split"] == split]
        failures = sorted({r["case"] for r in subset if not r["ok"]})
        n = len({r["case"] for r in subset})
        print(arm, split, f'{sum(r["ok"] for r in subset)}/{len(subset)} turns',
              f"{n-len(failures)}/{n} dialogues", ",".join(failures))
    with open(arm + ".jsonl", "w") as out:
        for record in logs:
            print(json.dumps(record), file=out)
