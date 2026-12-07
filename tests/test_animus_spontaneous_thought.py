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
            for name, spontaneous, charge in (("quiet","0","0"),("lesion","1","0"),
                                               ("intact","1","1"),("restore","1","1")):
                shutil.copytree(founder.state_dir, root/name)
                brain = PretoriusBrain(root/name)
                with patch.dict(os.environ, {"PRETORIUS_EXPERIMENTAL_SPONTANEOUS":spontaneous,
                                             "PRETORIUS_EXPERIMENTAL_CHARGE":charge,
                                             "PRETORIUS_EXPERIMENTAL_SIGNIFICANCE":"0"}):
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
            # Record whether the charged experience actually entered thought.
            # Null selection effect is evidence, not a failing arithmetic test.
            print("EC-R04 selection", {name: [mid in t["source_record_ids"]
                  for t in outputs[name][0]] for name in outputs})
