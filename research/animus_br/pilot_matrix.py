"""Expanded BR-001 computational experiment; no human-behavior claim.

Ten recurrent seeds, four historical conditions, nine recorded conditions
per seed/history. Seven scoring conditions and two projector conditions
are kept distinct; never treat them as 360 independent human encounters.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from .returning_visitor import run
from .hbri import assess

ARMS = ("intact", "relational_lesion", "sham", "irrelevant_actor",
        "memory_policy_lesion", "irrelevant_memory_control", "restored",
        "legacy_frame", "focused_frame")


def experiment(root, seeds=range(1842, 1852)):
    runs = []
    for seed in seeds:
        result = run(Path(root) / str(seed), seed=seed)
        for row in result["observations"]:
            assert row["state_unchanged"]
            assert row["intact"] == row["restored"] == row["sham"]
        runs.append(result)
    rows = [row for r in runs for row in r["observations"]]
    differentiated = [r for r in rows if r["history"] in ("trusted","unreliable")]
    return {"schema":"animus-br-001-computational-matrix-v2",
            "seeds":[r["seed"] for r in runs],
            "independent_fixture_histories":len(rows),
            "recorded_conditions":len(rows)*len(ARMS),
            "arms":ARMS,
            "relational_distribution_changed":sum(
                r["intact"]["scores"] != r["relational_lesion"]["scores"] for r in differentiated),
            "relational_winner_changed":sum(
                r["intact"]["selected_tendency"] != r["relational_lesion"]["selected_tendency"] for r in differentiated),
            "memory_distribution_changed":sum(
                r["intact"]["scores"] != r["memory_policy_lesion"]["scores"] for r in rows),
            "memory_winner_changed":sum(
                r["intact"]["selected_tendency"] != r["memory_policy_lesion"]["selected_tendency"] for r in rows),
            "focused_shorter":sum(len(r["focused_frame"]) < len(r["legacy_frame"]) for r in rows),
            "runs":runs,"hbri":assess({})}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    with TemporaryDirectory() as root:
        result=experiment(root)
    a.out.write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k not in ("runs","hbri")},sort_keys=True))


if __name__=="__main__":
    main()
