"""Frozen natural Tower P6D causal study, using the original host/verifiers.

Run all four independent founder trajectories. A successful study is not
necessarily a successful P6D qualification: absence of a natural transition
is a failed gate, not grounds to change the donor threshold or select a memory.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ARMS = {"intact": None, "lesion": "1", "sham": "0", "restored": None}
CYCLES = 40
REF = "5c1e8154e1bdc1fd06fbfefbfa197258c22d69e0"
TOWER = "2e2ffb0658dea77da4b6cece1b783ad236bf30ff"


def read_reports(log):
    reports = []
    for line in log.read_text().splitlines():
        if line.startswith("{"):
            reports.append(json.loads(line))
    return reports


def audit_arm(out, arm, episode_context=False, recall_arbitration=False, epistemic=False, concern_admission=False):
    """Independently measure recurrence and transitions from the sealed store.

    Report only aggregate scientific metrics, never exact forgotten times.
    The original full life, history, P4/P5/P6 and cadence verifiers must have
    finished before any arm is accepted.
    """
    reports = read_reports(out / (arm + ".log"))
    life, = [r for r in reports if "autonomous_completed_activities" in r]
    memory, = [r for r in reports if "native_p6_detail_axis_changes" in r]
    cadence, = [r for r in reports if "physical_duration_matches_original" in r]
    assert life["autonomous_completed_activities"] + life["autonomous_failed_activities"] == CYCLES
    assert life["initial_fatigue_fixture"] is False
    assert cadence["physical_duration_matches_original"] is True
    assert memory["native_p6_uncontested_controls"] > 0
    path = out / arm / "native.sqlite3"
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        records = db.execute("""SELECT p.tick,p.selected_record_ids_json,p.state_pressure_json
             FROM policy_decisions p JOIN thoughts w ON w.generated_by='neural_policy:'||p.id
             WHERE json_type(p.state_pressure_json,'$.mnemosyne_p6')='object'
             ORDER BY p.tick,p.id""").fetchall()
        roots = {r[0]: r[1:] for r in db.execute("""SELECT m.id,m.created_tick,m.source
             FROM memories m JOIN meta h ON h.key='ipseity:tower-history:acquisition:'||m.id
             WHERE m.external=0 AND m.active=1 AND m.evidence_class='lived_runtime_memory'
             AND m.kind='virtual_world_observation'""")}
        histories = {}
        opportunities = Counter()
        recalls = Counter()
        tested = contested = eligible = reached_threshold = 0
        context_activations = 0
        transitions = []
        eligible_ticks = []
        later_generalized = 0
        minimum = 1.
        signature = []
        for tick, ids, raw in records:
            a = json.loads(raw)
            if episode_context:
                scores = a["episode_context_scores"]
                assert all(0 < score <= .28 for _, score in scores)
                context_activations += bool(scores)
            p4, p6 = a["mnemosyne_p4"], a["mnemosyne_p6"]
            mid, ep, st = p4["memory_id"], p4.get("episode_time"), p6["detail_state"]
            if recall_arbitration:
                assert p4["recall_arbitration"] == "donor-content-confidence-v1"
            selected = json.loads(ids)
            assert selected[p4["selected_slot"]] == mid
            for selected_id in selected[:4]:
                root = roots.get(selected_id)
                if root and root[0] < tick and ":action:" in root[1]:
                    opportunities[selected_id] += 1
            if not ep:
                continue
            root_tick, root_source = roots[mid]
            assert root_tick < tick and ":action:" in root_source
            slot = ep["slot"]
            old = histories.get(mid)
            recalls[mid] += 1
            tested += 1
            contested += bool(ep["competitor"])
            prior_confidence = old[0] if old else 1.
            omitted = p4["detail_metrics"][slot]["omission_cause"]
            confidence = st["details"][slot][3]
            minimum = min(minimum, confidence)
            reached_threshold += prior_confidence <= .35
            ready = prior_confidence <= .35 and omitted == 0 and not (old and old[1])
            eligible += bool(ready)
            if ready:
                eligible_ticks.append((root_tick, tick))
            broad = st["episode_generalized"]
            assert bool(ep["allow_generalization"]) == (arm != "lesion")
            if old and old[1]:
                assert broad and ep["form"] == "generalized"
                assert "@" not in ep["representation"]
                later_generalized += 1
            else:
                assert ep["form"] == "exact"
                assert broad == (ready and arm != "lesion")
                if broad:
                    transitions.append((root_tick, tick))
            histories[mid] = (confidence, broad)
            signature.append([root_tick, tick, p6["version"], omitted,
                              st["context"], st["details"][slot][2:], broad])
        assert len(records) == memory["native_p6_successors"]
        assert len(transitions) == memory["native_p6_episode_generalizations"]
        # Record protected source identities as tick pairs rather than raw
        # recording times or generated IDs that differ between wall clocks.
        result = dict(
            completed=life["autonomous_completed_activities"],
            failed=life["autonomous_failed_activities"],
            p6_successors=len(records), episode_recalls=tested,
            distinct_episode_roots=len(recalls),
            max_recalls_per_episode=max(recalls.values(), default=0),
            max_selected_opportunities=max(opportunities.values(), default=0),
            repeated_selected_episode_roots=sum(n > 1 for n in opportunities.values()),
            contested_episode_recalls=contested, minimum_temporal_confidence=minimum,
            below_threshold_reactivation_count=reached_threshold,
            eligible_exact_detail_recalls=eligible,
            spontaneous_generalizations=len(transitions),
            later_generalized_recalls=later_generalized,
            axis_decreases=memory["native_p6_detail_axis_changes"],
            uncontested_controls=memory["native_p6_uncontested_controls"],
            context_activations=context_activations,
            physical_elapsed_pulses=cadence["verified_elapsed_pulses"],
            transitions=transitions, eligible_recall_ticks=eligible_ticks,
        )
        if epistemic:
            decisions = [json.loads(row[0]) for row in db.execute(
                "SELECT json_extract(state_pressure_json,'$.mnemosyne_epistemic') FROM policy_decisions WHERE trigger='situated-context' ORDER BY tick,id")]
            assert len(decisions) == CYCLES and all(d is not None for d in decisions)
            for d in decisions:
                assert d["version"] == "native-epistemic-donor-v1" and d["motor_authority"] is False
                if d["action"] == "recall":
                    assert d["candidate_gap_id"] and d["source_state_entry"] and d["source"]
                    assert not d["cooldown"]
                if not d["candidate_gap_id"]:
                    assert d["pressure"] == 0 and d["raw_scores"]["recall"] == 0
            result["epistemic_decisions"] = dict(Counter(d["action"] for d in decisions))
            result["epistemic_eligible_gaps"] = sum(bool(d["candidate_gap_id"]) for d in decisions)
        if concern_admission:
            gaps = db.execute("SELECT status FROM concerns WHERE actor='NATIVE_OUTCOME'").fetchall()
            result["native_outcome_gaps"] = len(gaps)
            result["native_outcome_gaps_resolved"] = sum(status == "resolved" for (status,) in gaps)
    return result, life["choices"], signature


def run_arm(a, arm):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("PRETORIUS_EXPERIMENTAL_")}
    env.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", PYTHONHASHSEED="0")
    if a.episode_context:
        env["PRETORIUS_EXPERIMENTAL_MNEMOSYNE_EPISODE_CONTEXT"] = "1"
    if a.context_contrast:
        env["PRETORIUS_EXPERIMENTAL_MNEMOSYNE_CONTEXT_CONTRAST"] = "1"
    if a.recall_arbitration:
        env["PRETORIUS_EXPERIMENTAL_MNEMOSYNE_RECALL_ARBITRATION"] = "1"
    if a.epistemic:
        env["PRETORIUS_EXPERIMENTAL_MNEMOSYNE_EPISTEMIC"] = "1"
    if a.concern_admission:
        env["PRETORIUS_EXPERIMENTAL_MNEMOSYNE_CONCERN_ADMISSION"] = "1"
    if ARMS[arm] is not None:
        env["PRETORIUS_EXPERIMENTAL_MNEMOSYNE_P6D_LESION"] = ARMS[arm]
    with (a.out / (arm + ".log")).open("x") as log:
        subprocess.run([sys.executable, str(HERE / "test_autonomous_tower_life.py"),
                        "--root", str(a.root), "--tower", str(a.tower),
                        "--exe", str(a.exe), "--out", str(a.out / arm),
                        "--natural", "--mnemosyne-p5-p6", "--cycles", str(CYCLES)],
                       env=env, stdout=log, stderr=subprocess.STDOUT, check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("root", "tower", "exe", "out"):
        p.add_argument("--" + k, type=Path, required=True)
    p.add_argument("--episode-context", action="store_true", help="Enable experimental authenticated preceding-context scoring in all four arms.")
    p.add_argument("--context-contrast", action="store_true", help="Exclude terms shared by same-action visits in all four arms.")
    p.add_argument("--recall-arbitration", action="store_true", help="Use donor confidence among actual selected roots in all four arms.")
    p.add_argument("--epistemic", action="store_true", help="Enable the source-qualified donor uncertainty decision in all four arms.")
    p.add_argument("--concern-admission", action="store_true", help="Admit verified native expectation-outcome gaps in all four arms.")
    p.add_argument("--audit-existing", action="store_true",
                   help="Audit completed arm logs and databases, without rerunning.")
    p.add_argument("--observe-only", action="store_true",
                   help="Report a failed spontaneous gate without a nonzero exit.")
    a = p.parse_args()
    if a.context_contrast and not a.episode_context:
        p.error("--context-contrast requires --episode-context")
    if a.concern_admission and not a.epistemic:
        p.error("--concern-admission requires --epistemic")
    for k in ("root", "tower", "exe", "out"):
        setattr(a, k, getattr(a, k).resolve())
    for path, expected in ((a.root, REF), (a.tower, TOWER)):
        actual = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
        assert actual == expected, (path, actual)
    if not a.audit_existing:
        a.out.mkdir()
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda arm: run_arm(a, arm), ARMS))
    audited = {arm: audit_arm(a.out, arm, a.episode_context, a.recall_arbitration, a.epistemic, a.concern_admission) for arm in ARMS}
    intact, lesion, sham, restored = (audited[arm] for arm in ARMS)
    # Cold founder runs, matched within arm by action sequence and source tick,
    # not by wall-clock time or generated IDs. No equivalence is presumed.
    controls_equivalent = intact == sham == restored
    lesion_has_no_transition = lesion[0]["spontaneous_generalizations"] == 0
    # For causal P6D evidence the matched lesion must reach the same eligible
    # opportunity, rather than merely never recalling an uncertain detail.
    lesion_matched = (
        intact[1] == lesion[1] and
        intact[0]["eligible_exact_detail_recalls"] > 0 and
        set(intact[0]["transitions"]) <= set(lesion[0]["eligible_recall_ticks"])
    )
    passed = (controls_equivalent and lesion_has_no_transition and lesion_matched
              and intact[0]["spontaneous_generalizations"] > 0
              and intact[0]["later_generalized_recalls"] > 0)
    report = dict(study="P6D natural Tower causal qualification v1",
                  cycles_per_arm=CYCLES, episode_context_enabled=a.episode_context, recall_arbitration_enabled=a.recall_arbitration, reference_sha=REF, tower_sha=TOWER,
                  executable_sha256=hashlib.sha256(a.exe.read_bytes()).hexdigest(),
                  arms={k: v[0] for k, v in audited.items()},
                  sham_restoration_equivalent=controls_equivalent,
                  lesion_no_generalization=lesion_has_no_transition,
                  lesion_matched_eligible_opportunity=lesion_matched,
                  spontaneous_p6d_qualified=passed)
    if a.epistemic:
        report["epistemic_enabled"] = True
    if a.concern_admission:
        report["concern_admission_enabled"] = True
    report["context_contrast_enabled"] = a.context_contrast
    print(json.dumps(report, indent=2, sort_keys=True))
    if not passed and not a.observe_only:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
