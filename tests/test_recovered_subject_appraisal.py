"""Recovery qualification for the original Ensemble appraisal equation."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from contextlib import closing
from unittest.mock import patch

from doctor_lives.recovered_subject_appraisal import (
    SemanticEventAnnotation, SubjectAppraisalContext, appraise_subjectively,
    appraise_relationship)
from doctor_lives.cognition import PretoriusBrain
from doctor_lives.ingress import project_raw_ingress
from doctor_lives.projection import ProjectionContext
from doctor_lives.tower_ipseity import TowerIpseity, LABORATORY_OWNERSHIP


class RecoveredSubjectAppraisal(unittest.TestCase):
    def test_original_cancellation_contrast(self):
        event=SemanticEventAnnotation(event_id="cancel-1",event_type="plan_change",
            interpersonal=.9,goal_bearing=1.,cooperation_signal=-.1,
            novelty=.3,uncertainty=.1,tags=("cancellation",))
        before=event.to_dict()
        attached=appraise_subjectively(event,SubjectAppraisalContext(
            relationship_importance=.95,trust=.85,attachment=.9,
            guardedness=.1,goal_preference=-1.,perceived_control=.3))
        relieved=appraise_subjectively(event,SubjectAppraisalContext(
            relationship_importance=.15,trust=.25,attachment=.05,
            guardedness=.8,goal_preference=1.,perceived_control=.6))
        self.assertEqual(attached.social_meaning,"relational_disruption")
        self.assertEqual(relieved.social_meaning,"relief_or_release")
        self.assertLess(attached.threat_opportunity,0)
        self.assertGreater(relieved.threat_opportunity,0)
        self.assertEqual(before,event.to_dict())

    def test_adapter(self):
        self.assertEqual(appraise_relationship("e","social",.5,0,
                         {"trust":.8,"affection":0}),0)
        self.assertAlmostEqual(appraise_relationship("e","social",.8,0,
                         {"trust":.8,"affection":.7}),.8*.7*(.65+.35*.8))
        self.assertEqual(appraise_relationship("e","social",0,0,
                         {"trust":.8,"affection":.7}),0)
        with self.assertRaises(ValueError):
            appraise_relationship("e","social",float("nan"),0,
                                  {"trust":.8,"affection":.7})

    def test_prior_owned_relationship_changes_memory_priority(self):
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

            def message(b,actor,text,valence):
                projected=project_raw_ingress(dict(channel="user",source="operator:conversation",
                    actor=actor,text=text,valence=valence,social=.5),
                    context=ProjectionContext(subject_id="pretorius",
                    tick=b.store.tick,source_state_digest=b.store.digest()))
                result=b.ingest(projected.experience,projected_event=projected.event)
                self.assertIn(result["memory_id"],TowerIpseity(b).owned_memory_ids())
                with closing(b.store.connect()) as db:
                    row=db.execute("SELECT m.base_salience,e.payload_json FROM memories m JOIN events e ON m.source_event_id=e.id WHERE m.id=?",
                                   (result["memory_id"],)).fetchone()
                return float(row[0]),json.loads(row[1])

            flags={"PRETORIUS_RECOVERED_SUBJECT_APPRAISAL":"0",
                   "PRETORIUS_EXPERIMENTAL_SOCIAL_APPRAISAL":"0"}
            with patch.dict(os.environ,flags):
                message(brain,"Ada","Your observations were helpful.",.8)
                message(brain,"Bert","Your observations were unhelpful.",-.8)
            prior={row["peer_id"]:row for row in subject.owned_state_rows("relationships")}
            self.assertGreater(prior["ada"]["affection"],prior["bert"]["affection"])
            outcomes={}
            for actor in ("Ada","Bert","Newcomer"):
                for mode in ("off","on","restore"):
                    path=root/(actor+mode)
                    shutil.copytree(brain.state_dir,path)
                    fork=PretoriusBrain(path)
                    with patch.dict(os.environ,{**flags,
                           "PRETORIUS_RECOVERED_SUBJECT_APPRAISAL":"0" if mode=="off" else "1"}):
                        outcomes[actor,mode]=message(fork,actor,"The folio is on the desk.",0)
                self.assertEqual(outcomes[actor,"on"],outcomes[actor,"restore"])
                self.assertEqual(outcomes[actor,"on"][1],outcomes[actor,"off"][1])
                expected=.05*appraise_relationship("test","communication",.5,0,
                         prior[actor.lower()]) if actor.lower() in prior else 0.
                self.assertAlmostEqual(outcomes[actor,"on"][0]-outcomes[actor,"off"][0],
                                       expected)
            self.assertGreater(outcomes["Ada","on"][0],outcomes["Bert","on"][0])
            self.assertEqual(outcomes["Newcomer","on"],outcomes["Newcomer","off"])
            print("Recovered Ensemble owned memory relevance",
                  {actor: outcomes[actor,"on"][0]-outcomes[actor,"off"][0]
                   for actor in ("Ada","Bert","Newcomer")})
