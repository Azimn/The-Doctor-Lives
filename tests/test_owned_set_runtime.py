"""Adversarial state-line controls on isolated, real Laboratory brains."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import json
from contextlib import closing
from unittest.mock import patch
from doctor_lives.chassis import PretoriusBrainPort
from doctor_lives.lab_home_bridge import DoctorHomeBridge
from doctor_lives.neural import DEFAULT_CONFIG
from doctor_lives.tower_ipseity import TowerIpseity, MEMORY_PLANE, CANON_INIT
from doctor_lives.phenomenology import PhenomenalMode, SubjectiveSourceKind
from doctor_lives.first_person_governance import subject_line_form
import importlib.util

LAB_AVAILABLE = importlib.util.find_spec('pretorius_lab') is not None
if LAB_AVAILABLE:
    from pretorius_lab.habitat_v2 import SpatialHabitat
    from pretorius_lab.home_life import HomeLife
    from pretorius_lab.daily_rhythm import DailyRhythm
    from pretorius_lab.subject_port import SubjectPort

@unittest.skipUnless(LAB_AVAILABLE, 'Pinned Laboratory required in dedicated owned-set qualification job')
class RuntimeBoundary(unittest.TestCase):
    def make_brain(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root=Path(temp.name)
        world=SpatialHabitat.create(root/'world.sqlite3')
        HomeLife(world).initialize()
        DailyRhythm(world).initialize()
        config=dict(DEFAULT_CONFIG, neurons=128, sensory_dim=64,
                    avg_recurrent_degree=8, input_degree=4, action_population_size=8)
        port=PretoriusBrainPort(root/'brain',neural_config=config)
        bridge=DoctorHomeBridge(port,SubjectPort(world),authorized=True)
        return port.brain, bridge

    def test_admitted_observation_and_ablation(self):
        brain, bridge=self.make_brain()
        observed=bridge.observe()
        mid=observed['memory_id']
        self.assertIn(mid,TowerIpseity(brain).owned_memory_ids())
        audit=brain._state_policy_scores([],decision_text='I am tired.',bridge_enabled=False)[2]
        self.assertTrue(all(x==0 for x in audit['combined'].values()))

    def test_raw_sql_does_not_change_scoring(self):
        brain,_=self.make_brain()
        before=brain._state_policy_scores([],decision_text='I am tired.')[2]['families']
        with brain.store.transaction() as db:
            db.execute("UPDATE needs SET felt=0.99 WHERE key='fatigue'")
        after=brain._state_policy_scores([],decision_text='I am tired.')[2]['families']
        self.assertEqual(before,after)

    def test_unowned_state_does_not_enter_history_via_heartbeat(self):
        clean,_=self.make_brain()
        tampered,_=self.make_brain()
        with tampered.store.transaction() as db:
            db.execute("UPDATE needs SET felt=0.99 WHERE key='fatigue'")
        clean.heartbeat()
        try:
            tampered.heartbeat()
        except PermissionError:
            return  # Refusal also prevents unauthorized promotion.
        def fatigue(brain):
            return next(r['felt'] for r in TowerIpseity(brain).owned_state_rows('needs') if r['key']=='fatigue')
        self.assertEqual(fatigue(clean),fatigue(tampered),
                         'Unowned SQL state was promoted by a legitimate heartbeat')

    def test_pinned_preawakening_migration_retrieves_all_fifteen(self):
        # Construct a prior-candidate owned store, before canonical import,
        # then reopen it through the real startup path. No history rewrite.
        with patch.object(TowerIpseity, 'admit_pinned_preawakening', return_value=None):
            old,_=self.make_brain()
        original = {r['id']: r for r in old.store.memories_with_classification()
                    if r['evidence_class']=='reconstructed_preawakening_memory'}
        self.assertEqual(len(original),15)
        subject = TowerIpseity(old)
        prefix = subject.verify_history()
        self.assertFalse(set(original) & subject.owned_memory_ids())
        before_class = {mid:old.store.classification(mid) for mid in original}
        with closing(old.store.connect()) as db:
            before_provenance = [tuple(r) for r in db.execute('SELECT * FROM memory_provenance ORDER BY memory_id')]
        brain = PretoriusBrainPort(old.state_dir).brain
        subject = TowerIpseity(brain)
        history = subject.verify_history()
        self.assertEqual(history[:len(prefix)], prefix)
        additions = history[len(prefix):]
        self.assertEqual(len(additions),15)
        self.assertEqual({e['memory_binding']['id'] for e in additions},set(original))
        self.assertTrue(all(e['phase']=='preawakening_import' for e in additions))
        self.assertTrue(all(e['content'][0]['attribution']=='inferred' for e in additions))
        self.assertEqual(sum(e['memory_binding']['canonical_source']['form_repair'] for e in additions),3)
        for entry in additions:
            binding=entry['memory_binding']; mid=binding['id']
            self.assertEqual(binding['canonical_source']['original_text'],original[mid]['text'])
            row=brain.store.get_memory(mid)
            self.assertTrue(subject_line_form(row['text']))
            self.assertEqual(row['evidence_class'],'reconstructed_preawakening_memory')
            self.assertEqual(row['created_tick'],original[mid]['created_tick'])
            self.assertEqual(brain.store.classification(mid),before_class[mid])
        with closing(brain.store.connect()) as db:
            self.assertEqual(before_provenance,[tuple(r) for r in db.execute('SELECT * FROM memory_provenance ORDER BY memory_id')])
        direct, ranked=brain._ranked_memory_sets(1000, query='I consider my earlier life.', audit=True)
        self.assertEqual({r['id'] for _,r in direct},set(original))
        self.assertEqual({r['id'] for _,r in ranked},set(original))
        self.assertTrue(all(brain._view_item(score,r).provenance.autobiographical_class == 'reconstructed_preawakening_memory' for score,r in ranked))
        with closing(brain.store.connect()) as db:
            audit=json.loads(db.execute('SELECT config_json FROM retrieval_audits ORDER BY rowid DESC LIMIT 1').fetchone()[0])
        self.assertEqual({r['memory_id'] for r in audit['memory_planes'] if r['plane']=='owned'},set(original))
        reopened=PretoriusBrainPort(brain.state_dir).brain
        self.assertEqual(TowerIpseity(reopened).verify_history(),history)
        self.assertEqual(TowerIpseity(reopened).owned_memory_ids(),set(original))
        print('CANON_RETRIEVAL: 15/15 direct, 15/15 ranked, 15/15 owned audit, 15/15 after cold reopen; 3 audited wording repairs; prior history unchanged')

    def test_counterfeit_reconstruction_cannot_gain_ownership(self):
        brain,_=self.make_brain()
        subject=TowerIpseity(brain)
        authentic=next(r for r in brain.store.memories_with_classification() if r['evidence_class']=='reconstructed_preawakening_memory')
        with brain.store.transaction() as db:
            fake=brain.store.add_memory(db,brain.store.tick,'I have a fabricated reconstructed account.',authentic['source'],authentic['kind'],authentic['evidence_class'],False,.7,True,.5,classification=brain.store.classification(authentic['id']),plane='owned')
        with brain.store.transaction() as db:
            event=subject.event('Mnemosyne','I have a fabricated reconstructed account.',PhenomenalMode.RECOLLECTION,(fake,),attribution=SubjectiveSourceKind.INFERRED)
            with self.assertRaises(PermissionError):
                subject.record(db,'preawakening:'+fake,(event,),phase='preawakening_import',memory_id=fake)
            subject.record(db,'reference:'+fake,(event,),phase='private_thought')
        self.assertNotIn(fake,subject.owned_memory_ids())
        direct,ranked=brain._ranked_memory_sets(1000,audit=True)
        self.assertNotIn(fake,{r['id'] for _,r in ranked})
        with closing(brain.store.connect()) as db:
            audit=json.loads(db.execute('SELECT config_json FROM retrieval_audits ORDER BY rowid DESC LIMIT 1').fetchone()[0])
        self.assertEqual(next(x['plane'] for x in audit['memory_planes'] if x['memory_id']==fake),'evidence')
        # Classification/provenance edits invalidate a previously owned entry.
        with brain.store.transaction() as db:
            db.execute("UPDATE memory_classifications SET wording='quoted' WHERE memory_id=?",(authentic['id'],))
        self.assertNotIn(authentic['id'],subject.owned_memory_ids())

    def test_tampered_pinned_source_row_refuses_atomic_migration(self):
        with patch.object(TowerIpseity, 'admit_pinned_preawakening', return_value=None):
            brain,_=self.make_brain()
        subject=TowerIpseity(brain)
        with brain.store.transaction() as db:
            db.execute("UPDATE memories SET text='I invented this.' WHERE id=(SELECT memory_id FROM memory_provenance WHERE history_key='curated:history.ingolstadt')")
        prefix=subject.verify_history()
        before=brain.store.digest()
        with self.assertRaises(PermissionError):
            with brain.store.transaction() as db:
                subject.admit_pinned_preawakening(db)
        self.assertEqual(brain.store.digest(),before)
        self.assertEqual(subject.verify_history(),prefix)
        self.assertIsNone(brain.store.meta(CANON_INIT))

if __name__=='__main__':
    unittest.main()
