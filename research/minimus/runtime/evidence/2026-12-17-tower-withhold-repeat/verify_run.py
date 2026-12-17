"""Audit completed baseline and candidate prospective-life runs."""
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

baseline, candidate, exe = (Path(s).resolve() for s in sys.argv[1:])
epoch = "minimus-autonomous-life"
opener = "Rosa, what brings you to the tower today?"
repeat = "Good day. I am glad to have another opportunity to talk."

def inspect(folder, check):
    db = folder / "native.sqlite3"
    before = hashlib.sha256(db.read_bytes()).hexdigest()
    def call(action, policy, *args):
        return subprocess.run([exe, action, db, epoch, policy, *args],
                              text=True, capture_output=True, timeout=90)
    with sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True) as conn:
        rows = conn.execute("""
          SELECT p.id,p.tick,p.selected_action,e.content,e.state,m.source,
                 c.status,c.outcome,t.value,o.text
          FROM policy_decisions p
          JOIN commitments c ON c.source='telos:native:tower:'||p.id
          LEFT JOIN emissions e ON e.delivery_key='tower-conversation:'||p.id
          LEFT JOIN memories m ON m.source='local-emission:'||e.delivery_key
          LEFT JOIN meta t ON t.key='expression:tower-withheld:'||p.id
          LEFT JOIN memories o ON o.id=json_extract(p.state_pressure_json,'$.observation_memory_id')
          WHERE p.trigger='native_situated_source_choice'
          ORDER BY p.tick
        """).fetchall()
        assert len(rows) == 16
        evidence = []
        for policy, tick, choice, content, state, heard, status, outcome, audit, observation in rows:
            if choice != "converse":
                continue
            assert status in ("kept", "broken")
            file = Path(str(db) + ".written-transcript") / (policy + ".txt")
            if audit:
                assert check and content is None and heard is None and not file.exists()
                for table in ("memories", "events"):
                    assert conn.execute(f"SELECT 1 FROM {table} WHERE source=?",
                        ("local-emission:tower-conversation:"+policy,)).fetchone() is None
                assert conn.execute("SELECT 1 FROM minimus_native_requests WHERE id=?",
                                    ("tower-expression:"+policy,)).fetchone() is None
                for _ in range(2):
                    response = call("certified-tower-expression-preview", policy)
                    assert response.returncode == 0, response.stderr
                    assert json.loads(response.stdout) == dict(
                        state="withheld", key="tower-conversation:"+policy,
                        reason="no_new_grounded_content")
                with tempfile.NamedTemporaryFile() as token:
                    token.write(b"0"*64)
                    token.flush()
                    assert call("certified-tower-expression-ack", policy, token.name).returncode != 0
            else:
                assert state == "acknowledged" and file.read_text() == content and heard
            evidence.append(dict(tick=tick, policy=policy, physical_status=status, physical_report=outcome,
                                 written_line=content, withheld=bool(audit), self_heard=bool(heard),
                                 observation=observation))
    assert before == hashlib.sha256(db.read_bytes()).hexdigest()
    return dict(choices=[row[2] for row in rows], written=[r["written_line"] for r in evidence if r["written_line"]],
                withheld=sum(r["withheld"] for r in evidence), contacts=evidence)

a, b = inspect(baseline, False), inspect(candidate, True)
assert a["written"][0] == b["written"][0] == opener, (a, b)
assert a["written"].count(repeat) > 0 and repeat not in b["written"] and b["withheld"] > 0
assert a["choices"] == b["choices"], (a["choices"], b["choices"])
assert [(r["physical_status"],r["physical_report"]) for r in a["contacts"]] == [(r["physical_status"],r["physical_report"]) for r in b["contacts"]]
assert [r["observation"] for r in a["contacts"]] == [r["observation"] for r in b["contacts"]]
print(json.dumps(dict(baseline=a,candidate=b,matched_choices=True,matched_observations=True),indent=2))
