#!/usr/bin/env python3
"""P5 shadow: test existing source monitor against actual native P4 records."""
import argparse
import ast
from collections import Counter
from contextlib import closing
import ctypes as C
from dataclasses import replace
from dataclasses import fields
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import tempfile

def cue_mapper(path, cue_type):
    # Use the original restricted cue adapter, not a fresh mapping.
    tree=ast.parse(path.read_text())
    donor=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="reconstruct_selected")
    names=("words","cue_terms","overlap","cues")
    statements=[n for n in donor.body if isinstance(n,ast.Assign) and
                any(isinstance(t,ast.Name) and t.id in names for t in n.targets)]
    assert [n.targets[0].id for n in statements]==list(names)
    mapped=compile(ast.Module(body=statements,type_ignores=[]),str(path),"exec")
    def cues(selected_line,question,trace):
        args=dict(selected_line=selected_line,question=question,trace=trace,re=re,SourceMonitoringCues=cue_type)
        exec(mapped,args)
        return args["cues"]
    return cues

def audit_awareness(donor, sm, candidate, decision, mem, row, pressure):
    from doctor_lives.models import SubjectFrameError
    from doctor_lives.phenomenology import CertaintyBand, PrivacyState, SubjectiveSourceKind
    provenance=donor.ObjectiveProvenance(mem["evidence_class"],mem["source"],bool(mem["external"]),
                  float(mem["confidence"]),candidate.protected_evidence_refs)
    context=sm.RecollectionFinalizationContext(row["tick"],pressure["raw_decision_text_sha256"],provenance)
    f=sm.finalize_recollection(candidate=candidate,decision=decision,context=context)
    ev=f.event
    assert ev.awareness==donor.AwarenessLevel.LATENT and ev.privacy==PrivacyState.PRIVATE
    assert ev.subjective_source.kind==SubjectiveSourceKind.UNKNOWN
    assert ev.subjective_source.certainty==CertaintyBand.LOW
    assert ev.subjective_certainty==CertaintyBand.MODERATE
    assert ev.objective_provenance==provenance
    def hidden(event):
        try:
            donor.SubjectFrame.from_events((event,))
        except SubjectFrameError:
            return
        raise AssertionError("nonconscious event leaked into subject frame")
    hidden(ev)
    low=donor.AwarenessRouter().route((donor.AwarenessCandidate(ev,salience=0),))[0]
    hidden(low.event)
    # Copy the original selected-recollection adapter's normal activation inputs.
    def route(event):
        return donor.AwarenessRouter().route((donor.AwarenessCandidate(
            event,salience=.8,change=.5,novelty=.4,goal_relevance=.8,persistence=.5),))[0].event
    visible=route(ev)
    assert visible.awareness in (donor.AwarenessLevel.CONSCIOUS,donor.AwarenessLevel.FOCAL)
    assert visible.event_id==ev.event_id and visible.objective_provenance==provenance
    assert visible.subjective_source==ev.subjective_source and visible.privacy==PrivacyState.PRIVATE
    text,=donor.SubjectRendererCapability.read(donor.SubjectFrame.from_events((visible,)))
    assert text==ev.canonical_first_person
    assert text.startswith("I can call to mind the following: ")
    for marker in (mem["id"],provenance.source,ev.event_id,decision.decision_fingerprint):
        assert marker not in text
    # Change audit metadata on an explicitly counterfactual in-memory lane only.
    other=replace(provenance,source="shadow-only-counterfactual")
    other_event=sm.finalize_recollection(candidate=candidate,decision=decision,
                                         context=replace(context,objective_provenance=other)).event
    assert other_event.event_id!=ev.event_id and other_event.content_fingerprint==ev.content_fingerprint
    assert donor.SubjectRendererCapability.read(donor.SubjectFrame.from_events((route(other_event),)))==(text,)
    wrong=replace(provenance,record_ids=("shadow-wrong-record",))
    try:
        sm.finalize_recollection(candidate=candidate,decision=decision,
                                context=replace(context,objective_provenance=wrong))
    except ValueError as exc:
        assert "record_ids" in str(exc)
    else:
        raise AssertionError("unbound evidence accepted")
    return visible.awareness.value

def run(root, database, cc):
    sys.path.insert(0,str(root))
    from doctor_lives import mnemosyne_reconstruction as donor
    from doctor_lives import source_monitoring as sm
    from doctor_lives.history import render_memory_for_workspace
    from doctor_lives.phenomenology import SubjectiveSourceKind as Kind, CertaintyBand as Band
    kinds=(Kind.LIVED,Kind.TOLD,Kind.READ,Kind.IMAGINED,Kind.INFERRED,Kind.DREAMED)
    bands=(Band.LOW,Band.MODERATE,Band.HIGH,Band.VERY_HIGH)
    reason_bits={"top_score_below_attribution_threshold":1,
                 "winner_margin_below_attribution_threshold":2,
                 "strong_competing_source":4,"clear_highest_supported_source":8}
    mapper=cue_mapper(root/"doctor_lives/mnemosyne_reconstruction.py",sm.SourceMonitoringCues)
    code=root/"research/minimus/m3/mt_native.c"
    f=C.c_double
    i=C.c_int
    with tempfile.TemporaryDirectory() as tmp, closing(sqlite3.connect(database.resolve().as_uri()+"?mode=ro",uri=True)) as db:
        library=Path(tmp)/"mt.so"
        subprocess.run([cc,"-std=c99","-Wall","-Wextra","-Werror","-pedantic","-fPIC",
                        "-shared","-ffp-contract=off","-fno-fast-math",str(code),"-lm","-o",str(library)],check=True)
        fun=C.CDLL(str(library)).mt_source
        fun.argtypes=[C.POINTER(f),C.c_size_t,C.POINTER(f),C.POINTER(i),C.POINTER(i),
                      C.POINTER(i),C.POINTER(i),C.POINTER(f)]
        fun.restype=i
        db.row_factory=sqlite3.Row
        rows=db.execute("""SELECT p.id,p.tick,p.selected_record_ids_json selected,p.state_pressure_json pressure,t.text thought
          FROM policy_decisions p JOIN thoughts t ON t.generated_by='neural_policy:'||p.id
          WHERE p.trigger='situated-context' AND json_type(p.state_pressure_json,'$.mnemosyne_p4')='object'
          ORDER BY p.tick,p.id""").fetchall()
        stats=Counter()
        basis=Counter()
        awareness=Counter()
        max_error=0.0
        for row in rows:
            pressure=json.loads(row["pressure"])
            p4=pressure["mnemosyne_p4"]
            mem=dict(db.execute("""SELECT m.*,c.autobiographical_class,c.material_category
                FROM memories m LEFT JOIN memory_classifications c ON c.memory_id=m.id WHERE m.id=?""",
                (p4["memory_id"],)).fetchone())
            pid=p4["source_event_id"]
            event=db.execute("SELECT source,kind,evidence_class,external,payload_json FROM events WHERE id=?",(pid,)).fetchone()
            assert mem["source_event_id"]==pid and mem["created_tick"]<row["tick"] and mem["active"]==1
            assert mem["evidence_class"]=="lived_runtime_memory" and not mem["external"]
            assert tuple(event)[:4]==(mem["source"],mem["kind"],mem["evidence_class"],0)
            assert json.loads(event["payload_json"])["text"]==mem["text"]
            assert json.loads(row["selected"])[p4["selected_slot"]]==mem["id"]
            assert p4["candidate_text"] in row["thought"] and p4["world_fact_created"] is False
            proof=db.execute("SELECT value FROM meta WHERE key=?",("ipseity:tower-history:acquisition:"+mem["id"],)).fetchone()
            assert json.loads(proof[0])["memory_binding"]["fingerprint"]==p4["protected_fingerprint"]
            meta=db.execute("SELECT value FROM meta WHERE key=?",(pressure["ipseity_context"]["key"],)).fetchone()
            question=json.loads(meta[0])["content"][0]["text"]
            assert sha256(question.encode()).hexdigest()==pressure["raw_decision_text_sha256"]
            selected_line=donor.first_person_line(render_memory_for_workspace(mem))
            trace=donor._root(mem)
            cues=mapper(selected_line,question,trace)
            vector=(f*16)(*(getattr(cues,x.name) for x in fields(cues)))
            episode=donor.RetrievalEpisode(row["id"],"pretorius",row["tick"],question,(trace.trace_id,),
                        subject_state_digest=pressure["raw_decision_text_sha256"])
            candidate=donor.reconstruct_recollection((trace,),episode,
                         config=donor.ReconstructionConfig(max_details=3,minimum_detail_score=.1))
            ref=sm.monitor_recollection_source(candidate=candidate,cues=cues)
            scores,order=(f*6)(),(i*6)()
            selected,certainty,reasons,margin=i(),i(),i(),f()
            assert fun(vector,16,scores,order,C.byref(selected),C.byref(certainty),C.byref(reasons),C.byref(margin))==0
            assert tuple(kinds[x] for x in order)==tuple(x.source_kind for x in ref.contributions)
            assert (Kind.UNKNOWN if selected.value<0 else kinds[selected.value])==ref.selected_source
            assert bands[certainty.value]==ref.certainty
            assert reasons.value==sum(reason_bits[b] for b in ref.decision_basis)
            max_error=max(max_error,abs(margin.value-ref.margin),
                          *(abs(scores[kinds.index(x.source_kind)]-x.score) for x in ref.contributions))
            assert max_error<=1e-12
            stats[ref.selected_source.value]+=1
            basis.update(ref.decision_basis)
            awareness[audit_awareness(donor,sm,candidate,ref,mem,row,pressure)]+=1
        assert rows
        print(json.dumps(dict(authentic_p4_receipts=len(rows),native_python_source_score_max_error=max_error,
             shadow_source_labels=dict(stats),basis_counts=dict(basis),persisted_events_created=0,
             private_awareness_routes=dict(awareness),latent_blocked=len(rows),weak_attention_blocked=len(rows),
             renderer_unchanged_under_audit_source_swap=len(rows),wrong_record_binding_refused=len(rows)),sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("database",type=Path)
    p.add_argument("--cc",default="gcc")
    a=p.parse_args()
    run(a.root.resolve(),a.database,a.cc)
