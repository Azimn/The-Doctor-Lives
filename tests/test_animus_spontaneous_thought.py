"""EC-R04: actual unprompted owned thought with an emotional memory lesion."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

from doctor_lives.cognition import PretoriusBrain
from doctor_lives.ingress import project_raw_ingress
from doctor_lives.projection import ProjectionContext
from doctor_lives.spontaneous_thought import due
from doctor_lives.tower_ipseity import TowerIpseity, LABORATORY_OWNERSHIP


class SpontaneousThoughtTests(unittest.TestCase):
    def test_native_cadence_contract(self):
        for curiosity, interval in ((.50, 6), (.53, 5), (.60, 4)):
            self.assertFalse(due(10+interval-1, 10, curiosity))
            self.assertTrue(due(10+interval, 10, curiosity))
        with self.assertRaises(ValueError):
            due(10, 10, .5)

    def test_habituation_contract(self):
        from doctor_lives.attention_habituation import habituation_penalty as p
        def penalty(age, count=1, query=False, concern=False):
            return p(100, 100-age, count, query_present=query, concern_related=concern)
        self.assertAlmostEqual(penalty(0), .6)
        self.assertAlmostEqual(penalty(4), .5)
        self.assertAlmostEqual(penalty(12), .3)
        for value in (penalty(24), penalty(-1), penalty(4,0),
                      penalty(4,query=True), penalty(4,concern=True)):
            self.assertEqual(value,0)

    def test_identity_attention_contract(self):
        from doctor_lives.attention_habituation import identity_attention_cost as cost
        for pinned in (False, True):
            for query in (False, True):
                for concern in (False, True):
                    self.assertEqual(cost(pinned=pinned, query_present=query,
                                          concern_related=concern),
                                     .40 if pinned and not query and not concern else 0.0)

    def test_owned_idle_thought_and_charge_ablation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = dict(neurons=128, sensory_dim=64,
                          avg_recurrent_degree=8, input_degree=4, action_population_size=8)
            founder = PretoriusBrain(root/"founder", neural_config=config)
            subject = TowerIpseity(founder)
            with founder.store.transaction() as db:
                founder.store.set_meta(LABORATORY_OWNERSHIP, "required", db)
                subject.initialize_owned_state(db)
                subject.admit_pinned_preawakening(db)
            with patch.dict(os.environ, {"PRETORIUS_EXPERIMENTAL_CHARGE":"0",
                                         "PRETORIUS_EXPERIMENTAL_SPONTANEOUS":"0"}):
                projected = project_raw_ingress(
                    dict(channel="world", percept="I see a blue folio with a torn cover.",
                         source="laboratory-home:sensory:visual:eye:folio",
                         kind="observation", valence=-.7, arousal=.2),
                    context=ProjectionContext(subject_id="pretorius", tick=founder.store.tick,
                                              source_state_digest=founder.store.digest()),
                    _laboratory_verified=True)
                result = founder.ingest(projected.experience, projected_event=projected.event)
            self.assertIsNone(result["thought"])
            mid = result["memory_id"]
            self.assertIn(mid, subject.owned_memory_ids())
            outputs = {}
            for name, spontaneous, charge, habituation, balance in (
                    ("quiet","0","0","0","0"),("lesion","1","0","0","0"),
                    ("intact","1","1","0","0"),("restore","1","1","0","0"),
                    ("habituation_only","1","0","1","0"),("combined","1","1","1","0"),
                    ("combined_restore","1","1","1","0"),
                    ("balance_only","1","0","0","1"),("balance_habituation","1","0","1","1"),
                    ("all","1","1","1","1"),("all_restore","1","1","1","1")):
                shutil.copytree(founder.state_dir, root/name)
                brain = PretoriusBrain(root/name)
                with patch.dict(os.environ, {"PRETORIUS_EXPERIMENTAL_SPONTANEOUS":spontaneous,
                                             "PRETORIUS_EXPERIMENTAL_CHARGE":charge,
                                             "PRETORIUS_EXPERIMENTAL_SIGNIFICANCE":"0",
                                             "PRETORIUS_EXPERIMENTAL_HABITUATION":habituation,
                                             "PRETORIUS_EXPERIMENTAL_IDENTITY_BALANCE":balance}):
                    # Every heartbeat is a new opportunity on the existing clock.
                    # No visitor text or selected recollection is supplied.
                    thought = brain.heartbeat(7)["thoughts"]
                with closing(brain.store.connect()) as db:
                    events = [tuple(r) for r in db.execute("SELECT * FROM events ORDER BY id")]
                    audits = [json.loads(r[0]) for r in db.execute(
                        "SELECT config_json FROM retrieval_audits ORDER BY rowid")]
                    triggers = [r[0] for r in db.execute("SELECT trigger FROM thoughts ORDER BY tick")]
                history = TowerIpseity(brain).verify_history()
                for item in thought:
                    self.assertTrue(any(e["phase"]=="private_thought" and
                        e["content"][0]["source_refs"][0]==item["id"] for e in history))
                self.assertEqual(triggers, ["spontaneous"]*len(thought))
                outputs[name] = (thought, events, audits)
            self.assertEqual(outputs["quiet"][0], [])
            self.assertGreater(len(outputs["intact"][0]), 0)
            self.assertEqual(len(outputs["intact"][0]), len(outputs["lesion"][0]))
            self.assertEqual([t["tick"] for t in outputs["intact"][0]],
                             [t["tick"] for t in outputs["restore"][0]])
            for name in outputs:
                self.assertEqual(outputs[name][1], outputs["quiet"][1])
            def contribution(name):
                return [row["applied_bonus"] for audit in outputs[name][2]
                        for row in audit.get("emotional_charge_contributions", [])
                        if row["memory_id"]==mid]
            self.assertEqual(contribution("lesion"), [])
            self.assertTrue(any(v>0 for v in contribution("intact")))
            self.assertEqual(contribution("intact"), contribution("restore"))
            def penalties(name):
                return [row["penalty"] for audit in outputs[name][2]
                        for row in audit.get("attention_habituation_contributions", [])]
            self.assertFalse(penalties("intact"))
            self.assertTrue(any(v>0 for v in penalties("combined")))
            self.assertEqual(penalties("combined"), penalties("combined_restore"))
            def observed(name):
                return [(t["tick"], t["source_record_ids"], t["text"]) for t in outputs[name][0]]
            self.assertEqual(observed("combined"), observed("combined_restore"))
            print("EC-R05 observed", {name: observed(name) for name in
                   ("intact","habituation_only","combined","combined_restore")})
            self.assertEqual(observed("all"), observed("all_restore"))
            def costs(name):
                return [row for audit in outputs[name][2]
                        for row in audit.get("identity_balance_contributions", [])]
            self.assertFalse(costs("combined"))
            # The certified founder need not contain any pinned memories.
            # Do not manufacture one or infer pin status from biography.
            eligible = {r["id"] for r in founder.store.memories_with_classification()
                        if r["id"] in subject.owned_memory_ids()
                        and "pinned" in r.get("tags", [])
                        and not (founder._tokens(r["text"]) & founder._open_terms())}
            self.assertEqual({r["memory_id"] for r in costs("all")}, eligible)
            print("EC-R06 actual eligible pins", len(eligible))
            self.assertTrue(all(row["memory_id"] != mid for row in costs("all")))
            with patch.dict(os.environ, {"PRETORIUS_EXPERIMENTAL_CHARGE":"0",
                                         "PRETORIUS_EXPERIMENTAL_HABITUATION":"0",
                                         "PRETORIUS_EXPERIMENTAL_IDENTITY_BALANCE":"0"}):
                baseline = founder._ranked_memory_sets(100,query="homunculi",audit=False)
                before = founder.store.digest()
                with patch.dict(os.environ, {"PRETORIUS_EXPERIMENTAL_IDENTITY_BALANCE":"1"}):
                    balanced = founder._ranked_memory_sets(100,query="homunculi",audit=False)
                self.assertEqual(baseline, balanced)
                self.assertEqual(before, founder.store.digest())
            print("EC-R06 observed", {name: [(t["tick"],mid in t["source_record_ids"],
                        t["text"]) for t in outputs[name][0]] for name in
                        ("combined","balance_only","balance_habituation","all","all_restore")})
            # Record whether the charged experience actually entered thought.
            # Null selection effect is evidence, not a failing arithmetic test.
            print("EC-R04 selection", {name: [mid in t["source_record_ids"]
                  for t in outputs[name][0]] for name in outputs})
