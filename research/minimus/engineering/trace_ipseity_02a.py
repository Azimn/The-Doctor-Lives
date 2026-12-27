"""02A. Instrument the original TowerIpseity transaction on disposable stores."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

root = Path.cwd()
sys.path[:0] = [str(root), str(root / "tests")]
from doctor_lives.tower_ipseity import TowerIpseity, RECORD
from test_six_organ_mnemosyne_pilot import EndogenousRecallOrganTests

original = TowerIpseity.record
traces = []


def traced(self, db, key, events, **kwargs):
    if not key.startswith("recollection:"):
        return original(self, db, key, events, **kwargs)
    events = tuple(events)
    grant = self.brain._pending_recollection_admission
    if not db.in_transaction or grant is None or grant[0] != key:
        raise AssertionError("missing selected grant or transaction")
    before = self.verify_tail(db)
    start = db.total_changes
    entry = original(self, db, key, events, **kwargs)
    if self.brain._pending_recollection_admission is not None:
        raise AssertionError("unconsumed grant")
    if (entry["sequence"] != before["sequence"] + 1 or
            entry["previous_sha256"] != before["sha256"] or
            entry["key"] != RECORD + key or entry["content"] != grant[2]):
        raise AssertionError("broken order or content")
    writes = db.total_changes - start
    if writes <= 0:
        raise AssertionError("missing append")
    try:
        original(self, db, key, events, **kwargs)
    except PermissionError:
        pass
    else:
        raise AssertionError("second admission accepted")
    if db.total_changes != start + writes or not db.in_transaction:
        raise AssertionError("replay affected transaction")
    traces.append(dict(sequence=entry["sequence"], writes=writes, replay_writes=0))
    return entry


if __name__ == "__main__":
    case = EndogenousRecallOrganTests("test_unbound_recollection_admitted_before_policy_and_persists")
    with patch.object(TowerIpseity, "record", traced):
        result = unittest.TextTestRunner().run(case)
    if not result.wasSuccessful() or len(traces) != 2:
        sys.exit(1)
    print(json.dumps(dict(admissions=traces, rejected_replays=len(traces),
                          committed_before_noesis=True, checkpoint_reopens=2), indent=2))
