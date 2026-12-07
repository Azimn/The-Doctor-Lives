"""Native checkpoint controls against the real pinned Tower and sealed brain.

No fake physical actions or fabricated receipt admissions. The harness
interrupts the authentic host at the checkpoint transaction, then tests the
same admitted suffix on independent frozen copies of that cartridge.
"""
import hashlib
import hmac
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
DOMAIN = "MINIMUS:AS004:tower-source-progress:v1"
FAULTS = (
    "tower-progress-written",
    "tower-progress-before-commit",
    "tower-progress-after-commit",
)


def rows(db, sql, args=()):
    with sqlite3.connect(db) as conn:
        return conn.execute(sql, args).fetchall()


def event_tags(provider, snapshot):
    tags = []
    for event in snapshot["events"]:
        receipt = provider.event_receipt(event)
        assert provider.verify_receipt(receipt)
        tag = receipt.kind + ":" + receipt.event_id
        assert tag.split(":", 1)[1].startswith("L" + str(event["sequence"]) + "-")
        tags.append(tag)
    assert len(tags) == len(set(tags))
    return tags


def source_prefix(epoch):
    return "virtual-world:small-tower:" + epoch + ":"


def assert_progress(native, db, provider, epoch):
    """Compare every checkpointed visible original event to the event ledger."""
    snap = provider.snapshot()
    status = native("certified-tower-progress", db, epoch, "-")
    assert status["scope"] == "sealed_tower_source_progress", status
    assert status["cursor"] == snap["cursor"], (status, snap["cursor"])
    tags = event_tags(provider, snap)
    assert status["anchor"] == (tags[-1] if tags else ""), (status, tags)
    for tag in tags:
        assert native("certified-tower-progress", db, epoch, tag)["seen"], tag
        source = source_prefix(epoch) + tag
        linked = rows(
            db,
            "SELECT e.id,m.id,m.evidence_class,m.external FROM events e "
            "JOIN memories m ON m.source_event_id=e.id AND m.source=e.source "
            "WHERE e.source=?",
            (source,),
        )
        assert len(linked) == 1 and linked[0][2:] == ("lived_runtime_memory", 0), linked
    ledger = rows(
        db,
        "SELECT substr(source,length(?)+1) FROM events WHERE substr(source,1,length(?))=?",
        (source_prefix(epoch), source_prefix(epoch), source_prefix(epoch)),
    )
    physical = {tag for (tag,) in ledger if tag.startswith(("observation:L", "action:L"))}
    assert physical == set(tags), (physical, tags)
    return status


def make_fault_wrapper(out, exe, fault_exe):
    """A test-only executable adapter; production host still strips fault env."""
    control = out / "checkpoint-interrupted.json"
    wrapper = out / "native-checkpoint-fault"
    script = f"""#!{sys.executable}
import json, os, pathlib, sys
normal = {str(exe)!r}
fault = {str(fault_exe)!r}
control = pathlib.Path({str(control)!r})
args = sys.argv[1:]
if len(args) == 8 and args[0] == "certified-tower-source-advance":
    manifest = json.loads(pathlib.Path(args[6]).read_text())
    if any(tag.startswith("action:L") for tag in manifest) and not control.exists():
        control.write_text(json.dumps({{"args": args[2:6], "manifest": manifest}}))
        env = dict(os.environ, MINIMUS_RT_FAULT="tower-progress-before-commit")
        os.execve(fault, [fault, *args], env)
os.execv(normal, [normal, *args])
"""
    wrapper.write_text(script)
    wrapper.chmod(0o700)
    return wrapper, control


def snapshot_suffix(provider, prior):
    snap = provider.snapshot(prior["cursor"])
    assert snap["cursor"] > prior["cursor"]
    tags = event_tags(provider, snap)
    assert tags and len(tags) <= 256
    return snap, tags


def checkpoint_args(native, db, epoch, out, key, prior, snap, tags, label,
                    *, manifest_override=None, revision=None, token_override=None):
    state = native("certified-quiet-inspect", db)
    digest = native("certified-fingerprint", db)["state_sha256"]
    manifest = (
        json.dumps(tags, separators=(",", ":"))
        if manifest_override is None else manifest_override
    )
    revision = revision or snap["revision"]
    fields = [
        DOMAIN, "pretorius", epoch, str(prior["cursor"]), str(snap["cursor"]),
        prior["anchor"], revision, str(state["waking_tick"]),
        str(state["state_revision"]), state["checkpoint_sha256"], digest, manifest,
    ]
    token = hmac.new(bytes.fromhex(key), "\n".join(fields).encode(), hashlib.sha256).hexdigest()
    if token_override is not None:
        token = token_override
    packet = out / (label + ".manifest.json")
    signature = out / (label + ".signature")
    packet.write_text(manifest)
    signature.write_text(token)
    return (
        "certified-tower-source-advance", db, epoch, prior["cursor"], snap["cursor"],
        revision, packet, signature,
    )


def raw_native(exe, args, code, fault=None):
    env = dict(os.environ)
    env.pop("MINIMUS_RT_FAULT", None)
    if fault:
        env["MINIMUS_RT_FAULT"] = fault
    p = subprocess.run(
        [str(exe), *map(str, args)], capture_output=True, text=True,
        env=env, timeout=120,
    )
    assert p.returncode == code, (args, fault, p.returncode, p.stdout, p.stderr)
    return json.loads(p.stdout) if code == 0 else None


def clock(native, db):
    info = native("certified-quiet-inspect", db)
    return tuple(info[key] for key in (
        "waking_tick", "neural_tick", "state_revision", "checkpoint_sha256",
    ))


def run_progress_controls(a, native, host, db, provider, epoch, key, pending):
    """Called after dispatching an authentic native sleep intention."""
    wrapper, control = make_fault_wrapper(a.out, a.exe, a.fault)
    failed = host(exe=wrapper, expect_failure=True)
    assert "certified-tower-source-advance" in failed.stderr, failed.stderr
    assert control.exists(), failed.stderr
    intercepted = json.loads(control.read_text())
    assert any(tag.startswith("action:L") for tag in intercepted["manifest"])
    # The prior transaction already admitted the physical completion.
    # Its cognitive work and the world action cannot be run a second time.
    prior = native("certified-tower-progress", db, epoch, "-")
    assert prior["pending"] is None
    assert not provider.snapshot()["busy"]
    assert rows(db, "SELECT status FROM commitments WHERE id=?",
                (pending["commitment_id"],)) == [("kept",)]
    snap, tags = snapshot_suffix(provider, prior)
    assert tags == intercepted["manifest"]
    assert all(native("certified-tower-progress", db, epoch, tag)["seen"] for tag in tags)
    assert prior["cursor"] == int(intercepted["args"][1])
    assert snap["cursor"] == int(intercepted["args"][2])
    before = clock(native, db)
    initial_bytes = hashlib.sha256(db.read_bytes()).hexdigest()
    terminal_tag = next(tag for tag in tags if tag.startswith("action:L"))
    terminal_source = source_prefix(epoch) + terminal_tag
    memory = rows(db, "SELECT id FROM memories WHERE source=?", (terminal_source,))
    assert len(memory) == 1
    assert len(rows(db, "SELECT value FROM meta WHERE key LIKE 'phantasmagorium:minimus-event:%'")) == 1

    # Validly signed but independently incomplete, duplicate, out-of-order,
    # malformed and nonexistent receipt manifests must fail atomically.
    forged = terminal_tag[:-1] + ("0" if terminal_tag[-1] != "0" else "1")
    invalid = {
        "omitted": json.dumps([tag for tag in tags if tag != terminal_tag]),
        "duplicate": json.dumps(tags + [terminal_tag]),
        "forged": json.dumps([forged if tag == terminal_tag else tag for tag in tags]),
        "not-array": '{"receipt":"invented"}',
        "malformed": "[",
        "revision-observation": json.dumps(["observation:" + "a" * 48]),
        "oversized": json.dumps([terminal_tag] * 257),
    }
    if len(tags) > 1:
        invalid["reversed"] = json.dumps(list(reversed(tags)))
    for label, bad in invalid.items():
        args = checkpoint_args(native, db, epoch, a.out, key, prior, snap, tags,
                               label, manifest_override=bad)
        raw_native(a.exe, args, 2)
        assert hashlib.sha256(db.read_bytes()).hexdigest() == initial_bytes, label
        assert clock(native, db) == before
    args = checkpoint_args(native, db, epoch, a.out, key, prior, snap, tags,
                           "wrong-token", token_override="0" * 64)
    raw_native(a.exe, args, 2)
    assert hashlib.sha256(db.read_bytes()).hexdigest() == initial_bytes

    # Independent crash copies use the same authentic admitted source
    # suffix, not manufactured database rows or a second cognitive engine.
    for label in FAULTS:
        clone = a.out / (label + ".sqlite3")
        shutil.copyfile(db, clone)
        args = checkpoint_args(native, clone, epoch, a.out, key, prior, snap, tags, label)
        raw_native(a.fault, args, 91, fault=label)
        native("certified-quiet-inspect", clone)  # SQLite rollback recovery.
        assert clock(native, clone) == before
        recovered = native("certified-tower-progress", clone, epoch, "-")
        if label == "tower-progress-after-commit":
            assert recovered["cursor"] == snap["cursor"]
            raw_native(a.exe, args, 2)  # stale signed checkpoint
        else:
            assert recovered == prior, (label, recovered, prior)
            outcome = raw_native(a.exe, args, 0)
            assert outcome["cursor"] == snap["cursor"] and outcome["admitted"] == len(tags)
        assert_progress(native, clone, provider, epoch)
        assert rows(clone, "SELECT id FROM memories WHERE source=?", (terminal_source,)) == memory
        assert clock(native, clone) == before

    # Real host restart on the original cartridge recovers the checkpoint,
    # then reserves another native intention. No repeat of sleep or dreaming.
    recovered = host("reserve")
    assert recovered["pending"]["policy"] != pending["policy"], recovered
    assert recovered["admitted"] == [] or all(
        not event.get("intention_closed") for event in recovered["admitted"]
    )
    assert_progress(native, db, provider, epoch)
    assert rows(db, "SELECT id FROM memories WHERE source=?", (terminal_source,)) == memory
    assert len(rows(db, "SELECT value FROM meta WHERE key LIKE 'phantasmagorium:minimus-event:%'")) == 1
    assert rows(db, "SELECT status FROM commitments WHERE id=?",
                (pending["commitment_id"],)) == [("kept",)]
    print(json.dumps({
        "authentic_source_checkpoint_controls": len(FAULTS),
        "authenticated_invalid_manifests_refused": len(invalid) + 1,
        "checkpoint_recovery_without_duplicate_cognition": True,
        "source_cursor": snap["cursor"],
        "admitted_suffix": len(tags),
        "native_clock_unchanged_by_checkpoint": True,
        "original_sleep_receipt_preserved": True,
    }))
