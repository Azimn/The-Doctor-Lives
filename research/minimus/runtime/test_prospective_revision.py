"""Regression for the actual native prospective candidate SQL.
Run: python3 research/minimus/runtime/test_prospective_revision.py
Uses synthetic ledger rows, not authenticated end-to-end evidence.
"""
import json
import pathlib
import re
import sqlite3
import unittest

def query():
    source = pathlib.Path(__file__).with_name("certified_prospective.h").read_text()
    block = source.split('candidate_sql=sqlite3_mprintf("%s%s",', 1)[1].split('if(!candidate_sql)', 1)[0]
    return "".join(json.loads(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"', block))

class Revision(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript("""
        CREATE TABLE policy_decisions(id,selected_action,state_pressure_json,tick,trigger);
        CREATE TABLE commitments(id,source,status,updated_tick);
        CREATE TABLE meta(key,value);
        CREATE TABLE memories(id,text,active,external,evidence_class,source,created_tick,source_event_id);
        CREATE TEMP TABLE rt10_memory_owned(id);
        CREATE TEMP TABLE cp_verified(pid,memory_id,status,tick);
        """)
    def add(self, i, tick, status, room="I am in my library.", owned=True):
        p, o, m = ("p"+str(i), "o"+str(i), "m"+str(i))
        self.db.execute("INSERT INTO policy_decisions VALUES(?,?,?,?,?)",
            (p,"read",json.dumps({"observation_memory_id":o,"offer_appraisals":{"read":{"tendency":"study","text":"I could read."}}}),tick,"native_situated_source_choice"))
        self.db.execute("INSERT INTO commitments VALUES(?,?,?,?)",(p,"telos:native:tower:"+p,status,tick+1))
        for key, value in [
            ("telos:tower-outcome:",dict(origin_policy_id=p,status=status,source_memory_id=m,source_event_id=m)),
            ("small-tower:native-verified-outcome:",dict(status=status,memory_id=m,operation="read",source_sha256="a"*64))]:
            self.db.execute("INSERT INTO meta VALUES(?,?)",(key+p,json.dumps(value)))
        for ident, label, kind, t in [(o,room,"observation",tick),(m,"Outcome","action",tick+1)]:
            self.db.execute("INSERT INTO memories VALUES(?,?,?,?,?,?,?,?)",(ident,label,1,0,"lived_runtime_memory","epoch:"+kind+":"+"a"*32,t,ident))
            if owned:
                self.db.execute("INSERT INTO rt10_memory_owned VALUES(?)",(ident,))
        if owned:
            self.db.execute("INSERT INTO cp_verified VALUES(?,?,?,?)",(p,m,status,tick+1))
    def candidates(self, wake=100):
        return {r[0] for r in self.db.execute(query(),("epoch:",wake))}
    def test_suppression_and_recovery(self):
        self.add(1,10,"kept")
        self.assertIn("p1",self.candidates())
        self.add(2,20,"broken")
        self.assertNotIn("p1",self.candidates())
        self.add(3,30,"kept")
        self.assertIn("p1",self.candidates())
        self.assertNotIn("p1",self.candidates(25))
        self.add(4,40,"broken")
        self.assertNotIn("p1",self.candidates())
    def test_other_room_and_unowned(self):
        self.add(1,10,"kept")
        self.add(2,20,"broken","I am in my kitchen.")
        self.add(3,30,"broken",owned=False)
        self.assertIn("p1",self.candidates())
    def test_future_rows_do_not_exhaust_candidate_budget(self):
        self.add(1,10,"kept")
        for i in range(2,40):
            self.add(i,100+i,"kept")
        self.assertIn("p1",self.candidates(100))
    def test_failure_started_before_success_completed(self):
        self.add(1,10,"kept")
        self.add(2,20,"broken")
        self.db.execute("UPDATE commitments SET updated_tick=25 WHERE id='p1'")
        self.db.execute("UPDATE memories SET created_tick=25 WHERE id='m1'")
        self.db.execute("UPDATE cp_verified SET tick=25 WHERE pid='p1'")
        self.assertIn("p1",self.candidates())
    def test_missing_room_delimiter(self):
        self.add(1,10,"kept","Unknown room")
        self.add(2,20,"broken","Different unknown room")
        self.assertIn("p1",self.candidates())

if __name__ == "__main__":
    unittest.main()
