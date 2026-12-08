"""Checkpoint-safe execution of the existing ANIMUS longitudinal gate.

One host opportunity per durable receipt. Never resume an indeterminate
wake or combine receipts from different source versions or lifetimes.
No new cognitive authority, no forced activity and no relaxed gate.
Run with python -m tools.qualify_animus_life from the reviewed checkout.
"""
import argparse
from contextlib import closing
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import time
import uuid

from doctor_lives.animus_local import research_profile
from doctor_lives.cascade_background import BackgroundLedger
from doctor_lives.lab_phantasmagorium import configured_archive
from doctor_lives.local_subject_gloss import valid_local_model
from doctor_lives.small_tower import (
    initialize_tower, run_tower_life, SmallTowerSource, _background_clock, PENDING, CURSOR)
from doctor_lives.store import BrainStore
from tools.qualify_tower_life import inspect_life

MIN_TICKS = 3000
MAX_OPPORTUNITIES = 300


def durable(path, payload, append=False):
    with path.open("a" if append else "w", encoding="utf-8") as f:
        f.write(json.dumps(payload, sort_keys=True)+"\n")
        f.flush()
        os.fsync(f.fileno())


def runtime_identity(model, source):
    import doctor_lives
    root = Path(doctor_lives.__file__).resolve().parent
    commit_file = root.parent/"doctor-commit.txt"
    commit = (commit_file.read_text().strip() if commit_file.is_file() else
              subprocess.check_output(["git","-C",str(root.parent),"rev-parse","HEAD"],text=True).strip())
    h = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()
                       and "__pycache__" not in p.parts and p.suffix != ".pyc"):
        h.update(str(path.relative_to(root)).encode()+b"\0")
        h.update(hashlib.sha256(path.read_bytes()).digest())
    donor = configured_archive()
    if donor is None:
        raise FileNotFoundError("Exact original Phantasmagorium donor required")
    from doctor_lives.small_tower import verify_source
    verify_source(source)
    return {"source_commit":commit, "runtime_sha256":h.hexdigest(),
            "phantasmagorium_sha256":hashlib.sha256(donor.read_bytes()).hexdigest(),
            "model":model,"minimum_source_ticks":MIN_TICKS,
            "max_opportunities":MAX_OPPORTUNITIES,
            "steps":100,"background_every_source_ticks":100}


def validate_boundary(state, world, source, runs):
    ledger=BackgroundLedger(state)
    ledger.assert_reconciled()
    store=BrainStore(state/"brain.sqlite3")
    clock=_background_clock(store)
    pulses=[]
    for r in runs:
        if (r["opportunities_completed"] != 1 or len(r["pulses"]) != 1
                or r["background_every_source_ticks"] != 100
                or not r["background_during_activity"]
                or r["operator_supplied_goals"]):
            raise RuntimeError("Incompatible qualification receipt")
        p=r["pulses"][0]
        if (p["source_ticks"] != r["new_source_ticks"]+r["recovered_source_ticks"]
                or not p["phantasmagorium_configured"]):
            raise RuntimeError("Qualification receipt clock or donor mismatch")
        pulses.append(p)
    ids={p["request_id"] for p in pulses}
    if len(ids)!=len(pulses):
        raise RuntimeError("Duplicate physical opportunity")
    with closing(store.connect()) as db:
        canonical={k.removeprefix("small-tower:receipt:"):json.loads(v)
                   for k,v in db.execute("SELECT key,value FROM meta WHERE key LIKE 'small-tower:receipt:%'")}
    if set(canonical)!=ids:
        raise RuntimeError("Physical receipts missing from qualification journal")
    for p in pulses:
        c=canonical[p["request_id"]]
        if any(c[a]!=p[b] for a,b in (("elapsed","source_ticks"),("cursor","source_cursor"),
                                     ("replayed","replayed"),("busy","busy"),("deceased","deceased"))):
            raise RuntimeError("Qualification pulse differs from canonical receipt")
    ticks=sum(p["source_ticks"] for p in pulses)
    if (clock["source_ticks"]!=ticks or clock["pending_wake"] is not None
            or store.meta(PENDING) is not None):
        raise RuntimeError("Unreconciled canonical clock or world request")
    wakes={w["wake_id"]:w for r in runs for w in r["background_receipts"]}
    with ledger.connect() as db:
        actual={row["id"]:json.loads(row["receipt"]) for row in
                db.execute("SELECT id,receipt FROM wakes WHERE status='completed'")}
    if set(actual)!=set(wakes):
        raise RuntimeError("Qualification wake receipts differ from ledger")
    for key, receipt in actual.items():
        if any(wakes[key].get(k)!=v for k,v in receipt.items()):
            raise RuntimeError("Qualification wake evidence differs from ledger")
    snapshot=SmallTowerSource(source,world).snapshot()
    if int(store.meta(CURSOR) or 0)!=snapshot["cursor"] and pulses:
        raise RuntimeError("World cursor differs from canonical admission")
    return ticks


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workspace",type=Path,required=True)
    ap.add_argument("--tower-source",type=Path,required=True)
    ap.add_argument("--model",required=True)
    ap.add_argument("--resume-clean",action="store_true")
    ap.add_argument("--slice-seconds",type=float,default=0.,
                    help="Optional stop at the next completed opportunity; zero is full gate")
    a=ap.parse_args(argv)
    if not valid_local_model(a.model) or not math.isfinite(a.slice_seconds) or a.slice_seconds<0:
        raise ValueError("Invalid renderer or slice budget")
    work=a.workspace.resolve();source=a.tower_source.resolve()
    state=work/"doctor";world=work/"tower.json";progress=work/"qualification-progress.jsonl"
    manifest=work/"qualification-manifest.json"
    identity=runtime_identity(a.model,source)
    with research_profile():
        if a.resume_clean:
            if not manifest.is_file() or json.loads(manifest.read_text())!=identity:
                raise RuntimeError("Resume requires identical reviewed runtime and donor identity")
            if (work/"expression.jsonl").exists():
                raise RuntimeError("Trial has reached final expression; inspect its report")
        else:
            work.mkdir(parents=True,exist_ok=False)
            initialize_tower(state,source,world,epoch="qualify-"+uuid.uuid4().hex)
            durable(manifest,identity)
        runs=[json.loads(line) for line in progress.read_text().splitlines()] if progress.exists() else []
        total=validate_boundary(state,world,source,runs)
        started=time.monotonic()
        complete=False
        report=None
        while True:
            snapshot=SmallTowerSource(source,world).snapshot()
            if total>=MIN_TICKS:
                report=inspect_life(BrainStore(state/"brain.sqlite3"),snapshot,runs)
            if (snapshot["deceased"] or len(runs)>=MAX_OPPORTUNITIES
                    or (report is not None and report["supporting_mechanisms_observed"]["procedural_sequence_positive_use"])):
                complete=True
                break
            if a.slice_seconds and time.monotonic()-started>=a.slice_seconds:
                break
            r=run_tower_life(state,source,world,authorize=True,opportunities=1,
                steps=100,background_every_ticks=100,require_phantasmagorium=True)
            durable(progress,r,True);runs.append(r)
            total+=r["new_source_ticks"]+r["recovered_source_ticks"]
            print(json.dumps({"source_ticks":total,"opportunities":len(runs)}),flush=True)
        total=validate_boundary(state,world,source,runs)
        snapshot=SmallTowerSource(source,world).snapshot()
        expression_error="not_attempted_before_longitudinal_end"
        if complete and not snapshot["deceased"]:
            from doctor_lives.ipseity_local import local_turn
            from doctor_lives.speech_emission import SpeechSinkAck,digest
            def sink(text,key):
                durable(work/"expression.jsonl",{"key":key,"text":text},True)
                return SpeechSinkAck(key,"longitudinal-local-file",digest(text))
            try:
                local_turn(state,user_text="What is on your mind at present?",
                           model=a.model,governed=True,emit=sink,behavioral_realism=True)
                expression_error=None
            except Exception as exc:
                expression_error=type(exc).__name__
        report=inspect_life(BrainStore(state/"brain.sqlite3"),snapshot,runs)
        report.update(identity)
        report.update(recorded_opportunities=len(runs),clean_boundary=True,
                      longitudinal_budget_finished=complete,expression_error=expression_error)
        report["mechanical_gate_passed"]=(complete and report["alive"]
            and total>=MIN_TICKS and all(report["organs_observed"].values())
            and all(report["supporting_mechanisms_observed"].values())
            and expression_error is None)
        durable(work/"qualification.json",report)
        print(json.dumps(report,sort_keys=True),flush=True)
        return 0 if report["mechanical_gate_passed"] else 2 if not complete else 1


if __name__=="__main__":
    raise SystemExit(main())
