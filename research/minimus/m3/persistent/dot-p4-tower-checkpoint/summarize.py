"""Normalize real matched P4 receipts without publishing history text or IDs."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import sys

def one(log, key):
    rows = []
    for line in log.splitlines():
        if line.startswith("{"):
            record = json.loads(line)
            if key in record:
                rows.append(record)
    if len(rows) != 1:
        raise ValueError(f"Expected one {key} receipt, found {len(rows)}")
    return rows[0]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runtime", type=Path)
    p.add_argument("run_dir", type=Path)
    p.add_argument("stdout", type=Path)
    a = p.parse_args()
    sys.path.insert(0, str(a.runtime.resolve()))
    from test_autonomous_tower_life import verify_native_p4
    log = a.stdout.read_text()
    match = one(log, "exact_sham_restoration")
    assert match["experiment"] == "p4-matched-context-attention"
    assert match["exact_sham_restoration"] and not match["dispatch"]
    arms=match["arms"]
    assert arms["intact"]==arms["sham"]==arms["restored"]
    assert len({row["query"] for row in arms.values()})==1
    assert len({row["observation"] for row in arms.values()})==1
    source=arms["intact"]["recalled_source"]
    assert source and source in arms["intact"]["selected"]
    assert arms["lesion"]["recalled_source"] is None and source not in arms["lesion"]["selected"]
    assert len({row["choice"] for row in arms.values()})==1
    counts={}
    for label in arms:
        out=io.StringIO()
        with contextlib.redirect_stdout(out):
            verify_native_p4(a.run_dir/f"p4-matched-{label}"/"native.sqlite3")
        data=one(out.getvalue(),"native_p4_thoughts")
        assert data["full_organ_qualified"] is False
        counts[label]=data["native_p4_thoughts"]
    assert counts["intact"]==counts["sham"]==counts["restored"]==counts["lesion"]+1
    life=one(log,"native_p4_thoughts")
    terminal=one(log,"autonomous_completed_activities")
    cadence=one(log,"physical_duration_matches_original")
    assert life["full_organ_qualified"] is False and cadence["physical_duration_matches_original"]
    assert terminal["verified_terminal_outcomes"]==24 and terminal["initial_fatigue_fixture"] is False
    print(json.dumps(dict(
        verified_fork_receipts=counts, reserved_action=arms["intact"]["choice"],
        exact_sham_restoration=True, lesion_excludes_source=True, matched_observation_and_query=True,
        continuation_p4=life["native_p4_thoughts"],
        continuation_sources=life["distinct_protected_sources"],
        continuation_choices=terminal["choices"],
        continuation_cadence=True, full_organ_qualified=False),indent=2,sort_keys=True))

if __name__=="__main__":
    main()
