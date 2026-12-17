"""Write one explicitly approved native reply to a disposable lab file sink.

Run only with exclusive operator control of the lab cartridge. This is not
Tower ingress or public chat. Never retry into a different output directory
if a write may already have happened.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from doctor_lives.speech_emission import (
    SpeechEmissionJournal, SpeechEmissionUncertain, SpeechSinkAck,
)


def deliver(exe, db, actor, event, expected, output):
    if not re.fullmatch(r"evt_[0-9a-f]{32}", event):
        raise ValueError("Expected an exact native question event ID")
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Expected the approved SHA-256")
    exe, db = exe.resolve(strict=True), db.resolve(strict=True)

    def call(cmd, *args, path=db):
        reply = subprocess.run([str(exe), cmd, str(path), *map(str, args)],
                               capture_output=True, timeout=30)
        if reply.returncode:
            raise ValueError(f"Native lab refused {cmd}")
        return json.loads(reply.stdout)

    if output.exists():
        raise ValueError("Output already exists; inspect it before any recovery")
    key = "lab-reply:" + event
    clocks = call("certified-quiet-inspect")
    before = call("certified-fingerprint")["state_sha256"]
    preview = call("certified-lab-recall-reply", actor)
    proposal = preview["proposal"]
    if (not proposal or proposal["question_event_id"] != event or
            proposal["delivery_key"] != key):
        raise ValueError("No matching current proposal for this actor")
    words = proposal["text"]
    if hashlib.sha256(words.encode()).hexdigest() != expected:
        raise ValueError("Current proposal differs from the approved text")
    if call("certified-fingerprint")["state_sha256"] != before:
        raise ValueError("Cartridge changed during approval validation")
    output.mkdir(mode=0o700, exist_ok=False)
    written = output / "spoken.txt"

    def sink(text, delivery_key):
        with written.open("xb") as f:
            f.write(text.encode())
            f.flush()
            os.fsync(f.fileno())
        fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return SpeechSinkAck(delivery_key, "minimus-operator-lab-file",
                             hashlib.sha256(written.read_bytes()).hexdigest())

    with SpeechEmissionJournal(output) as journal:
        journal.prepare(key, words, before_tick=clocks["waking_tick"],
                        before_neural_tick=clocks["neural_tick"])
        journal.emit_once(key, sink)
    jpath = output / "speech_emission.sqlite3"
    digest = call("speech-source-digest", path=jpath)["journal_sha256"]
    call("certified-lab-file-import", jpath, digest, key)
    receipt = call("certified-hear-ack", key)
    return dict(scope="local_lab_written_reply", actor=actor,
                delivery_key=key, content_sha256=expected, receipt=receipt)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("exe", "db", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    for name in ("actor", "event", "sha256"):
        p.add_argument("--" + name, required=True)
    a = p.parse_args()
    try:
        result = deliver(a.exe, a.db, a.actor, a.event, a.sha256, a.output)
    except (OSError, ValueError, SpeechEmissionUncertain, subprocess.TimeoutExpired) as exc:
        p.exit(2, f"{exc}. If output exists, do not retry; reconcile it locally.\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
