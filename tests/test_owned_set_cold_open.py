"""Issue #133 cold-open integrity controls using the real BrainStore."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from doctor_lives import tower_ipseity as ip
from doctor_lives.phenomenology import PhenomenalMode
from doctor_lives.store import BrainStore


class ColdOpenIntegrity(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'brain.sqlite3'
        self.store = BrainStore(self.path)
        self.brain = SimpleNamespace(store=self.store)
        self.subject = ip.TowerIpseity(self.brain)
        for i in range(3):
            self.append(self.subject, str(i))

    def append(self, subject, key):
        event = subject.event('Noesis', 'I consider my notes.',
                              PhenomenalMode.INTERNAL_THOUGHT)
        with subject.store.transaction() as db:
            return subject.record(db, key, (event,), phase='private_thought')

    def test_cold_append_refuses_middle_corruption(self):
        with self.store.transaction() as db:
            key = ip.RECORD + '1'
            item = json.loads(ip._read(db, key))
            item['content'][0]['text'] = 'I changed my notes.'
            self.store.set_meta(key, json.dumps(item), db)
        reopened = SimpleNamespace(store=BrainStore(self.path))
        before = reopened.store.digest()
        with self.assertRaises(PermissionError):
            self.append(ip.TowerIpseity(reopened), 'new')
        self.assertEqual(before, reopened.store.digest())
        self.assertFalse(hasattr(reopened, '_ipseity_verified_store'))

    def test_intact_cold_chain_audits_once_then_tail_only(self):
        reopened = SimpleNamespace(store=BrainStore(self.path))
        with patch.object(ip, 'verify_subject_history', wraps=ip.verify_subject_history) as audit:
            self.append(ip.TowerIpseity(reopened), 'new')
            self.append(ip.TowerIpseity(reopened), 'later')
            self.assertEqual(audit.call_count, 1)
        self.assertEqual(len(ip.TowerIpseity(reopened).verify_history()), 5)

    def test_explicit_startup_audit_is_reused(self):
        reopened = SimpleNamespace(store=BrainStore(self.path))
        with patch.object(ip, 'verify_subject_history', wraps=ip.verify_subject_history) as audit:
            ip.TowerIpseity(reopened).verify_history()
            self.append(ip.TowerIpseity(reopened), 'new')
            self.assertEqual(audit.call_count, 1)


if __name__ == '__main__':
    unittest.main()
