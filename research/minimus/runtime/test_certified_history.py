"""Original certified envelope/form comparison; no fabricated historical checkpoint claims."""
import argparse
import hashlib
import json
import pathlib
import sqlite3
import subprocess
import sys

def main():
    p = argparse.ArgumentParser()
    for x in ("exe", "root", "out"):
        p.add_argument("--"+x, required=True, type=pathlib.Path)
    a = p.parse_args()
    sys.path.insert(0, str(a.root))
    from doctor_lives.tower_ipseity import HEAD, TAIL, RECORD, _stable, _digest, verify_subject_history
    a.out.mkdir(parents=True, exist_ok=True)

    def item(text, diary=False):
        result = dict(organ="Mnemosyne", text=text, mode="recollection",
                      attribution="inferred", source_refs=[], external=False)
        if diary:
            result["diary_fragment"] = True
        return result

    def fixture(name, specs, tamper=None):
        path = a.out / (name+".sqlite3")
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
            prev = None
            last = None
            for idx, (version, content, binding) in enumerate(specs, 1):
                last = RECORD + "control:" + str(idx)
                payload = dict(subject="pretorius", sequence=idx, previous_sha256=prev,
                               key=last, phase="control", tick=idx, content=content)
                if version is not None:
                    payload["form_version"] = version
                if binding is not None:
                    payload["memory_binding"] = binding
                entry = dict(payload, sha256=_digest(payload))
                prev = entry["sha256"]
                db.execute("INSERT INTO meta VALUES(?,?)", (last, _stable(entry)))
            db.execute("INSERT INTO meta VALUES(?,?)", (HEAD, _stable(dict(sequence=len(specs), sha256=prev))))
            if last:
                db.execute("INSERT INTO meta VALUES(?,?)", (TAIL, last))
            if tamper:
                db.execute(*tamper)
        with sqlite3.connect(path) as db:
            db.row_factory = sqlite3.Row
            try:
                original = verify_subject_history(db)
            except PermissionError:
                original = None
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        result = subprocess.run([str(a.exe.resolve()), "certified-history-audit", str(path.resolve())],
                                capture_output=True, text=True)
        assert hashlib.sha256(path.read_bytes()).hexdigest() == before
        if original is None:
            assert result.returncode == 2 and not result.stdout, (name, result)
        else:
            assert result.returncode == 0, (name, result.stderr)
            expected = dict(scope="certified_history_structure_and_form_only",
                            history_entries=len(original),
                            subject_lines=sum(len(x["content"]) for x in original),
                            ownership_validated=False, admission_authority=False)
            assert json.loads(result.stdout) == expected, (name, result)
        return {"name": name, "certified_accepts": original is not None, "native_rc": result.returncode,
                "unchanged": True}

    legacy = (None, [item("I recall tea.")], None)
    v2 = (2, [item("Perhaps I ought to rest.")], None)
    bound = (2, [item("Drank tea.", True)], {"id": "test-only", "fingerprint": "0"*64})
    report = [
        fixture("empty", []),
        fixture("legacy", [legacy]),
        fixture("mixed", [legacy, v2, bound]),
        fixture("ungranted-diary", [(2, [item("Drank tea.")], None)]),
        fixture("quote-only", [(2, [item("“I recall tea.”")], None)]),
        fixture("third-person", [(2, [item("I think that Pretorius was cold.")], None)]),
        fixture("legacy-nonprefix", [(None, [item("Perhaps I ought to rest.")], None)]),
        fixture("unknown-form", [(3, [item("I recall tea.")], None)]),
        fixture("broken-head", [legacy, v2],
                ("UPDATE meta SET value=? WHERE key=?", (_stable(dict(sequence=0, sha256=None)), HEAD))),
        fixture("broken-tail", [legacy, v2],
                ("UPDATE meta SET value=? WHERE key=?", (RECORD+"control:1", TAIL))),
        fixture("altered-record", [legacy, v2],
                ("UPDATE meta SET value=replace(value, 'Perhaps I ought to rest.', 'I am hungry.') WHERE key=?",
                 (RECORD+"control:2",))),
    ]
    print(json.dumps({"fixtures": report, "scope": "envelope/form only; synthetic controls, not developed states"}))

if __name__ == "__main__":
    main()
