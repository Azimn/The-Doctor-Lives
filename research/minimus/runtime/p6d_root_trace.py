"""06A diagnostic only. Run on already verified frozen P6D output."""
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

from test_p6d_autonomous_qualification import ARMS


def trace(path):
    # Same acquisition and policy filters as the frozen audit_arm.
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        records = db.execute("""SELECT p.tick,p.selected_record_ids_json,p.state_pressure_json
             FROM policy_decisions p JOIN thoughts w ON w.generated_by='neural_policy:'||p.id
             WHERE json_type(p.state_pressure_json,'$.mnemosyne_p6')='object'
             ORDER BY p.tick,p.id""").fetchall()
        roots = {r[0]: r[1:] for r in db.execute("""SELECT m.id,m.created_tick,m.source
             FROM memories m JOIN meta h ON h.key='ipseity:tower-history:acquisition:'||m.id
             WHERE m.external=0 AND m.active=1 AND m.evidence_class='lived_runtime_memory'
             AND m.kind='virtual_world_observation'""")}
    if not records:
        raise ValueError("no P6 records")
    result = {}
    pending = {}
    for tick, ids, raw in records:
        selected = json.loads(ids)
        p = json.loads(raw)["mnemosyne_p4"]
        mid = p["memory_id"]
        if selected[p["selected_slot"]] != mid:
            raise ValueError("selection mismatch")
        for key in selected[:4]:
            if key in roots and roots[key][0] < tick and ":action:" in roots[key][1]:
                result.setdefault(key, dict(opportunities=[], selections=[], details=[]))
                result[key]["opportunities"].append(tick)
        ep = p.get("episode_time")
        if not ep:
            continue
        if mid not in selected[:4] or mid not in result:
            raise ValueError("unowned episode")
        item = result[mid]
        item["selections"].append(tick)
        slot = ep["slot"]
        cause = p["detail_metrics"][slot]["omission_cause"]
        if type(cause) is not int or cause < 0:
            raise ValueError("invalid omission cause")
        event = dict(tick=tick, slot=slot, omission_cause=cause)
        item["details"].append(event)
        waiting = pending.setdefault((mid, slot), [])
        if cause:
            event["later_inclusion"] = None
            waiting.append(event)
        else:
            for prior in waiting[:]:
                if prior["tick"] < tick:
                    prior["later_inclusion"] = tick
                    waiting.remove(prior)
    return result


def audit(directory):
    seen = set()
    report = {}
    for arm in ARMS:
        path = directory / arm / "native.sqlite3"
        if not path.is_file():
            raise ValueError("missing arm " + arm)
        if any(Path(str(path) + ext).exists() for ext in ("-wal", "-journal")):
            raise ValueError("require closed, checkpointed stores")
        with path.open("rb") as stream:
            digest = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1048576), b""):
                digest.update(chunk)
        signature = digest.hexdigest()
        if signature in seen:
            raise ValueError("duplicate store " + arm)
        seen.add(signature)
        report[arm] = dict(sha256=signature, roots=trace(path))
    return report


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
