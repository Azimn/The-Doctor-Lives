"""Recovered pressure vessels: real owned state, decay and limited self-access."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from contextlib import closing
from types import SimpleNamespace
from unittest.mock import patch

from doctor_lives.cognition import PretoriusBrain
from doctor_lives.ingress import project_raw_ingress
from doctor_lives.projection import ProjectionContext
from doctor_lives.tower_ipseity import TowerIpseity, LABORATORY_OWNERSHIP
from doctor_lives.recovered_emotional_pressures import (
    PressureSystem, restore, conscious_pressure, PHASE)


class RecoveredPressureTests(unittest.TestCase):
    def test_original_donor_dynamics(self):
        s=PressureSystem(clock=lambda: 3)
        s.apply_appraisal(SimpleNamespace(accusation=.8, threat=.8,
             repair_attempt=0,kindness=0,intimacy_bid=0,boundary_violation=0),.5)
        self.assertAlmostEqual(s.pressures["shame"].magnitude,.36)
        self.assertAlmostEqual(s.pressures["fear"].magnitude,.48)
        self.assertAlmostEqual(s.pressures["anger"].magnitude,.40)
        self.assertEqual(s.pressures["shame"].last_triggered,3)
        self.assertEqual(s.pressures["shame"].accessible_name(),"vague unease")
        s.decay_all(4)
        self.assertAlmostEqual(s.pressures["shame"].magnitude,.28)
        self.assertAlmostEqual(s.pressures["fear"].magnitude,.36)

    def test_owned_lifetime_and_renderer_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            brain=PretoriusBrain(root/"founder",neural_config=dict(
                neurons=128,sensory_dim=64,avg_recurrent_degree=8,
                input_degree=4,action_population_size=8))
            subject=TowerIpseity(brain)
            with brain.store.transaction() as db:
                brain.store.set_meta(LABORATORY_OWNERSHIP,"required",db)
                subject.initialize_owned_state(db)
                subject.admit_pinned_preawakening(db)

            def admit(b,label,app,tags=(),user=False):
                raw=dict(channel="user",source="operator:conversation",actor="Visitor",
                         text="I have news.",tags=tags,**app) if user else dict(
                    channel="world",source="laboratory-home:sensory:visual:eye:"+label,
                    percept="I receive sad news.",kind="observation",tags=tags,**app)
                projected=project_raw_ingress(raw,context=ProjectionContext(
                    subject_id="pretorius",tick=b.store.tick,source_state_digest=b.store.digest()),
                    _laboratory_verified=not user)
                result=b.ingest(projected.experience,projected_event=projected.event)
                self.assertIn(result["memory_id"],TowerIpseity(b).owned_memory_ids())
                return result["memory_id"]

            def state(b):
                with closing(b.store.connect()) as db:
                    db.execute("BEGIN")
                    s,receipt=restore(TowerIpseity(b),db,b.store.tick)
                    return {k:p.magnitude for k,p in s.pressures.items()},receipt

            flags={"PRETORIUS_RECOVERED_PRESSURES":"1",
                   "PRETORIUS_EXPERIMENTAL_SPONTANEOUS":"0"}
            with patch.dict(os.environ,flags):
                admit(brain,"untrusted",{"valence":-.8},("bereavement",),user=True)
                self.assertNotIn("grief",state(brain)[0])
                mid=admit(brain,"loss",{"valence":-.8,"threat":.8},("bereavement",))
                initial,receipt=state(brain)
                self.assertAlmostEqual(initial["grief"],.8)
                self.assertAlmostEqual(initial["fear"],.48)
                self.assertIn(mid,receipt["content"][0]["source_refs"])
                self.assertEqual(conscious_pressure(subject)[0],"I feel uneasy without quite knowing why.")
                before=brain.store.digest()
                request=brain._subject_frame_from_view(brain.cognitive_view(audit=False))
                self.assertIn("I feel uneasy without quite knowing why.",request.renderer_context())
                self.assertFalse(any("pressure_snapshot" in line or "I feel grief." in line
                                     for line in request.renderer_context()))
                self.assertEqual(before,brain.store.digest())
                path=root/"reopened"
                shutil.copytree(brain.state_dir,path)
                restored=PretoriusBrain(path)
                for b in (brain,restored):
                    b.heartbeat(10)
                after,entry=state(brain)
                self.assertAlmostEqual(after["grief"],.75)
                self.assertAlmostEqual(after["fear"],.18)
                self.assertEqual(after,state(restored)[0])
                self.assertEqual(entry["tick"],brain.store.tick)
                self.assertTrue(any(e["phase"]==PHASE for e in subject.verify_history()))
                with patch.dict(os.environ,{"PRETORIUS_RECOVERED_PRESSURES":"0"}):
                    self.assertIsNone(conscious_pressure(subject))
                print("Recovered pressure lifetime",initial,after)

                # Establish a strong grief pressure through another admitted
                # event. A cue can now reactivate protective behavior without
                # revealing what the person cannot consciously identify.
                from doctor_lives.recovered_emotional_pressures import protection_pressure
                admit(brain,"second-loss",{"valence":-.8},("bereavement",))
                query="I remember what was lost."
                needs={row["key"]:row["felt"] for row in subject.owned_state_rows("needs")}
                risk,ref=protection_pressure(subject,query,needs["fatigue"])
                self.assertGreater(risk,.8)
                baseline_digest=brain.store.digest()
                def policy(enabled,conversational=True,bridge=True):
                    with patch.dict(os.environ,{"PRETORIUS_RECOVERED_PRESSURES":enabled}):
                        return brain._state_policy_scores([],decision_text=query,
                            direct_history_ranked=[],conversational=conversational,
                            bridge_enabled=bridge)
                base,control,lesion=policy("0")
                base2,intact,audit=policy("1")
                self.assertEqual(base,base2)
                self.assertGreater(audit["unclipped_families"]["needs"]["conceal"],
                                   lesion["unclipped_families"]["needs"]["conceal"])
                self.assertGreater(intact["conceal"],control["conceal"])
                self.assertIn(ref,audit["source_ids"]["needs"])
                self.assertNotIn(ref,lesion["source_ids"]["needs"])
                self.assertEqual(policy("1"),(base2,intact,audit))
                self.assertEqual(policy("1",False),policy("0",False))
                self.assertEqual(policy("1",bridge=False)[1],policy("0",bridge=False)[1])
                self.assertEqual(brain.store.digest(),baseline_digest)
                print("Recovered inhibition behavior",risk,control["conceal"],intact["conceal"],
                      max(control,key=control.get),max(intact,key=intact.get))

    def test_disabled_does_not_create_pressure_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            brain=PretoriusBrain(Path(tmp)/"founder",neural_config=dict(
                neurons=128,sensory_dim=64,avg_recurrent_degree=8,
                input_degree=4,action_population_size=8))
            subject=TowerIpseity(brain)
            with brain.store.transaction() as db:
                brain.store.set_meta(LABORATORY_OWNERSHIP,"required",db)
                subject.initialize_owned_state(db)
                subject.admit_pinned_preawakening(db)
            with patch.dict(os.environ,{"PRETORIUS_RECOVERED_PRESSURES":"0"}):
                brain.heartbeat(2)
            self.assertFalse(any(e["phase"]==PHASE for e in subject.verify_history()))


    def test_recovered_speech_appraisal_actual_conversation(self):
        with tempfile.TemporaryDirectory() as tmp:
            brain=PretoriusBrain(Path(tmp)/"founder",neural_config=dict(
                neurons=128,sensory_dim=64,avg_recurrent_degree=8,
                input_degree=4,action_population_size=8))
            subject=TowerIpseity(brain)
            with brain.store.transaction() as db:
                brain.store.set_meta(LABORATORY_OWNERSHIP,"required",db)
                subject.initialize_owned_state(db)
                subject.admit_pinned_preawakening(db)
            def say(text,source):
                event=project_raw_ingress(dict(channel="user",source=source,actor="Visitor",text=text),
                    context=ProjectionContext(subject_id="pretorius",tick=brain.store.tick,
                                              source_state_digest=brain.store.digest()))
                self.assertFalse(any(event.experience.scalars().values()))
                result=brain.ingest(event.experience,projected_event=event.event)
                self.assertIn(result["memory_id"],subject.owned_memory_ids())
                with closing(brain.store.connect()) as db:
                    db.execute("BEGIN")
                    system,receipt=restore(subject,db,brain.store.tick)
                    return {k:p.magnitude for k,p in system.pressures.items()},receipt
            with patch.dict(os.environ,{"PRETORIUS_RECOVERED_PRESSURES":"1"}):
                neutral,receipt=say("The folio is on the desk.","local-conversation:neutral")
                self.assertEqual(neutral,{})
                before,receipt=say("You lied to me.","local-conversation:accusation")
                self.assertAlmostEqual(before["shame"],.315)
                self.assertAlmostEqual(before["anger"],.21)
                self.assertAlmostEqual(before["trust_wound"],.14)
                self.assertNotIn("grief",before)
                after,receipt=say("I apologize. I was wrong to accuse you.","local-conversation:repair")
                self.assertAlmostEqual(after["shame"],.175)
                self.assertGreater(after["trust_wound"],0)
                self.assertEqual(receipt["tick"],brain.store.tick)
                self.assertTrue(all(not x.startswith("I feel shame.")
                    for x in brain.render_request().first_person_context))
                print("Recovered real speech appraisal",before,after)


    def test_scoped_retraction_preserves_mixed_accusations(self):
        from doctor_lives.recovered_speech_appraisal import appraise_event, appraise_received_speech
        cases=(
            ("I apologize. I was wrong to accuse you.",0.0),
            ("I should not have blamed you.",0.0),
            ("I am sorry for accusing you of dishonesty.",0.0),
            ("I apologize. You lied to me.",.7),
            ("I was wrong to accuse you. You lied again.",.7),
            ("I was wrong to accuse you, but you lied.",.7),
            ('I apologize. He said "I was wrong to accuse you."',.7),
        )
        for text,expected in cases:
            with self.subTest(text=text):
                original=appraise_event(text)
                scoped=appraise_received_speech(text)
                self.assertAlmostEqual(scoped.accusation,expected)
                self.assertEqual(scoped.repair_attempt,original.repair_attempt)
                self.assertEqual(scoped.threat,original.threat)
                self.assertEqual(scoped.boundary_violation,original.boundary_violation)
