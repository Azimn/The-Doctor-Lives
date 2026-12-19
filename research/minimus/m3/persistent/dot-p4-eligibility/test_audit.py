import re
import sqlite3
import sys
import unittest
from pathlib import Path
from audit import audit

# Execute the exact native SELECT from the pinned C source. The temporary
# tables below stand in only for observed admission/ownership during a turn.
source = Path(sys.argv.pop(1)).read_text()
NATIVE = re.search(r'sqlite3_prepare_v2\(db,"(SELECT m\.id,m\.text,e\.id,CAST\(j\.key AS INTEGER\).*?)",-1', source)[1]

class Probe(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript("""
        CREATE TABLE policy_decisions(id,tick,trigger,selected_record_ids_json,candidate_record_ids_json);
        CREATE TABLE memories(id,text,source,kind,evidence_class,external,source_event_id,created_tick,active);
        CREATE TABLE events(id,source,kind,evidence_class,external,payload_json);
        CREATE TABLE memory_classifications(memory_id,autobiographical_class,material_category);
        CREATE TABLE meta(key,value);
        CREATE TEMP TABLE rt10_memory_owned(id);
        CREATE TEMP TABLE rt10_allowed(id);
        INSERT INTO memories VALUES('m','rain','tower','observation','lived_runtime_memory',0,'e',9,1);
        INSERT INTO events VALUES('e','tower','observation','lived_runtime_memory',0,'{"text":"rain"}');
        INSERT INTO rt10_memory_owned VALUES('m');
        INSERT INTO rt10_allowed VALUES('m');
        INSERT INTO meta VALUES('ipseity:tower-history:acquisition:m','{}');
        """)
        self.add('["m"]', '["m"]')

    def add(self, selected, ranked):
        self.db.execute('DELETE FROM policy_decisions')
        self.db.execute("INSERT INTO policy_decisions VALUES('p',10,'situated-context',?,?)",(selected,ranked))

    def check(self, reason, admitted, slot=0):
        selected=self.db.execute('SELECT selected_record_ids_json FROM policy_decisions').fetchone()[0]
        got=self.db.execute(NATIVE,('{"selected_record_ids":'+selected+'}',10)).fetchall()
        self.assertEqual(bool(got), admitted)
        row=next(r for r in audit(self.db) if r['stage']=='selected' and r['slot']==slot)
        self.assertEqual(row['reason'],reason)
        return row

    def test_eligible(self): self.assertEqual(self.check('structurally_eligible',True)['acquisition_marker_present'],1)
    def test_same_tick(self):
        self.db.execute('UPDATE memories SET created_tick=10')
        self.check('not_earlier',False)
    def test_reconstructed(self):
        self.db.execute("UPDATE memories SET evidence_class='reconstructed_preawakening_memory'")
        self.check('not_active_internal_lived',False)
    def test_external(self):
        self.db.execute('UPDATE memories SET external=1')
        self.check('not_active_internal_lived',False)
    def test_excluded_category(self):
        self.db.execute("INSERT INTO memory_classifications VALUES('m',NULL,'design_material')")
        self.check('classification_excluded',False)
    def test_excluded_class(self):
        self.db.execute("INSERT INTO memory_classifications VALUES('m','testimony',NULL)")
        self.check('classification_excluded',False)
    def test_event_text_mismatch(self):
        self.db.execute("UPDATE events SET payload_json=json_object('text','snow')")
        self.check('event_binding_failed',False)
    def test_event_missing(self):
        self.db.execute('DELETE FROM events')
        self.check('event_binding_failed',False)
    def test_slot_limit(self):
        self.add('[null,null,null,null,"m"]','["m"]')
        self.check('beyond_selected_limit',False,4)
    def test_ranked_not_selected(self):
        self.add('[]','["m"]')
        self.check('empty',False,None)
        self.assertEqual(audit(self.db)[0]['reason'],'structurally_eligible')
    def test_scope_not_visible(self):
        self.db.execute('DELETE FROM rt10_allowed')
        self.check('structurally_eligible',False)
    def test_marker_not_fingerprint(self):
        self.db.execute('DELETE FROM meta')
        self.assertEqual(self.check('structurally_eligible',True)['acquisition_marker_present'],0)

if __name__=='__main__':
    unittest.main(verbosity=2)
