"""Compare native before/after scope fixture receipts, not a simulated ranker."""
import copy, json, sys
from pathlib import Path

def read(path):
    records = [json.loads(line) for line in Path(path).read_text().splitlines()
               if line.startswith("{")]
    assert records.pop() == {"source_unchanged": True}
    result = {(r["case"], r["flag"]): r["receipt"] for r in records}
    assert len(records) == len(result) == 16
    return result

before, after = map(read, sys.argv[1:3])
assert before.keys() == after.keys()
changed = {"excluded-preceding", "excluded-partial", "unowned-preceding"}
for key, old in before.items():
    case, flag = key
    new = after[key]
    if flag and case in changed:
        assert old["detail_metrics"][1]["overlap"] > 0
        assert new["detail_metrics"][1]["overlap"] == 0
        expected = copy.deepcopy(old)
        expected["detail_metrics"][1] = new["detail_metrics"][1]
        assert expected == new
    else:
        assert old == new
for case in ("complete-ambiguous", "complete-partial"):
    assert after[case, 1]["detail_metrics"][1]["overlap"] == 0
for case in ("excluded-action", "excluded-action-partial", "excluded-action-time"):
    assert after[case, 1]["detail_metrics"][1]["overlap"] > 0
print("3/3 missing-peer contextual boosts withheld; 13/13 paired receipts identical.")
print("All source identity, content, temporal origin and non-temporal metrics preserved.")
print("Both disposable main databases byte-identical across temporary scope lesions.")
