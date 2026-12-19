#!/usr/bin/env python3
"""Matched replay of the actual post-direct MINIMUS SQL stages."""
import json
from pathlib import Path
import re
import sqlite3
import sys
import unittest

root=Path(sys.argv.pop(1))
def sql(name, start):
    src=(root/name).read_text()
    # Extract the complete adjacent C literal sequence, not just its first line.
    groups=re.findall(r'(?:"[^"\\\n]*(?:\\.[^"\\\n]*)*"\s*)+',src)
    matches=[]
    for group in groups:
        literals=re.findall(r'"(?:[^"\\\n]|\\.)*"',group)
        if literals and literals[0][1:].startswith(start):
            matches.append(''.join(json.loads(t) for t in literals))
    if len(matches)!=1:
        raise ValueError((name,start,len(matches)))
    return matches[0]

att='attention_habituation.h'
ret='deliberation_retrieval.h'
balance=sql(att,'UPDATE temp.rt10_direct AS d SET score=score-.40*d.access*(')
hab=sql(att,'UPDATE temp.rt10_direct AS d SET score=max(0.,score-.60*(1.0-(?1-m.last_rehearsed_tick)/24.0)*d.access*(')
spread=sql(ret,'CREATE TEMP TABLE rt10_ranked AS')
select=sql(ret,"SELECT id FROM rt10_ranked r WHERE kind<>'identity_root'")
p4=sql('mnemosyne_reconstruction.h','SELECT m.id,m.text,e.id,CAST(j.key AS INTEGER)')

def snapshot(kind):
    db=sqlite3.connect(':memory:')
    db.executescript("""
    CREATE TABLE memories(id TEXT PRIMARY KEY,text,active,external,evidence_class,created_tick,source,kind,source_event_id,authored,rehearsal_count,last_rehearsed_tick);
    CREATE TABLE events(id TEXT PRIMARY KEY,external,evidence_class,source,kind,payload_json);
    CREATE TABLE memory_classifications(memory_id,autobiographical_class,material_category);
    CREATE TABLE relationships(display_name);
    CREATE TEMP TABLE rt10_query(word TEXT PRIMARY KEY);
    CREATE TEMP TABLE rt10_cue(word TEXT PRIMARY KEY);
    CREATE TEMP TABLE rt10_scope(required);
    CREATE TEMP TABLE rt10_allowed(id TEXT PRIMARY KEY);
    CREATE TEMP TABLE rt10_memory_owned(id TEXT PRIMARY KEY);
    CREATE TEMP TABLE rt10_bonus(memory TEXT PRIMARY KEY,bonus);
    CREATE TEMP TABLE rt10_direct(id TEXT PRIMARY KEY,score REAL,access REAL,query_hits,concern_hit,tags_json,kind,text,external,created_tick,updated_tick);
    INSERT INTO rt10_query VALUES('rain');
    INSERT INTO rt10_scope VALUES(1);
    INSERT INTO events VALUES('observed',0,'lived_runtime_memory','tower','observation','{"text":"I heard rain."}');
    INSERT INTO memories VALUES('lived','I heard rain.',1,0,'lived_runtime_memory',9,'tower','observation','observed',0,0,0);
    INSERT INTO rt10_direct VALUES('lived',1.0,1.0,1,0,'[]','observation','I heard rain.',0,9,9);
    INSERT INTO rt10_allowed VALUES('lived');
    INSERT INTO rt10_memory_owned VALUES('lived');
    """)
    if kind=='bad_event':
        db.execute("UPDATE events SET payload_json=json_object('text','I heard bells.')")
    if kind=='out_of_scope':
        db.execute("DELETE FROM rt10_memory_owned WHERE id='lived'")
        db.execute("DELETE FROM rt10_allowed WHERE id='lived'")
        db.execute("DELETE FROM rt10_direct WHERE id='lived'")
    for i in range(52):
        mid=f'founder-{i:02}'
        db.execute("INSERT INTO memories VALUES(?,'I read folios.',1,0,'reconstructed_preawakening_memory',0,'founder','observation',NULL,1,1,9)",(mid,))
        db.execute("INSERT INTO rt10_direct VALUES(?,?,1,?,?, '[]','observation','I read folios.',0,0,0)",(mid,1.35 if kind=='ordinary' else 1.65,int(kind=='fully_matched'),int(kind=='concern')))
        db.execute("INSERT INTO rt10_allowed VALUES(?)",(mid,))
        db.execute("INSERT INTO rt10_memory_owned VALUES(?)",(mid,))
    if kind=='empty_query':
        db.execute('DELETE FROM rt10_query')
    # Test query weighting alone: no semantic final-cue or graph bonus.
    db.create_function('rt09_overlap',2,lambda *_:0)
    db.create_function('rt10_lower',1,lambda x:x.lower())
    db.create_function('rt10_slug',1,lambda x:x.lower())
    return db

def execute(db, mask):
    if mask&1: db.execute(balance)
    if mask&2: db.execute(hab,(10,))
    db.execute(spread,(48,))
    ranked=list(x[0] for x in db.execute('SELECT id FROM rt10_ranked'))
    selected=list(x[0] for x in db.execute(select,(0,)))
    eligible=list(x[0] for x in db.execute(p4,(json.dumps({'selected_record_ids':selected}),10)))
    return dict(ranked=ranked,selected=selected,eligible=eligible)

class Matched(unittest.TestCase):
    def arms(self,kind):
        db=snapshot(kind)
        outputs=[]
        for mask in [0,1,2,3,0,3]:
            db.execute('SAVEPOINT arm')
            outputs.append(execute(db,mask))
            db.execute('ROLLBACK TO arm')
            db.execute('RELEASE arm')
        self.assertEqual(outputs[0],outputs[4])
        self.assertEqual(outputs[3],outputs[5])
        return outputs[:4]

    def test_combined_crosses_shortlist(self):
        arms=self.arms('ordinary')
        self.assertEqual([a['eligible'] for a in arms],[[],['lived'],['lived'],['lived']])
        self.assertNotIn('lived',arms[0]['ranked'])
        self.assertEqual(arms[3]['selected'][0],'lived')

    def test_both_needed_with_higher_founder_margin(self):
        arms=self.arms('wider_gap')
        self.assertEqual([a['eligible'] for a in arms],[[],[],[],['lived']])

    def test_matched_founder_preserved(self):
        arms=self.arms('fully_matched')
        self.assertTrue(all(a==arms[0] for a in arms))
        self.assertEqual(arms[3]['eligible'],[])

    def test_owned_concern_preserved(self):
        arms=self.arms('concern')
        self.assertTrue(all(a==arms[0] for a in arms))

    def test_no_query_preserved(self):
        arms=self.arms('empty_query')
        self.assertTrue(all(a==arms[0] for a in arms))

    def test_missing_exact_event_binding_still_rejected(self):
        arms=self.arms('bad_event')
        self.assertIn('lived',arms[3]['selected'])
        self.assertEqual(arms[3]['eligible'],[])

    def test_out_of_scope_stays_out(self):
        arms=self.arms('out_of_scope')
        self.assertTrue(all('lived' not in a['ranked'] for a in arms))

if __name__=='__main__':
    unittest.main(verbosity=2)
