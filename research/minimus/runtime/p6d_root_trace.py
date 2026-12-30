"""06A diagnostic only. Run on already verified frozen P6D output."""
from bisect import bisect_right
from collections import Counter, deque
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
from contextlib import closing
from tempfile import TemporaryDirectory

from test_p6d_autonomous_qualification import ARMS, CYCLES


def unique_fields(pairs):
    """Prevent last-key-wins decoding from changing the inclusion timeline."""
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError("duplicate field " + key)
        fields[key] = value
    return fields


def trace(path, arm=None, expected_successors=None, sources=None, signature=None):
    # Same acquisition and policy filters as the frozen audit_arm.
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        records = db.execute("""SELECT p.id,p.tick,p.selected_record_ids_json,p.state_pressure_json,w.generated_by
             FROM policy_decisions p LEFT JOIN thoughts w ON w.generated_by='neural_policy:'||p.id
             ORDER BY p.tick,p.id""").fetchall()
        roots = {}
        for key, created, source in db.execute("""SELECT m.id,m.created_tick,m.source
             FROM memories m JOIN meta h ON h.key='ipseity:tower-history:acquisition:'||m.id
             WHERE m.external=0 AND m.active=1 AND m.evidence_class='lived_runtime_memory'
             AND m.kind='virtual_world_observation'"""):
            if key in roots:
                raise ValueError("duplicate acquisition")
            if type(created) is not int or created < 0:
                raise ValueError("invalid acquisition tick")
            roots[key] = (created, source)
    if sources is not None:
        sources.update((key, value[1]) for key, value in roots.items())
    result = {}
    pending = {}
    histories = {}
    generalized = set()
    decisions = set()
    for decision, tick, ids, raw, thought in records:
        # SQLite json_type sees only the first duplicate. Validate before
        # filtering so a leading null cannot hide an omission or inclusion.
        pressure = json.loads(raw, object_pairs_hook=unique_fields)
        if not isinstance(pressure, dict) or not isinstance(pressure.get("mnemosyne_p6"), dict):
            continue
        if thought is None:
            raise ValueError("missing decision thought")
        if decision in decisions:
            raise ValueError("duplicate decision")
        decisions.add(decision)
        if type(tick) is not int or tick < 0:
            raise ValueError("invalid decision tick")
        selected = json.loads(ids)
        p = pressure["mnemosyne_p4"]
        mid = p["memory_id"]
        index = p["selected_slot"]
        if (not isinstance(selected, list) or type(index) is not int
                or not 0 <= index < len(selected)
                or not all(isinstance(key, str) and key for key in selected[:4])):
            raise ValueError("invalid selection")
        if len(set(selected[:4])) != len(selected[:4]):
            raise ValueError("duplicate candidate")
        if selected[index] != mid:
            raise ValueError("selection mismatch")
        # A second copy outside the four opportunity slots must not let a
        # later slot claim a selection for an earlier candidate.
        if selected.count(mid) != 1:
            raise ValueError("duplicate selected memory")
        ep = p.get("episode_time")
        for key in selected[:4]:
            if key in roots and roots[key][0] < tick and ":action:" in roots[key][1]:
                item = result.setdefault(key, dict(root_tick=roots[key][0], opportunities=[], selections=[], details=[],
                                                   not_selected=[], selected_without_time=[]))
                item["opportunities"].append(tick)
                if key != mid:
                    item["not_selected"].append(tick)
                elif ep is None:
                    item["selected_without_time"].append(tick)
        if ep is None:
            continue
        if not isinstance(ep, dict) or "slot" not in ep:
            raise ValueError("invalid episode")
        # The native writer emits an integer switch on every timed episode.
        # Only lesion differs. This cannot distinguish intact, sham and restored.
        if arm is not None:
            flag = ep.get("allow_generalization")
            if type(flag) is not int or flag not in (0, 1):
                raise ValueError(f"invalid arm flag in {arm} at tick {tick}")
            if flag != int(arm != "lesion"):
                raise ValueError(f"arm mismatch in {arm} at tick {tick}")
        if mid not in selected[:4] or mid not in result:
            raise ValueError("unowned episode")
        item = result[mid]
        item["selections"].append(tick)
        slot = ep["slot"]
        metrics = p["detail_metrics"]
        if (not isinstance(metrics, list) or type(slot) is not int
                or not 0 <= slot < len(metrics)):
            raise ValueError("invalid detail slot")
        cause = metrics[slot]["omission_cause"]
        if type(cause) is not int or cause < 0:
            raise ValueError("invalid omission cause")
        event = dict(tick=tick, slot=slot, omission_cause=cause)
        # Mirror audit_arm's root history, independent of same-slot follow-up.
        # Missing diagnostic state breaks the chain rather than reusing old data.
        prior = histories.get(mid, (1.0, False))
        event["prior_confidence"] = prior[0] if prior else None
        event["ready_before_lesion"] = (
            prior[0] <= .35 and cause == 0 and not prior[1] if prior else None)
        state = pressure["mnemosyne_p6"].get("detail_state")
        event["transition_state"] = None
        histories[mid] = None
        if state is not None:
            try:
                confidence = state["details"][slot][3]
                broad = state["episode_generalized"]
            except (KeyError, IndexError, TypeError) as exc:
                raise ValueError("invalid P6 detail state") from exc
            if (type(confidence) not in (int, float) or not 0 <= confidence <= 1
                    or type(broad) not in (int, bool) or broad not in (0, 1)):
                raise ValueError("invalid P6 confidence or generalization flag")
            # Confidence depends on the immediately preceding observation.
            # These invariants survive gaps without inferring a transition.
            if arm == "lesion" and broad:
                raise ValueError(f"forbidden lesion transition at tick {tick}")
            if mid in generalized:
                representation = ep.get("representation")
                if (not broad or ep.get("form") != "generalized"
                        or not isinstance(representation, str) or "@" in representation):
                    raise ValueError(f"invalid retained transition in {arm} at tick {tick}")
            if arm is not None and broad:
                generalized.add(mid)
            # The transition recall itself remains exact. Subsequent recalls
            # must preserve generalization without exposing the exact time.
            if prior is not None and arm is not None:
                ready = event["ready_before_lesion"]
                expected = prior[1] or (ready and arm != "lesion")
                if broad != expected:
                    raise ValueError(f"inconsistent transition in {arm} at tick {tick}")
                if prior[1]:
                    event["transition_state"] = "retained"
                else:
                    if ep.get("form") != "exact":
                        raise ValueError(f"invalid transition form in {arm} at tick {tick}")
                    event["transition_state"] = ("transition" if broad else
                                                 "lesion_blocked" if ready else "exact")
            histories[mid] = (confidence, bool(broad))
        if signature is not None:
            # Mirror the ordered timed recall fields in frozen audit_arm.
            # A missing field cannot establish control equivalence.
            version = pressure["mnemosyne_p6"].get("version")
            if state is None or state.get("context") is None or version is None:
                signature.append(None)
            else:
                signature.append([item["root_tick"], tick, version, cause,
                                  state["context"], state["details"][slot][2:], broad])
        item["details"].append(event)
        waiting = pending.setdefault((mid, slot), deque())
        if cause:
            event["later_inclusion"] = None
            waiting.append(event)
        else:
            # Rows arrive in (tick, decision id) order. Freeze the count
            # here, before another decision on this tick can extend it.
            while waiting and waiting[0]["tick"] < tick:
                prior = waiting.popleft()
                prior["later_inclusion"] = tick
                prior["_stop"] = len(item["opportunities"])
    if expected_successors is not None and len(decisions) != expected_successors:
        raise ValueError(f"successor count mismatch in {arm}: {len(decisions)} vs {expected_successors}")
    if not decisions:
        raise ValueError("no P6 records")
    # Count actual opportunities after omission through the first same-slot
    # inclusion, or through the end of observation if still unresolved.
    # Decisions at the omission tick cannot establish later inclusion.
    for item in result.values():
        ticks = item["opportunities"]
        # Classify the furthest observed stage, without inferring causality.
        # Strictly later ticks only. An inclusion supersedes prior retries.
        last_slot = {d["slot"]: d["tick"] for d in item["details"]}
        for detail in item["details"]:
            if detail["omission_cause"]:
                end = detail["later_inclusion"]
                stop = detail.pop("_stop", len(ticks))
                detail["subsequent_opportunities"] = stop - bisect_right(ticks, detail["tick"])
                tick = detail["tick"]
                if end is not None:
                    outcome = "included"
                elif last_slot[detail["slot"]] > tick:
                    outcome = "omitted_again"
                elif item["selections"][-1] > tick:
                    outcome = "other_slot"
                elif item["selected_without_time"] and item["selected_without_time"][-1] > tick:
                    outcome = "untimed_only"
                elif detail["subsequent_opportunities"]:
                    outcome = "not_selected"
                else:
                    outcome = "no_opportunity"
                detail["follow_up"] = outcome
    return result


def successor_counts(directory, actions=None):
    """Cross-check native logs when present. Store-only diagnostics remain available."""
    if actions is None:
        actions = {}
    paths = {arm: directory / (arm + ".log") for arm in ARMS}
    if not any(path.exists() for path in paths.values()):
        return {}
    counts = {}
    for arm, path in paths.items():
        if not path.is_file():
            raise ValueError("missing native log for " + arm)
        # Same report marker as frozen audit_arm, with duplicate-field rejection.
        for line in path.read_text().splitlines():
            if not line.startswith("{"):
                continue
            row = json.loads(line, object_pairs_hook=unique_fields)
            if "autonomous_completed_activities" in row:
                done = row["autonomous_completed_activities"]
                failed = row.get("autonomous_failed_activities")
                choices = row.get("choices")
                if (arm in actions or type(done) is not int or type(failed) is not int
                        or min(done, failed) < 0 or done + failed != CYCLES
                        or row.get("initial_fatigue_fixture") is not False
                        or not isinstance(choices, list) or len(choices) != CYCLES
                        or not all(isinstance(choice, str) and choice.strip() for choice in choices)):
                    raise ValueError("invalid or duplicate life report for " + arm)
                actions[arm] = (choices, done, failed)
            if "native_p6_detail_axis_changes" not in row:
                continue
            count = row.get("native_p6_successors")
            if arm in counts or type(count) is not int or count < 0:
                raise ValueError("invalid native successor count for " + arm)
            transitions = row.get("native_p6_episode_generalizations")
            if "native_p6_episode_generalizations" in row and (
                    type(transitions) is not int or not 0 <= transitions <= count):
                raise ValueError("invalid native transition count for " + arm)
            counts[arm] = (count, transitions)
        if arm not in counts:
            raise ValueError("missing native successor count for " + arm)
    if len({value is None for _, value in counts.values()}) > 1:
        raise ValueError("incomplete native transition counts")
    if actions and set(actions) != set(ARMS):
        raise ValueError("incomplete life reports")
    return counts


def content_identity(snapshot):
    """Compare stored rows independently of page layout and scan order.

    Keep multiplicities and SQLite value types. Ignore implicit rowids, which
    VACUUM may renumber. This is a duplicate check, not proof of provenance.
    """
    digest = hashlib.sha256()
    with closing(sqlite3.connect(snapshot.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        tables = db.execute("""SELECT name FROM sqlite_master
            WHERE type='table' AND substr(name,1,7) != 'sqlite_'
            ORDER BY name""").fetchall()
        for (name,) in tables:
            quoted = '"' + name.replace('"', '""') + '"'
            rows = db.execute("SELECT * FROM " + quoted)
            columns = tuple(field[0] for field in rows.description)
            # repr distinguishes bytes, strings, integers, floats and None.
            # Only fixed-size row digests for one table need to be sorted.
            hashes = sorted(hashlib.sha256(repr(row).encode()).digest() for row in rows)
            digest.update(hashlib.sha256(repr((name, columns, len(hashes))).encode()).digest())
            for value in hashes:
                digest.update(value)
    return digest.digest()


def summarize(roots):
    """Count root opportunities, not decisions. One inclusion may resolve many omissions."""
    totals = dict(opportunities=0, not_selected=0, selected_without_time=0,
                  timed_selections=0, omissions=0, omissions_later_included=0,
                  distinct_recovery_ticks_by_root_slot=0, unresolved=0, follow_up={})
    for item in roots.values():
        for field in ("opportunities", "not_selected", "selected_without_time"):
            totals[field] += len(item[field])
        totals["timed_selections"] += len(item["selections"])
        recoveries = set()
        for event in item["details"]:
            if not event["omission_cause"]:
                continue
            totals["omissions"] += 1
            outcomes = totals["follow_up"]
            outcome = event["follow_up"]
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
            end = event["later_inclusion"]
            if end is None:
                totals["unresolved"] += 1
            else:
                totals["omissions_later_included"] += 1
                recoveries.add((event["slot"], end))
        totals["distinct_recovery_ticks_by_root_slot"] += len(recoveries)
    return totals


def compare_lesion(intact, lesion, sources):
    """Diagnostic only. Match observed events on the frozen audit's tick pair.

    Count each lesion opportunity at most once. A pair alone cannot verify
    source identity, signature equality, or qualification.
    """
    # Independent diagnostic. Source labels may be arm-specific and do
    # not establish identity. Never emit the protected strings.
    bound = Counter()
    aligned = 0
    available = Counter()
    unknown = 0
    for key, item in lesion.items():
        for event in item["details"]:
            if event["transition_state"] == "lesion_blocked":
                pair = item["root_tick"], event["tick"]
                available[pair] += 1
                bound[pair, event["slot"], sources["lesion"][key]] += 1
            elif event["transition_state"] is None:
                unknown += 1
    matched = retained = 0
    missing = []
    for key, item in intact.items():
        last = max((e["tick"] for e in item["details"]
                    if e["transition_state"] == "retained"), default=-1)
        for event in item["details"]:
            if event["transition_state"] is None:
                unknown += 1
            if event["transition_state"] != "transition":
                continue
            pair = item["root_tick"], event["tick"]
            binding = pair, event["slot"], sources["intact"][key]
            if bound[binding]:
                bound[binding] -= 1
                aligned += 1
            if available[pair]:
                available[pair] -= 1
                matched += 1
            else:
                missing.append(list(pair))
            retained += last > event["tick"]
    return dict(same_source_and_slot=aligned, matched=matched, unmatched=sorted(missing), later_retained=retained,
                unknown_events=unknown, unused_lesion_opportunities=sum(available.values()))


def verify_actions(snapshot, arm, choices, done, failed):
    """Use the native Tower life policy order on the same hashed snapshot."""
    with closing(sqlite3.connect(snapshot.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("""SELECT selected_action,id FROM policy_decisions
            WHERE trigger='native_situated_source_choice' ORDER BY tick,id""")
        # One extra row suffices to detect an overlong trajectory.
        decisions = rows.fetchmany(len(choices) + 1)
        observed = [row[0] for row in decisions]
        if observed != choices:
            raise ValueError("action sequence mismatch for " + arm)
        # Use the source relation from test_tower_life_outcomes. A join
        # count alone can hide a missing decision behind a duplicate.
        expected = {"telos:native:tower:" + str(pid) for _, pid in decisions if pid is not None}
        outcomes = db.execute("""SELECT source,status FROM commitments
            WHERE source GLOB 'telos:native:tower:*'""").fetchmany(len(choices) + 1)
        if (len(expected) != len(choices) or len(outcomes) != len(expected)
                or {source for source, _ in outcomes} != expected
                or Counter(status for _, status in outcomes) != +Counter(kept=done, broken=failed)):
            raise ValueError("commitment outcome mismatch for " + arm)

        # Mirror the stored evidence checks in test_tower_life_outcomes.
        # Only the live provider can authenticate the original receipt.
        proofs = db.execute("""SELECT c.source,c.status,c.outcome,m.id,m.text,m.source,v.value
            FROM policy_decisions p
            JOIN commitments c ON c.source='telos:native:tower:'||p.id
            JOIN meta v ON v.key='small-tower:native-verified-outcome:'||p.id
            LEFT JOIN memories m ON m.id=CASE WHEN json_valid(v.value)
                THEN json_extract(v.value,'$.memory_id') END
              AND m.external=0 AND m.evidence_class='lived_runtime_memory'
            WHERE p.trigger='native_situated_source_choice'
            """).fetchmany(len(choices) + 1)
        seen = set()
        events = set()
        for _, status, outcome, mid, message, source, raw in proofs:
            # SQLite takes the first duplicate key, Python normally takes the last.
            try:
                proof = json.loads(raw, object_pairs_hook=unique_fields)
            except (TypeError, ValueError) as exc:
                raise ValueError("invalid commitment proof for " + arm) from exc
            if (mid is None or not isinstance(proof, dict)
                    or type(proof.get("memory_id")) is not type(mid)
                    or proof["memory_id"] != mid or source in events):
                raise ValueError("ambiguous commitment evidence for " + arm)
            events.add(source)
            kind = "completed" if status == "kept" else "action_failed"
            if (mid in seen or not isinstance(message, str) or outcome != message
                    or not isinstance(source, str) or not source.startswith("virtual-world:small-tower:")
                    or not source.partition(":" + kind + ":")[2]
                    or (":completed:" in source and ":action_failed:" in source)):
                raise ValueError("commitment memory mismatch for " + arm)
            seen.add(mid)
        if len(proofs) != len(expected) or {row[0] for row in proofs} != expected:
            raise ValueError("commitment proof coverage mismatch for " + arm)


def audit(directory):
    actions = {}
    counts = successor_counts(directory, actions)
    seen = set()
    signatures = {name: [] for name in ("intact", "sham", "restored")}
    sources = {"intact": {}, "lesion": {}}
    contents = set()
    report = {}
    for arm in ARMS:
        path = directory / arm / "native.sqlite3"
        if not path.is_file():
            raise ValueError("missing arm " + arm)
        if any(Path(str(path) + ext).exists() for ext in ("-wal", "-journal")):
            raise ValueError("require closed, checkpointed stores")
        # Query exactly the bytes hashed, even if the source path is replaced.
        # Keep only one private arm copy at a time.
        with TemporaryDirectory(prefix="p6d-trace-") as tmp:
            snapshot = Path(tmp) / "native.sqlite3"
            with path.open("rb") as stream, snapshot.open("xb") as copy:
                digest = hashlib.sha256()
                # Preserve the exact evidence digest. Compare copies separately,
                # ignoring only SQLite's change counter and version-valid-for.
                header = stream.read(100)
                copy.write(header)
                digest.update(header)
                identity = hashlib.sha256(header[:24] + header[28:92] + header[96:])
                for chunk in iter(lambda: stream.read(1048576), b""):
                    copy.write(chunk)
                    digest.update(chunk)
                    identity.update(chunk)
            signature = digest.hexdigest()
            if identity.digest() in seen:
                raise ValueError("duplicate store " + arm)
            seen.add(identity.digest())
            logical = content_identity(snapshot)
            if logical in contents:
                raise ValueError("duplicate store contents " + arm)
            contents.add(logical)
            successors, transitions = counts.get(arm, (None, None))
            if actions:
                verify_actions(snapshot, arm, *actions[arm])
            roots = trace(snapshot, arm, successors, sources.get(arm), signatures.get(arm))
        report[arm] = dict(sha256=signature, roots=roots, summary=summarize(roots))
        if counts:
            report[arm]["verified_successors"] = successors
        if transitions is not None:
            # A retained generalized recall is not a second transition.
            observed = 0
            for item in roots.values():
                for event in item["details"]:
                    state = event["transition_state"]
                    if state is None:
                        raise ValueError("unverifiable transition count for " + arm)
                    observed += state == "transition"
            if observed != transitions:
                raise ValueError(f"transition count mismatch in {arm}: {observed} vs {transitions}")
            report[arm]["verified_transitions"] = observed
    # Publish comparisons only. Memory-only logs cannot establish action parity.
    report["intact"]["action_sequences"] = (
        {arm: actions[arm][0] == actions["intact"][0] for arm in ARMS if arm != "intact"}
        if actions else None)
    reference = signatures["intact"]
    controls = {}
    for name in ("sham", "restored"):
        candidate = signatures[name]
        complete = reference and candidate and None not in reference and None not in candidate
        controls[name] = (reference == candidate) if complete else None
    report["intact"]["control_signatures"] = controls
    report["intact"]["lesion_comparison"] = compare_lesion(
        report["intact"]["roots"], report["lesion"]["roots"], sources)
    return report


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
