"""Controlled SQLite fixtures only, never qualification inputs."""
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import p6d_root_trace

from p6d_root_trace import ARMS, audit


class TraceTest(unittest.TestCase):
    def test_row_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "rows.sqlite3"
            db = sqlite3.connect(path)
            try:
                db.execute("CREATE TABLE sample(value)")
                def identity(values):
                    db.execute("DELETE FROM sample")
                    db.executemany("INSERT INTO sample VALUES(?)", [(v,) for v in values])
                    db.commit()
                    return p6d_root_trace.content_identity(path)
                original = identity([1, "1", None, b"1", 1])
                self.assertEqual(original, identity([None, 1, 1, b"1", "1"]))
                self.assertNotEqual(original, identity([1, "1", None, b"1"]))
                self.assertNotEqual(original, identity([1, "1", None, b"1", 1.0]))
            finally:
                db.close()

    def test_arms(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for arm in ARMS:
                path = root / arm / "native.sqlite3"
                path.parent.mkdir()
                db = sqlite3.connect(path)
                db.executescript("""
                    CREATE TABLE memories(id,created_tick,source,external,active,evidence_class,kind);
                    CREATE TABLE meta(key);
                    CREATE TABLE thoughts(generated_by);
                    CREATE TABLE policy_decisions(id,tick,selected_record_ids_json,state_pressure_json);
                """)
                db.execute("INSERT INTO meta VALUES(?)", (arm,))
                for key in ("a", "b"):
                    db.execute("INSERT INTO memories VALUES(?,1,':action:x',0,1,'lived_runtime_memory','virtual_world_observation')", (key,))
                    db.execute("INSERT INTO meta VALUES(?)", ("ipseity:tower-history:acquisition:" + key,))
                for tick, index, slot, cause in [(2,0,0,1), (3,1,0,0), (4,0,1,0), (5,0,0,0), (6,1,0,1)]:
                    p = dict(memory_id="ab"[index], selected_slot=index,
                             episode_time=dict(slot=slot, allow_generalization=int(arm != "lesion")),
                             detail_metrics=[dict(omission_cause=cause)] * 2)
                    db.execute("INSERT INTO thoughts VALUES(?)", ("neural_policy:" + str(tick),))
                    db.execute("INSERT INTO policy_decisions VALUES(?,?,?,?)",
                               (tick, tick, '["a","b"]', json.dumps(dict(mnemosyne_p4=p, mnemosyne_p6={}))))
                # A selected memory without episode_time is not a lost competition.
                db.execute("INSERT INTO thoughts VALUES('neural_policy:9')")
                db.execute("INSERT INTO policy_decisions VALUES(9,9,?,?)",
                           ('["a","b"]', json.dumps(dict(mnemosyne_p4=dict(
                               memory_id="b", selected_slot=1), mnemosyne_p6={}))))
                db.commit()
                db.close()
            report = audit(root)
            self.assertEqual(len(report), 4)
            for arm in report.values():
                a, b = arm["roots"]["a"], arm["roots"]["b"]
                self.assertEqual(a["opportunities"], [2,3,4,5,6,9])
                self.assertEqual(a["selections"], [2,4,5])
                self.assertEqual(a["details"][0]["later_inclusion"], 5)
                self.assertIsNone(b["details"][-1]["later_inclusion"])
                self.assertEqual(a["not_selected"], [3,6,9])
                self.assertEqual(b["not_selected"], [2,4,5])
                self.assertEqual(b["selected_without_time"], [9])
                self.assertEqual(b["selections"], [3,6])
                for item in (a, b):
                    self.assertEqual(sorted(item["not_selected"] + item["selected_without_time"]
                                            + item["selections"]), item["opportunities"])
                self.assertEqual(a["details"][0]["subsequent_opportunities"], 3)
                self.assertEqual(b["details"][-1]["subsequent_opportunities"], 1)
            intact_path = root / "intact" / "native.sqlite3"
            original = intact_path.read_bytes()
            # The inclusion is decision 5. A second opportunity on its tick
            # counts only if it precedes that decision in the audit order.
            for decision, tick, expected in [(50, 5, 3), (1, 5, 4), (50, 2, 3)]:
                with self.subTest(decision=decision, tick=tick):
                    try:
                        db = sqlite3.connect(intact_path)
                        try:
                            db.execute("INSERT INTO thoughts VALUES(?)",
                                       ("neural_policy:" + str(decision),))
                            db.execute("""INSERT INTO policy_decisions
                                SELECT ?, ?, selected_record_ids_json, state_pressure_json
                                FROM policy_decisions WHERE id=9""", (decision, tick))
                            db.commit()
                        finally:
                            db.close()
                        item = audit(root)["intact"]["roots"]["a"]
                        event = item["details"][0]
                        self.assertEqual(len(item["opportunities"]), 7)
                        self.assertEqual(event["later_inclusion"], 5)
                        print("window", decision, tick, event["subsequent_opportunities"])
                        self.assertEqual(event["subsequent_opportunities"], expected)
                    finally:
                        intact_path.write_bytes(original)
            self.assertEqual(audit(root), report)
            baseline = report["intact"]["summary"]
            self.assertEqual(baseline, dict(
                opportunities=12, not_selected=6, selected_without_time=1,
                timed_selections=5, omissions=2, omissions_later_included=1,
                distinct_recovery_ticks_by_root_slot=1, unresolved=1,
                follow_up={"included": 1, "untimed_only": 1}))
            print("baseline", json.dumps(baseline))
            # Repeat the tick 2 omission at tick 4 instead of including slot 1.
            # Both observations resolve at the single tick 5 inclusion.
            try:
                db = sqlite3.connect(intact_path)
                try:
                    db.execute("""UPDATE policy_decisions SET state_pressure_json=
                        (SELECT state_pressure_json FROM policy_decisions WHERE tick=2)
                        WHERE tick=4""")
                    db.commit()
                finally:
                    db.close()
                repeated = audit(root)["intact"]
                self.assertEqual([d["later_inclusion"] for d in
                                  repeated["roots"]["a"]["details"][:2]], [5, 5])
                self.assertEqual(repeated["summary"], dict(
                    baseline, omissions=3, omissions_later_included=2,
                    follow_up={"included": 2, "untimed_only": 1}))
                print("repeated", json.dumps(repeated["summary"]))
            finally:
                intact_path.write_bytes(original)
            self.assertEqual(audit(root), report)
            print(json.dumps(report["intact"]["roots"]))
            # The frozen audit carries confidence by root across detail slots.
            probe = root / "intact" / "native.sqlite3"
            saved = probe.read_bytes()
            # Replace the source after hashing but before the first SQL read.
            alternate = root / "alternate.sqlite3"
            alternate.write_bytes(saved)
            db = sqlite3.connect(alternate)
            db.execute("UPDATE policy_decisions SET tick=10 WHERE tick=9")
            db.commit()
            db.close()
            original_trace = p6d_root_trace.trace

            def swap(path, arm, expected, sources, signature):
                if arm == "intact":
                    alternate.replace(probe)
                return original_trace(path, arm, expected, sources, signature)

            try:
                with patch.object(p6d_root_trace, "trace", swap):
                    captured = audit(root)["intact"]
                self.assertFalse(alternate.exists())
                self.assertEqual(captured["sha256"], hashlib.sha256(saved).hexdigest())
                self.assertEqual(captured["roots"]["b"]["selected_without_time"], [9])
                self.assertEqual(audit(root)["intact"]["roots"]["b"]["selected_without_time"], [10])
            finally:
                probe.write_bytes(saved)
            for confidence, broad, cause, ready in [
                (.35, 0, 0, True), (.350001, 0, 0, False),
                (.35, 1, 0, False), (.35, 0, 1, False),
            ]:
                with self.subTest(confidence=confidence, broad=broad, cause=cause):
                    try:
                        db = sqlite3.connect(probe)
                        state = dict(details=[[0, 0, 0, .9], [0, 0, 0, confidence]],
                                     episode_generalized=broad)
                        db.execute("""UPDATE policy_decisions SET state_pressure_json=
                            json_set(state_pressure_json,'$.mnemosyne_p6.detail_state',json(?))
                            WHERE tick=4""", (json.dumps(state),))
                        db.execute("""UPDATE policy_decisions SET state_pressure_json=
                            json_set(state_pressure_json,'$.mnemosyne_p4.detail_metrics[0].omission_cause',?)
                            WHERE tick=5""", (cause,))
                        db.commit()
                        db.close()
                        events = audit(root)["intact"]["roots"]["a"]["details"]
                        self.assertIs(events[2].get("ready_before_lesion"), ready)
                        self.assertIsNone(events[1]["ready_before_lesion"])
                        self.assertEqual(events[2]["prior_confidence"], confidence)
                        print("readiness", confidence, broad, cause, ready)
                    finally:
                        probe.write_bytes(saved)
            # Equal totals and action frequencies can hide a changed trajectory.
            originals = {}
            for name in ARMS:
                store = root / name / "native.sqlite3"
                originals[store] = store.read_bytes()
                db = sqlite3.connect(store)
                try:
                    db.execute("CREATE TABLE commitments(source TEXT, status TEXT)")
                    db.executemany("INSERT INTO commitments VALUES(?,?)",
                                   [("telos:native:tower:" + str(100+i),
                                     "broken" if i == 39 else "kept") for i in range(40)])
                    db.execute("INSERT INTO commitments VALUES('telos:native:tower-prospective:100','open')")
                    db.execute("ALTER TABLE meta ADD COLUMN value TEXT")
                    db.execute("ALTER TABLE memories ADD COLUMN text TEXT")
                    db.execute("ALTER TABLE commitments ADD COLUMN outcome TEXT")
                    for pid in range(100, 140):
                        kind = "action_failed" if pid == 139 else "completed"
                        source = f"virtual-world:small-tower:fixture:{kind}:{pid}"
                        message = f"I experienced event {pid}"
                        db.execute("INSERT INTO memories VALUES(?,?,?,0,1,'lived_runtime_memory','event',?)",
                                   (pid, pid, source, message))
                        db.execute("INSERT INTO meta VALUES(?,?)",
                                   (f"small-tower:native-verified-outcome:{pid}", json.dumps({"memory_id": pid})))
                        db.execute("UPDATE commitments SET outcome=? WHERE source=?",
                                   (message, f"telos:native:tower:{pid}"))
                    db.execute("ALTER TABLE policy_decisions ADD COLUMN trigger TEXT")
                    db.execute("ALTER TABLE policy_decisions ADD COLUMN selected_action TEXT")
                    db.executemany("""INSERT INTO policy_decisions VALUES
                        (?, ?, '[]', '{}', 'native_situated_source_choice', ?)""",
                        [(100+i, 100+i, "private-rest" if i % 2 else "private-read")
                         for i in reversed(range(40))])
                    db.commit()
                finally:
                    db.close()
            choices = ["private-read", "private-rest"] * 20
            for name in ARMS:
                log = root / (name + ".log")
                life = dict(autonomous_completed_activities=39, autonomous_failed_activities=1,
                            initial_fatigue_fixture=False, choices=choices)
                log.write_text(json.dumps(life) + "\n" + json.dumps(dict(
                    native_p6_detail_axis_changes=1, native_p6_successors=6)))
            for name in ARMS:
                log = root / (name + ".log")
                store = root / name / "native.sqlite3"
                saved_store = store.read_bytes()
                saved_log = log.read_text()
                try:
                    for fault, sql in [
                            ("duplicate_memory_field", """UPDATE meta SET value='{"memory_id":100,"memory_id":139}'
                                WHERE key='small-tower:native-verified-outcome:100'"""),
                            ("reused_event", """UPDATE memories SET source=(SELECT source FROM memories WHERE id=100)
                                WHERE id=101"""),
                            ("duplicate_proof", """INSERT INTO meta SELECT key,'{}' FROM meta
                                WHERE key='small-tower:native-verified-outcome:102'"""),
                            ("swap", """UPDATE commitments SET status=CASE status WHEN 'kept' THEN 'broken'
                                ELSE 'kept' END WHERE source IN ('telos:native:tower:100','telos:native:tower:139')"""),
                            ("missing_proof", "DELETE FROM meta WHERE key='small-tower:native-verified-outcome:101'"),
                            ("misbound", """UPDATE meta SET value='{"memory_id":102}'
                                WHERE key='small-tower:native-verified-outcome:101'"""),
                            ("external", "UPDATE memories SET external=1 WHERE id=103"),
                            ("wrong_total", "UPDATE commitments SET status='kept' WHERE status='broken'"),
                            ("missing", "DELETE FROM commitments WHERE source='telos:native:tower:100'"),
                            ("duplicate", "UPDATE commitments SET source='telos:native:tower:101' WHERE source='telos:native:tower:100'"),
                            ("unfinished", "UPDATE commitments SET status='open' WHERE status='broken'")]:
                        with self.subTest(arm=name, outcome=fault):
                            db = sqlite3.connect(store)
                            try:
                                db.execute(sql)
                                db.commit()
                            finally:
                                db.close()
                            try:
                                with self.assertRaisesRegex(ValueError, "commitment"):
                                    audit(root)
                            finally:
                                store.write_bytes(saved_store)
                    row, memory = saved_log.splitlines()
                    changed = json.loads(row)
                    changed["choices"][18:20] = reversed(choices[18:20])
                    log.write_text(json.dumps(changed) + "\n" + memory)
                    with self.subTest(log_only=name):
                        with self.assertRaisesRegex(ValueError, "action sequence mismatch"):
                            audit(root)
                    db = sqlite3.connect(store)
                    try:
                        db.executemany("UPDATE policy_decisions SET selected_action=? WHERE id=?",
                                       [(changed["choices"][i], 100+i) for i in (18, 19)])
                        db.commit()
                    finally:
                        db.close()
                    measured = audit(root)
                    self.assertNotIn("private-read", json.dumps(measured))
                    comparison = measured["intact"]["action_sequences"]
                    print("swap", name, json.dumps(comparison))
                    for other in ("lesion", "sham", "restored"):
                        self.assertIs(comparison[other], name not in ("intact", other))
                    for invalid in (memory, row + "\n" + saved_log,
                                    saved_log.replace("false", "true"),
                                    saved_log.replace("39", "38"),
                                    saved_log.replace('"private-read", ', '', 1)):
                        log.write_text(invalid)
                        with self.assertRaisesRegex(ValueError, "life report"):
                            audit(root)
                finally:
                    log.write_text(saved_log)
                    store.write_bytes(saved_store)
            self.assertTrue(all(audit(root)["intact"]["action_sequences"].values()))
            for name in ARMS:
                (root / (name + ".log")).unlink()
            for store, data in originals.items():
                store.write_bytes(data)
            self.assertIsNone(audit(root)["intact"]["action_sequences"])
            # The native successor total includes untimed P6 decisions, but
            # never unrelated policy rows. A lost row must not look like silence.
            for name in ARMS:
                (root / (name + ".log")).write_text(json.dumps(dict(
                    native_p6_detail_axis_changes=1, native_p6_successors=6)) + "\n")
            for name in ARMS:
                store = root / name / "native.sqlite3"
                saved = store.read_bytes()
                for tick in (2, 9):
                    with self.subTest(missing_tick=tick, arm=name):
                        try:
                            db = sqlite3.connect(store)
                            db.execute("DELETE FROM policy_decisions WHERE tick=?", (tick,))
                            db.commit()
                            db.close()
                            with self.assertRaisesRegex(ValueError, "successor count"):
                                audit(root)
                        finally:
                            store.write_bytes(saved)
            with self.subTest(valid_logs=True):
                for entry in audit(root).values():
                    self.assertEqual(entry.get("verified_successors"), 6)
            for name in ARMS:
                (root / (name + ".log")).unlink()
                if name == "intact":
                    with self.assertRaisesRegex(ValueError, "missing native log"):
                        audit(root)
            self.assertEqual(audit(root), report)
            # A matching successor total can still hide a wrong transition count.
            snapshots = {}
            for name in ARMS:
                store = root / name / "native.sqlite3"
                snapshots[store] = store.read_bytes()
                db = sqlite3.connect(store)
                for tick in (2, 3, 4, 5, 6):
                    retained = tick == 5 and name != "lesion"
                    state = dict(details=[[0, 0, 0, .35]] * 2, context="private-original",
                                 episode_generalized=int(tick in (4, 5) and name != "lesion"))
                    db.execute("""UPDATE policy_decisions SET state_pressure_json=
                        json_set(state_pressure_json, '$.mnemosyne_p6.detail_state',json(?),
                        '$.mnemosyne_p6.version',1, '$.mnemosyne_p4.episode_time.form',?,
                        '$.mnemosyne_p4.episode_time.representation',?) WHERE tick=?""",
                        (json.dumps(state), "generalized" if retained else "exact",
                         "past" if retained else "past@2", tick))
                db.commit()
                db.close()
                (root / (name + ".log")).write_text(json.dumps(dict(
                    native_p6_detail_axis_changes=1, native_p6_successors=6,
                    native_p6_episode_generalizations=int(name != "lesion"))))
            with self.subTest(transition_totals=True):
                totals = {k: v.get("verified_transitions") for k, v in audit(root).items()}
                self.assertEqual(totals, dict(intact=1, lesion=0, sham=1, restored=1))
                print("verified transitions", totals)
                sham = root / "sham" / "native.sqlite3"
                original_sham = sham.read_bytes()
                try:
                    for context, expected in [("private-original", True),
                                              ("private-altered", False), (None, None)]:
                        db = sqlite3.connect(sham)
                        try:
                            db.execute("""UPDATE policy_decisions SET state_pressure_json=
                                json_set(state_pressure_json, '$.mnemosyne_p6.detail_state.context', ?)
                                WHERE tick=4""", (context,))
                            db.commit()
                        finally:
                            db.close()
                        checked = audit(root)
                        self.assertEqual({k: v["verified_transitions"]
                                          for k, v in checked.items()}, totals)
                        self.assertNotIn("private-", json.dumps(checked))
                        status = checked["intact"]["control_signatures"]
                        print("control", json.dumps(status))
                        self.assertIs(status["sham"], expected)
                        self.assertIs(status["restored"], True)
                finally:
                    sham.write_bytes(original_sham)
                lesion_store = root / "lesion" / "native.sqlite3"
                saved_lesion = lesion_store.read_bytes()
                try:
                    for tick, slot, source, expected in [
                            (4, 1, ":action:x", 1), (5, 1, ":action:x", 0),
                            (4, 0, ":action:x", 0), (4, 1, ":action:other", 0)]:
                        lesion_store.write_bytes(saved_lesion)
                        db = sqlite3.connect(lesion_store)
                        try:
                            db.execute("""UPDATE policy_decisions SET tick=?, state_pressure_json=
                                json_set(state_pressure_json, '$.mnemosyne_p4.episode_time.slot', ?)
                                WHERE id=4""", (tick, slot))
                            db.execute("UPDATE memories SET source=? WHERE id='a'", (source,))
                            db.commit()
                        finally:
                            db.close()
                        measured = audit(root)
                        self.assertEqual({k: v["verified_transitions"]
                                          for k, v in measured.items()}, totals)
                        comparison = measured["intact"]["lesion_comparison"]
                        print("binding", tick, slot, source, json.dumps(comparison))
                        self.assertEqual(comparison["matched"], int(tick == 4))
                        self.assertEqual(comparison["unmatched"], [] if tick == 4 else [[1, 4]])
                        self.assertEqual(comparison["later_retained"], 1)
                        self.assertEqual(comparison["same_source_and_slot"], expected)
                        self.assertNotIn(":action:", json.dumps(measured))
                finally:
                    lesion_store.write_bytes(saved_lesion)
            for name in ARMS:
                log = root / (name + ".log")
                data = json.loads(log.read_text())
                for wrong in (int(name == "lesion"), 2, True):
                    with self.subTest(arm=name, wrong=wrong):
                        try:
                            log.write_text(json.dumps(dict(data, native_p6_episode_generalizations=wrong)))
                            with self.assertRaisesRegex(ValueError, "transition count"):
                                audit(root)
                        finally:
                            log.write_text(json.dumps(data))
            for store, saved in snapshots.items():
                store.write_bytes(saved)
                (root / (store.parent.name + ".log")).unlink()
            self.assertEqual(audit(root), report)
            # A missing prior confidence cannot enable generalization in a
            # lesion, or erase a previously observed generalized state.
            for name, initial, final, form, reject in [
                    ("lesion", 0, 1, "exact", True),
                    ("lesion", 0, 0, "exact", False),
                    ("intact", 1, 0, "exact", True),
                    ("intact", 1, 1, "exact", True),
                    ("intact", 1, 1, "generalized", False)]:
                with self.subTest(gap=name, final=final, form=form):
                    store = root / name / "native.sqlite3"
                    saved = store.read_bytes()
                    try:
                        db = sqlite3.connect(store)
                        try:
                            # Tick 2 lacks state. Tick 4 establishes the first
                            # known state, tick 5 is missing, tick 8 resumes.
                            db.execute("INSERT INTO thoughts VALUES('neural_policy:8')")
                            db.execute("""INSERT INTO policy_decisions SELECT 8,8,
                                selected_record_ids_json,state_pressure_json
                                FROM policy_decisions WHERE id=5""")
                            for tick, flag, kind in [(4, initial, "exact"), (8, final, form)]:
                                state = dict(details=[[0, 0, 0, .4]] * 2, episode_generalized=flag)
                                db.execute("""UPDATE policy_decisions SET state_pressure_json=
                                    json_set(state_pressure_json,'$.mnemosyne_p6.detail_state',json(?),
                                    '$.mnemosyne_p4.episode_time.form',?,
                                    '$.mnemosyne_p4.episode_time.representation','past')
                                    WHERE tick=?""", (json.dumps(state), kind, tick))
                            db.commit()
                        finally:
                            db.close()
                        if reject:
                            with self.assertRaisesRegex(ValueError, "transition"):
                                audit(root)
                        else:
                            event = audit(root)[name]["roots"]["a"]["details"][-1]
                            self.assertIsNone(event["prior_confidence"])
                            self.assertIsNone(event["transition_state"])
                    finally:
                        store.write_bytes(saved)
            # Same evidence in all arms. Only the lesion blocks transition.
            for name in ARMS:
                store = root / name / "native.sqlite3"
                saved = store.read_bytes()
                enabled = int(name != "lesion")
                for fault in ("none", "inverted", "lost", "exact_time"):
                    if not enabled and fault in ("lost", "exact_time"):
                        continue
                    with self.subTest(arm=name, fault=fault):
                        try:
                            db = sqlite3.connect(store)
                            for tick in (2, 4, 5):
                                broad = enabled if tick > 2 else 0
                                if tick == 4 and fault == "inverted":
                                    broad = 1 - enabled
                                if tick == 5 and fault == "lost":
                                    broad = 0
                                later = tick == 5 and enabled
                                state = dict(details=[[0, 0, 0, .35]] * 2,
                                             episode_generalized=broad)
                                db.execute("""UPDATE policy_decisions SET state_pressure_json=
                                    json_set(state_pressure_json, '$.mnemosyne_p6.detail_state',json(?),
                                    '$.mnemosyne_p4.episode_time.form',?,
                                    '$.mnemosyne_p4.episode_time.representation',?) WHERE tick=?""",
                                    (json.dumps(state), "generalized" if later else "exact",
                                     "past" if later and fault != "exact_time" else "past@2", tick))
                            db.commit()
                            db.close()
                            if fault == "none":
                                details = audit(root)[name]["roots"]["a"]["details"]
                                expected = (["exact", "transition", "retained"] if enabled
                                            else ["exact", "lesion_blocked", "lesion_blocked"])
                                self.assertEqual([d.get("transition_state") for d in details], expected)
                                print(name, expected)
                            else:
                                with self.assertRaisesRegex(ValueError, "transition"):
                                    audit(root)
                                print(name, "rejected", fault)
                        finally:
                            store.write_bytes(saved)
            self.assertEqual(audit(root), report)
            # Vary only the final decision after b's tick 6 omission.
            probe_path = root / "intact" / "native.sqlite3"
            original = probe_path.read_bytes()
            for expected, mutation in [
                ("no_opportunity", "DELETE FROM policy_decisions WHERE tick=9"),
                ("not_selected", """UPDATE policy_decisions SET state_pressure_json=
                    json_set(state_pressure_json,'$.mnemosyne_p4.memory_id','a',
                    '$.mnemosyne_p4.selected_slot',0) WHERE tick=9"""),
                ("untimed_only", "SELECT 1"),
                ("other_slot", """UPDATE policy_decisions SET state_pressure_json=
                    (SELECT json_set(state_pressure_json,'$.mnemosyne_p4.episode_time.slot',1)
                     FROM policy_decisions WHERE tick=3) WHERE tick=9"""),
                ("omitted_again", """UPDATE policy_decisions SET state_pressure_json=
                    (SELECT state_pressure_json FROM policy_decisions WHERE tick=6) WHERE tick=9"""),
                ("included", """UPDATE policy_decisions SET state_pressure_json=
                    (SELECT state_pressure_json FROM policy_decisions WHERE tick=3) WHERE tick=9"""),
            ]:
                with self.subTest(outcome=expected):
                    db = sqlite3.connect(probe_path)
                    db.execute(mutation)
                    db.commit()
                    db.close()
                    try:
                        roots = audit(root)["intact"]["roots"]
                        event = roots["b"]["details"][1]
                        self.assertEqual(event.get("follow_up"), expected)
                        self.assertEqual(event["later_inclusion"], 9 if expected == "included" else None)
                        self.assertEqual(roots["a"]["details"][0]["follow_up"], "included")
                        print("tick 6 follow-up", event["follow_up"])
                    finally:
                        probe_path.write_bytes(original)
            self.assertEqual(audit(root), report)
            # A swap preserves four distinct files and defeats digest-only checks.
            lesion = root / "lesion" / "native.sqlite3"
            intact = root / "intact" / "native.sqlite3"
            for first, second in ((intact, lesion), (lesion, path),
                                  (lesion, root / "sham" / "native.sqlite3")):
                with self.subTest(swapped=(first.parent.name, second.parent.name)):
                    left, right = first.read_bytes(), second.read_bytes()
                    try:
                        first.write_bytes(right)
                        second.write_bytes(left)
                        with self.assertRaisesRegex(ValueError, "arm mismatch"):
                            audit(root)
                    finally:
                        first.write_bytes(left)
                        second.write_bytes(right)
                    self.assertEqual(audit(root), report)
            flag = "$.mnemosyne_p4.episode_time.allow_generalization"
            # An unrelated policy row may legitimately have no thought.
            db = sqlite3.connect(path)
            db.execute("INSERT INTO policy_decisions VALUES(10,10,'[]','{}')")
            db.commit()
            db.close()
            control = audit(root)
            for arm in report:
                self.assertEqual(control[arm]["roots"], report[arm]["roots"])
            report = control
            # Additional distinct records outside the opportunity window are legal.
            db = sqlite3.connect(path)
            db.execute("""UPDATE policy_decisions SET selected_record_ids_json=
                          '["a","b","c","d","e"]' WHERE tick IN (2,5,9)""")
            db.commit()
            db.close()
            control = audit(root)
            for arm in report:
                self.assertEqual(control[arm]["roots"], report[arm]["roots"])
            report = control
            for mutation, reason in [
                *[(f"""UPDATE policy_decisions SET selected_record_ids_json=
                       json_set(selected_record_ids_json, '$[4]', json_extract(state_pressure_json,
                       '$.mnemosyne_p4.memory_id')), state_pressure_json=json_set(state_pressure_json,
                       '$.mnemosyne_p4.selected_slot', 4) WHERE tick={tick}""",
                   "duplicate selected memory") for tick in (2, 5, 9)],
                ("""UPDATE policy_decisions SET state_pressure_json=replace(state_pressure_json,
                    '"mnemosyne_p6":', '"mnemosyne_p6":null,"mnemosyne_p6":') WHERE id=5""",
                 "duplicate field mnemosyne_p6"),
                ("""UPDATE policy_decisions SET state_pressure_json=replace(state_pressure_json,
                    '"mnemosyne_p6":', '"mnemosyne_p6":0,"mnemosyne_p6":') WHERE id=2""",
                 "duplicate field mnemosyne_p6"),
                ("DELETE FROM thoughts WHERE generated_by='neural_policy:5'", "missing decision thought"),
                ("INSERT INTO memories SELECT * FROM memories WHERE id='a'", "duplicate acquisition"),
                ("INSERT INTO meta VALUES('ipseity:tower-history:acquisition:a')", "duplicate acquisition"),
                ("UPDATE memories SET created_tick=-1 WHERE id='a'", "invalid acquisition tick"),
                (f"UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'{flag}',0) WHERE id=5", "arm mismatch"),
                (f"UPDATE policy_decisions SET state_pressure_json=json_remove(state_pressure_json,'{flag}') WHERE id=5", "invalid arm flag"),
                (f"UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'{flag}','1') WHERE id=5", "invalid arm flag"),
                (f"UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json,'{flag}',2) WHERE id=5", "invalid arm flag"),
                ("UPDATE policy_decisions SET tick=4.5 WHERE id=5", "invalid decision tick"),
                ("UPDATE policy_decisions SET tick='5' WHERE id=5", "invalid decision tick"),
                ("UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json, '$.mnemosyne_p4.episode_time', json('{}')) WHERE id=5", "invalid episode"),
                ("""UPDATE policy_decisions SET state_pressure_json=replace(state_pressure_json,
                     '"omission_cause": 0', '"omission_cause": 1, "omission_cause": 0') WHERE id=5""", "duplicate field omission_cause"),
                ("""UPDATE policy_decisions SET state_pressure_json=replace(state_pressure_json,
                     '"slot": 0', '"slot": 1, "slot": 0') WHERE id=5""", "duplicate field slot"),
                ("""UPDATE policy_decisions SET state_pressure_json=replace(state_pressure_json,
                     '"mnemosyne_p4":', '"mnemosyne_p4": {}, "mnemosyne_p4":') WHERE id=5""", "duplicate field mnemosyne_p4"),
                ("INSERT INTO thoughts VALUES('neural_policy:2')", "duplicate decision"),
                ("UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json, '$.mnemosyne_p4.selected_slot', -1) WHERE tick=3", "invalid selection"),
                ("UPDATE policy_decisions SET selected_record_ids_json='[\"a\",\"a\"]' WHERE tick=2", "duplicate candidate"),
                ("UPDATE policy_decisions SET state_pressure_json=json_set(state_pressure_json, '$.mnemosyne_p4.episode_time.slot', -1) WHERE tick=2", "invalid detail"),
            ]:
                with self.subTest(reason=reason):
                    original = path.read_bytes()
                    try:
                        db = sqlite3.connect(path)
                        db.execute(mutation)
                        db.commit()
                        db.close()
                        with self.assertRaisesRegex(ValueError, reason):
                            audit(root)
                    finally:
                        path.write_bytes(original)
                    self.assertEqual(audit(root), report)
            for label in ARMS:
                data = (root / label / "native.sqlite3").read_bytes()
                self.assertEqual(report[label]["sha256"], hashlib.sha256(data).hexdigest())
            # Physical repacking cannot turn an intact copy into a new arm.
            other = root / "restored" / "native.sqlite3"
            intact = root / "intact" / "native.sqlite3"
            saved_other = other.read_bytes()
            try:
                shutil.copyfile(intact, other)
                db = sqlite3.connect(other)
                try:
                    size = db.execute("PRAGMA page_size").fetchone()[0]
                    db.execute("PRAGMA page_size=" + str(8192 if size != 8192 else 4096))
                    db.execute("VACUUM")
                finally:
                    db.close()
                self.assertNotEqual(other.read_bytes(), intact.read_bytes())
                with self.assertRaisesRegex(ValueError, "duplicate store"):
                    audit(root)
            finally:
                other.write_bytes(saved_other)
            self.assertEqual(audit(root), report)
            # An otherwise identical arm can have different transaction counters.
            original = path.read_bytes()
            intact = root / "intact" / "native.sqlite3"
            shutil.copyfile(intact, path)
            db = sqlite3.connect(path)
            db.execute("PRAGMA user_version=1")
            db.execute("PRAGMA user_version=0")
            db.close()
            self.assertNotEqual(path.read_bytes(), intact.read_bytes())
            with self.assertRaisesRegex(ValueError, "duplicate store"):
                audit(root)
            path.write_bytes(original)
            self.assertEqual(audit(root), report)
            path.unlink()
            with self.assertRaisesRegex(ValueError, "missing arm"):
                audit(root)
            shutil.copyfile(root / "intact" / "native.sqlite3", path)
            with self.assertRaisesRegex(ValueError, "duplicate store"):
                audit(root)


if __name__ == "__main__":
    unittest.main()
