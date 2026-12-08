"""Integrated ANIMUS research profile, not a production qualification."""
from contextlib import closing
import os
from pathlib import Path
import tempfile
import sys
from types import ModuleType
import unittest
from unittest.mock import patch
from doctor_lives.animus_local import FLAGS, research_profile, prepare_profile, PROFILE_MARKER
from doctor_lives.cognition import PretoriusBrain
from doctor_lives.ingress import project_raw_ingress
from doctor_lives.projection import ProjectionContext
from doctor_lives.recovered_emotional_pressures import restore
from doctor_lives.tower_ipseity import TowerIpseity, LABORATORY_OWNERSHIP


class IntegratedAnimusProfile(unittest.TestCase):
    def test_profile_restores_environment_and_forwards_to_existing_runtime(self):
        from doctor_lives.animus_local import main
        prior={name:os.environ.get(name) for name in FLAGS}
        def existing(argv):
            self.assertTrue(all(os.environ.get(name)=="1" for name in FLAGS))
            self.assertEqual(argv,["--state","research-state","--model","qwen3:1.5b",
                                    "--behavioral-realism","--animus-profile","--say","Hello Doctor."])
            return 0
        # The core suite intentionally does not install the optional pinned
        # Synthetic Ipseity donor. Stub only the launcher delegation here;
        # the donor-installed qualification workflow exercises the real path.
        stub=ModuleType("doctor_lives.ipseity_local")
        stub.main=existing
        with patch.dict(sys.modules,{"doctor_lives.ipseity_local":stub}):
            self.assertEqual(main(["--state","research-state","--say","Hello Doctor."]),0)
        self.assertEqual(prior,{name:os.environ.get(name) for name in FLAGS})

    def test_all_recovered_functions_on_one_owned_brain(self):
        with tempfile.TemporaryDirectory() as tmp, research_profile():
            path=Path(tmp)/"brain"
            brain=PretoriusBrain(path,neural_config=dict(neurons=128,sensory_dim=64,
                avg_recurrent_degree=8,input_degree=4,action_population_size=8))
            prepare_profile(brain,requested=True)
            self.assertEqual(brain.store.meta(PROFILE_MARKER),"1")
            with self.assertRaises(PermissionError):
                prepare_profile(brain,requested=False)
            def say(text,label):
                projected=project_raw_ingress(dict(channel="user",actor="User",text=text,
                    source="local-conversation:"+label),context=ProjectionContext(
                    subject_id="pretorius",tick=brain.store.tick,source_state_digest=brain.store.digest()))
                result=brain.ingest(projected.experience,projected_event=projected.event)
                self.assertIn(result["memory_id"],TowerIpseity(brain).owned_memory_ids())
                return result
            first=say("You lied to me.","accusation")
            second=say("I apologize.","repair")
            # The original appraisals influence separate pressures even when
            # no explicit appraisal values accompany incoming speech.
            def pressures(b):
                with closing(b.store.connect()) as db:
                    db.execute("BEGIN")
                    system,_=restore(TowerIpseity(b),db,b.store.tick)
                    return {k:p.magnitude for k,p in system.pressures.items()}
            before=pressures(brain)
            self.assertAlmostEqual(before["shame"],.175)
            self.assertGreater(before["trust_wound"],0)
            request=brain.render_request("What do you think?",behavioral_realism=True)
            self.assertFalse(any("pressure_snapshot" in line for line in request.first_person_context))
            prior_tick=brain.store.tick
            brain.save()
            brain=PretoriusBrain(path)
            prepare_profile(brain,requested=True)
            self.assertEqual(pressures(brain),before)
            waking=brain.heartbeat(6)
            self.assertEqual(brain.store.tick,prior_tick+6)
            self.assertLess(pressures(brain)["shame"],before["shame"])
            self.assertTrue(waking["thoughts"])
            self.assertTrue(TowerIpseity(brain).verify_history())
            print("ANIMUS integrated trajectory",before,pressures(brain),
                  [t["text"] for t in waking["thoughts"]])
