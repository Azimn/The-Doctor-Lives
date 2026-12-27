"""Independently rebuild recorded cases and fail on a changed measurement."""
import json
from run import CASES, HERE, run


def verify():
    paths = sorted((HERE / "results").glob("*.json"))
    required = {"temporal", "causes", "pressure", "conflict", "rank_order", "detail_replay",
                "rollback", "weather_restore", "reasons", "trace_restart", "malformed", "policy_inputs"}
    if not required.issubset({path.stem for path in paths}):
        raise ValueError("Missing required control results")
    for path in paths:
        expected = json.loads(path.read_text())
        if path.stem not in CASES or expected["case"] != path.stem:
            raise ValueError(f"Incorrect case identity in {path}")
        actual = run(path.stem)
        if actual["result"] != expected["result"] or actual["scope"] != expected["scope"]:
            raise ValueError(f"Changed measurement for {path.stem}: {actual}")
        print(actual["compiler"], actual["case"], actual["result"])


if __name__ == "__main__":
    verify()
