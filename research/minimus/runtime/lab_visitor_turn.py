"""Single-operator local lab adapter. Native code owns admission and recall."""
import argparse
import hashlib
import hmac
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid


def turn(exe, db, source, keyfile, actor, raw):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 .,'_-]{0,79}", actor):
        raise ValueError("Invalid lab actor label")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,63}", source):
        raise ValueError("Invalid enrolled auditory source ID")
    # One exact line, with only the transport terminator removed.
    raw = raw.removesuffix(b"\n").removesuffix(b"\r")
    line = raw.decode("utf-8")
    if not 0 < len(raw) <= 1000 or not line.strip() or any(ord(c) < 32 or ord(c) == 127 for c in line):
        raise ValueError("Provide one nonempty UTF-8 line (up to 1000 bytes)")
    key = keyfile.read_bytes()
    if len(key) != 32:
        raise ValueError("Expected a 32-byte enrolled auditory source key")
    exe, db = exe.resolve(strict=True), db.resolve(strict=True)

    def call(cmd, *args):
        p = subprocess.run([str(exe), cmd, str(db), *map(str, args)],
                           capture_output=True, timeout=30)
        if p.returncode:
            raise ValueError(f"Native lab refused {cmd}")
        return json.loads(p.stdout)

    state = call("certified-quiet-inspect")
    digest = call("certified-fingerprint")["state_sha256"]
    tick = state["waking_tick"] + 1
    event = "lab-console-" + uuid.uuid4().hex
    # Same authoring envelope as the enrolled fixture; the character's
    # actual cognitive policy remains native, not supplied by the terminal.
    text = f"I hear {actor} say: ".encode() + raw
    vector = b"[0,0,0,0,0,0,0,0,0,0.2,0,0]"
    fields = ("MINIMUS:AS004:social:v1", "pretorius", source, "auditory",
              event, str(tick), str(state["state_revision"]), state["checkpoint_sha256"], digest, actor)
    payload = ("\n".join(fields) + "\n").encode() + vector + b"\n" + text
    with tempfile.TemporaryDirectory(prefix="minimus-lab-turn-") as tmp:
        base = Path(tmp)
        data, appraisal, token = (base / name for name in ("line", "appraisal", "token"))
        data.write_bytes(text)
        appraisal.write_bytes(vector)
        token.write_text(hmac.new(key, payload, hashlib.sha256).hexdigest(), encoding="ascii")
        ingress = call("certified-social", source, "auditory", event, tick, data, appraisal, actor, token)
    preview = call("certified-lab-recall-reply", actor)
    reply = preview["proposal"]
    # A statement cannot accidentally re-offer an older pending reply.
    if reply and reply["question_event_id"] != ingress["event_id"]:
        reply = None
    return dict(scope="local_lab_console_turn", actor=actor,
                source_event=event, ingress=ingress, proposal=reply,
                proposal_sha256=hashlib.sha256(reply["text"].encode()).hexdigest() if reply else None,
                delivery_authority=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for flag in ("exe", "db", "keyfile"):
        p.add_argument("--" + flag, type=Path, required=True)
    for flag in ("actor", "source"):
        p.add_argument("--" + flag, required=True)
    a = p.parse_args()
    try:
        result = turn(a.exe, a.db, a.source, a.keyfile, a.actor, sys.stdin.buffer.read(1003))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        if isinstance(exc, OSError):
            p.exit(2, "Lab turn could not read or write a required local file\n")
        p.exit(2, f"{exc}\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
