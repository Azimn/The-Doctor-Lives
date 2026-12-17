"""Read the native run and exercise its exact receipt-binding query in scratch."""
import json
from pathlib import Path
import sqlite3
import sys

dbfile, log = map(Path, sys.argv[1:])
runtime=Path(__file__).resolve().parents[2]
before=json.loads((runtime/"evidence/2026-12-17-tower-contact-provenance/contact-comparison.json").read_text())
prior_choices=json.loads((runtime/"evidence/2026-12-17-tower-contact-provenance/native-run.jsonl").read_text().splitlines()[-1])["choices"]
after_run=json.loads(log.read_text().splitlines()[-1])
assert after_run["choices"]==prior_choices and after_run["cold_reservation_replays"]==16
opening="Rosa, what brings you to the tower today?"
with sqlite3.connect(f"{dbfile.resolve().as_uri()}?mode=ro",uri=True) as db:
    rows=db.execute("""
        SELECT p.id,c.status,c.outcome,m.text,r.value,e.content,e.state,i.value
        FROM policy_decisions p
        JOIN commitments c ON c.source='telos:native:tower:'||p.id
        JOIN meta o ON o.key='small-tower:native-verified-outcome:'||p.id
        JOIN memories m ON m.id=json_extract(o.value,'$.memory_id')
        LEFT JOIN meta r ON r.key='small-tower:contact-provenance:'||p.id
        LEFT JOIN emissions e ON e.delivery_key='tower-conversation:'||p.id
        LEFT JOIN meta i ON i.key='expression:tower-intent:'||p.id
        WHERE p.trigger='native_situated_source_choice' AND p.selected_action='converse'
        ORDER BY p.tick
    """).fetchall()
    assert len(rows)==len(before["candidate"])==7
    for old,row in zip(before["candidate"],rows):
        policy,status,outcome,text,audit,content,state,intent=row
        assert status==old["status"] and content==old["written"] and outcome==text
        if content:
            assert content==opening and state=="acknowledged"
            assert text=="I wrote an opening addressed to Rosa Brandl."
            audit=json.loads(audit)
            assert audit["projection"]=="written_opening_without_exchange_claim"
            assert audit["provider_text"]==old["lived_text"]
            intent=json.loads(intent)
            mem=intent["self_heard_memory_id"]
            hearing=db.execute("SELECT text FROM memories WHERE id=?",(mem,)).fetchone()[0]
            assert hearing=="I see my words appear in the conversation: “"+opening+"”"
            first=dict(policy=policy,written=content,prior_lived=old["lived_text"],
                       current_lived=text,raw_provenance=audit,self_hearing=hearing)
        else:
            assert text==old["lived_text"]
    scratch=sqlite3.connect(":memory:")
    db.backup(scratch)
body=(runtime/"sensory_lifecycle.h").read_text().split("static int sensory_tower_written_opening",1)[1]
sql="SELECT 1 FROM main.meta t"+body.split('"SELECT 1 FROM main.meta t',1)[1].split('"',1)[0]
p=first["policy"]
parameters=(p,"I see my words appear in the conversation: “","”")
def opens():
    return scratch.execute(sql,parameters).fetchone()==(1,)
assert opens()
lesions={
  "prepared_not_acknowledged":("UPDATE emissions SET state='prepared' WHERE delivery_key=?", "tower-conversation:"+p),
  "different_line":("UPDATE emissions SET content='Good day.' WHERE delivery_key=?", "tower-conversation:"+p),
  "different_recipient":("UPDATE meta SET value=json_set(value,'$.observed_recipient','Henry') WHERE key=?", "expression:tower-intent:"+p),
  "missing_request":("DELETE FROM minimus_native_requests WHERE id=?", "tower-expression:"+p),
  "unowned_memory":("UPDATE memories SET external=1 WHERE id=?", mem),
  "missing_hearing":("DELETE FROM memories WHERE id=?", mem),
}
for name,(cmd,key) in lesions.items():
    scratch.execute("SAVEPOINT variant")
    assert scratch.execute(cmd,(key,)).rowcount==1
    assert not opens(),name
    scratch.execute("ROLLBACK TO variant")
    scratch.execute("RELEASE variant")
    assert opens(),name
print(json.dumps(dict(first=first,unchanged_other_contacts=6,matched_choices=16,
                      binding_negatives=list(lesions)),indent=2))
