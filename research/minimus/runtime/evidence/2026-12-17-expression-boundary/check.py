"""Compare actual native lab question custody and actual Tower delivery.
Run the two existing runtime drivers first; then pass their output directories.
No writes, fake messages, private-trace extraction or claims of reply quality.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3

def open_db(p):
    return sqlite3.connect(p.resolve().as_uri()+"?mode=ro",uri=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("lab",type=Path)
    p.add_argument("tower",type=Path)
    a=p.parse_args()
    with open_db(a.lab/"expression-heard-moves.sqlite3") as db:
        rows=db.execute("""SELECT json_extract(i.value,'$.actor'),
                          json_extract(i.value,'$.status'), json_extract(i.value,'$.intent'),
                          json_extract(i.value,'$.question_spans'), m.text, m.created_tick,
                          json_extract(i.value,'$.content_sha256'), p.selected_action
                          FROM meta i JOIN memories m ON m.id=json_extract(i.value,'$.memory_id')
                          JOIN policy_decisions p ON p.id=json_extract(i.value,'$.policy_id')
                          WHERE i.key LIKE 'expression:event-intent:%'
                          ORDER BY m.created_tick""").fetchall()
        lab=[]
        for actor,status,intent,spans,body,tick,digest,action in rows:
            assert hashlib.sha256(body.encode()).hexdigest()==digest
            assert intent==("consider_reply" if action in ("approach","cooperate") else "defer")
            questions=[body.encode()[s["offset"]:s["offset"]+s["length"]].decode().strip()
                       for s in json.loads(spans)]
            lab.append(dict(actor=actor,status=status,intent=intent,questions=questions,tick=tick,policy=action))
        pending=[r for r in lab if r["status"]=="unresolved"]
        assert {r["actor"] for r in pending}=={"Rosa Brandl","Henry Frankenstein"}
        assert len(pending)==2
        assert [r["questions"] for r in pending if r["actor"]=="Rosa Brandl"]==[["Have you seen Dr. Vale?"]]
        assert not any(r["status"]=="resolved" for r in lab)
    with open_db(a.tower/"native.sqlite3") as db:
        social=db.execute("""SELECT created_tick,text FROM memories WHERE active=1 AND external=0
                         AND kind='social' AND source LIKE 'virtual-world:small-tower:%'
                         AND evidence_class='lived_runtime_memory'
                         AND text LIKE 'I heard Rosa Brandl say, %' ORDER BY created_tick""").fetchall()
        outbound=db.execute("""SELECT p.content,p.before_tick,m.created_tick
                         FROM emissions p JOIN memories m ON m.source='local-emission:'||p.delivery_key
                         WHERE p.state='acknowledged' AND p.sink_id='local-written-transcript'
                         AND p.delivery_key LIKE 'tower-conversation:%'
                         AND m.kind='confirmed_written_utterance' AND m.active=1 AND m.external=0
                         ORDER BY p.before_tick""").fetchall()
        inbound=db.execute("SELECT count(*) FROM meta WHERE key LIKE 'expression:event-intent:%'").fetchone()[0]
        assert social and outbound, (social,outbound)
        assert all("?" not in line for _,line in social)
        assert inbound==0
        assert all(resolved==prepared+1 for _,prepared,resolved in outbound)
        assert min(resolved for _,_,resolved in outbound)<min(tick for tick,_ in social)
    print(json.dumps(dict(lab_intentions=lab,tower_incoming_questions=inbound,
                          tower_social=social,tower_acknowledged_outbound=outbound),
                     indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
