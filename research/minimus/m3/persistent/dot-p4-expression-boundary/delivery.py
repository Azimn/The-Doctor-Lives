#!/usr/bin/env python3
"""Inspect the actual P4 and acknowledged Expression boundary on one Tower run."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import subprocess

def guard(content, candidate, source_refs, audit):
    normalized=lambda s: " ".join(s.casefold().split())
    assert normalized(candidate) not in normalized(content), "private P4 text in delivered content"
    for value in source_refs:
        assert value not in content, "private source identifier in delivered content"
    assert "mnemosyne_p4" not in audit and "protected_fingerprint" not in audit

def main(dbpath, native):
    with closing(sqlite3.connect(dbpath.resolve().as_uri()+"?mode=ro",uri=True)) as conn:
        conn.row_factory=sqlite3.Row
        public=conn.execute("""SELECT p.id,p.tick,p.state_pressure_json,e.*
                FROM policy_decisions p JOIN emissions e ON e.delivery_key='tower-conversation:'||p.id
                WHERE p.trigger='native_situated_source_choice' AND p.selected_action='converse' AND e.state='acknowledged'
                ORDER BY p.tick,p.id""").fetchall()
        assert public
        measures=[]
        for spoken in public:
            # Explicit same-turn link: not just a nearby thought sharing a word.
            situation=json.loads(spoken["state_pressure_json"])
            pid=spoken["id"]
            abstract=situation["abstract_policy_id"]
            shadow=conn.execute("""SELECT p.tick,p.selected_record_ids_json,p.state_pressure_json,t.text
                FROM policy_decisions p JOIN thoughts t ON t.generated_by='neural_policy:'||p.id
                WHERE p.id=? AND p.trigger='situated-context'""",(abstract,)).fetchall()
            assert len(shadow)==1
            thought=shadow[0]
            recall=json.loads(thought["state_pressure_json"]).get("mnemosyne_p4")
            if not recall:
                continue
            assert thought["tick"]<=spoken["tick"]
            mid=recall["memory_id"]
            assert json.loads(thought["selected_record_ids_json"])[recall["selected_slot"]]==mid
            assert recall["candidate_text"] and recall["candidate_text"] in thought["text"]
            assert recall["source_monitoring"]=="not_finalized" and recall["world_fact_created"] is False
            mem=conn.execute("SELECT created_tick,source_event_id,external,evidence_class FROM memories WHERE id=?",(mid,)).fetchone()
            assert mem["created_tick"]<thought["tick"] and tuple(mem)[1:]==(recall["source_event_id"],0,"lived_runtime_memory")
            def record(key):
                (value,),=conn.execute("SELECT value FROM meta WHERE key=?",(key,)).fetchall()
                return json.loads(value)
            proof=record("ipseity:tower-history:acquisition:"+mid)
            assert proof["memory_binding"]["fingerprint"]==recall["protected_fingerprint"]
            audit=record("expression:tower-intent:"+pid)
            key=spoken["delivery_key"]
            assert re.fullmatch(r"policy_[0-9a-f]+",pid)
            transcript=Path(str(dbpath.resolve())+".written-transcript")/(pid+".txt")
            delivered=transcript.read_bytes()
            assert spoken["sink_id"]=="local-written-transcript" and spoken["emitted_utc"]
            assert spoken["content"].encode()==delivered
            assert sha256(delivered).hexdigest()==spoken["content_sha256"]==audit["content_sha256"]
            assert audit["status"]=="resolved" and audit["public"] is True and audit["delivery_key"]==key
            assert audit["observation_memory_id"]==situation["observation_memory_id"]!=mid
            hearing=conn.execute("SELECT id,source_event_id,kind,external FROM memories WHERE source=?",("local-emission:"+key,)).fetchall()
            assert [tuple(r) for r in hearing]==[(audit["self_heard_memory_id"],audit["self_heard_event_id"],"confirmed_written_utterance",0)]
            native_status=json.loads(subprocess.check_output([str(native.resolve()),"certified-speech-status",
                                                               str(dbpath.resolve()),key],text=True))
            assert native_status["state"]=="acknowledged"
            guard(spoken["content"],recall["candidate_text"],(mid,recall["source_event_id"],recall["protected_fingerprint"]),audit)
            measures.append(audit["intent"])
        assert measures,"No same-turn protected P4 and acknowledged Expression pair"
        print(json.dumps(dict(acknowledged_conversations=len(public),same_turn_private_p4_and_public_delivery=len(measures),
                              public_intents=measures,exact_literal_candidate_leaks=0,
                              native_cold_status_verified=True,full_expression_qualified=False),sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("db",type=Path)
    p.add_argument("native",type=Path)
    a=p.parse_args()
    main(a.db,a.native)
